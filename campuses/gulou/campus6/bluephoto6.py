"""Render separate blue hour exposures. Supply the evaluated model and
the eventide6 setup directory. All images are new full-frame exposures.
"""
import argparse,sys,time,hashlib,json,os,csv,subprocess as sp
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stills6 import digest,common,sheet,read


def record(o):
    meta=read(o.look/'source.json')
    src,values=common(o)
    for path,sig in [(src['scene'],meta['source']),(o.stage/'survey.parts.json',meta['materials']),
                     (o.look/'panes.bin',meta['panes']),(o.look/'lamps.txt',meta['fixtures'])]:
        if digest(path)!=sig:raise ValueError(('Lighting setup and model disagree',path))
    if o.width%16 or not 320<=o.width<=7680:raise ValueError('Camera width')
    if not -.75<=o.hour<=2 or not 0<=o.wet<=1:raise ValueError('Light or moisture')
    w=o.width;h=w*9//16
    o.out.mkdir(parents=True,exist_ok=False)
    seq={a['name']:a['pose'] for a in sheet(o.take)}
    names={a['name']:a['title'] for a in sheet(o.take)}
    edit=read(o.take/'edit.json')
    poses=(o.take/'camera.txt').read_text().splitlines()
    for s in edit['shots']:
        seq['film_'+s['name']]=poses[(s['first']+s['stop'])//2]
        names['film_'+s['name']]=s['title']
    if o.extra:
        with o.extra.open(encoding='utf8') as f:
            for spec in csv.DictReader(f):
                key=spec['name']
                if key in seq or not key.replace('_','').isalnum():raise ValueError(key)
                seq[key]=spec['pose']
                names[key]=spec['title']
    rows=[]
    with (o.out/'views.txt').open('x') as f:
        for n,key in enumerate(o.views):
            args=seq[key].split()
            if len(args)!=16:raise ValueError(key)
            args[8:11]=list(map(str,[o.ev,o.balance,o.chroma]))
            pose=' '.join(args)
            f.write(pose+'\n')
            rows.append(dict(name=key,title=names[key],index=n,pose=pose,width=w,height=h,
                             samples=o.passes,hour=o.hour,rain=o.wet))
    values.update(renderer=digest(o.renderer),plan=meta,views=digest(o.out/'views.txt'))
    env=os.environ.copy()
    for k in ['NJU_LEAVES','NJU_PROJECTION','NJU_RIDER']:env.pop(k,None)
    cmd=[o.renderer.resolve(),src['scene'],o.maps,o.out/'views.txt',str(w),str(h),str(o.passes),o.field,
         src['irradiance'],o.look,str(o.hour),str(o.wet)]
    start=time.monotonic()
    with (o.out/'lens.log').open('xb') as log,sp.Popen(cmd,env=env,stderr=log,stdout=sp.PIPE) as p:
        for row in rows:
            raw=p.stdout.read(w*h*3)
            if len(raw)!=w*h*3:raise ValueError(('Short exposure',row['name'],o.out/'lens.log'))
            path=o.out/(row['name']+'.png')
            with path.open('xb') as dest:
                Image.frombytes('RGB',(w,h),raw).save(dest,format='PNG',compress_level=4)
            with Image.open(path) as proof:
                if proof.tobytes()!=raw:raise ValueError('Lost pixels')
            after=time.monotonic()
            row.update(file=path.name,sha256=digest(path),source=values,pixel_sha256=hashlib.sha256(raw).hexdigest(),
                       bytes=path.stat().st_size,seconds=round(after-start,3))
            start=after
            with path.with_suffix('.json').open('x',encoding='utf8') as f:
                json.dump(row,f,indent=2,ensure_ascii=False,allow_nan=False)
            print(path.name,row['bytes'],row['seconds'],row['sha256'],flush=True)
        if p.stdout.read(1) or p.wait():raise ValueError('Exposure sequence')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('stage','maps','field','take','look','renderer','out'):p.add_argument(name,type=Path)
    p.add_argument('views',nargs='+')
    p.add_argument('--width',type=int,default=640)
    p.add_argument('--passes',type=int,default=3)
    p.add_argument('--hour',type=float,default=.2,help='light parameter, not physical time')
    p.add_argument('--wet',type=float,default=.92)
    p.add_argument('--ev',type=float,default=.65)
    p.add_argument('--balance',type=float,default=-.08)
    p.add_argument('--chroma',type=float,default=.983)
    p.add_argument('--extra',type=Path)
    record(p.parse_args())
