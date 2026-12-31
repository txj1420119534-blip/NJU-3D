"""A/A geometry controls and paired material exposures. Film6 reads the
same geometry, registered poses, probes and light sources in both cases.
No annotations are baked into the paired plates.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import subprocess
from PIL import Image, ImageCms
import numpy as np

SHOTS=('sprig','star','north','gate','museum','timber','east','tiles','hall',
       'foyer','date','threshold','corridor','reading')


def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def expose(args):
    dest=args.out.resolve()
    dest.mkdir()
    book=json.loads((args.roll/'edit.json').read_bytes())
    camera=args.roll/'camera.txt'
    track=camera.read_bytes().splitlines(keepends=True)
    if book['hash']!=sha(camera) or len(track)!=book['frames']:raise ValueError('Picture edit')
    shots={r['name']:r for r in book['shots']}
    names=args.names or SHOTS
    if len(set(names))!=len(names) or not set(names)<=set(shots):raise ValueError(names)
    keys=[shots[name]['first']+shots[name]['frames']//2 for name in names]
    take=dest/'camera.txt'
    take.write_bytes(b''.join(track[f] for f in keys))
    w=args.width;h=27*w//64
    if w%64 or min(w,h)<128 or args.samples<1:raise ValueError('Sampling')
    stage=args.stage
    surface=args.baked/'surface.bin'
    meta=json.loads(surface.with_suffix('.json').read_bytes())
    if sha(surface)!=meta['sha256']:raise ValueError('Surface fingerprint')
    canon=[stage/'survey.geo',stage/'film.bin',args.maps,stage/'sight06H.field',stage/'front.light']
    entry=[canon[0],args.maps,take,str(w),str(h),str(args.samples),*canon[3:]]
    proof=dict(fps=book['fps'],frames=keys,shots=names,samples=args.samples,dimensions=[w,h],
               negative={p.name:sha(p) for p in canon},picture_edit=sha(camera),
               camera=sha(take),sources=meta['source'],bank=meta['sha256'],pairs=[])
    srgb=ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
    suffix='.jpg' if args.jpeg else '.png'
    proof.update(format=suffix,raw_rgb={})
    for render,label in [(args.control,'old'),(args.develop,'finish')]:
        env=os.environ.copy()
        for k in ['NJU_PROJECTION','NJU_RIDER','NJU_PAINT6','NJU_SURFACE6']:env.pop(k,None)
        if label=='finish':env['NJU_SURFACE6']=str(surface.resolve())
        folder=dest/label
        folder.mkdir()
        log=folder/'camera.log'
        proof[label]=sha(render)
        raw=proof['raw_rgb'][label]={}
        with log.open('xb') as err,subprocess.Popen([render.resolve(),*entry],env=env,
                  stdout=subprocess.PIPE,stderr=err) as proc:
            for name,key in zip(names,keys):
                data=proc.stdout.read(w*h*3)
                if len(data)!=w*h*3:raise ValueError(('Partial image',label,key,log))
                file=folder/(name+suffix)
                raw[name]=hashlib.sha256(data).hexdigest()
                with file.open('xb') as out:
                    image=Image.frombytes('RGB',(w,h),data)
                    if args.jpeg:image.save(out,'JPEG',quality=96,subsampling=0,icc_profile=srgb)
                    else:image.save(out,'PNG',icc_profile=srgb)
                print(label,key,name,sha(file)[:12],flush=True)
            if proc.stdout.read(1) or proc.wait()!=0:raise ValueError(('Probe exit',label))
        if (meta['sha256'] in log.read_text()) != (label=='finish'):
            raise ValueError('One control, one material variant required')
    for key,name in zip(keys,names):
        files=[dest/n/(name+suffix) for n in ('old','finish')]
        imgs=[np.asarray(Image.open(f),dtype='f') for f in files]
        d=np.abs(imgs[0]-imgs[1])
        proof['pairs'].append(dict(name=name,frame=key,sha256=[sha(f) for f in files],
                               mean_absolute_rgb=float(d.mean()),
                               changed_fraction=float(np.mean(d.max(axis=2)>4)),
                               clipped=[float(np.mean(x.min(axis=2)>252)) for x in imgs]))
    with (dest/'evidence.json').open('x') as out:json.dump(proof,out,indent=2,allow_nan=False)
    print('Matched',len(names),'pairs',proof['camera'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('stage','maps','roll','control','develop','baked','out'):
        p.add_argument(k,type=Path)
    p.add_argument('--names',nargs='+')
    p.add_argument('--width',type=int,default=896)
    p.add_argument('--samples',type=int,default=5)
    p.add_argument('--jpeg',action='store_true',help='Identical 4:4:4 q96 encodes on both sides')
    expose(p.parse_args())
