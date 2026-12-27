"""Benchmark a representative uncut sample, including post-processing.

Only use an already checked edit and stage. Derived caches are not mixes.
The timing excludes loading, FFmpeg and initialization before the first
pixel. CPU seconds are useful even if other reviewers are sharing the host.
"""
import argparse
import json
import os
from pathlib import Path
import re
import resource
import sys
import subprocess as sp

import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import reel


SAMPLE=('RailFly','JinDaWalk','Inscription','Gold2','AxisToLibrary','du_scroll',
        'StairsToLecture','Athletics','Astro','XXH_Quay','Afterglow','FountainShore')


def reel_subset(src,sequence,n,cache):
    import struct
    with src.open('rb') as f:
        tag,fc,k=struct.unpack('<8sII',f.read(16))
        if tag!=b'XLreel01' or fc!=len(sequence['frames']):
            raise ValueError('Reel header mismatch')
        fr=np.fromfile(f,dtype='V96',count=fc)
        keys=np.fromfile(f,dtype='u4',count=k)
        track=np.fromfile(f,dtype='<f',count=fc*k*12).reshape(fc,k,3,4)
        if f.read(1):
            raise ValueError('Unrecognized data')
    output=[]
    ids=[]
    labels=[]
    for name in SAMPLE:
        cut=next(c for c in sequence['cuts'] if c['name']==name)
        for u in ([.175,.522,.723,.908] if name=='AxisToLibrary' else
                  [.245,.717,.899] if name=='StairsToLecture' else [.536]):
            start=int((1-u)*(cut['start']-1)+u*cut['end'])
            for k in range(start,start+n):
                frame=dict(sequence['frames'][k],cut=0)
                output.append(frame)
                ids.append(k)
                labels.append([name,k+1])
    reel.write(cache,output,keys.tolist(),track[ids])
    return labels


def cpu():
    r=resource.getrusage(resource.RUSAGE_CHILDREN)
    return r.ru_utime+r.ru_stime


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('engine','stage','maps','look','gi','plume','edit','output'):
        p.add_argument(n,type=Path)
    p.add_argument('--width',type=int,default=1280)
    p.add_argument('--spp',type=int,default=1)
    p.add_argument('--n',type=int,default=2)
    p.add_argument('--threads',type=int,default=4)
    a=p.parse_args()
    a.output.mkdir(parents=True)
    edit=reel.read(a.edit)
    cache=a.output/'short.xl'
    selected=reel_subset(a.edit.with_suffix('.xl'),edit,a.n,cache)
    env=dict(os.environ,OMP_NUM_THREADS=str(a.threads))
    cmd=[a.engine,a.stage,a.maps,a.look,a.gi,cache,str(a.width),str(round(a.width*9/16)),'0','-1','1',str(a.spp),'1',a.plume]
    with (a.output/'timing.log').open('x') as log:
        t=cpu()
        sp.run(cmd,env=env,stdout=sp.DEVNULL,stderr=log,check=True)
        cost=cpu()-t
    raw=(a.output/'timing.log').read_text()
    times=[float(s) for s in re.findall(r'taa [01] ([.0-9]+)s total',raw)]
    if len(times)!=len(selected):
        raise ValueError('Timing log missing frames')
    values=np.asarray(times[1:])
    aggregate=dict(n=len(values),spp=a.spp,width=a.width,
        median_wall_s=float(np.median(values)),mean_wall_s=float(values.mean()),
        cpu_seconds_including_setup=cost,cpu_s_per_frame=cost/len(times),
        breakdown=[[*v,t] for v,t in zip(selected,times)])
    with (a.output/'report.json').open('x') as f:json.dump(aggregate,f,indent=2)
    print('CPU seconds',round(cost,4),'Frame cost including setup',cost/len(times),'Average wall time',values.mean())


if __name__=='__main__':
    main()
