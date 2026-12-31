"""Separate the tree canopy and the complete bent screen by projection.

Each triangle must admit a unit axis separating all three vertices from
the entire tree by more than 210 mm. Retain the previous direction and
check others, since the sill and fascia need not lie on the same plane.
A projection lower bound applies to both convex hulls, including interiors.
"""
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from revision import require
from check import tri,wing_mesh


def divider(v,panel,k):
    pts,idx,_=wing_mesh(panel)
    t=pts[tri(idx)].astype(float)
    near=(t[:,:,1].min(1)<v[:,1].max()+1.)&(t[:,:,1].max(1)>v[:,1].min()-1.)
    # Axes stay perpendicular to d. The omitted triangles already have
    # a rigorous one metre lower bound along the remaining axis.
    test=np.arange(0,1.101,.025)
    axes=np.c_[np.ones_like(test),np.zeros_like(test),-test]
    axes/=np.linalg.norm(axes,axis=1)[:,None]
    h=(v@axes.T).max(0)
    dots=(t[near].reshape(-1,3)@axes.T).reshape(-1,3,len(test))
    separation=dots.min(1)-h
    trial=26 if k==1 else 18
    first=float(separation[:,trial].min())
    best=separation.max(1)
    loc=int(best.argmin())
    face=int(np.flatnonzero(near)[loc])
    axis=axes[separation[loc].argmax()]
    gap=float(best[loc])
    require(near.any() and gap>.21,('canopy',k,gap,face,t[face].tolist()))
    return dict(nearby=int(near.sum()),triangles=len(t),normal=axis.tolist(),
                first_m=first,projected_m=gap,lower_bound_m=min(1.,gap),
                limiting_triangle=face,axes_used=len(np.unique(separation.argmax(1))))
