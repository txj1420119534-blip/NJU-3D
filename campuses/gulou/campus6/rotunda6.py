"""Photograph full spherical fields at verified positions in the film.

Each output is six equal square exposures with an actual guard band. The
physical pupil is centred for projection. Sun, camera time, animation and
all pose data are taken from the corresponding camera negative.
"""
import argparse,sys,json,subprocess,hashlib,os,math,time
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stills6 import read,common,carry,digest

NODES=[
    (481,'gate','汉口路校门','穿过两边门柱，中大路在树荫下伸向北园。'),
    (795,'avenue','中大路','看向树下的单车，再回望汉口路。落叶和骑行者停在正片这一刻。'),
    (1960,'rabe','拉贝旧居','看向入口台阶、二层阳台和坡屋顶。周边城市建筑为估建。'),
    (1540,'archive','校史博物馆','沿着两侧展柜回望展厅。展陈与内装含推定。'),
    (995,'bell','钟亭与小礼拜堂','钟亭的红柱和小礼拜堂的拱窗分列在视野两侧。'),
    (2370,'observatory','天文楼上空','从上空看屋面圆顶、地面的步道和校园边界。'),
    (3015,'steps','郑钢楼','从台阶下看柱脚与门洞，回望校园里的树影。'),
    (4036,'hall','大礼堂','抬头看屋顶和脊饰，转过身看礼堂前的小径。'),
    (4230,'stalls','大礼堂池座','银幕上放映的是北大楼。座椅、灯具和放映活动含推定。'),
    (4596,'threshold','北大楼前','从台阶前向上看塔身，再转身望草坪。'),
    (5155,'threshold','北大楼门厅','走过台阶回望来路。门厅尺度和装饰含推定。'),
    (5445,'reading','北大楼阅览室','灯下的书桌、书柜与窗边陈设属于室内想象。')
]
FACES='NESWUD'


def catalogue(take):
    edit=read(take/'edit.json')
    proof=read(take/'sweep.json')
    track=take/'camera.txt'
    lines=track.read_text().splitlines()
    if (digest(track)!=edit['hash'] or proof['poses_sha256']!=edit['hash'] or edit['frames']!=5742
            or proof['failures'] or proof['measurements_sha256']!=digest(take/'rays.csv')
            or edit['fps']!=24 or len(lines)!=edit['frames']):raise ValueError('Camera edition')
    result=[]
    for key,(frame,code,title,detail) in enumerate(NODES,1):
        pose=lines[frame]
        p=list(map(float,pose.split()))
        index=int(p[-1])
        s=edit['shots'][index]
        if (s['name']!=code or not s['first']<=frame<s['stop'] or len(p)!=16
                or not all(map(math.isfinite,p)) or abs(p[11]*24-frame)>.001
                or proof['shots'][index]['issues']):raise ValueError(('Pose mismatch',key,code))
        result.append(dict(key=key,name=code,shot=index+1,title=title,text=detail,frame=frame,pose=pose))
    return result


def signature(o):
    seq=catalogue(o.take)
    _,stamp=common(o)
    stamp['renderer']=digest(o.renderer)
    stamp['sweep']=digest(o.take/'sweep.json')
    stamp['verges']=digest(o.stage/'survey.parts.json')
    if o.courtyard:
        from develop6 import garden
        stamp['courtyard']=garden(o.courtyard,stamp['scene'],stamp['cameras'])
    env=os.environ.copy()
    carry(o,'rider',stamp,env)
    lamps={}
    carry(o,'show',stamp,lamps)
    env.update(lamps)
    return seq,stamp,env


def capture(o):
    seq,stamp,env=signature(o)
    first=o.first
    stop=o.last or len(seq)
    if not 1<=first<=stop<=len(seq):raise ValueError('Node range')
    side,b,n=o.side,o.border,o.samples
    if (side%8 or b%4 or not 128<=side<=2048 or not 4<=b<=side//5 or not 1<=n<=48
            or not o.proof and (side<1024 or n<4 or b<16)):raise ValueError('Cube quality')
    w=side+2*b
    o.out.mkdir(parents=True,exist_ok=False)
    rows=seq[first-1:stop]
    txt=o.out/'nodes.txt'
    with txt.open('x',encoding='ascii') as f:
        for row in rows:f.write(row['pose']+'\n')
    cmd=[o.renderer.resolve(),o.stage,o.maps,txt,o.field,str(side),str(b),str(n),str(first)]
    if o.courtyard:cmd.append(o.courtyard)
    print(len(rows),'nodes',side,b,n,flush=True)
    with (o.out/'expose.log').open('xb') as log,subprocess.Popen(cmd,stderr=log,stdout=subprocess.PIPE,env=env) as p:
        for row in rows:
            tag=f"{row['key']:02}-{row['name']}"
            start=time.monotonic()
            cards={}
            for d in FACES:
                data=p.stdout.read(w*w*3)
                if len(data)!=w*w*3:raise EOFError((tag,d))
                im=Image.frombytes('RGB',(w,w),data)
                path=o.out/(tag+'-'+d+'.png')
                with path.open('xb') as dest:im.save(dest,format='PNG',compress_level=3)
                with Image.open(path) as card:
                    if card.size!=(w,w) or card.tobytes()!=data:raise ValueError('Corrupt image')
                cards[d]=dict(file=path.name,sha256=digest(path),size=path.stat().st_size,
                              rgb=hashlib.sha256(data).hexdigest())
            meta=dict(node=row,faces=cards,source=stamp,side=side,border=b,samples=n,proof=o.proof,exposure='pinhole')
            with (o.out/(tag+'.json')).open('x',encoding='utf8') as f:
                json.dump(meta,f,ensure_ascii=False,indent=2,allow_nan=False)
            print(tag,round(time.monotonic()-start,3),'s',flush=True)
        if p.stdout.read(1) or p.wait():raise RuntimeError('Incomplete exposure sequence')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('stage','maps','field','take','renderer','rider','leaves','out'):p.add_argument(k,type=Path)
    p.add_argument('--first',type=int,default=1)
    p.add_argument('--last',type=int)
    p.add_argument('--side',type=int,default=1280)
    p.add_argument('--border',type=int,default=24)
    p.add_argument('--samples',type=int,default=6)
    p.add_argument('--proof',action='store_true')
    p.add_argument('--courtyard',type=Path,help='Additional Rabe garden meshes')
    capture(p.parse_args())
