"""One 4:3 camera move through blue hour. Inputs are geometry, a numeric
lighting design and a verified lens. No pixel from the still is sampled.
"""
from pathlib import Path
import argparse, csv, hashlib, math, os, subprocess, sys
import numpy as np
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent))
from develop6 import capture, digest, report, store
from travelling6 import optical
from vesper6 import read

FPS=24
STAR=np.array([1.51,-9.50,27.99])


def sources(o):
    doc=read(o.even/'north.json')
    if doc['photo']!='W47' or (doc['width'],doc['height'])!=(3840,2880) or doc['samples']<16:
        raise ValueError('Start from the verified 4:3 full-gate setup')
    files={'scene':o.stage/'survey.geo','materials':o.stage/'survey.parts.json',
           'detail':o.stage/'film.bin','irradiance':o.stage/'front.light',
           'maps':o.maps,'field':o.field,'layer':o.lawn/'survey.geo',
           'index':o.lawn/'survey.parts.json','planting':o.lawn/'trees.txt',
           'bed_sha256':o.lawn/'bed.bin','plants':o.lawn/'summer.json',
           'panes':o.light/'panes.bin','fixtures':o.light/'lamps.txt','plan':o.light/'source.json',
           'glazing':o.even/'glazing.txt'}
    book={k:digest(f) for k,f in files.items()}
    if any(v!=doc['source'][k] for k,v in book.items()):
        raise ValueError('Mismatch in the stage, lights or planting')
    people=read(files['index'])['instances']
    masked=[j for j,t in enumerate(people) if t[0].startswith('summer_walk_')]
    if masked!=list(range(1,9)) or any(people[k][2]!=k for k in masked):
        raise ValueError('Re-evaluate which instances to hide')
    if not read(files['plants'])['full']:raise ValueError('Need final garden')
    book.update(renderer=digest(o.renderer),still=digest(o.even/'north.json'))
    return doc,book


def compose(doc,frames,finish):
    start=np.fromstring(doc['pose'],sep=' ')
    eye,_,forward,_=optical(start)
    pivot=eye+forward*68.72
    values=[]
    for i,u in enumerate(np.linspace(0.,1.,frames)):
        # Travel in metres. The first eight parameters in the opening
        # exposure retain the single-view calibration of the still.
        s=u-.141*math.sin(2*math.pi*u)
        p=eye+np.array([-2.88,10.45,3.97])*s
        p+=np.array([.816,.372,-.644])*math.sin(s*math.pi)
        if finish in ('arc','drift'):
            # Move west near the end to open a sliver of sky between the
            # old roof and the modern office. Both buildings stay fixed.
            p[0]-=(7.31*s**1.16 if finish=='drift' else 4.51*s**1.31)
        target=pivot*(1-s)+np.array([1.05,-8.665,17.96])*s
        if finish in ('spire','arc','drift'):
            target+=np.array([-.52,-.785,5.46])*(s**1.45)
        if finish=='drift':
            # Keep the footpath and both three-light fixtures in frame a
            # little longer during their ignition, then float up to the star.
            target[2]-=1.618*math.sin(s*math.pi)**2
        v=target-p
        yaw=math.degrees(math.atan2(-v[0],v[1]))
        pitch=math.degrees(math.atan2(v[2],np.hypot(*v[:2])))
        lens=start[5]+10.44*s
        if finish in ('spire','arc','drift'):lens+=27.61*s*s
        focus=start[6]*(1-s)+np.linalg.norm(STAR-p)*s
        pose=[*p,yaw,pitch,lens,focus,start[7],.744+.462*u,-.133-.094*u,1.102-.026*u,
              start[11]+i/FPS,u,.865+.051*u,0.,0]
        if i==0:pose[:8]=start[:8]
        values.append(pose)
    return np.array(values)


def placement(rows):
    centers=[]
    for q in rows:
        eye,side,d,up=optical(q)
        v=STAR-eye
        f=q[5]/np.dot(v,d)
        centers.append([.5+f*(side@v)/36,.5-f*(up@v)/27])
    centres=np.asarray(centers)
    travel=np.linalg.norm(np.diff(rows[:,:3],axis=0),axis=1)
    spin=np.linalg.norm(np.diff(rows[:,3:5],axis=0),axis=1)*FPS
    if (np.max(abs(centres[:,0]-.5))>.085 or centres[:,1].min()<.08 or centres[:,1].max()>.52
            or np.max(travel)*FPS>4.25 or np.max(spin)>5):
        raise ValueError(('Check the star and dolly',centres.min(0),centres.max(0),travel.max(),spin.max()))
    return dict(metres=float(travel.sum()),peak_mps=float(travel.max()*FPS),peak_degrees_s=float(spin.max()),
                star_bounds=[centres.min(0).tolist(),centres.max(0).tolist()],anchor=STAR.tolist())


def survey(o,doc,book,cmd):
    n=o.frames
    if n<48 or n>576 or n%24:raise ValueError('Use two to twenty-four whole seconds')
    rows=compose(doc,n,o.finish)
    path=placement(rows)
    o.cut.mkdir(parents=True)
    poses=o.cut/'camera.txt'
    with poses.open('x') as f:
        for p in rows:print(*(f'{x:.8f}' for x in p[:-1]),'0',file=f)
    with (o.cut/'rays.csv').open('xb') as output,(o.cut/'sweep.log').open('xb') as log:
        subprocess.run(cmd+['survey'],stdout=output,stderr=log,check=True)
    with (o.cut/'rays.csv').open() as fd:
        tests=list(csv.DictReader(fd))
    if [int(r['frame']) for r in tests]!=list(range(n)):raise ValueError('Incomplete rays')
    s={k:np.array([float(r[k]) for r in tests]) for k in tests[0]}
    if (s['front'].min()<.9 or s['bubble'].min()<.8 or s['ground'].max()>12.0
            or not np.isin(s['star'],[3259,3273]).all() or not np.isin(s['slot'],[788,789,790]).all()
            or np.max(abs(s['distance']-np.linalg.norm(rows[:,:3]-STAR,axis=1)))>.37):
        raise ValueError('Check rays.csv for unexpected obstructions, floor or missing star')
    check=dict(near=float(s['front'].min()),clear=float(s['bubble'].min()),
               floor=[float(s['ground'].min()),float(s['ground'].max())],front_rays=n*31*19,
               bubble_rays=96*n,star=n,down=n,rays=digest(o.cut/'rays.csv'))
    keys=sorted({0,n//6,n//3,round(.427*(n-1)),n//2,2*n//3,5*n//6,n-1})
    shot=dict(name='northlight',title='北园初灯',first=0,stop=n,frames=n,seconds=n/FPS,probes=keys,**path)
    edit=dict(title=shot['title'],hash=digest(poses),frames=n,fps=FPS,seconds=n/FPS,shots=[shot],
              check=check,source=book,aspect=[4,3],hidden=list(range(1,9)),finish=o.finish,
              format='x y z yaw pitch lens_mm focus_m f_number ev balance chroma seconds progress wetness sky_offset cut')
    store(o.cut/'edit.json',edit)
    print(shot,check,flush=True)


def proof(o,cmd,edit,inputs,w,h):
    keys=o.keys or edit['shots'][0]['probes']
    if len(set(keys))!=len(keys) or min(keys)<0 or max(keys)>=edit['frames']:
        raise ValueError('Invalid proof frame')
    o.out.mkdir(parents=True)
    records=[]
    with (o.out/'proof.log').open('xb') as log,subprocess.Popen(
            cmd+['proof',*map(str,keys)],stdout=subprocess.PIPE,stderr=log) as camera:
        for f in keys:
            b=camera.stdout.read(w*h*3)
            if len(b)!=w*h*3:raise EOFError(('Short print',f))
            dest=o.out/f'F{f:04}.png'
            with dest.open('xb') as fd:
                Image.frombytes('RGB',(w,h),b).save(fd,format='PNG',compress_level=4)
            with Image.open(dest) as pic:
                if pic.size!=(w,h) or pic.tobytes()!=b:raise ValueError('Incomplete image')
            records.append(dict(frame=f,file=dest.name,sha256=digest(dest),pixels=hashlib.sha256(b).hexdigest()))
            print(dest.name,records[-1]['sha256'],flush=True)
        if camera.stdout.read(1) or camera.wait():raise ValueError('Exposure failed')
    store(o.out/'prints.json',dict(frames=records,inputs=inputs,size=[w,h],passes=o.passes))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=['survey','proof','roll'])
    for name in ('stage','maps','field','light','lawn','even','renderer','cut'):
        p.add_argument(name,type=Path)
    p.add_argument('out',type=Path,nargs='?')
    p.add_argument('--frames',type=int,default=240)
    p.add_argument('--finish',choices=['spire','wide','arc','drift'],default='spire')
    p.add_argument('--passes',type=int,default=4)
    p.add_argument('--width',type=int,default=640)
    p.add_argument('--keys',nargs='+',type=int)
    p.add_argument('--surface',type=Path,help='Optional matched surface.bin')
    o=p.parse_args()
    w,h=o.width,o.width*3//4
    if w%16 or not 320<=w<=3840 or not 1<=o.passes<=16:
        p.error('Width must be divisible by 16. Use one through sixteen samples')
    doc,book=sources(o)
    bank=o.surface or os.environ.get('NJU_SURFACE6')
    for k in list(os.environ):
        if k.startswith('NJU_'):os.environ.pop(k)
    if bank:
        from stockcheck6 import identify
        identify(o.renderer,book,bank)
    cmd=[o.renderer.resolve(),o.stage,o.maps,o.field,o.light,o.lawn,o.cut/'camera.txt',
         o.even/'glazing.txt',str(w),str(h),str(o.passes)]
    if o.mode=='survey':return survey(o,doc,book,cmd)
    edit=read(o.cut/'edit.json')
    if (edit['source']!=book or edit['hash']!=digest(o.cut/'camera.txt')
        or edit['check']['rays']!=digest(o.cut/'rays.csv') or o.out is None
        or len((o.cut/'camera.txt').read_bytes().splitlines())!=edit['frames']):
        raise ValueError('Need the checked camera and a fresh output directory')
    inputs=dict(**book,camera=edit['hash'],check=digest(o.cut/'edit.json'))
    if o.mode=='proof':return proof(o,cmd,edit,inputs,w,h)
    if o.keys:raise ValueError('The shot is continuous')
    o.out.mkdir(parents=True,exist_ok=True)
    settings=dict(size=[w,h],passes=o.passes,format='yuv444p',crf=12,preset='fast',bounded=True)
    table={0:dict(clip='01-northlight.mp4',shot=edit['shots'][0],settings=settings,
                  inputs=inputs,poses=edit['hash'])}
    if list(report(o.out,table)):capture(cmd+['roll'],o.out,table,settings,o.field)
    if list(report(o.out,table)):raise ValueError('Negative missing')


if __name__=='__main__':main()
