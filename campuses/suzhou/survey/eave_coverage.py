"""Compare the regular sky grid with off-grid samples between ceiling battens."""
from argparse import ArgumentParser
from pathlib import Path
import sys

import numpy as np
from scipy.stats import qmc
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from eave_lining import revise as lining,KEY
from hill_site import source,require,write,digest
from shaft_views import LOOK,SKY,arcs,ceiling
from check import tri


def sample(profile,seed):
    poly=sh.Polygon(arcs(profile,.597))
    a,b,c,d=poly.bounds
    if seed is None:
        pts=np.array([(x,y) for x in np.arange(a+.025,c,.322) for y in np.arange(b+.039,d,.334)])
    else:
        pts=qmc.Sobol(2,scramble=True,seed=seed).random_base2(m=12)*[c-a,d-b]+[a,b]
    x,y=pts[sh.contains_xy(poly,*pts.T)].T
    return np.c_[x,y,ceiling(profile,x,y)+.0841]


def cross(points,eye,part):
    """Two-sided segment-triangle intersection. Cull in the local frame."""
    v,f,_,t=part
    require(len(t)==1 and t[0,4]==1. and (t[0,:3]==0.).all(),'identity local pose')
    T=v[tri(f)].astype(float)
    span=np.vstack([points,eye])
    lo,hi=T.min(1),T.max(1)
    T=T[np.all((lo<=span.max(0))&(hi>=span.min(0)),axis=1)]
    if not len(T):return np.zeros(len(points),bool)
    A=T[:,0]
    D=eye-A
    B=T[:,1]-A
    C=T[:,2]-A
    normal=np.cross(B,C)
    plane=np.einsum('ij,ij->i',D,normal)
    # Homogeneous intersection and triangle coordinates with common
    # denominator. Check limits on both ends, not just a half-line.
    k=-plane[:,None]
    s=np.cross(D,C)
    u=np.cross(B,D)
    values=[]
    for j in range(0,len(points),64):
        q=(points[j:j+64]-eye).T
        det=normal@q
        den=np.where(abs(det)>1.e-13,det,np.nan)
        t=k/den
        a=(s@q)/den
        b=(u@q)/den
        hit=(t>=1.e-6)&(t<1.)&(a>=-1.e-8)&(b>=-1.e-8)&(a+b<=1.00000001)
        values.extend(np.any(hit,axis=0).tolist())
    return np.array(values)


def compare(get,changed):
    result=[]
    for i,(p,cam) in enumerate(zip(SKY,LOOK[5:7],strict=True)):
        eye=np.array(cam[1])
        groups=[sample(p,k) for k in (None,313,537,961,721)]
        pts=np.concatenate(groups)
        bounds=np.cumsum([len(k) for k in groups[:-1]])
        unchanged=np.zeros(len(pts),bool)
        for part in ('ridge_deck','ridge_garden','ridge_curbs','ridge_planters'):
            unchanged|=cross(pts,eye,get(part))
        rows=[]
        for name,row in [('before',get(KEY)),('after',changed)]:
            clear=~(unchanged|cross(pts,eye,row))
            blocks=np.split(clear,bounds)
            val=dict(name=name,regular=[len(blocks[0]),int(blocks[0].sum())],
                     off=[[len(o),int(o.sum())] for o in blocks[1:]],
                     open=float(np.mean(np.concatenate(blocks[1:]))))
            print(cam[0],val,flush=True)
            rows.append(val)
        require(rows[0]['regular']==[[125,2],[131,53]][i],'check against whole campus')
        result.append(rows)
    return result


def run(site,hill,out):
    meta,get=source(site,hill)
    updated,stats=lining(get(KEY))
    result=compare(get,updated)
    write(out,dict(centres=result,ceiling=stats,parent=digest(hill/'campus.json'),
                   solver=digest(Path(__file__))))
    print('sha256',digest(out),flush=True)


if __name__=='__main__':
    cmd=ArgumentParser(description=__doc__)
    for k in ('site','hill','out'):cmd.add_argument(k,type=Path)
    run(**vars(cmd.parse_args()))
