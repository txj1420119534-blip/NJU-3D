"""Calibrate the 2018 cylindrical lawn panorama with its own vertical crop."""
from pathlib import Path
import argparse
import sys
import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from fields_fit import axes
from frame import dump
import orchard as o
import century as c

# Measurements reported at 1604 px width. The source EXIF field lists
# 2018-06-07. Origins in this smaller image, scales in the full 26519.
S=26519./1604.
SIZE=(1604.,5565/S)


def scale(x,y,ratio,pixels):
    return np.array([x,y])+np.array(pixels)/(ratio*S)


G=scale(715,143,.293,[(125,163),(157,119),(228,123),(274,84),(1185,201),
                      (278,649),(1187,587),(193,192)])
A=scale(985,158,.251,[(106,152),(328,201),(387,98),(527,88),(540,100),
                     (625,99),(692,168),(967,75),(1054,76),(1063,59),(1203,64),(915,143)])
P=scale(0,145,.23,[(415,72),(482,83)])
R=scale(1190,197,.48,[(801,465),(807,292),(790,355)])


def corners(i,ii):
    return [(*o.world(i,*o.outline(i)[j]),o.BLOCKS[i][2]) for j in ii]


CONTROL=np.r_[corners(12,[4,3,2,1,0]),corners(13,[1,0]),corners(14,[4,3,2,1,0]),
              corners(15,[4,3,2,1,5]),[(*c.place(0.,0.),c.CAP),(*c.place(c.B,-c.B),c.CAP)]]
MARKS=np.r_[G[:5],A,P]
HOLD=[4,5,6,9,11,16,18]
FIT=np.setdiff1d(np.arange(len(CONTROL)),HOLD)


def cylinder(q,v):
    eye,r,forward,sky=axes(v[:6],False)
    a=q-eye
    f,right,u=a@forward,a@r,a@sky
    r0=np.hypot(f,right)
    return np.c_[SIZE[0]*.5+v[6]*np.arctan2(right,f),v[8]-v[7]*u/r0]


def ray(v,xy):
    e,r,f,u=axes(v[:6],False)
    x,y=xy
    a=(x-SIZE[0]*.5)/v[6]
    return e,f*np.cos(a)+r*np.sin(a)+u*(v[8]-y)/v[7]


def rock(v):
    # The wide image constrains bearing and elevation. Intersect the
    # camera ray with an assumed east coordinate near the 2-17 pedestal.
    xyz=[]
    for uv in R:
        e,d=ray(v,uv)
        xyz.append(e+d*(-377.-e[0])/d[0])
    return np.array(xyz)


def residual(q):
    data=(cylinder(CONTROL[FIT],q)-MARKS[FIT])/1.416
    return np.r_[data.ravel(),(q[6]-q[7])/4,q[4]/11,q[5]/3.6,(q[2]-6.4)/1.41]


def stats(delta):
    return dict(points=len(delta),component_rms_px=round(float(np.mean(delta**2)**.5),5),
                maximum_px=round(float(np.linalg.norm(delta,axis=1).max()),5),
                residuals_px=delta.round(4).tolist())


def solve():
    start=np.array([-335.,228.,6.23,200.,1.,.3,313.,313.,239.])
    opt=least_squares(residual,start,loss="soft_l1",x_scale="jac")
    if not opt.success:raise RuntimeError(opt.message)
    v=opt.x
    delta=cylinder(CONTROL,v)-MARKS
    l=14
    y,z,top=o.ANNEX[l]
    hall=[(o.FRONT,y,z),(o.FRONT,y,top)]
    landing_obs=scale(985,158,.251,[(794,390),(794,319)])
    foot=[(*p[:2],o.AT[12]) for p in CONTROL[[3,4]]]
    return v,dict(reference_size=SIZE,projection="cylindrical, yaw from north, position x/-y/z",
                  values=v.round(8).tolist(),fov_deg=round(float(np.degrees(SIZE[0]/v[6])),4),
                  fitted=stats(delta[FIT]),held=stats(delta[HOLD]),
                  dorm12_foot=stats(cylinder(foot,v)-G[5:7]),
                  lobby14=stats(cylinder(hall,v)-landing_obs),
                  rock_x_assumed_m=-377.,rock_base_peak_detail_m=rock(v).round(4).tolist())


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    result,info=solve()
    dump(args.out,info)
    print(info)
