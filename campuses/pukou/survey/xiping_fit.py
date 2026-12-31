"""Triangulate Xiping roof lines with the fixed 2-20, 2-06 and 2-17 cameras.

Only numeric annotations. No images, EXIF data or proprietary textures.
Each tuple is for one working crop, after scaling, in (cx, cy, fx) order.
The common frame and eye poses are frozen in dining.py and residence.py.
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
import dining as d
import residence as r
import xiping
from platform_fit import backproject,camera_matrix,project

# 2-20_f, face 8704 crop (3584,5120) at 75%. 2-06_b and l are
# 8448 sides, origins (4948,5138) at 34% and (0,5734) at 30%.
# 2-17_f/r are 4352 sides, effective scales 0.525. The last fraction
# of a pixel in each depends on the direction of rounding at resize.
VIEWS={
    "W":(r.WINTER,"front",(576.,-576.,3264.)),
    "S":(d.AIR,"back",(-246.16,-310.76,1436.16)),
    "N":(d.AIR,"left",(1267.2,-453.,1267.2)),
    "H":(d.HILL,"front",(-288.4,-620.9,1142.4)),
    "R":(d.HILL,"right",(1142.4,-566.3,1142.4))
}
CAMERA={k:camera_matrix(*v) for k,v in VIEWS.items()}


def spans(v,along):
    """The two gables have a narrow flat link. Index ridge, minus and plus eaves."""
    x,y,w,gap,rad,top,eave=v
    rows=[]
    for side,z in ((0.,top),(-rad,eave),(rad,eave)):
        for a in (x,x+w,x+w+gap,x+2*w+gap):
            rows.append((a,y+side,z) if along else (y+side,a,z))
    return np.array(rows)


def shed(v):
    x,y,a,b,h,e=v
    return np.array([(u,y+t*b,z) for t,z in ((0.,h),(-1.,e),(1.,e)) for u in (x,x+a)])


def east(v):
    return spans(v,False)


def row(v):
    return spans(v,True)


def west(v):
    return shed(v)[:,[1,0,2]]


def box(v):
    x,y,w,z,h=v
    return np.array([[x,y,h],[x,y+z,h],[x+w,y,h],[x+w,y+z,h]])


# Control points are roof tips, not cadastral outlines. Where a hip
# disappears under a flat link, only the visible corner is retained.
DATA={
 "south":(row,
    [-127,-113,26,2.53,5.37,7.16,4.39],
    [("W",[0,1,2,3,4,5,6,7],[475,590,845,645,879,645,1304,710,435,665,805,728,847,731,1275,804]),
     ("S",[0,1,2,3,10],[932,104,605,100,577,98,257,92,624,154]),
     ("H",[0,1,2,3,11],[736,178,658,233,643,243,536,304,592,364])]),
 "north":(row,
    [-127,-47,26,2.79,5.37,7.16,4.39],
    [("W",[0,1,2,3,4,5,6],[805,341,1086,374,1140,382,1453,417,763,402,1071,439,1106,443]),
     ("N",[0,2,8,10],[564,11,221,216,652,41,376,258]),
     ("R",[0,2,3,8,11],[429,187,397,318,367,460,474,190,433,463])]),
 "east":(east,
    [-100,-70.,15.22,6.,8.47,7.8,4.6],
    [("S",[0,1,2,3,8,10,11],[281,131,370,213,413,248,544,376,167,164,266,292,373,438]),
     ("W",[0,1,2,3,8,9,10,11],[1378,628,1406,549,1427,518,1463,458,1507,690,1534,610,1546,569,1571,510]),
     ("H",[0,8],[645,387,603,441]),
     ("R",[7],[241,467])]),
 "west":(west,
    [-103,-116.8,30.,11.3,7.69,4.87],
    [("W",[0,1,2,4,5],[684,527,810,411,539,555,830,608,956,474]),
     ("S",[0,4,5],[907,112,746,157,1109,339]),
     ("R",[3,5],[237,242,191,345]),
     ("H",[4],[749,293])]),
 "utility":(box,
    [-103,-14.94,17.4,8.14,5.56],
    [("W",[0,1,2],[1167,281,1188,260,1357,301]),
     ("N",[0,1,2,3],[965,197,1116,198,844,432,1047,440]),
     ("R",[0,1,2,3],[675,222,729,207,681,302,744,285])])
}


def errors(v,model,observations):
    points=model(v)
    return {view:project(CAMERA[view],points[idx])-np.asarray(uv).reshape(-1,2)
            for view,idx,uv in observations}


def solve(model,seed,observations):
    def residual(v):
        return np.concatenate(list(errors(v,model,observations).values())).ravel()
    fit=least_squares(residual,seed,loss="soft_l1",f_scale=6.)
    if not fit.success:raise ValueError(fit.message)
    return fit.x


def score(t):
    return dict(points=len(t),rms_component_px=round(float(np.mean(t**2)**.5),3),
                worst_px=round(float(np.linalg.norm(t,axis=1).max()),3))


def estimate(verbose=False):
    report={}
    for key,(model,seed,obs) in DATA.items():
        # Re-solve with one image removed. The worst near-face error
        # should stay visible even if the final fit is well constrained.
        holdout={}
        for frame in obs:
            held=solve(model,seed,[item for item in obs if item!=frame])
            holdout[frame[0]]=score(errors(held,model,[frame])[frame[0]])
        v=solve(model,seed,obs)
        previous=xiping.UTILITY_P27 if key=="utility" else getattr(xiping,key.upper())
        np.testing.assert_allclose(v,previous,atol=.0001)
        data=errors(v,model,obs)
        report[key]=dict(parameters=np.round(v,6).tolist(),holdout=holdout,views={k:score(t) for k,t in data.items()})
        if verbose:
            print(key,np.round(v,3))
            for k,t in data.items():print(k,np.round(t).astype(int).tolist())
    return report

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    parser.add_argument("--verbose",action="store_true")
    args=parser.parse_args()
    data=estimate(args.verbose)
    with args.out.open("x") as stream:json.dump(data,stream,indent=2)
    for key,value in data.items():
        print(key,value["parameters"],{k:t["rms_component_px"] for k,t in value["views"].items()})
