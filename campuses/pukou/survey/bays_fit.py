"""Compare two roadside rooms. Calibrated panorama poses remain fixed.

The lamps and paint do not settle either absolute level. In particular
moving the base along the viewing ray of 3 gives a nearly equal fit.
Keep both the adopted and the perturbed placements for inspection.
"""
import argparse
from math import cos,sin,radians
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from poly_fit import errors
from platform_fit import project,camera_matrix
from backcourt_fit import crop
import gables
import bays

VIEW={8:crop(gables.GYM,"back",8448,0,6144,.51),
      11:crop(gables.COURTS,"back",8704,3072,6144,.42)}
M={k:camera_matrix(*v) for k,v in VIEW.items()}
# NE, NW, SW, SE parapet, toe of the inset front wall, opposite toe.
# Lower left corner by the red object on 8 and NW on 11 are uncertain.
ROOF={8:[(649,294),(844,296),(904,241),(718,239),(676,390),(842,394)],
      11:[(1017,325),(1316,348),(1279,283),(1005,264),(1060,471),(1311,488)]}
# Four corners per opening, clockwise from top east. Hold the western
# one out of the fit. The last is partly hidden behind a tree on 11.
GLAZING={8:[(706,318),(735,319),(735,366),(706,366),
            (785,320),(815,321),(815,369),(785,368)],
         11:[(1101,373),(1146,377),(1146,443),(1101,439),
             (1222,383),(1265,386),(1265,452),(1222,449)]}
PRIOR=[-337.2,60.93,-.09,.983,-460.24,121.01,-.09,4.301,
       7.548,3.386,3.807,.961,2.214,1.164,.929,2.841]
SIGMA=[3.,3.,.72,.12,2.,2.,.72,.094,.21,.29,.236,.125,.13,.15,.16,.15]


def sites(q):
    w,d,h,notch,e,u,sill,lintel=q[8:]
    frames={}
    for k,j in ((8,0),(11,4)):
        x,y,a,z=q[j:j+4]
        c,s=cos(radians(a)),sin(radians(a))
        def xyz(west,south,height):
            return (x-c*west+s*south,y-s*west-c*south,z+height)
        points=[xyz(0,0,h),xyz(w,0,h),xyz(w,d,h),xyz(0,d,h),
                xyz(notch,0,0),xyz(w,0,0)]
        for t in (e,e+bays.PITCH):
            points.extend([xyz(i,0,j) for i,j in ((t,lintel),(t+u,lintel),(t+u,sill),(t,sill))])
        frames[k]=np.asarray(points)
    return frames


def measure(q):
    return {i:project(M[i],p)-np.array(ROOF[i]+GLAZING[i]) for i,p in sites(q).items()}


def solve(delta=0.,factor=1.):
    initial=np.array(PRIOR)
    initial[3]+=delta
    sigma=np.asarray(SIGMA)*factor
    def residual(q):
        d=measure(q)
        return np.r_[np.vstack([v[:10] for v in d.values()]).ravel()/2.9,(q-initial)/sigma]
    opt=least_squares(residual,initial,loss="soft_l1",f_scale=1.55)
    if not opt.success:raise ValueError(opt.message)
    return opt.x


def compare():
    q=solve()
    d=measure(q)
    report={i:dict(fit=errors(d[i][:10]),west=errors(d[i][10:])) for i in d}
    for i,item in report.items():
        print(i,[(k,round(v["rms"],3),round(v["maximum"],3)) for k,v in item.items()])
    if max(abs(q-bays.SURVEY))>.0002:raise ValueError("Update shared footprint")
    return dict(values=q.tolist(),check=report,
                low=solve(-.68).tolist(),high=solve(.68).tolist(),
                half_sigma=solve(factor=.5).tolist(),double_sigma=solve(factor=2.).tolist())


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("out",type=Path)
    dump(ap.parse_args().out,compare())
