"""Cross-view control for the small items near the yellow box."""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent)]
from platform_fit import backproject,camera_matrix,project
import avenue_observe as av
import avenue_posts as posts
import plaza as p
import yu

# Read after resizing. 1-04 b/f are 2624x1536 (from row 512),
# 1_l is 2624x2112 (from row 512). For JOINTS crop 835x835 from
# (1658,62) on J at 64%, 785x440 from (1734,1672) on A at 58%.
J=(av.J[0],"front",(1312.,800.,1312.))
K=(av.J[0],"back",J[2])
A=(av.A[0],"front",J[2])
N=(av.N[0],"under",(1312.,1312.,1312.))
JOINTS=(
    ((229.,138.),(326.,169.)),
    ((260.,98.),(356.,184.)),
)
# K face reduced to 42%, N cropped from (2012,1304) then reduced to 58%.
SIDE=[(941,404),(856,399),(831,390),(755,384),(991,410),(1096,416)]
TOP=[(141,298),(195,245),(54,309),(148,273),(261,358),(107,393),(282,262)]


def dual(j,a):
    r=np.array(j)/.64+(1658,62)
    s=np.array(a)/.58+(1734,1672)
    def residual(x):
        world=np.array([(*p.local(*x[:2]),x[2]-p.Z)])
        return np.r_[project(camera_matrix(*J),world)[0]-r,project(camera_matrix(*A),world)[0]-s]
    opt=least_squares(residual,[-13.7,-259.94,3.52])
    if not opt.success:raise ValueError("Lamp control")
    error=residual(opt.x)
    return dict(xyz=opt.x.round(4).tolist(),pixel_offsets=error.round(4).tolist(),
                rms=round(float(np.linalg.norm(error)/np.sqrt(2)),4))


def survey():
    def grade(x,y):
        u,v=yu.local(x,y)
        return yu.Z+yu.LANE+(yu.CARPET-yu.LANE)*(u-yu.ROAD_END)/(yu.WEST-yu.ROAD_END)
    def ground(t,uv):
        xyz=av.world(av.on_grade(t,np.array(uv),grade))
        local=np.array([yu.local(x,y) for x,y,_ in xyz])
        return xyz,local
    side,a=ground(K,np.array(SIDE)/.42)
    top,c=ground(N,np.array(TOP)/.58+(2012,1304))
    # Hold the easting of the short pole foot when estimating its arm.
    v=p.local(*side[0,:2])[1]
    tips=backproject(*K,np.array([(943,269),(881,270)])/.42,1,v)
    arm=av.world(tips)-side[0]
    gaps=np.linalg.norm(a[:2]-c[:2],axis=1)
    if np.max(gaps)>.65:raise ValueError(("Two-view inconsistency",gaps))
    centres=np.array([posts.BENT,posts.UP_BIN])
    return dict(lamp=[dual(*pair) for pair in JOINTS],arm_m=arm.round(3).tolist(),
                east=a.round(3).tolist(),above=c.round(3).tolist(),
                separation_m=gaps.round(3).tolist(),
                to_model_m=np.linalg.norm(centres-(a[:2]+c[:2])/2,axis=1).round(3).tolist())


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("out",type=Path)
    data=survey()
    with ap.parse_args().out.open("x") as f:json.dump(data,f,indent=2,allow_nan=False)
    print(data)
