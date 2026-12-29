"""Register the 1-10 autumn flight to the independently measured 1-11 cube.

Uses only numerical observations. No source image is required to replay.
Angles as in fields_fit. Work in campus metres with camera (X,-Y,Z).
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0,str(Path(__file__).resolve().parent))

import plaza
import yu
from platform_fit import camera_matrix,project,backproject


# Principal point and focal length in the measured crop. Coordinates for
# the two sides of a tie are read independently. 1-10 means L3 2624 px.
F=(656.,144.,656.)                    # 1-10_f or _l, y0=1024, scale .50
R=(590.4,129.6,590.4)                 # 1-10_r or _b, y0=1024, scale .45
V=(384.,-230.4,2534.4)                # 1-11_b, 3584/4608, scale .60
K=(-194.,-174.,4224.)                 # 1-05_l, 4418/4398, native L4
AIR=plaza.campus(plaza.AIR)
PARK=yu.campus(yu.PARK)
AV=camera_matrix(AIR,"left",V)
POLE=yu.world(31.26,-19.34,plaza.MID+17.804)

# Name, face, small camera pixels, plaza pixels, height prior,
# height sigma (metres), observation sigma (pixels).
TIES=[
    ("west_lamp","front",(813.,399.),(1989.,1052.),-4.16,.46,3.),
    ("east_lamp","right",None,(324.,1008.),-4.16,.46,4.),
    ("flag","front",(991.,39.),(771.,493.),16.44,1.7,4.),
    ("stone","front",(678.,545.),(2058.,884.),-4.35,.45,8.),
    ("ash","front",(549.,411.),(2484.,1005.),-4.10,.48,9.),
    ("tree","front",(439.,409.),(2713.,1030.),-4.10,.48,9.),
    ("palm1","right",(348.,358.),(863.,756.),-5.03,.52,6.),
    ("palm2","right",(218.5,361.5),(904.,835.),-4.56,.51,5.),
    ("palm3","right",(156.5,372.3),(970.,866.),-4.39,.47,5.),
    ("palm4","right",(92.6,380.),(1026.,893.),-4.23,.50,6.),
    ("palm5","right",(117.6,397.7),(1079.,851.),-4.43,.50,7.),
    ("palm6","right",(67.65,433.7),(1195.,860.),-4.52,.50,7.),
    ("palm7","front",(1278.,491.),(1278.,887.),-4.31,.50,6.)]
BEGIN=(-89.44,348.82,5.69,2.56,1.28,.17)
START=np.array([*BEGIN,7.22,*[t[4] for t in TIES]])


def world(uv,h):
    return backproject(AIR,"left",V,uv,2,h)


def evaluate(raw,report=False):
    cam=raw[:6]
    length=raw[6]
    mats={side:camera_matrix(cam,side,F if side in ("front","left") else R)
          for side in ("front","right","left","back")}
    cost=[]
    points={}
    checks={}
    def residual(a,b,s):
        cost.extend(((np.array(a)-b)/s).reshape(-1))
    def check(name,q,side,uv,sigma):
        xy=project(AV if side=="air" else mats[side],q)
        residual(xy,uv,sigma)
        if report:checks[name]=[list(np.round(xy,2)),round(float(np.linalg.norm(xy-uv)),2)]
    residual(cam,[-86.,350.,5.,1.,0.,0.],[8.,7.,3.,3.,.55,.55])
    residual(length,7.3,.64)
    for (name,side,uv,ref,z,s,pixel),h in zip(TIES,raw[7:]):
        pos=world(ref,h)
        points[name]=pos
        residual(h,z,s)
        if uv is not None:check(name,pos,side,uv,pixel)
    residual(points["flag"][:2],POLE[:2],.74)
    residual(points["east_lamp"][2],points["west_lamp"][2],.34)
    for name,side,uv,ref in (("west_lamp","front",(813.,220.),(1989.,703.)),
                             ("east_lamp","right",(185.,176.),(324.,671.))):
        top=points[name]+(0.,0.,length)
        check(name+"_tip",top,side,uv,3.)
        check(name+"_tip_air",top,"air",ref,6.)
    # Relaxed ties to existing architecture, not constrained to OSM.
    x,y=yu.world(0.,-plaza.WALL)
    residual(project(mats["front"],(x,y,10.))[0],653.,10.)
    check("blockA",yu.world(56.82,19.415,8.136),"front",(1013.,157.),(11.,9.))
    check("signA",yu.world(32.028,19.415,5.83),"front",(850.,179.),(11.,9.))
    for a,b,c,u in ((yu.WEST,yu.EDGE,yu.TOP,180.),(yu.SOUTH,yu.OUTER,yu.LOW,315.)):
        residual(project(mats["right"],yu.world(a,b,c))[0],u,31.)
    if report:return points,checks
    return cost


KL=(702.24,-413.72,2154.24)           # 1-11_b, 0/4096, scale .51, crop 1452/479
KB=(-291.8,-115.8,852.8)             # 1_b, 1024/1024, scale .65, crop 479/303
KH=(-1575.72,-618.88,3463.68)        # 1-07_b, 5120/4608, scale .82, crop 841/304
DECK_Z=-4.31
# Visible paving perimeter. Hidden arcs under the willows are not controls.
# Use a constant level for both, and keep the variation with height visible.
KM=(131.,-111.,1312.)
CLUB=np.array([(309,169),(324,151),(393,142),(488,140),(338,188),(380,199),(416,211),(630,163),(664,197),(615,225)])
BOW=np.array([(416,211),(386,223),(375,235),(391,257),(409,268),(448,282),(513,300),(630,311),(709,305),(745,293),(724,248),(662,232),(568,224)])
def circle(q):
 x,y=q[:,:2].T
 a,b,c=np.linalg.lstsq(np.stack((x*2,y*2,np.ones_like(x)),axis=1),x*x+y*y,rcond=None)[0]
 return np.array((a,b,np.sqrt(c+a*a+b*b)))


def inspect(cam,points):
    def err(pair,k,face,camera):
        pix,xyz=pair
        uv=project(camera_matrix(camera,face,k),xyz)
        diff=uv-pix
        return dict(model_px=uv.tolist(),observed_px=pix,
                    distance_px=float(np.linalg.norm(diff)),fraction_of_focal_pct=float(np.linalg.norm(diff)*100/k[2]))
    west=backproject(cam,"left",F,[(536.,249.),(736.,263.)],2,-4.68)
    return {
        "1_b_palm":err(((551.,186.),points["palm1"]),KB,"left",plaza.campus(plaza.AXIS)),
        "1-07_b_palm":err(((474.,200.),points["palm1"]),KH,"back",yu.campus(yu.HILL)),
        "1-05_l_far_corner":err(((159.,320.),west[0]),K,"left",PARK),
        "1-05_l_near_deck":err(((515.,330.),west[1]),K,"left",PARK)}


def discs(cam):
    for name,px in (("west",CLUB),("east",BOW)):
        for h in (DECK_Z,DECK_Z-.35,DECK_Z+.35):
            q=backproject(cam,"left",KM,px,2,h)
            params=circle(q)
            error=np.linalg.norm(q[:,:2]-params[:2],axis=1)-params[2]
            yield dict(name=name,z=h,center_radius=params.tolist(),
                       samples=len(q),rms_m=float(np.mean(error**2)**.5))


def fit():
    result=least_squares(evaluate,START,loss="soft_l1")
    if not result.success:raise ArithmeticError(result.message)
    cam=result.x[:6]
    pts,checks=evaluate(result.x,True)
    # Bearings at the eastern notch are independent of the new camera.
    notch=backproject(AIR,"left",KL,[(125.,448.),(110.,296.),(383.,194.),
                                     (380.,168.),(442.,137.)],2,-5.38)
    return dict(camera=cam.tolist(),lamp_m=result.x[6],markers={k:v.tolist() for k,v in pts.items()},
                fit_px=checks,control_median_px=float(np.median([v[1] for v in checks.values()])),
                discs=list(discs(cam)),notch_m=notch.tolist(),holdout=inspect(cam,pts))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("file",type=Path)
    args=parser.parse_args()
    obj=fit()
    with args.file.open("x") as f:json.dump(obj,f,ensure_ascii=False,indent=2)
    print(obj["camera"],"median",obj["control_median_px"])
    print("unfitted px",{k:round(v["distance_px"],2) for k,v in obj["holdout"].items()})
    for row in obj["discs"]:
        if row["z"]==DECK_Z:print(row)
