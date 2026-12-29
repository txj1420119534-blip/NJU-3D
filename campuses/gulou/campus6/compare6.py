"""Build a standalone, registered two-revision light table. No CDNs.

Every pair starts with two JPEGs from match6.py. Image verification is
against the recorded original file hashes before any optional encoding.
No camera solves, photometric matching or per-view cropping are applied.
"""
import argparse
import base64
import csv
import io
import json
from pathlib import Path
import sys
from urllib.parse import urlparse

from PIL import Image

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from travelling6 import digest
from match6 import samples

def keyed(file,key):
    with file.open(encoding='utf-8-sig',newline='') as f:
        items=list(csv.DictReader(f))
    result={item[key]:item for item in items}
    if len(items)!=len(result) or any(None in item or None in item.values() for item in items):
        raise ValueError(('Missing or duplicate fields',file.name))
    return result


def checked(root,t,v,n,width,height):
    name=t[v]['file']
    if name!=f"{n:02d}-{t['name']}.jpg":raise ValueError(name)
    p=root/v/name
    if digest(p)!=t[v]['sha256']:raise ValueError(('Corrupt exposure',name))
    with Image.open(p) as pic:
        if pic.format!='JPEG' or pic.size!=(width,height) or pic.mode!='RGB':
            raise ValueError(('Different formats',p))
        pic.load()
        return pic.copy()


def image_data(photo,quality=0,small=0):
    render=io.BytesIO()
    if small:
        photo=photo.resize((small,round(small*photo.height/photo.width)),Image.Resampling.LANCZOS)
    photo.save(render,format='WEBP',quality=quality,method=4)
    return 'data:image/webp;base64,'+base64.b64encode(render.getvalue()).decode('ascii')


def facts(root,take):
    report=json.loads((root/'pairs.json').read_text(encoding='utf8'))
    notes=keyed(HERE/'pairnotes6.csv','name')
    sources=keyed(HERE/'sources.csv','ref')
    rows=report['plates']
    if report['V']['scene']==report['VI']['scene']:raise ValueError('Duplicated geometry')
    if report['camera']!=digest(root/'view.txt'):raise ValueError('Different view.txt')
    view,picks,key=samples(take,[r['name'] for r in rows])
    if report['cut']!=key or (root/'view.txt').read_text()!=view:raise ValueError('Different cut')
    for t,pose in zip(rows,picks):
        for k,value in pose.items():
            if t[k]!=value:raise ValueError(('Inconsistent metadata',t['name'],k))
        text=notes[t['name']]
        t.update(place=text['place'],look=text['look'])
        t['sources']=[]
        for ref in text['refs'].split():
            r=sources[ref]
            vr=ref.startswith('VR')
            if vr:title=ref+' '+r['subject']
            elif ref.startswith('A1') or ref.startswith('A3'):title='档案馆 '+ref[1:]
            elif ref.startswith('W'):title='实景照片 '+ref
            elif ref.startswith('JJC'):title='规划图册 '+ref[-1]
            elif ref.startswith('M3') or ref=='M108':title='数学学院 '+ref
            else:title=r['subject'].split('·')[0]
            link='https://vr.nju.edu.cn/' if vr else r['url']
            if urlparse(link).scheme not in ['https','http']:raise ValueError('Bad source')
            t['sources'].append([title,link,r['scene_or_source'] if vr else r['subject']])
    return report


def build(o):
    if o.output.exists():raise FileExistsError(o.output)
    report=facts(o.pairs,o.take)
    w,h=report['width'],report['height']
    if w*27!=h*64:raise ValueError('Frame gate')
    if not 65<=o.quality<=100:raise ValueError('Choose a WebP quality of 65–100')
    for n,t in enumerate(report['plates'],1):
        for v in ('V','VI'):
            rgb=checked(o.pairs,t,v,n,w,h)
            if o.original:
                payload=base64.b64encode((o.pairs/v/t[v]['file']).read_bytes()).decode('ascii')
                t[v]['src']='data:image/jpeg;base64,'+payload
            else:t[v]['src']=image_data(rgb,o.quality)
        t['thumb']=image_data(rgb,72,192)
        print(n,t['name'],flush=True)
    template=(HERE/'compare6.html').read_text('utf8')
    if template.count('/*REPORT*/')!=1:raise ValueError('Page layout')
    manifest=json.dumps(report,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    html=template.replace('/*REPORT*/',manifest.replace('<',r'\u003c'))
    with o.output.open('x',encoding='utf8') as fd:fd.write(html)
    print(o.output.name,o.output.stat().st_size,digest(o.output))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('pairs','take','output'):p.add_argument(k,type=Path)
    p.add_argument('--quality',type=int,default=90)
    p.add_argument('--original',action='store_true',help='embed exact match6 output instead of portable WebPs')
    build(p.parse_args())
