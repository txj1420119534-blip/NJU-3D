"""Locate the east wing corner independently of the stand and its parapet.

Coordinates of the reflected feature are explicitly virtual. They cannot
substitute for a surveyed corner. F is held out, including the folded toe.
"""
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from crown import P,GLASS,FRONT,LIMIT
from crown_fit import VIEWS,projection,proj,points,CAMERAS,numerics,require

# Roofline step, front arris, soffit at the glass, virtual image of the
# front corner in the glazing. V127 and F69 have a half-size gate.
CORNERS=np.array([[698.3,358.6],[1075.3,313.4],[727.6,229.6],
                  [727.6,541.4],[705.7,555.3],[686.6,549.6]])
SIGMA=np.array([[2.,2.],[5.,5.],[4.,4.],[4.,4.],[4.,5.],[6.,6.]])
# Direct, back, reflected. First pass at the toe was the virtual lower edge.
F69=np.array([[915.,213.3],[887.1,222.7],[860.7,230.3]])
TOE_REVIEW=np.array([837.25,116.])
BASE=np.array([20.6,-148.428,23.94,9.26,-148.126])
SPREAD=np.array([.65,.49,.46,.72,.23])
PLANE=-148.126


def layout(v):
    x,y,h,l,g=v
    return np.array([[x,y,h],[x,y,l],[x,g,l],[x,2*g-y,l]])


def observe(v):
    q=layout(v)
    a,b,c=(projection(c,q) for c in VIEWS.values())
    return np.vstack([a[0],b[0],c])


def solve(bound=False,take=(0,1,2,3,4,5)):
    # Fitting a free glass plane puts it inside the existing wall. Also
    # fit with the supported glass position and structural limits.
    if bound:
        lo=np.array([LIMIT+.068,-149.32,23.58,7.91])
        hi=np.array([20.83,-148.61,24.17,9.18])
        init=[20.55,-149.,24.,8.19]
    else:
        lo,hi=-np.inf,np.inf
        init=BASE
    def params(q):
        return np.r_[q,PLANE] if bound else q
    def metric(q):
        v=params(q)
        delta=(observe(v)-CORNERS)/SIGMA
        return np.r_[delta[list(take)].ravel(),(v-BASE)/SPREAD]
    fit=least_squares(metric,init,bounds=(lo,hi),loss='soft_l1')
    require(fit.success and np.isfinite(fit.x).all(),'failed corner')
    return params(fit.x)


def report(v):
    a=observe(v)-CORNERS
    xyz=layout(v)
    physical=proj(CAMERAS[:1],xyz)[0,1:]
    err=physical-F69
    toe=proj(CAMERAS[:1],points(P))[0,4]
    delta=err-(toe-TOE_REVIEW)
    return dict(xyz=xyz.round(7).tolist(),error=a.round(3).tolist(),
                photo=numerics(np.linalg.norm(a,axis=1)),
                direct=numerics(np.linalg.norm(a[:5],axis=1)),
                F69=numerics(np.linalg.norm(err,axis=1)),
                F69_relative_to_fold=numerics(np.linalg.norm(delta,axis=1)),
                pixels=physical.round(3).tolist(),toe=toe.round(3).tolist())


def examine(v):
    require(v[0]>LIMIT+.05 and v[1]<-148.61 and v[2]<24.181
            and v[3]>7.9 and v[4]==PLANE and not np.isclose(v[4],GLASS),'buildable corner')
    return dict(prior=report(BASE),unconstrained=report(solve()),
                fixed_plane=report(solve(True)),built=report(v),
                omit_reflection=report(solve(True,range(5))),
                omit_A15=report(solve(True,(0,1))))


if __name__=='__main__':
    for v in (BASE,solve(),solve(True),solve(True,range(5))):
        a=report(v)
        print(v.round(6).tolist(),*[round(a[k]['rms'],3)
              for k in ('photo','direct','F69','F69_relative_to_fold')])
