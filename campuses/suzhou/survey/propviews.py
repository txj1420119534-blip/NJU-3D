"""Compare street-level contact details on two SJ01 meshes from identical lenses.

These are diagnostic cameras, independent of equipment coordinates read from
the scene. A move to a nearby terrace remains visible in the same crop.
"""
from pathlib import Path
import argparse
import hashlib
import json
import subprocess
import sys

from PIL import Image

base=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(base/'campus'),str(base/'film')]
from geometry import wing
from frame import prepare


def nanyong(x,y,z):
    return (*wing(x,y),z)


CAMERAS={
    'pu':((-485.91,-24.18,.822),(-482.82,-24.69,.367),36),
    'clinic':((-453.88,222.492,2.798),(-454.353,215.63,.326),24),
    'portico':((299.016,-530.452,1.546),(291.893,-530.83,.538),37),
    'hill':(nanyong(-.879,-52.66,14.721),nanyong(2.81,-56,13.931),34),
    'hill_south':(nanyong(-6.41,-115.59,6.062),nanyong(-8.87,-112,5.399),32),
    'club':((-744.736,100.635,17.524),(-750.314,101.24,16.335),27),
    'panel':(nanyong(-84.76,-127,.45),nanyong(-82.08,-125.57,.57),30),
    'barrier':(nanyong(-104.63,-128.771,.61),nanyong(-104.964,-126.249,.048),43),
    'tech':((301.278,-520.891,1.437),(305.471,-518.851,1.112),25),
}


def render(root,site,tool,out,width,samples,threads,names=CAMERAS):
    out.mkdir()
    data=(site/'campus.json').read_bytes()
    job=out/'layout.txt'
    prepare(site,job,json.loads(data))
    height=round(width*9/16)
    cmd=[tool,site/'mesh.bin',job,root/'cameras.txt',str(width),str(height),
         str(samples),str(threads),'1','1','1']
    meta=dict(scene=hashlib.sha256(data).hexdigest(),width=width,height=height,
              samples=samples,threads=threads,images={})
    with (out/'renderer.log').open('x') as log:
        with subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=log) as proc:
            for name in names:
                buf=proc.stdout.read(width*height*3)
                if len(buf)!=width*height*3:raise ValueError(('truncated image',name))
                Image.frombytes('RGB',(width,height),buf).save(out/(name+'.jpg'),quality=95,subsampling=0)
                meta['images'][name]=hashlib.sha256(buf).hexdigest()
                print(out.name,name,flush=True)
            if proc.stdout.read() or proc.wait():raise ValueError(('render failed',out))
    (out/'run.json').write_text(json.dumps(meta,indent=2)+'\n')


def contact_sheet(folder,names,filename):
    w=576
    h=324
    sheet=Image.new('RGB',(2*w+4,len(names)*(h+4)-4),'#faf9f6')
    for j,key in enumerate(names):
        for i,phase in enumerate(('before','after')):
            with Image.open(folder/phase/(key+'.jpg')) as src:
                resized=src.resize((w,h),Image.Resampling.LANCZOS)
                sheet.paste(resized,(i*(w+4),j*(h+4)))
    with (folder/filename).open('xb') as out:
        sheet.save(out,format='JPEG',quality=91,optimize=True,subsampling=0)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('tool','before','after','out'):ap.add_argument(name,type=Path)
    ap.add_argument('-w',type=int,default=960)
    ap.add_argument('-s',type=int,default=9)
    ap.add_argument('-j',type=int,default=2)
    a=ap.parse_args()
    if min(a.w,a.s,a.j)<1:ap.error('positive size, sample and thread counts required')
    a.out.mkdir(parents=True)
    with (a.out/'cameras.txt').open('x') as fp:
        for eye,target,lens in CAMERAS.values():print(*eye,*target,lens,0,file=fp)
    for name in ('before','after'):
        render(a.out,getattr(a,name),a.tool,a.out/name,a.w,a.s,a.j)
    contact_sheet(a.out,('pu','clinic','portico'),'bicycles.jpg')
    contact_sheet(a.out,('hill','hill_south','club','tech','panel'),'footings.jpg')
