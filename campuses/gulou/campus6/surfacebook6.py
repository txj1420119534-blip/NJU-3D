"""Build a self-contained material study from fourteen matched exposures.

'day'/'night' are slot names in the shared optical comparator, not clock
values. The embedded JPEG plates at native size are the exact camera outputs.
"""
import argparse
import base64
import json
from pathlib import Path
import sys
from PIL import Image

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from surfaceproof6 import sha, SHOTS
from twilight6 import webp

NOTES={
    'sprig':('爬山虎','北大楼的爬山虎','看橙叶的主脉如何分叉，再把竖线移到左侧的灰砖上。',.33,.36),
    'star':('红星','北大楼塔尖','从红星的折面移到屋脊，比较釉瓦和金属下缘的反光。',.49,.54),
    'north':('北大楼','北大楼南面','放大塔窗，观察爬山虎在阳光和檐影中的深浅。',.51,.42),
    'gate':('校门','汉口路校门','从右边门柱的红字往下看石材分缝和路面的反光。',.72,.62),
    'museum':('博物馆','校史博物馆','比较屋面和瓦口，再往下看二层的一排窗格。',.49,.45),
    'timber':('木扶手','校史博物馆木梯','沿扶手转角向左看木面高光，再对照灰白墙面。',.47,.59),
    'east':('东大楼','东大楼正立面','比较砖墙上日照和树荫交界的地方，留意原有砖缝。',.51,.7),
    'tiles':('回廊','西大楼回廊','看尽头和右手边的墙。近处的抹灰、木条与砖应有不同的颗粒感。',.59,.52),
    'hall':('大礼堂','大礼堂前','把树干与红门放在同一幅里，比较两种表面对光的反应。',.61,.61),
    'foyer':('观众席','大礼堂入口','透过砖柱看舞台和顶棚。注意室内墙面是否残留室外的雨痕。',.49,.44),
    'date':('一九一九','北大楼奠基石','看数字边缘、石板的颗粒和上方压顶背光处的明暗。',.405,.56),
    'threshold':('石柱','北大楼南门','沿柱脚的阴影往上看柱身，再与门扇的木色对照。',.695,.556),
    'corridor':('走廊','北大楼走廊','比较顶灯周围的粉刷表面和墙裙处的接缝。',.39,.35),
    'reading':('灯下','北大楼阅览室','从木桌、书柜看到窗框和墙角。室内布置是复原设想。',.46,.6)
}
SCANS={'brick_wall_08':'旧砖','asphalt_07':'沥青','bark_platanus':'悬铃木树皮',
       'fine_grained_wood':'细纹木','granular_concrete':'混凝土','grey_plaster':'灰色抹灰'}


def assemble(folder,out,roll,width):
    native=width==2048
    extension='jpg' if native else 'webp'
    record=out.with_suffix('.json')
    if out.suffix!='.html' or out.exists() or record.exists():
        raise ValueError('Choose a fresh output name')
    evidence=folder/'evidence.json'
    proof=json.loads(evidence.read_bytes())
    credits=HERE/'patina6.json'
    if (tuple(proof['shots'])!=SHOTS or proof['format']!='.jpg'
        or proof['dimensions']!=[2048,864] or proof['sources']!=sha(credits)
        or proof['samples']<1 or len(proof['pairs'])!=len(SHOTS)
        or proof['old']==proof['finish']):raise ValueError('Expected paired material study')
    assets=json.loads(credits.read_bytes())
    if set(assets)!=set(SCANS):raise ValueError('Update captions')
    camera=folder/'camera.txt'
    shots=roll/'camera.txt'
    if sha(camera)!=proof['camera'] or sha(shots)!=proof['picture_edit']:
        raise ValueError('Camera digest')
    track=shots.read_bytes().splitlines(keepends=True)
    book=json.loads((roll/'edit.json').read_bytes())
    middle={e['name']:e['first']+e['frames']//2 for e in book['shots']}
    if (book['hash']!=proof['picture_edit'] or proof['frames']!=[middle[k] for k in SHOTS]
        or camera.read_bytes()!=b''.join(track[middle[k]] for k in SHOTS)):
        raise ValueError('Cut list does not match printed camera')
    rows=[]; history=[]
    for key,pair in zip(SHOTS,proof['pairs']):
        short,title,note,x,y=NOTES[key]
        frame=middle[key]
        pose=[float(v) for v in track[frame].split()]
        if (pair['name']!=key or pair['frame']!=frame or len(pose)!=16
            or proof['raw_rgb']['old'][key]==proof['raw_rgb']['finish'][key]):
            raise ValueError(key)
        item=dict(short=short,title=title,note=note,key=key,frame=frame,
                  focus=[x,y],focal=pose[5],w=width,h=width*27//64)
        stat=dict(title=title,key=key,frame=frame,lens=pose[:8],clock=pose[11],
                  mean_absolute_rgb=pair['mean_absolute_rgb'],changed_fraction=pair['changed_fraction'])
        for j,(name,version) in enumerate([('day','old'),('night','finish')]):
            p=folder/version/(key+'.jpg')
            d=sha(p)
            if d!=pair['sha256'][j]:raise ValueError(p)
            with Image.open(p) as im:
                im.load()
                if im.mode!='RGB' or list(im.size)!=proof['dimensions']:raise ValueError(p)
                if native:
                    item[name]='data:image/jpeg;base64,'+base64.b64encode(p.read_bytes()).decode('ascii')
                    meta=dict(width=im.width,height=im.height,sha256=d,bytes=p.stat().st_size)
                else:
                    item[name],meta=webp(im,width,86)
                if j:item['thumb'],_=webp(im,256,78)
            stat[name]=dict(**meta,side=version,original=d,pixels=proof['raw_rgb'][version][key])
        if stat['day']['sha256']==stat['night']['sha256']:raise ValueError('Identical plates')
        rows.append(item);history.append(stat)
    stock=dict(extension=extension,samples=proof['samples'],
               edition='2048 × 864 · JPEG 原幅' if native else '1024 × 432 · WebP 浏览版',
               credits=[dict(zh=zh,authors=assets[k]['authors'],source=assets[k]['source'])
                        for k,zh in SCANS.items()])
    spec=json.dumps(dict(plates=rows,width=width,stock=stock),ensure_ascii=False,
                    separators=(',',':'),allow_nan=False).replace('</','<\\/')
    html=(HERE/'twilight6.html').read_text()
    if html.count('/*PAIRS*/')!=1:raise ValueError('Viewer marker')
    html=html.replace('暮色到北园','砖石与叶脉').replace('01 / 07','01 / 14')
    with out.open('x',encoding='utf8') as f:f.write(html.replace('/*PAIRS*/',spec))
    log=dict(file=out.name,bytes=out.stat().st_size,sha256=sha(out),width=width,
             plates=history,stock=stock,evidence=sha(evidence),control=proof['old'],
             treatment=proof['finish'],bank=proof['bank'],inputs=proof['negative'],
             camera=proof['camera'],edit=proof['picture_edit'])
    with record.open('x',encoding='utf8') as f:
        json.dump(log,f,ensure_ascii=False,indent=2,allow_nan=False)
        f.write('\n')
    print(out.name,len(rows),'pairs',log['bytes'],log['sha256'])


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ('folder','out','roll'):ap.add_argument(k,type=Path)
    ap.add_argument('--width',type=int,choices=(1024,2048),default=2048)
    args=ap.parse_args()
    assemble(**vars(args))
