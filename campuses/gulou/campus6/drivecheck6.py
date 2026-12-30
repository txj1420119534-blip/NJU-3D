"""Matched 1:1 crops from two physical exposures. No resizing or sharpening."""
from pathlib import Path
import json,argparse,sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import gaussian_filter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lane6 import rd,sha

BOXES=[(120,203,159,606,256,'CHAIN   /   F0120'),
       (276,34,57,606,288,'LIGHT   /   F0276')]
ROAD=[(120,1398,667,606,389,'ENAMEL   /   F0120'),
      (198,1127,402,606,327,'COTTON   /   F0198'),
      (276,735,212,606,337,'HELMET   /   F0276')]


HUB=[(120,587,788,606,318,'REAR AXLE   /   F0120'),
     (120,229,819,606,354,'RIM     /     F0120'),
     (120,1382,748,606,399,'CRANK   /   F0120')]


def inspect(src,out,full=False,axle=False):
    inputs=[rd(p/'probes.json') for p in src]
    keys=['geometry','track','rig','route','leaves','field','maps','lighting','emulsion','check']
    for key in keys+(['rider'] if full else []):
        if inputs[0]['inputs'][key]!=inputs[1]['inputs'][key]:raise ValueError(key)
    boxes=ROAD if full else BOXES
    labels=('01     /     DIRECT','02     /     CURVATURE  +  SHUTTER') if full else \
           ('01     /     ORIGINAL DRIVE','02     /     LINKED DRIVE')
    if axle:
        if inputs[0]['inputs']['rider']==inputs[1]['inputs']['rider']:raise ValueError('Unchanged hub')
        labels=('01     /     OFFSET PIVOT','02     /     CENTRED PIVOT')
        boxes=HUB
    size=(3840,1620,4,136) if (full or axle) else (1280,540,5,136)
    height=173+sum(row[4]+54 for row in boxes)
    img=Image.new('RGB',(1296,height),(12,28,29))
    g=ImageDraw.Draw(img)
    paper=(231,228,202)
    copper=(231,168,109)
    def font(size):
        return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',size)
    report=[]
    for k,doc in enumerate(inputs):
        if (doc['width'],doc['height'],doc['passes'],doc['shutter_degrees'])!=size:
            raise ValueError('Exposure')
        x=28+632*k
        y=99
        g.text((x,29),labels[k],fill=paper,font=font(21))
        for frame,u,v,w,h,caption in boxes:
            info,=[q for q in doc['images'] if q['index']==frame]
            p=src[k]/info['file']
            if info['clock']!=456+frame or sha(p)!=info['sha256']:raise ValueError('Image')
            with Image.open(p) as shot:
                if shot.size!=size[:2]:raise ValueError('Image extent')
                img.paste(shot.crop((u,v,u+w,v+h)),(x,y))
                if frame==276:
                    region=[996,321,1113,366] if full else [332,107,371,122]
                    a=np.asarray(shot.crop(region).convert('L'),dtype='f')
                    delta=a-gaussian_filter(a,1.1)
                    report.append(dict(image=info['sha256'],region=region,mean=float(a.mean()),
                                       high_frequency_rms=float((delta**2).mean()**.5)))
            g.text((x,y+h+8),caption+'    ·    1:1',fill=copper,font=font(15))
            y+=h+54
    g.text((28,height-55),f'GULOU     06      /      136°     {size[2]} spp      ·      © OpenStreetMap contributors     openstreetmap.org/copyright',font=font(15),fill=paper)
    with out.open('xb') as f:img.save(f,format='PNG')
    with out.with_suffix('.json').open('x') as f:json.dump(dict(crops=report,proof=sha(out)),f,indent=2)
    print(report)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folders',nargs=2,type=Path)
    p.add_argument('out',type=Path)
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--full',action='store_true')
    mode.add_argument('--axle',action='store_true')
    a=p.parse_args()
    inspect(a.folders,a.out,a.full,a.axle)
