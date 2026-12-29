"""Register the school VR 'west gate' against the aerial view of South Gate 2.

2-20_d is the 4352 square cube face. Crop from (1024, 0), scale 0.6,
then crop from (625,146). 2-16_f is the 5120 face. Crop from (0,1536),
scale 0.52, crop from (547,342), then scale 0.75. Keep only annotations.
The height of the forecourt above the campus origin is provisional.
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from platform_fit import camera_matrix,project,backproject
from xiping_fit import score
import xiping as x
import residence as r

LEVEL=x.BASE
TOP=r.WINTER,"floor",(66.2,1159.6,1305.6)
FRONT=(588.15,142.86,998.4)
AERIAL=camera_matrix(*TOP)
START=[-36.12,289.,.12,-.66,.02,-.66,
       -44.99,-27.73,-253.85,4.82,
       -54.84,-47.6,-252.56,-243.19,3.83,
       -24.79,-21.43,-268.69,-255.17,3.59,
       -38.39,-37.01,-263.67,-260.73,3.31]


def landmarks(v):
    c=v[:6]
    l,r,y,h=v[6:10]
    xyz=[(l,y,h),(r,y,h),(l,y,0.),(r,y,0.)]
    for j in (10,15,20):
        x0,x1,y0,y1,z=v[j:j+5]
        xyz.extend(((x0,y0,z),(x1,y0,z),(x0,y1,z),(x1,y1,z),(x0,y0,0.),(x1,y0,0.)))
    return np.array(xyz)+[0.,0.,LEVEL]


# The overhead marks use centres for the pier heads and roof extrema
# for the two buildings and the cycle canopy. Hide the lower part of
# the left shaft and roof corners obscured behind an advertising panel.
OVERHEAD=(
    [0,1,2,3,4,5,6,7,10,11,12,13,16,17,18,19],
    [298,239,545,347,285,284,522,391,154,174,258,216,212,43,316,83,
     488,599,538,619,565,403,618,422,319,442,338,450,338,402,359,409])
STREET=(
    [0,1,3,4,5,7,10,11,12,16,17,21],
    [332,40,820,48,819,191,38,55,253,60,311,72,1156,64,1320,70,916,91,497,79,556,80,552,190])


def evaluate(v,frame,observations):
    pick,pixels=observations
    return project(frame,landmarks(v)[pick])-np.array(pixels).reshape(-1,2)


def errors(v,selected=STREET):
    m=camera_matrix(v[:6],"front",FRONT)
    return evaluate(v,AERIAL,OVERHEAD),evaluate(v,m,selected)


def solve(selected=STREET):
    def objective(v):
        a,b=errors(v,selected)
        # Pixel scales differ. Give the top view the higher weight.
        return np.r_[a.ravel()/2.5,b.ravel()/5.,(v[2]-LEVEL-1.63)/.114]
    result=least_squares(objective,START,x_scale="jac",loss="soft_l1")
    if not result.success:raise ValueError(result.message)
    return result.x

def report():
    held=(1,3,5,10)
    def select(flag):
        pixels=np.array(STREET[1]).reshape(-1,2)
        pairs=[(i,u) for i,u in zip(STREET[0],pixels) if (i in held)==flag]
        return [i for i,u in pairs],np.array([u for i,u in pairs])

    # Retain the cap, the foot, one wall corner and one canopy tip
    # in the nadir fit only. Predict them in the second panorama.
    trial=solve(select(False))
    camera=camera_matrix(trial[:6],"front",FRONT)
    held_out=score(evaluate(trial,camera,select(True)))
    v=solve()
    a,b=errors(v)
    np.testing.assert_allclose(v,np.r_[x.STREET,x.POSTS,x.LODGE,x.SHELTER,x.BOOTH],atol=.0001)
    # Test the grid assumption against two independent speed hump endpoints.
    line=backproject(*TOP,np.array([[297.,317.],[501.,403.]]),2,LEVEL+.067)
    return dict(values=v.round(6).tolist(),post_span_m=round(float(v[7]-v[6]),4),
                street_holdout=held_out,air=score(a),street=score(b),
                line_m=line.round(5).tolist(),crossfall_plan_m=round(float(np.ptp(line[:,1])),4))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    data=report()
    with args.out.open("x") as stream:json.dump(data,stream,indent=2)
    print(json.dumps(data))
