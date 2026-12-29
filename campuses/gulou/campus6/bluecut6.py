"""Photograph and record the separate 36-second rainy evening sequence.

Leave all daytime assets in place. A completed clip must match the exact
camera, sweep, materials, light field, exposure, water and encoding settings.
"""
import argparse,os,json,sys,subprocess,hashlib
from pathlib import Path
from itertools import groupby
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent))
from develop6 import digest,store,capture,report


def read(file):
    return json.loads(file.read_text(encoding='utf8'))


def proof(o,cmd,edit,sig,shots,w,h):
    sel=[(idx,k) for idx,t in shots for k in range(3)]
    if not sel:raise ValueError('No photographs requested')
    raw=(o.cut/'proof.txt').read_bytes().splitlines(keepends=True)
    original=(o.cut/'camera.txt').read_bytes().splitlines(keepends=True)
    for i,k in sel:
        if raw[i*3+k]!=original[edit['shots'][i]['probes'][k]]:
            raise ValueError('Unknown pose')
    lines=o.out/'plate.txt'
    with lines.open('xb') as f:
        for i,k in sel:f.write(raw[i*3+k])
    cmd[3]=lines
    with (o.out/'proof.log').open('xb') as err,subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=err) as p:
        records=[]
        for i,k in sel:
            s=edit['shots'][i]
            frame=s['probes'][k]
            img=o.out/f"{i+1:02}-{s['name']}-{k}.png"
            b=p.stdout.read(w*h*3)
            if len(b)!=w*h*3:raise EOFError(('Incomplete proof',frame))
            with img.open('xb') as fd:
                Image.frombytes('RGB',(w,h),b).save(fd,format='PNG',compress_level=4)
            with Image.open(img) as a:
                if a.size!=(w,h) or a.tobytes()!=b:raise ValueError('Round-trip')
            records.append(dict(file=img.name,sha256=digest(img),frame=frame,pose=raw[i*3+k].decode().strip()))
            print(img.name,records[-1]['sha256'],flush=True)
        if p.stdout.read(1) or p.wait():raise RuntimeError('Late exposure failure')
    store(o.out/'prints.json',dict(plates=records,inputs=sig,size=[w,h],samples=o.samples))


def film(o):
    scene=o.stage/'survey.geo'
    lamps=o.stage/'front.light'
    angles=o.cut/'camera.txt'
    sheet=o.cut/'proof.txt'
    edit=read(o.cut/'edit.json')
    lights=read(o.setup/'source.json')
    checks=read(o.cut/'sweep.json')
    sig=dict(camera=digest(o.renderer),maps=digest(o.maps),field=digest(o.field),rig=digest(o.stage/'rig.json'),
             geometry=digest(scene),materials=digest(o.stage/'survey.parts.json'),emulsion=digest(o.stage/'film.bin'),
             lighting=digest(lamps),fixtures=digest(o.setup/'lamps.txt'),rooms=digest(o.setup/'panes.bin'),
             path=digest(angles),check=digest(o.cut/'sweep.json'),weather=[o.hour,o.wet])
    if (edit['hash']!=sig['path'] or edit['proof']!=digest(sheet)
            or edit['rig']!=sig['rig'] or edit['frames']!=864 or edit['fps']!=24
            or checks['failures'] or checks['geometry_sha256']!=sig['geometry']
            or checks['poses_sha256']!=sig['path'] or checks['frames']!=edit['frames']
            or lights['materials']!=sig['materials'] or lights['source']!=sig['geometry']
            or lights['panes']!=sig['rooms'] or lights['fixtures']!=sig['fixtures']):
        raise ValueError('Inconsistent scene, lighting or camera sweep')
    frames=angles.read_bytes().splitlines(keepends=True)
    shots=[]
    pos=0
    for idx,t in enumerate(edit['shots']):
        stop=pos+t['frames']
        if (pos!=t['first'] or stop!=t['stop'] or not t['name'].isalpha() or not t['name'].isascii()
                or any(len(a.split())!=16 or int(a.split()[-1])!=idx for a in frames[pos:stop])):
            raise ValueError(t)
        pos=stop
        if not o.only or t['name'] in o.only:shots.append((idx,t))
    if pos!=len(frames) or (o.only and len(shots)!=len(o.only)) or not shots:raise ValueError('Shot selection')
    for k in ('NJU_LEAVES','NJU_RIDER','NJU_PROJECTION'):os.environ.pop(k,None)
    w=o.width
    h=w*27//64
    if not (320<=w<=4096 and w%128==0 and 1<=o.samples<=16 and -.65<=o.hour<=1.6 and 0<=o.wet<=1):
        raise ValueError('Film format')
    cmd=[o.renderer.resolve(),scene,o.maps,angles,str(w),str(h),str(o.samples if o.proof else 0),
         o.field,lamps,o.setup,str(o.hour),str(o.wet)]
    o.out.mkdir(parents=True,exist_ok=not o.proof)
    if o.proof:
        return proof(o,cmd,edit,sig,shots,w,h)
    settings=dict(size=[w,h],passes=o.samples,format='yuv444p',preset='medium',crf=12)
    table={}
    for idx,t in shots:
        rows=frames[t['first']:t['stop']]
        table[idx]=dict(clip=f"{idx+1:02}-{t['name']}.mp4",shot=t,settings=settings,inputs=sig,
                        poses=hashlib.sha256(b''.join(rows)).hexdigest())
    todo=list(report(o.out,table))
    for _,group in groupby(enumerate(todo),lambda a:a[1]-a[0]):
        run=[i for j,i in group]
        first=table[run[0]]['shot']['first']
        count=table[run[-1]]['shot']['stop']-first
        capture(cmd+[first,count],o.out,{k:table[k] for k in run},settings,o.field)
    if list(report(o.out,table)):raise RuntimeError('Partial take')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('stage','cut','renderer','maps','field','setup','out'):p.add_argument(key,type=Path)
    p.add_argument('--hour',type=float,default=.255)
    p.add_argument('--wet',type=float,default=.94)
    p.add_argument('--proof',action='store_true')
    p.add_argument('--width',type=int,default=2048)
    p.add_argument('--samples',type=int,default=3)
    p.add_argument('--only',nargs='+')
    film(p.parse_args())
