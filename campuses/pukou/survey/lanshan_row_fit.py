"""Rebuild the row and street-sign dimensions from image readings alone."""
import argparse
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from scipy.optimize import brentq

sys.path.insert(0,str(Path(__file__).resolve().parent))
from backcourt_fit import crop
from banks_fit import stats
from platform_fit import project,camera_matrix,backproject
from frame import dump
import lanshan_row as row
import lanshan_fit
import lanshan
import upper
import gables

# 3-12 front: approximate horizontal positions through the main stems
# in the lower crop. 3-05 front: vertical envelope of the nearby crown.
W=crop(gables.WINTER,"front",8704,4608+97/.61,4608+176/.61,.61*.91)
A=crop(upper.WEST,"front",8448,3072+254/.48,5632+212/.48,.48*.67)
STEMS=[89,155,206,265,324,370,418,466,502,553,611,661,724,760,805,875,928,969,
       1022,1066,1113,1166,1211]
HEIGHT=[42,35,24,38,47,56,29,36,33,50,45,29,46,41,31,24,37,41,48,59,64,56,76]
SIGN_CORNERS=[(854.,135.),(937.,141.),(937.,198.),(854.,192.)]


def solve(offset=row.SPAN,elevation=6.43):
    axis=sh.LineString(lanshan.LANE).offset_curve(offset)
    mw,ma=[camera_matrix(*q) for q in (W,A)]
    rows=[]
    for u,y in zip(STEMS,HEIGHT):
        x=79.+u/1.48
        def at(s,z):
            p=axis.interpolate(s)
            return [p.x,p.y,z]
        def pixel(s):return project(mw,at(s,elevation))[0]-x
        if pixel(0)>=0:
            s=0.
        else:
            s=brentq(pixel,0,axis.length)
        z=brentq(lambda z:project(ma,at(s,z))[1]-y,5.,50.)
        rows.append([s,*at(s,z)])
    return np.array(rows)


def report():
    q=solve()
    model=np.array(row.high(fitted=True))
    delta=np.linalg.norm(model-q[:,1:],axis=1)
    weak=solve(row.SPAN+1.87,8.0)
    high=solve(row.SPAN-1.87,4.84)
    sign=lanshan_fit.report()["photos"]
    xyz=backproject(*lanshan_fit.SIGN[0][0],SIGN_CORNERS,1,row.SIGN[1])
    panel=np.mean([xyz[1]-xyz[0],xyz[2]-xyz[3]],axis=0)[0],np.mean(
        [xyz[0]-xyz[3],xyz[1]-xyz[2]],axis=0)[2]
    diff=xyz.mean(axis=0)-row.SIGN
    if (delta.max()>.008 or np.max(abs(np.array(row.PANEL)-panel))>.02 or
            np.linalg.norm(np.array(sign["sign_xyz"])-row.SIGN)>.00002):
        raise ValueError((q,panel,sign))
    return dict(controls=q.tolist(),rounding_m=stats(delta),width_height_m=list(panel),
                verge_adjustment_m=stats(np.linalg.norm(model-row.high(),axis=1)),
                sign_centre_gap_xyz_m=diff.tolist(),sign_position=sign["sign_xyz"],
                sensitivity_xy_m=stats(np.linalg.norm(weak[:,1:3]-high[:,1:3],axis=1)),
                sensitivity_z_m=stats(weak[:,3]-high[:,3]))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("report",type=Path)
    args=parser.parse_args()
    result=report()
    dump(args.report,result)
    print({k:v for k,v in result.items() if k!="controls"})
