"""Trace observed directions against installed triangles, separate from fitting.

The small mirror test deliberately isolates the sloped panes. Use slot_optics for the full campus with occluders and metalwork.
"""
from argparse import ArgumentParser
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import prism_fit as fit
import prism_stage
import basin_stage
from check import tri,wing_mesh
from revision import read,digest,write,require,checked


def first(sheets,eye,direction):
    """Return the first front hit. Faces retain the renderer's two triangles."""
    a,b,c=sheets.transpose(1,0,2)
    u=b-a
    v=c-a
    n=np.cross(u,v)
    def dot(a,b):return (a*b).sum(1)
    det=-dot(direction,n)
    p=eye-a
    d=dot(n,p)
    x=dot(p,np.cross(direction,v))
    y=dot(direction,np.cross(p,u))
    live=(det>1.e-10)&(d>0.)&(x>=0.)&(y>=0.)&(x+y<=det)
    require(live.any(),'missed sloping face')
    t=np.divide(d,det,out=np.full(len(det),np.inf),where=live)
    i=int(np.argmin(t))
    return eye+t[i]*direction,fit.unit(n[i])


def mirror(data,get):
    v,f,m=wing_mesh(get('ridge_glass'))
    names=[r[0] for r in data['materials']]
    sheets=v[tri(f[m==names.index('eave_silver')])].astype(float)
    rows=[]
    gap=[]
    for k,(eye,ray,goal) in enumerate(zip(fit.eyes,fit.dirn,fit.Y,strict=True)):
        at,normal=first(sheets,eye,ray)
        reflected=ray-2.*np.dot(ray,normal)*normal
        t=max(0.,float((goal-at)@reflected))
        miss=np.linalg.norm(goal-at-reflected*t)
        gap.append(miss)
        rows.append(dict(frame=int(fit.F[k]),tree=int(fit.J[k]),point=at.tolist(),
                         normal=normal.tolist(),distance_m=float(miss),fit=bool(fit.training[k])))
    gap=np.array(gap)
    return dict(all=fit.describe(gap,fit.training),
                crown_m={str(j):np.percentile(gap[fit.J==j],[50,90]).tolist() for j in (1,2,3)},
                samples=rows)


def check(site,prior,folder,out):
    d={}
    for key,path,verify in (('before',prior,basin_stage.verify),('after',folder,prism_stage.verify)):
        m=mirror(*verify(site,path))
        d[key]=dict(model=read(path/'assembly.json'),**m)
        print('mirror',key,m['all'],m['crown_m'],flush=True)
    d['code']=digest(Path(__file__))
    d['controls']=digest(Path(fit.__file__))
    d=checked(d)
    write(out,d)
    require(read(out)==d,'reflection readback')
    print('rays',digest(out),flush=True)


if __name__=='__main__':
    cmd=ArgumentParser(description=__doc__)
    for k in ('site','prior','folder','out'):cmd.add_argument(k,type=Path)
    check(**vars(cmd.parse_args()))
