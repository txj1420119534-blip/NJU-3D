"""Eight Cycles exposures, each matched to the original finish.

One or more proof directories per side. Do not mix resolutions,
integrator settings, editions or lenses in one folio.
"""
import argparse
import base64
import json
from pathlib import Path
import sys
from PIL import Image
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from surfacebook6 import NOTES,SCANS,sha,webp

CAPTIONS={
    'threshold':('南门','南门石柱','从柱脚往上看石材的水痕与细孔，再看门楣上半圆窗的反射。',.302,.6),
    'latch':('把手','铜把手和木格','注意拉手正面的窄亮带。背板、握柄和漆木各自保留不同的光泽。',.511,.52),
    'motto':('匾额','飲水思源','从右向左读匾额。比较金漆在窗边和檐影里的变化。字形为重新排印。',.628,.53),
    'sprig':('爬山虎','墙角的爬山虎','看橙叶叶脉和亮边的变化，向左拖到灰砖上。',.32,.372),
    'date':('奠基石','奠基石上的年份','比较石材表面的小孔、数字的边缘及上方石檐的阴影。',.468,.547),
    'star':('红星','屋脊的红星','沿瓦垄往上看，比较釉面、红星和脊饰各自的高光。',.52,.56),
    'corridor':NOTES['corridor'],'reading':NOTES['reading']}


def collect(roots,lookup,treated):
    recipe=lookup['recipe']
    tables={}
    versions=[]
    if not roots:raise ValueError('Proof directory required')
    for root in roots:
        path=root/'proof.json'
        q=json.loads(path.read_bytes())
        for k in ('trees','card','light','cut','version'):
            if q[k]!=recipe[k]:raise ValueError((path,k))
        for k in ('objects','meshes','triangles','vertices','inventory'):
            if q['model'][k]!=recipe['model'][k]:raise ValueError(('Geometry',path,k))
        if q['original']==treated:raise ValueError('Check labels')
        if treated:
            if (q.get('negative')!=lookup['sha256'] or q['retake']!=recipe['retake'] or
                q['model']!=recipe['model']):raise ValueError('Require reopened rig')
        elif q['model']['finishes'] or q['retake']['slots'] or q['retake']['materials']:
            raise ValueError('Control includes new surfaces')
        for k in ('slotted_heads','lights'):
            if q['retake'][k]!=recipe['retake'][k]:raise ValueError(('Mismatch',k))
        for row in q['plates']:
            k=row['key']
            if k not in CAPTIONS or k in tables:raise ValueError(('Unknown or duplicate',k))
            v=lookup['views'][k]
            if row['camera']!=v['matrix'] or row['lens']!=v['lens']:raise ValueError('Camera '+k)
            p=root/(k+'.jpg')
            if p.stat().st_size!=row['bytes'] or row['sha256']!=sha(p):raise ValueError(p)
            tables[k]=(p,row['sha256'])
        versions.append((q['width'],q['samples'],sha(path)))
    if set(tables)!=set(CAPTIONS):raise ValueError('Incomplete series')
    return tables,versions


def assemble(args):
    out=args.file
    record=out.with_suffix('.json')
    if out.suffix!='.html' or out.exists() or record.exists():raise FileExistsError(out)
    data=json.loads(args.rig.read_bytes())
    if len(data['views'])!=8 or len(data['recipe']['trees'])!=7 or data['heads']!=16:
        raise ValueError('Not a portico scene')
    old,controls=collect(args.original,data,False)
    new,finishes=collect(args.treated,data,True)
    publish(args,data['views'],CAPTIONS,old,new,controls,finishes,
            data['recipe']['model']['inventory'],'portico','北大楼南檐')


def publish(args,views,captions,old,new,controls,finishes,inventory,series,title):
    out=args.file
    record=out.with_suffix('.json')
    if out.suffix!='.html' or out.exists() or record.exists():raise FileExistsError(out)
    tests={(w,n) for w,n,_ in controls+finishes}
    if len(tests)!=1:raise ValueError('Mixed resolutions or sample counts')
    (source,samples),=tests
    width=args.width or source
    if not 512<=width<=source or width%64 or samples<1:raise ValueError('64:27 plate')
    h=width*27//64
    native=width==source
    album=[];items=[]
    for key,(short,caption,note,x,y) in captions.items():
        v=views[key]
        frame=v.get('frame',list(views).index(key)+1)
        item=dict(short=short,title=caption,note=note,key=key,frame=frame,focus=[x,y],focal=v['lens'],w=width,h=h)
        stats=dict(key=key,title=caption,frame=frame,fstop=v.get('fstop'),focus_m=v['focus'],lens=v['lens'])
        rgb=[]
        for name,(p,d) in [('day',old[key]),('night',new[key])]:
            with Image.open(p) as im:
                im.load()
                if im.mode!='RGB' or im.size!=(source,source*27//64):raise ValueError('Wrong input')
                rgb.append(np.array(im,dtype=np.int16))
                if native:
                    item[name]='data:image/jpeg;base64,'+base64.b64encode(p.read_bytes()).decode('ascii')
                    file=dict(width=width,height=h,bytes=p.stat().st_size,sha256=d)
                else:item[name],file=webp(im,width,89)
                stats[name]=dict(**file,original=d)
                if name=='night':item['thumb'],_=webp(im,256,79)
        delta=np.abs(rgb[1]-rgb[0])
        stats.update(mean_absolute_rgb=float(delta.mean()),changed_fraction=float(np.any(delta>0,axis=2).mean()),
                     clipped_pixels=[int((a.min(axis=2)>=252).sum()) for a in rgb])
        if not delta.max() or stats['day']['sha256']==stats['night']['sha256']:raise ValueError(key)
        album.append(item);items.append(stats)
    sources=HERE/'patina6.json'
    assets=json.loads(sources.read_bytes())
    if set(assets)!=set(SCANS):raise ValueError('Missing credit')
    stock=dict(series=series,extension='jpg' if native else 'webp',samples=samples,
               edition=f'{width} × {h} · '+('JPEG 原幅' if native else 'WebP 浏览版'),
               credits=[dict(zh=zh,authors=assets[k]['authors'],source=assets[k]['source'])
                        for k,zh in SCANS.items()])
    spec=json.dumps(dict(plates=album,width=width,stock=stock),ensure_ascii=False,
                    separators=(',',':'),allow_nan=False).replace('</','<\\/')
    html=(HERE/'twilight6.html').read_text()
    if html.count('/*PAIRS*/')!=1:raise ValueError('Template')
    html=html.replace('<title>暮色到北园','<title>'+title).replace('01 / 07','01 / %02d'%len(items))
    with out.open('x',encoding='utf8') as f:f.write(html.replace('/*PAIRS*/',spec))
    log=dict(file=out.name,sha256=sha(out),bytes=out.stat().st_size,stock=stock,width=width,
             original_width=source,rig=sha(args.rig),plates=items,controls=controls,finishes=finishes,
             source_record=sha(sources),geometry=inventory)
    with record.open('x',encoding='utf8') as f:json.dump(log,f,ensure_ascii=False,allow_nan=False,indent=2)
    print(out.name,log['bytes'],log['sha256'],flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('file',type=Path)
    ap.add_argument('rig',type=Path,help='portico.json from porchdesk6.py check')
    ap.add_argument('--original',type=Path,nargs='+',required=True)
    ap.add_argument('--treated',type=Path,nargs='+',required=True)
    ap.add_argument('--width',type=int)
    assemble(ap.parse_args())
