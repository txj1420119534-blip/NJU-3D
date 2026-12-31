"""Numeric controls near 3901. See notes/verge.md for image crops and limitations.

The survey photographs are not included or read by this script. All fits
use the exported relief rather than a horizontal chart. No fitting of the
ground, date, material or movement restrictions is attempted.
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent)]
import aster
import crown
from platform_fit import basis,camera_matrix,project
from route import terrain_height
from walks import terrain


def station(cam,origin,scale,face="front"):
    # A 1280-pixel image has focal length in cam[6]. All square
    # panorama faces are pinholes with their own 90 degree field.
    if len(cam)==7:
        u,v,f=4032.,2268.,cam[6]*6.3
    else:
        u=v=f=4224.
    x,y=origin
    return cam[:6],face,np.asarray((u-x,v-y,f))*scale


A=station(aster.DRONE,(6040,1926),.53)
B=station(aster.AVENUE,(5697,4397),.85)
C=station(aster.EAST,(3088,6194),.5)
D=station(crown.GARDEN,(3088,6194),.5,"left")
P=station(aster.DRONE,(1840,2210),.45)
Q=station(aster.AVENUE,(2602,4545),.54)

# Centre joint, two road edges, two repairs. Ignore the closest
# rounded grass corner and points beyond the transverse junction.
EAST=(
    {"joint":[(412,894),(412,814),(411,711),(405,544),(404,437)],
     "inner":[(171,803),(182,719),(214,549)],
     "outer":[(680,882),(657,781),(637,691),(601,550),(564,385),(548,322)],
     "light":[(124,730),(145,512)],
     "near":[(269,837),(410,862),(413,816),(275,794)],
     "far":[(405,463),(572,484),(566,452),(405,429)]},
    {"joint":[(300,767),(321,731),(371,650),(477,491)],
     "inner":[(141,692),(242,568)],
     "outer":[(614,546),(648,453)],
     "light":[(105,672),(107,482)],
     "near":[(193,737),(313,753),(329,727),(216,712)],
     "far":[(452,529),(618,548),(631,511),(483,485)]}
)
CHECK={"near":[(242,706),(209,740),(248,757),(277,719)],"light":[(337,691),(338,598)]}
WEST=(
    {"white":[(543,271),(502,354),(458,451),(405,566),(253,856)],
     "end":[(615,271),(587,354),(551,451),(506,566),(382,856)]},
    {"white":[(641,519),(715,416),(787,301),(851,199)]}
)


def intersect(grid,pose,marks,level=.074):
    cam,side,window=pose
    e,r,f,u=basis(cam,side)
    d=(np.asarray(marks)-window[:2])/window[2]
    ray=f+d[:,0:1]*r-d[:,1:]*u
    if np.any(ray[:,2]>-.02):raise ValueError("Expected ground rays")
    def point(z):
        return e+ray*((z-e[2])/ray[:,2:3])
    xyz=point(-3.55)
    for _ in range(20):
        target=point(np.asarray([terrain_height(grid,x,y)+level for x,y,z in xyz])[:,None])
        if np.max(np.abs(target-xyz))<1.e-6:return target
        xyz=target
    raise ValueError("Terrain iteration did not settle")


def light(grid,pose,marks):
    p=intersect(grid,pose,marks[:1],0.)[0]
    m=camera_matrix(*pose)
    def head(h):return project(m,p+(0.,0.,h[0]))-marks[1]
    top=least_squares(head,[3.71])
    return dict(foot=p,height_m=top.x[0],residual_px=np.linalg.norm(top.fun))


def normals(v,xy,origin):
    slope=v[1]
    return (xy[:,0]-v[0]-slope*(xy[:,1]-origin))/(1.+slope*slope)**.5


def fit(sides):
    # Three parallel traces with perpendicular offsets. Lateral
    # separation of the two edges is the inferred road width.
    def residual(v):
        return np.concatenate([normals(v,row[k],-55.)-v[2]*offset
                               for row in sides
                               for k,offset in (("inner",-.5),("joint",0.),("outer",.5))])
    q=least_squares(residual,(27.6,.41,6.6),loss="soft_l1",f_scale=.19)
    return dict(x_at_55=q.x[0],slope=q.x[1],width=q.x[2],n=len(q.fun),
                rms_m=np.sqrt(np.mean(q.fun**2)),max_m=max(abs(q.fun))),q.x


def pairs(a,b):
    delta=np.linalg.norm(a[:,:2]-b[:,:2],axis=1)
    return dict(distance=delta,rms_m=np.sqrt(np.mean(delta**2)),mean_m=np.mean(delta))


def solve(model):
    scene=json.loads((model/"scene.json").read_text(encoding="utf-8"))
    g=terrain(model,scene)
    result=dict(cell_m=float(g["step"]))
    sides=[{k:intersect(g,pose,marks) for k,marks in row.items() if k!="light"}
           for pose,row in zip((A,B),EAST)]
    result["east"],v=fit(sides)
    result["separate"]=[fit([row])[0] for row in sides]
    result["level_checks"]={}
    for offset in (-.15,.15):
        shifted=[{k:intersect(g,pose,row[k],.074+offset) for k in ("joint","inner","outer")}
                 for pose,row in zip((A,B),EAST)]
        result["level_checks"][str(offset)]=fit(shifted)[0]
    result["line_checks"]=[(y,v[0]+v[1]*(y+55.)) for y in (-67.,-55.,-45.,-38.)]
    result["through_joint"]={k:[normals(v,row[k][[1,2] if k=="near" else [0,3]],-55.)
                                 for row in sides] for k in ("near","far")}
    result["east_xyz"]=sides
    result["patches"]={k:pairs(sides[0][k],sides[1][k]) for k in ("near","far")}
    ref=(sides[0]["near"]+sides[1]["near"])*.5
    result["left_checks"]=[pairs(ref,intersect(g,pose,CHECK["near"])) for pose in (C,D)]
    result["lights"]=[light(g,pose,row["light"]) for pose,row in zip((A,B,C,D),(*EAST,CHECK,CHECK))]
    park=[{k:intersect(g,pose,marks) for k,marks in row.items()} for pose,row in zip((P,Q),WEST)]
    xy=np.concatenate([row["white"] for row in park])
    line=least_squares(lambda v:normals(v,xy,-65.),(-9.88,-.04))
    result["west"]=dict(x_at_65=line.x[0],slope=line.x[1],n=len(xy),
                         rms_m=np.sqrt(np.mean(line.fun**2)),
                         bays_m=np.linalg.norm(np.diff(park[0]["white"][:,:2],axis=0),axis=1),
                         ticks_m=np.linalg.norm(park[0]["white"][:,:2]-park[0]["end"][:,:2],axis=1))
    result["west_xyz"]=park
    return result


def readable(x):
    if isinstance(x,dict):return {k:readable(v) for k,v in x.items()}
    if isinstance(x,(list,tuple)):return [readable(v) for v in x]
    if isinstance(x,np.ndarray):return x.round(6).tolist()
    return round(float(x),6) if isinstance(x,(np.floating,float)) else x


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("model",type=Path)
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    result=readable(solve(args.model))
    for name in ("east","separate","level_checks","line_checks","patches","west","lights","left_checks"):
        print(name,result[name])
    with args.out.open("x") as f:json.dump(result,f,indent=2,allow_nan=False)
