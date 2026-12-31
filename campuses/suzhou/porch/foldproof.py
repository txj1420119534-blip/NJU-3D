"""Report on a matched pair of local models. No photographs are embedded."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image,ImageDraw,ImageFont

sys.path.insert(0,str(Path(__file__).resolve().parent))
from record import gallery,read,digest
from verify import Measurements,approach_rows,rms
from fit import fit_colonnade,fit_water
import bundle


def panel(images,ttc):
    # Keep the whole camera gates. The two views of the west face use
    # different cameras, but the pair within each view shares one camera.
    canvas=Image.new('RGB',(1420,2504),'#f4f3ee')
    ink='#193e3b'
    red='#8b3529'
    draw=ImageDraw.Draw(canvas)
    def say(x,y,text,n=19,c=ink):
        draw.text((x,y),text,anchor='lt',fill=c,
                  font=ImageFont.truetype(ttc,n,index=2))
    def row(key,title,x,y,w):
        say(x,y,title,20)
        for j,im in enumerate(images[key]):
            h=round(w*im.height/im.width)
            canvas.paste(im.resize((w,h),Image.Resampling.LANCZOS),(x+j*(w+6),y+32))
    say(27,26,'天枢楼折板与文正楼南檐',37)
    say(844,36,'同一机位与曝光   /   每组左图为原版，右图为第十次试装',19,red)
    row('Passage786','01    在柱廊上空向北望    ·    F 78.6 秒，未用折板定位此帧',27,99,680)
    row('LinkG08','02    从文正楼屋面上方看向南雍楼    ·    G08 原机位',27,544,680)
    for i,(key,title) in enumerate([
        ('Approach78','03    F 78.0 秒，沿草坪接近'),
        ('Approach792','04    F 79.2 秒，跨过檐角'),
        ('Approach44','05    F 44 秒，越过题名石'),
        ('PondG14','06    G14，镜池低机位'),
        ('WestShift','07    A17，原西立面机位'),
        ('HallA17','08    A17，重估西立面机位'),
        ('TianshuRead','09    翼部阅览空间'),
        ('TianshuHall','10    折窗下的阅览厅'),
        ('TianshuStair','11    折板端部回旋梯')]):
        row(key,title,27+690*(i%2),1060+259*(i//2),334)
    say(727,2156,'第 07 与 08 组使用相同的几何版本。',19)
    say(727,2197,'第 08 组根据西侧檐口、砖墙和折板重新估计焦距及站位。',19)
    say(727,2238,'旧机位在新几何上的投影偏差增大，保留以供复查。',19)
    say(727,2279,'两组均未加入全校共享的树木及街景。',19)
    draw.line((27,2360,1393,2360),fill='#bdc5bf',width=2)
    say(27,2393,'南京大学苏州校区    /    东区 09、10、44 局部    ·    米制三维模型    ·    Embree    ·    7 样本',20,red)
    say(27,2436,'图片均为模型实渲。训练帧和留出读数来自同一组影像，局部试装省略部分远景、植物和人物。',18)
    return canvas


def folds(trial):
    # Match both sets of corners in the *same* 1300 x 731 pixel grid.
    coords=bundle.between(fit_colonnade(),fit_water())
    pose=bundle.localise(coords)
    marks=[v for v in coords if v[0].startswith('fold')]
    if len(marks)!=34 or any(r[-1] for r in marks):
        raise ValueError('78.6 s control set')
    shape=bundle.Shape(**read(trial/'site'/'campus.json')['meta']['porch']['screen_m'])
    summary={}
    for folder,g in [('before',bundle.ORIGINAL),('site',shape)]:
        mesh=Measurements(trial/folder)
        r=mesh.rows('Passage786',pose,approach_rows(marks,g,78.6))
        delta=bundle.distances(pose,g,78.6,marks)
        summary[folder]=dict(actual=r['summary'],ideal_px=rms(np.linalg.norm(delta,axis=1)),
            max_vertex_distance_m=max(v['distance_to_hint_m'] for v in r['rows']),
            labels_blocked=[v['label'] for v in r['rows'] if v['sight']['blocked']])
    return summary


def record(trial,baseline,out,font,steps):
    survey=read(trial/'surveya.json')
    checks=read(trial/'walka.json')['checks']
    clearance=read(steps)
    if len(checks)<70 or not all(v['ok'] for v in checks):
        raise ValueError('walk checks')
    info=survey['install']
    if (info['mesh']!=clearance['mesh'] or info['mesh']!=digest(trial/'site'/'mesh.bin')
            or info['catalogue']!=digest(trial/'site'/'campus.json')):
        raise ValueError('missed revision')
    views={k:r['summary'] for k,r in survey['views'].items()}
    if views['Passage786']['withheld']['n']!=45:
        raise ValueError('check film observations')
    legacy={}
    for folder in ('before','site'):
        old=read(trial/('ref-'+folder)/'sightlines.json')
        legacy[folder]={k:{v:r[v] for v in ('rms_px','largest_px','blocked')} for k,r in old.items()}
    imgs,pairs=gallery(baseline,trial,[(f'p{i}',f'p{i}') for i in range(5)])
    if len(pairs)!=11 or any(v['spp']!=7 for v in pairs.values()):
        raise ValueError('require all 11 matched views')
    hold=folds(trial)
    pic=panel(imgs,font)
    out.mkdir(exist_ok=False)
    jpg=out/'high-hall.jpg'
    pic.save(jpg,quality=91,subsampling=0,optimize=True)
    report=dict(input=info['input'],mesh=info['mesh'],catalogue=info['catalogue'],
                summary=info['summary'],tiers=survey['params']['screen_m'],
                views=views,reflection=survey['reflection'],old_neighbourhoods=legacy,
                fold_check=hold,steps=clearance,walk=len(checks),pairs=pairs,preview=digest(jpg))
    with (out/'high-hall.json').open('x') as f:
        json.dump(report,f,ensure_ascii=False,indent=1,allow_nan=False)
        f.write('\n')
    print(report['mesh'],report['preview'])


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('trial',type=Path)
    ap.add_argument('out',type=Path)
    ap.add_argument('--baseline',type=Path)
    ap.add_argument('--steps',type=Path)
    ap.add_argument('--font',default='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
    args=ap.parse_args()
    record(args.trial,args.baseline or args.trial,args.out,args.font,args.steps or args.trial/'stepa.json')
