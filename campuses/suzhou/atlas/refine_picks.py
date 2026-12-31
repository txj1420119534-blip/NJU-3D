"""Preserve thin depth pairs and refine distant pixels without moving a vertex.

Read the original 16-bit lookup again from the full mesh. Match the original
placement, depth planes, frame by frame, before adding precision. Keep the
original edition and its exported point documents intact.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import zlib

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from pick import SAMPLE,gate,packed
from frame import prepare
from records import read,digest,require

BOUND=.005
DIVISIONS=254
CODEC='SZ01-depth/2'
HIT=np.dtype([('pixel','<u4'),('front','<f4'),('back','<f4')])


def encode(a,legacy,block):
    """Use additional signed substeps only above a per-view depth code."""
    h,w=a.shape
    n=w*h
    base=zlib.decompress(block)
    require(len(base)==8*n,'base length')
    # Verify that every original ID and depth code was regenerated.
    raw,fields=packed(a)
    require(zlib.decompress(raw)==base and all(legacy[k]==v for k,v in fields.items()),
            'old and new ray tables disagree')
    def plane(channel):
        v=np.frombuffer(base,'u1',2*n,2*channel*n).reshape(2,h,w)
        q=v[0].astype('<u2')+v[1].astype('<u2')*256
        return np.cumsum(q,axis=1,dtype='<u2')
    front=plane(1)
    back=front^plane(3)
    require(np.array_equal(plane(0),a['id']) and np.array_equal(plane(2),a['id']^a['see']),
            'placement mismatch')
    step=legacy['step']
    near=legacy['base_m']
    last=legacy['far_m']
    require(last*math.expm1(.5*step/DIVISIONS+1.e-12)<BOUND,'increase precision')
    boundary=math.log(BOUND/near/math.expm1(.5*step+1.e-12))/step+1
    start=min(65536,max(1,math.ceil(boundary)))
    # Even a one-ULP gap in two overlapping layers must survive. Store the
    # original binary32 pair when the old depth codes would be equal.
    unequal=(front!=0)&(back!=0)&(a['z']!=a['back'])
    collapsed=(front==back)&unequal
    restored=int(np.count_nonzero(collapsed&(a['id']==a['see'])))
    require(legacy['secondary']+restored==legacy['raw_secondary'],'layer count')

    def refine(depth,codes):
        finer=(codes>=start)&~collapsed
        extra=np.zeros_like(codes,dtype='i1')
        z=depth[finer].astype('f8')
        unit=np.log(z/near)/step
        delta=np.rint((unit-(codes[finer].astype('f8')-1))*DIVISIONS)
        require(not z.size or np.max(np.abs(delta))<=127,'substep range')
        extra[finer]=delta.astype('i1')
        valid=(codes>0)&~collapsed
        grid=(codes[valid].astype('f8')-1)+extra[valid].astype('f8')/DIVISIONS
        out=near*np.exp(grid*step)
        err=np.abs(out-depth[valid])
        limits=out*np.expm1(.5*step/np.where(finer[valid],DIVISIONS,1)+1.e-12)
        require((err<=limits).all() and (limits<=BOUND).all(),'depth error')
        return extra,int(finer.sum()),float(err.max(initial=0))

    f,nf,df=refine(a['z'],front)
    g,ng,dg=refine(a['back'],back)
    # The end of one coarse cell and the start of the next can also
    # represent the same fine depth. Save that pair verbatim as well.
    distance=(front.astype('i4')-back)*DIVISIONS+f-g
    exact=collapsed|((distance==0)&unequal)
    require(np.array_equal((a['id']!=a['see'])|(distance!=0)|exact,
                           (a['id']!=a['see'])|(a['z']!=a['back'])),'lost a layer')
    exceptions=np.empty(int(exact.sum()),dtype=HIT)
    exceptions['pixel']=np.flatnonzero(exact)
    exceptions['front']=a['z'][exact]
    exceptions['back']=a['back'][exact]
    nf-=int(((front>=start)&exact&~collapsed).sum())
    ng-=int(((back>=start)&exact&~collapsed).sum())
    f[exact]=g[exact]=0
    # The second residual plane uses XOR against the first. Opaque surfaces
    # with equal depths compress to zero without any per-row lookup table.
    payload=base+f.tobytes()+(f^g).tobytes()+exceptions.tobytes()
    stream=zlib.compress(payload,6)
    require(zlib.decompress(stream)==payload and len(payload)==10*n+12*len(exceptions),'round trip')
    # Allow another decoder to compare *its reconstructed arrays*, including
    # every placement and signed offset, with these independently built ones.
    check=hashlib.sha256()
    for plane in (a['id'].astype('<u2'),front,a['see'].astype('<u2'),back,f,g,exceptions):
        check.update(plane.tobytes())
    flags=dict(codec=CODEC,divisions=DIVISIONS,first_code=start,front=nf,back=ng,
               exact=len(exceptions),restored=restored,forward_bound_m=BOUND,
               prior_m=legacy['quantisation_m'],prior_sha256=legacy['sha256'],
               decoded_sha256=check.hexdigest())
    return stream,dict(legacy,precision=flags,bytes=len(stream),secondary=legacy['raw_secondary'],
                       quantisation_m=max(df,dg),sha256=hashlib.sha256(stream).hexdigest())


def write(path,obj):
    with path.open('x') as f:json.dump(obj,f,ensure_ascii=False,separators=(',',':'),allow_nan=False)


def link(src,dest,sha):
    require(not src.is_symlink() and not dest.is_symlink() and digest(src)==sha,src)
    if not dest.exists():os.link(src,dest)
    require(digest(dest)==sha,dest)


def run(root,picker,out,jobs):
    site=root/'site'
    before=root/'qa/picking'
    index=read(before/'index.json')
    views=index['frames']
    scene=read(site/'campus.json')
    require(index['scene']==digest(site/'campus.json') and index['model']==digest(site/'mesh.bin')
            and index['project']==digest(root/'blend/Suzhou.blend') and len(views) in (56,75),
            'source edition')
    proof=dict(script=digest(Path(__file__)),picker=digest(picker),pick=digest(HERE/'pick.cpp'),
               legacy=digest(before/'index.json'),scene=index['scene'],model=index['model'])
    out.mkdir(exist_ok=True)
    require(not out.is_symlink() and out.resolve()!=before.resolve(),'new output required')
    if not (out/'base.json').exists():write(out/'base.json',proof)
    require(read(out/'base.json')==proof,'inputs changed between runs')
    for trial in range(1,100):
        run=out/f'pass_{trial:02}'
        if not run.exists():break
    run.mkdir()
    prepare(site,run/'layout.txt',scene)
    require(digest(run/'layout.txt')==digest(before/'layout.txt'),'placement layout')
    pending={}
    done={}
    for key,v in views.items():
        require(re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*',key) and 'precision' not in v,key)
        link(before/(key+'.json'),out/(key+'.json'),v['witnesses'])
        token=out/(key+'.checked')
        if token.exists():
            meta=read(token)
            require(meta['precision']['prior_sha256']==v['sha256'] and
                    meta['sha256']==digest(out/(key+'.z')),key)
            done[key]=meta
        else:pending[key]=v
    print('complete',len(done),'pending',len(pending),flush=True)
    if pending:
        with (run/'angles.txt').open('x') as f:
            for key,v in pending.items():
                cam=scene['cameras'][key]
                require(np.array_equal(gate(cam,v['width'],v['height']),v['basis']),key)
                print(v['width'],v['height'],*cam['eye'],*cam['target'],cam['lens'],
                      *cam.get('offset',[0.,0.]),cam.get('roll',0.),file=f)
        with (run/'angles.txt').open('rb') as rays,(run/'trace.log').open('xb') as log:
            with subprocess.Popen([picker,site/'mesh.bin',run/'layout.txt',str(jobs)],stdin=rays,
                                  stdout=subprocess.PIPE,stderr=log) as proc:
                try:
                    for key,v in pending.items():
                        h,w=v['height'],v['width']
                        raw=proc.stdout.read(w*h*SAMPLE.itemsize)
                        require(len(raw)==w*h*SAMPLE.itemsize,('short projection',key))
                        a=np.frombuffer(raw,SAMPLE).reshape(h,w)
                        original=before/(key+'.z')
                        require(digest(original)==v['sha256'],key)
                        block,meta=encode(a,v,original.read_bytes())
                        src=run/(key+'.z')
                        with src.open('xb') as f:f.write(block)
                        link(src,out/src.name,meta['sha256'])
                        record=run/(key+'.checked')
                        write(record,meta)
                        os.link(record,out/record.name)
                        done[key]=meta
                        print(key,len(block),meta['precision']['exact'],meta['quantisation_m'],flush=True)
                    require(not proc.stdout.read(1) and proc.wait()==0,'projection count')
                finally:
                    if proc.poll() is None:proc.kill()
    require(done.keys()==views.keys() and index['model']==digest(site/'mesh.bin') and
            proof['picker']==digest(picker) and proof['legacy']==digest(before/'index.json'),
            'version changed')
    index['frames']={k:done[k] for k in views}
    index['refined']=proof
    write(run/'index.json',index)
    link(run/'index.json',out/'index.json',digest(run/'index.json'))
    print('restored',sum(v['precision']['restored'] for v in done.values()),
          'exact',sum(v['precision']['exact'] for v in done.values()),
          'bytes',sum(v['bytes'] for v in done.values()),
          'max',max(v['quantisation_m'] for v in done.values()),digest(out/'index.json'))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ['root','picker','out']:ap.add_argument(name,type=Path)
    ap.add_argument('-j','--jobs',type=int,choices=range(1,5),default=1)
    run(**vars(ap.parse_args()))
