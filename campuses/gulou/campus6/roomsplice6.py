"""Write a full, independently verifiable Cycles negative for edit6.py.

Never substitutes exposures, estimates motion or repairs missing frames.
A different codec setting or new lighting variant needs a new directory.
"""
from pathlib import Path
import argparse,hashlib,sys,json,uuid,os,time
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent))
from develop6 import encode,verify,store
from travelling6 import digest
from edit6 import rd


def translate(o):
    package=rd(o.blend.with_suffix('.json'))
    if package['sha256']!=digest(o.blend):raise ValueError('Changed scene')
    if package['shot'] not in ('office','bottle'):raise ValueError('Check room')
    shots=rd(o.take/'edit.json')
    script=o.take/'camera.txt'
    key=shots['hash']
    if key!=digest(script) or key!=package['script'] or shots['fps']!=24:raise ValueError('Track')
    (i,shot),=[(i,k) for i,k in enumerate(shots['shots'],1) if k['name']==package['shot']]
    if (shot['first'],shot['frames'])!=(package['first'],package['frames']):raise ValueError('Timing')
    log=o.roll/'exposure.json'
    src=rd(log)
    if (src['size']!=[2048,864] or src['track']!=key or src['sha256']!=package['sha256']
        or src['shot']!=package['shot'] or src['geometry']!=package['source']
        or src['still'] or src['shutter']<=0. or src['engine']!='Cycles CPU'
        or src['samples']<6):raise ValueError('Unverified roll')
    archive=o.out
    archive.mkdir(parents=True,exist_ok=True)
    fn=f"{i:02}-{shot['name']}"
    file=archive/(fn+'.mp4')
    journal=archive/(fn+'.cycles')
    info=file.with_suffix('.json')
    if any(f.exists() for f in [file,info,journal]):raise FileExistsError(fn)
    settings=dict(size=src['size'],passes=src['samples'],format='yuv444p',preset=o.preset,crf=o.crf)
    sha=digest(log)
    frames=[]
    for j in range(shot['frames']):
        f=shot['first']+j
        p=o.roll/f'F{f:04}.png'
        rec=rd(p.with_suffix('.json'))
        if (rec['frame']!=f or rec['file']!=p.name or rec['local']!=j+1 or rec['exposure']!=sha
            or p.stat().st_size!=rec['bytes'] or digest(p)!=rec['sha256']):raise ValueError(f)
        frames.append(rec)
    rows=script.read_bytes().splitlines(keepends=True)
    poses=hashlib.sha256(b''.join(rows[shot['first']:shot['stop']])).hexdigest()
    stock=dict(camera=package['sha256'],geometry=src['geometry'],rig=shots['rig'],cycles=sha)
    source=dict(clip=file.name,shot=shot,settings=settings,inputs=stock,poses=poses,
                engine=src['engine'],exposure=src)
    pixels=hashlib.sha256()
    temp=archive/f'.{fn}.{uuid.uuid4().hex[:13]}.mp4'
    t=time.monotonic()
    with encode(settings,temp) as enc:
        for rec in frames:
            with Image.open(o.roll/rec['file']) as raw:
                if list(raw.size)!=src['size'] or raw.format!='PNG' or raw.mode!='RGB':
                    raise ValueError('Bad frame')
                a=raw.tobytes()
                pixels.update(a)
                enc.stdin.write(a)
        enc.stdin.close()
        if enc.wait():raise RuntimeError('Encoder')
    media=verify(temp,shot,settings)
    media['file']=file.name
    media['source_rgb24_sha256']=pixels.hexdigest()
    render_time=sum(k['seconds'] for k in frames)
    with journal.open('x') as f:
        json.dump(dict(frames=frames,render=render_time,encode=time.monotonic()-t),f,indent=2,allow_nan=False)
    os.link(temp,file)
    temp.unlink()
    store(info,dict(source=source,media=media,log=journal.name,log_sha256=digest(journal),
                    seconds_spent=round(render_time,3)))
    print(file,media['sha256'],len(frames),render_time,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['blend','take','roll','out']:p.add_argument(k,type=Path)
    p.add_argument('--preset',default='medium')
    p.add_argument('--crf',type=int,default=12)
    translate(p.parse_args())
