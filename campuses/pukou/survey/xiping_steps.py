"""Visible 2-06_b stair edges. Use a single image with explicit metric priors.

Crop the 8448 square face from (5364, 5948). Fitted widths bracket the two
outer noses, whose wall ends are obscured. Counts and floor are revisable.
"""
from pathlib import Path
import argparse
import sys
import json

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from platform_fit import camera_matrix,project
import dining as g
import xiping as x

CAMERA=camera_matrix(g.AIR,"back",(-1140.,-1724.,4224.))
OBS=np.array([[398,504],[393,488],[387,470],[384,454],[381,437],[376,420],
              [372,404],[367,388],[362,371],[357,356],[353,340],[500,504],[440,340]])
HELD=[1,3,5,7,9]


def fit(indices,base):
    def residual(v):
        east,y,w,going,rise=v
        pts=[(east,y-going*i,base+(i+1)*rise) for i in range(11)]
        pts.extend([(east-w,y,base+rise),(east-w,y-going*10,base+11*rise)])
        return project(CAMERA,np.asarray(pts))-OBS

    def score(v):
        return np.r_[residual(v)[indices].ravel()/3.8,(v[3]-.30)/.033,(v[4]-.151)/.018]

    result=least_squares(score,[-59.4,-71.,1.6,.3,.15],loss="soft_l1")
    if not result.success:raise ValueError(result.message)
    return result.x,residual(result.x)


def report():
    rows=[]
    for base in (x.BASE_STEP,-.45,.35):
        v,e=fit(list(range(13)),base)
        if base==x.BASE_STEP:
            np.testing.assert_allclose(v,x.FLIGHT[:5],atol=.00001)
        rows.append(dict(floor=base,parameters=v.round(5).tolist(),rms_component_px=float(np.mean(e**2)**.5),
                         max_px=float(np.linalg.norm(e,axis=1).max())))
    v,e=fit([i for i in range(13) if i not in HELD],x.BASE_STEP)
    return dict(fits=rows,held_noses=len(HELD),holdout_parameters=v.round(5).tolist(),
                holdout_rms_component_px=float(np.mean(e[HELD]**2)**.5),
                holdout_max_px=float(np.linalg.norm(e[HELD],axis=1).max()))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("out",type=Path)
    opt=ap.parse_args()
    with opt.out.open("x") as f:json.dump(report(),f,indent=2)
