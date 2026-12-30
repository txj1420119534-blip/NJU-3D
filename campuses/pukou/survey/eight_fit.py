"""Invert curb points in school panorama 3_b. X uses calibrated bays_fit.
Fit both road edges. Hold out rails, studs and the painted stripe.
"""
import argparse
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from platform_fit import backproject
from bays_fit import VIEW
from frame import dump
import eight_lane as a

# Full face 8448, window beginning at (0,6144), displayed at 51 percent.
NORTH=[(415,468),(640,471),(882,474),(1151,480),(1491,486),(1592,488)]
SOUTH=[(1058,400),(1362,406),(1696,412)]
STUD=[(907,421),(1120,427),(1402,434),(1549,438)]
# Closer crop of the same displayed face, (451,443), scale 86%.
FIELD=[(221,157),(352,161),(477,163),(606,166),(734,168),(865,170)]
HEAD=[(222,122),(352,125),(477,127),(606,130),(734,132),(865,135)]
POST=[(812,515),(979,517),(1148,519),(1320,521),(1492,523)]
YELLOW=[(841,444),(1144,449),(1518,457)]


def ground(p,h=0.):
    for j in range(6):
        z=backproject(*VIEW[8],p,2,1.+h if not j else a.datum(z[:,0,None])+h)
    return z


def measure(h=0.):
    n,s=ground(NORTH,h),ground(SOUTH,h)
    # The toe is just outside the drivable surface. Fit the common
    # direction with unit weights. Positive v points toward the pitch.
    u=np.r_[n[:,0],s[:,0]]+337
    v=np.r_[n[:,1],s[:,1]]
    side=np.r_[np.ones(len(n)),-np.ones(len(s))]
    m=np.c_[np.ones(len(u)),u,side]
    b,k,w=np.linalg.lstsq(m,v,rcond=None)[0]
    residual=m@[b,k,w]-v
    return dict(shift=h,intercept=b,slope=k,width=2*w/np.hypot(1.,k),
                rms_y=float(np.mean(residual**2)**.5),max_y=max(abs(residual)))


def offsets(data):
    q=ground(data)
    return ((q[:,1]-a.line_y(q[:,0]))/np.hypot(1.,a.line_y(1.)-a.line_y(0.))).tolist()


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("output",type=Path)
    q=ap.parse_args()
    solution=measure()
    for k,expected in [("width",a.LANE),("intercept",a.line_y(-337.)),
                       ("slope",a.line_y(-336.)-a.line_y(-337.))]:
        if abs(solution[k]-expected)>1.e-5:
            raise ValueError(("Inconsistent street",k,expected,solution[k]))
    report=dict(fit=solution,lower=measure(-.36),upper=measure(.36),
                paint=offsets(YELLOW),studs=offsets(STUD),posts=offsets(POST))
    print(solution)
    dump(q.output,report)
