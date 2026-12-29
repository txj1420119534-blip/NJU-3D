"""Estimate shared measurements from VR 1-18 and the school's 421611 photo.

A rectilinear projection is an approximation for both images. No distribution
of the source photos. Marked pixels use a 640 px cube and a 1280x720 resize.
"""
import argparse
import json
from math import sin,cos,radians
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from forecourt import TITLE,VANTAGE,PHOTO,measurements

NAMES=("ax ay az ah ap ar bx by bz bh bp br focal "
       "half_glass west height soffit wall_offset glass_top "
       "lower_width lower_bottom lower_run landing upper_width upper_bottom upper_run "
       "apron_z pier shift_lower shift_upper").split()
A=[.18,28,-1.16,6,0,0]
B=[7.02,46.6,12.61,.48,-10.7,0,978]
PREV=[7.84,9.36,13.95,2.65,1.355,12.75,23,18,2.73,-1.705,21.7,8.18,4.18,-2.69,2.90,0.,0.]
BASE=[*A,*B,*PREV]
LOW=[-7,19,-2,-12,-7,-5,0,32,6,-9,-19,-6,640,
     6.8,7.0,11.5,1.9,.41,11.3,18,12,1.9,-1.88,18,5.2,2.28,-3.05,1.55,-2,-2]
HIGH=[8,35,.12,16,7,5,16,87,18,9,-3,6,1850,
      8.71,10.5,15.4,3.26,2.3,14.3,28,22,3.7,-1.11,24,11.21,4.85,-2.3,4.1,2,2]


def project(cam,xyz,reverse=False):
    x,south,z,yaw,pitch,roll,*lens=cam
    h,p,r=map(radians,(yaw,pitch,roll))
    axis=np.array([sin(h)*cos(p),cos(h)*cos(p),sin(p)])
    right=np.array([cos(h),-sin(h),0])
    up=np.cross(right,axis)
    xyz=np.asarray(xyz)-(x,-south,z)
    xy=np.stack((xyz@(right*cos(r)+up*sin(r)),(-1 if not reverse else 1)*(xyz@(up*cos(r)-right*sin(r)))),axis=-1)
    return (np.array([640,360]) if lens else 320)+(lens[0] if lens else 320)*xy/(xyz@axis)[...,None]


def controls(v):
    a,b=v[:6],v[6:13]
    g,west,h,t,y,top,w0,b0,d0,z1,w1,b1,d1,z0,pier,e0,e1=v[13:]
    left,right=-g-west,-g-west+50.60
    out=[]
    def read(key,xyz,vr,drone,scale=(2.2,4.),held=False):
        for name,cam,target,sigma in zip(("vr","photo"),(a,b),(vr,drone),scale):
            if target is None:
                continue
            pred=project(cam,np.array(xyz))
            if pred.shape!=np.shape(target):
                raise ValueError(key)
            for i,(u,c) in enumerate(zip(pred.ravel(),np.ravel(np.asarray(target,object)))):
                if c is not None:
                    out.append((f"{name}.{key}.{i}",float(u-c),sigma,held))
    # Right return of 1-18_r (39,143) and left stair foot of
    # 1-18_l (573,331) reprojected to the extended front face.
    read("cornice",[(x,-y,h) for x in (left,-g,g,right)],
         [(56,118),(168,119),(375,121),(684,118)],[(55,161),(261,163),(645,166),(1257,164)])
    read("soffit",[(x,-y,t) for x in (left,-g,g)],[(62,260),(172,260),(375,259)],
         [(84,412),(279,412),(645,413)])
    read("sill",[(x,0,0) for x in (-g,g)],[(182,None),(370,None)],[(298,455),(645,455)])
    read("glass",[(x,0,top) for x in (-g,g)],[(179,134),(370,135)],[(281,172),(None,173)])
    read("transom",[(0,-.16,top*k/5) for k in (1,2,3,4)],
         [(None,259),(None,228),(None,198),(None,168)],
         [(None,397),(None,339),(None,284),(None,227)],(2.,3.3))
    read("piers",[(u*pier,.47,z) for z in (3.65,9) for u in (-1,1)],
         [(244,None),(309,None),(242,None),(309,None)],[(410,None),(534,None),(405,None),(531,None)])
    read("lower",[(e0+s*w0/2,-b0,z0) for s in (-1,1)],
         [(-85,334),(514,336)],[(33,678),(721,674)],(4.,5.3))
    read("landing",[(e0+s*w0/2,-b0+d0*6/7,z1) for s in (-1,1)],
         [(None,313),(490,309)],[(89,615),(716,611)],(4.,6.1))
    read("upper",[(e1+s*w1/2,-b1,z1) for s in (-1,1)],
         [(99,311),(421,307)],[(184,539),(703,536)],(2.5,4))
    read("threshold",[(e1+s*w1/2,-b1+d1*8/9,0) for s in (-1,1)],
         [(119,294),(402,292)],[(210,487),(696,486)],(3.,4.))
    # Only photo coordinates used to size and place the new title. Both
    # are excluded when fitting cameras. The VR reading is a separate check.
    cx,cz,step=TITLE if np.allclose(v[13:],measurements()) else (20.1,7.54,2.8734)
    read("title",[(cx+u*step,-y-.14,cz) for u in (-1.5,1.5)],
         [(483,197),(581,195)],[(846,305),(1034,305)],held=True)
    return out


def fit(fixed=None):
    def cost(x):
        v=x if fixed is None else np.r_[x,fixed]
        residuals=[d/s for k,d,s,test in controls(v) if not test]
        g,w,h,t,y,top,w0,b0,d0,z1,w1,b1,d1,z0,pier,e0,e1=v[13:]
        prior=[(v[2]-z0-1.64)/.12, (v[12]-985)/215]
        if fixed is None:
            prior.extend(((g-7.84)/.47,(w-9.36)/.51,(h-13.64)/.62,(y-1.31)/.39,
                          (t-2.65)/.26,(top-12.76)/.60,(z0+2.692)/.087,
                          (d0/7-.39)/.048,(d1/9-.39)/.048,
                          (z1/9+(z1-z0)/7)/.008,(b0-d0-b1-6.98)/1.64,e0/.31,e1/.31))
        return np.r_[residuals,prior]
    n=13 if fixed is not None else len(BASE)
    result=least_squares(cost,BASE[:n],bounds=(LOW[:n],HIGH[:n]),loss="soft_l1",f_scale=2)
    if not result.success:
        raise ValueError(result.message)
    return np.r_[result.x,fixed] if fixed is not None else result.x


def report(v):
    out={"model":dict(zip(NAMES,np.round(v,5).tolist()))}
    residual=controls(v)
    for name in ("vr","photo","vr.title","photo.title"):
        rows={k:round(d,3) for k,d,s,test in residual if k.startswith(name+".") and test==name.endswith(".title")}
        out[name]={"rms_px":round(float(np.mean(np.square(list(rows.values())))**.5),4),
                   "components":len(rows),"residuals":rows}
    return out


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("report",type=Path)
    a=ap.parse_args()
    cases={"P17_refit":report(fit(PREV)),"free":report(fit()),
           "P17_fixed_pose":report(np.r_[VANTAGE,PHOTO,PREV]),
           "P18":report(np.r_[VANTAGE,PHOTO,measurements()])}
    with a.report.open("x") as f:
        json.dump(cases,f,indent=2)
    for k,row in cases.items():
        print(k,{n:row[n]["rms_px"] for n in ("vr","photo","vr.title","photo.title")})
