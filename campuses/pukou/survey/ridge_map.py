"""Relative check against the September 2024 campus guide.

Seven approximate building centres. Coordinates in PDF points from
upper left. Sampling positions were read by eye. They have no authority
over the grade or the visible nosing positions in the university tour.
"""
import argparse
from pathlib import Path
import sys

import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
import gables
import yun
import yun_lane
import banks
import sentry_site
import ridge_steps as r


REF=np.array([[272.09,951.48],[272.09,890.49],[414.6,1065.1],[598.14,912.95],
              [658.28,1027.2],[658.28,1088.42],[658.28,1140.92]])
GROUND=np.array([yun.world(26,-25.15,0.),yun.world(28,-25.15,0.),[-598.,86.],
                 sentry_site.world(-14.83,13.23),
                 *[gables.world(i,19.89,5.6) for i in (11,10,9)]])
ROAD=np.array([[343,983],[358,993],[368,997],[385,993],[405,988],[434,984],
               [455,984],[484,981],[494,984],[501,990],[512,994],[525,995],
               [538,994],[562,986],[580,979],[592,977],[603,980]])
WEST=10


def convert(points):
    a=REF*[1.,-1.]
    x=a-a.mean(0)
    y=GROUND-GROUND.mean(0)
    p=np.sum(x*y)
    q=x[:,0]@y[:,1]-x[:,1]@y[:,0]
    m=np.array([[p,q],[-q,p]])/np.sum(x*x)
    return (np.asarray(points)*[1.,-1.]-a.mean(0))@m+GROUND.mean(0)


def check():
    start=list(yun_lane.join().coords)
    old=sh.LineString([*start,(-619.,121.),(-497.,130.522),banks.LINE[0]])
    new=sh.LineString([*start,*r.TRAIL[1:],r.start(),*[p[:2] for p in r.flight()],banks.LINE[0]])
    def residuals(d):
        return dict(rms_m=round(float(np.mean(d*d)**.5),4),max_m=round(float(max(d)),4))
    def offsets(line):
        d=sh.distance(sh.points(convert(ROAD)),line)
        return dict(west=residuals(d[:WEST]),east=residuals(d[WEST:]),
                    total=residuals(d),offsets_m=np.round(d,4).tolist())
    return dict(controls=residuals(np.linalg.norm(convert(REF)-GROUND,axis=1)),
                before=offsets(old),model=offsets(new))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    result=check()
    print(result)
    dump(args.out,result)
