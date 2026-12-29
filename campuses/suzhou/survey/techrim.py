"""Read the three overhanging curved lips of the restaurant in V195."""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
from tech_frame import TELE,LEAN
from forumfit import project
from geometry import read_model

# Outer extrema of the eaves, indexed upward. Vertical positions at
# intermediate columns check the curvature, independent of the fit.
ENDS=[(3635.,1431.),(3586.,1381.),(3519.,1320.)]
MIDPOINTS=[(3593.,1442.),(3402.,1408.),(3264.,1351.)]
LIPS=[[(3576.,1445.),(3584.,1443.),(3601.,1440.),(3630.,1434.)],
      [(3377.,1409.),(3466.,1402.),(3488.,1399.),(3503.,1398.),(3541.,1392.),(3554.,1390.),(3576.,1387.)],
      [(3215.,1353.),(3316.,1347.),(3391.,1342.),(3466.,1333.),(3503.,1328.)]]
PRIOR=[109.72,104.412,98.64,6.334,11.631,16.728]
SPREAD=[1.37,1.22,1.126,.58,.79,.892]


def screen(points):return project(TELE,points,roll=LEAN)


def silhouette(q):
    y=np.linspace(-38.22,38.22,257)
    hits=[]
    for r,z in zip(q[:3],q[3:],strict=True):
        u=screen(np.c_[np.sqrt(r*r-y*y),y,np.full_like(y,z)])
        hits.append(u[u[:,0].argmax()])
    return np.array(hits)


def solve():
    def cost(p):
        y=np.linspace(-38.22,38.22,49)
        v=[error(screen(np.c_[np.sqrt(r*r-y*y),y,np.full_like(y,z)]),[mid])[0]
           for r,z,mid in zip(p[:3],p[3:],MIDPOINTS,strict=True)]
        d=(silhouette(p)-ENDS)/[2.19,4.2]
        return np.r_[(p-PRIOR)/SPREAD,d.ravel(),np.asarray(v)/2.57,(p[5]+p[3]-2*p[4])/.481]
    return least_squares(cost,PRIOR).x


def error(curve,marks):
    front=curve[:curve[:,0].argmax()+1]
    u,v=np.asarray(marks).T
    assert np.all(np.diff(front[:,0])>0) and min(u)>front[0,0] and max(u)<front[-1,0]
    return np.interp(u,*front.T)-v


def run(model):
    from tech_cafe import EAVES,RADII
    meta,read=read_model(model)
    v,_,_,_=read(next(p for p in meta['parts'] if p['key']=='innovation_cafe'))
    assert np.max(abs(solve()-np.r_[RADII,EAVES]))<.00002
    result=[]
    radius=np.linalg.norm(v[:,:2],axis=1)
    for r,z,tip,marks in zip(RADII,EAVES,ENDS,LIPS,strict=True):
        rim=v[(abs(radius-r)<.001)&(abs(v[:,2]-z)<.001)].astype(float)
        p=np.unique(rim,axis=0)
        q=p[np.argsort(p[:,1])]
        xy=screen(q)
        err=error(xy,marks)
        b=xy[xy[:,0].argmax()]
        result.append(dict(count=len(q),radius_m=r,z_m=z,end_px=b.round(2).tolist(),
                           tip_error_px=(b-tip).round(2).tolist(),
                           n=len(marks),rms_px=round(float(np.mean(err**2)**.5),3),
                           dy_px=err.round(2).tolist()))
    return result


def validate(rows):
    assert len(rows)==3 and all(p['count']==49 for p in rows)
    assert sum(p['n'] for p in rows)==16
    assert max(p['rms_px'] for p in rows)<3.5
    assert max(abs(p['tip_error_px'][0]) for p in rows)<.6


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path)
    ap.add_argument('--output',type=Path)
    ap.add_argument('--strict',action='store_true')
    args=ap.parse_args()
    report=run(args.model)
    if args.output:
        with args.output.open('x') as f:json.dump(report,f,indent=2,ensure_ascii=False,allow_nan=False)
    print(report)
    if args.strict:validate(report)
