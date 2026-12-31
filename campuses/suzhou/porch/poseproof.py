"""Pin each matched seating / orientation render to its real input."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

from PIL import Image,ImageDraw,ImageFont
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from poseviews import Audit,cameras,digest

FRAMES=[
    ('Frame1857','南雍楼  ·  第 1,857 帧，双膝移至座阶前缘'),
    ('StepReader','座阶侧面  ·  书页抬至视线下方'),
    ('Knee','台阶灯  ·  低处看鞋底与踏面'),
    ('TianshuReaders','天枢楼  ·  读者转向桌面'),
    ('TianshuLap','阅览桌  ·  桌沿和膝部净空'),
    ('ArcTable','弧形长座  ·  茶几离开鞋面'),
    ('LunchBoard','十八食堂  ·  桌面上方的书脊'),
    ('LunchFrame','十八食堂  ·  桌下支架和踏脚空间'),
    ('CommunityDesk','社区长桌  ·  手掌托书'),
    ('CommunityLap','社区长桌  ·  侧看横撑与腿部净空'),
    ('LunchTray','十七食堂  ·  对坐餐盘'),
    ('TrayHands','十七食堂  ·  左手和餐盘外沿'),
    ('LectureChair','下沉报告厅  ·  复查座椅靠背和阅读距离'),
    ('WestDesk','西区  ·  木长凳上的读者'),
    ('CycleWheel','自行车旁  ·  鞋和车轮'),
    ('StackSide','图书馆  ·  从侧墙转向通道'),
    ('PuFoot','朴园  ·  在架空层转身'),
    ('Servicedesk','大礼堂  ·  入口接待台'),
    ('PlantEdge','绿篱边  ·  移开鞋跟'),
    ('PondG14','羲和广场  ·  水面正视'),
    ('PondBook','池畔  ·  书页与折顶构成的原创图案'),
    ('PondFace','池畔  ·  柱廊、水面和倒影')]
NAMES=' '.join(k for k,_ in FRAMES)


def read(f):
    return json.loads(f.read_text())


def check(previous,current,trial,proof):
    runs=[]
    cameras_used=[]
    shots=read(trial/'views.json')
    if shots!=read(trial/'b/campus.json')['cameras']:
        raise ValueError('replaced camera index')
    if json.loads(json.dumps(cameras(Audit(current))))!=shots:
        raise ValueError('reopen camera')
    for label,src in zip(['a','b'],[previous,current]):
        s=trial/label
        data=read(s/'campus.json')
        origin=read(s/'source.json')
        mark=read(src/'splice.json')
        if (mark['preview'] or origin!={k:mark[k] for k in ('mesh','catalogue')}
                or digest(src/'campus.json')!=origin['catalogue']
                or digest(src/'mesh.bin')!=origin['mesh']
                or digest(s/'mesh.bin')!=origin['mesh']
                or data!=dict(read(src/'campus.json'),cameras=shots)):
            raise ValueError('source '+label)
        run=trial/(label+'-render')
        config=read(run/'run.json')
        if (config['frames']!=NAMES.split() or config['motion'] or config['stills']!='png'
                or any(config[k]!=v for k,v in dict(width=960,height=540,spp=8,
                                                     sun=1.,ambient=1.,exposure=1.).items())
                or config['source_sha256']!=digest(s/'campus.json')):
            raise ValueError('render '+label)
        runs.append(dict(config,origin=origin))
        cameras_used.append(digest(run/'camera.txt'))
    if len(set(cameras_used))!=1:raise ValueError('moved camera')
    contact=read(proof)
    if (any(contact[k]!=runs[1]['origin'][k] for k in runs[1]['origin'])
            or contact['unexpected_hits'] or contact['figures']!=559):
        raise ValueError('figure clearance')
    return dict(runs=runs,view_hash=cameras_used[0],contact=contact)


def build(previous,current,trial,proof,out,font):
    job=check(previous,current,trial,proof)
    accent='#8d3542'
    ink='#213137'
    series={}
    for i,(key,title) in enumerate(FRAMES):
        pair=[]
        for j,letter in enumerate('ab'):
            path=trial/(letter+'-render')/(key+'.png')
            with Image.open(path) as im:
                if (im.size!=(960,540) or im.mode!='RGB' or
                    sha256(im.tobytes()).hexdigest()!=job['runs'][j]['rgb24_sha256'][key]):
                    raise ValueError(path)
                pair.append(im.copy())
        delta=np.max(np.abs(np.asarray(pair[0],np.int16)-np.asarray(pair[1],np.int16)),axis=2)
        series[key]=dict(title=title,pixels_changed=int(np.count_nonzero(delta)),
                         contrast16=int(np.count_nonzero(delta>=16)))
        if not series[key]['contrast16']:raise ValueError('no visible change '+key)
        if i%11==0:
            page=Image.new('RGB',(1580,1730),'#f7f6f1')
            g=ImageDraw.Draw(page)
            def label(x,y,s,size=20,c=ink,anchor='lt'):
                face=ImageFont.truetype(font,size,index=2)
                g.text((x,y),s,font=face,anchor=anchor,fill=c)
            label(30,23,['座阶、阅览桌与食堂','手持物、行人朝向与广场'][i//11],38)
            label(1546,33,'苏州校区    /    配对实渲    '+str(1+i//11)+'  ·  2',21,accent,'rt')
            label(31,84,'每组左图为修订前，右图为修订后。相机、太阳、曝光和采样保持一致。',21)
            g.line((31,124,1548,124),fill='#c8ccca',width=2)
        n=i%11
        x=30+n%2*770
        y=145+n//2*257
        label(x,y,f'{i+1:02}',20,accent)
        label(x+47,y,title,20)
        for j,im in enumerate(pair):
            page.paste(im.resize((368,207),Image.Resampling.LANCZOS),(x+j*374,y+32))
        if n==10:
            a,b=800,y
            notes=[['座面复核','559 人，含 81 个坐姿与 26 份餐盘。','小腿与桌下支架需在低机位另查。'],
                   ['表现范围','人物与室内陈设表示使用方式，未采集真人形象。','池畔图案为自行设计的几何组合。']][i//11]
            label(a,b,notes[0],23,accent)
            for j,s in enumerate(notes[1:]):label(a,b+50+j*38,s,19)
            label(a,b+184,'SJ01   /   960 × 540 px   /   8 samples per pixel',17,'#506b6c')
            label(31,1697,'NJU-3D     苏州 01     ·     站位与接触检查',16,'#506b6c')
            if i==10:out.mkdir()
            img=out/('figures-'+str(i//11+1)+'.jpg')
            page.save(img,quality=92,subsampling=0,optimize=True)
            job[img.name]=digest(img)
    job['differences']=series
    with (out/'figures.json').open('x') as fp:
        fp.write(json.dumps(job,ensure_ascii=False,indent=1,allow_nan=False)+'\n')
    print(job['view_hash'],len(series),min(q['contrast16'] for q in series.values()))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('previous','current','trial','proof','out'):p.add_argument(k,type=Path)
    p.add_argument('--font',default='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
    build(**vars(p.parse_args()))
