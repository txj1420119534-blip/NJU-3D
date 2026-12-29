"""Estimate the VR 2-15 camera yaw from four separately interpreted landmarks.

Angles are clockwise from the working +Y axis. A 90-degree 640-pixel cube
face has a horizontal focal length of 320 pixels. The source has no EXIF pose.
"""
from math import atan,atan2,degrees
from pathlib import Path
import argparse
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump,shapes

# name, face offset, column in 640px image, interpreted landmark X and Y.
# Gate (593198422) and salon gable (473604010) rely on mapped footprints.
# The moon gate shares the south entrance axis. The colonnade centre draws
# on the width of the eastern link and is not an independent survey point.
TIES=(
    ("south gate",90,58,-241.,-373.),
    ("west salon gable",0,311,-218.58,-370.21),
    ("office moon gate",-90,82,-241.,-339.54),
    ("covered walk",180,111,-254.43,-354.25),
)


def errors(p,ties):
    x,y,yaw=p
    out=[]
    for _,face,u,e,n in ties:
        angle=degrees(atan2(e-x,n-y))
        ray=yaw+face+degrees(atan((u-320.)/320.))
        out.append((angle-ray+180)%360-180)
    return np.asarray(out)


def solve(ties=TIES):
    fit=least_squares(errors,[-241.,-356.,128.],args=(ties,),
                      bounds=([-245.,-364.,95.],[-237.,-345.,150.]))
    if not fit.success:raise ValueError(fit.message)
    x,y,yaw=map(float,fit.x)
    return dict(station_xy=[x,y],clockwise_deg=yaw,angularResidual_deg=errors(fit.x,ties).tolist(),
                rms_deg=float(np.sqrt(np.mean(errors(fit.x,ties)**2))),ties=ties,
                caution="Four approximate correspondences, three parameters. No external check.")


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("file",type=Path)
    args=ap.parse_args()
    fit=solve()
    # Keep the mapped footway as a competing alignment, not a new tie.
    a,b=list(shapes()[593198432][1].coords)[-2:]
    x=TIES[-1][3]
    assert a[0]<x<b[0]
    y=a[1]+(x-a[0])*(b[1]-a[1])/(b[0]-a[0])
    other=(*TIES[:-1],(*TIES[-1][:4],y))
    fit["footway"]=solve(other)
    fit["north_shift_m"]=TIES[-1][-1]-y
    dump(args.file,fit)
    print(fit)
