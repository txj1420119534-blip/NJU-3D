"""Fit the upper walls of the Humanities block and check two held sites.

Usage and crop coordinates in notes/humanities.md. A local correction to a
camera must not change the station used by neighbouring buildings. No
photographs or online services are needed to repeat this calculation.
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
import crown
import aster
import humanities
from platform_fit import camera_matrix,project,backproject


def window(size,x,y,k):
    return np.asarray((size/2-x,size/2-y,size/2))*k


def frame(camera,side,dim,x,y,k):
    return camera,side,window(dim,x,y,k)


def back(p,pts,z):
    return backproject(*p,pts,2,z)


def onto(p,xyz):
    return project(camera_matrix(*p),np.asarray(xyz))


# Station priors. C, J and K have a common pose.
A=frame(crown.GARDEN,'left',8448,2247,4717,.68)
B=frame(crown.WINTER,'right',8704,5646,4630,.55)
C=frame(aster.AVENUE,'front',8448,3,3260,.43)
J=frame(aster.AVENUE,'left',8448,3623,3756,.51)
D=frame(crown.LIBRARY,'back',4224,14,2085,.51)
sides=[A,B,C,J,D]

# Outer edge in the order SE, NE, NW, SW. Subsets indexed below.
idx=[[0,1,2,3],[0,1,2,3],[0],[3],[2,3]]
roof=[[(196,688),(1115,698),(1212,320),(632,315)],
      [(686,470),(210,439),(299,699),(1015,765)],
      [(155,266)],[(1128,190)],[(630,277),(948,127)]]
# Window centres. D starts at the NW corner and runs east.
AB=[[361,434,521,611,699,788,877,949],[422,476,544,611,679,750,819,880]]
AA=[785,786,787,788,790,791,793,793]
BB=[775,780,785,792,798,806,812,818]
Ctop=[[530,500],[650,492],[774,484],[876,477],[965,472],[1041,468]]
Dtop=[[499,414],[391,409],[270,402],[155,395],[40,391]]
Jtop=[[1150,280],[1174,282],[1200,284],[1232,286],[1264,289]]
Ktop=[[31,445],[68,446],[109,449],[153,452],[209,454],[265,459],
      [335,464],[413,470],[510,475],[624,482],[765,492],[938,501]]

# Weak regularisation for a common scale and plausible local pose changes.
st=np.r_[[-31.6,-66.7,78,43,0.,14.54],np.zeros(24),[4.22,3.48,4.25,10.35,3.92,.15]]
w=np.r_[[3,3,6,4,1,2],[2,2,2,.81,.5,.5],[3,3,2,.47,.19,.19],
        [.48,.7,.3,.44,.17,.19],[2,2,1.5,.76,.29,.29],[.21,.42,.46,.54,.4,.77]]
LABELS=("A B C J D A.top B.top C.top J.top D.top K.top A.low C.low D.low "
        "A.soffit B.soffit").split()
PIXEL_SCALE=(3,2.5,2.5,2.5,3,2.5,2.5,3,3,4,4,4,8,8,4,4)


def rotation(t):
    a=np.deg2rad(t[4])
    return np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1.]])


def quad(t):
    x,y,a,b,r,z=t[:6]
    return np.array([[0,-b,0],[0,0,0],[-a,0,0],[-a,-b,0]])@rotation(t).T+[x,y,z]


def params(t):
    out=[]
    for (camera,side,dim),j in zip(sides,[0,1,2,2,3]):
        out.append((camera+t[6+6*j:12+6*j],side,dim))
    return out


def to_world(t,q):
    return quad(t)[3]*[1,1,0]+np.asarray(q)@rotation(t).T


def loc(t,q):
    return (np.asarray(q)-quad(t)[3]*[1,1,0])@rotation(t)


def residual(t):
    corners=quad(t)
    poses=params(t)
    errors=[onto(p,corners[i])-u for i,p,u in zip(idx,poses,roof)]
    x,y=t[2:4]
    pitch,step,out,high,height,low=t[30:]
    u=np.r_[-2.5*pitch-step,np.arange(-2.5,2.6)*pitch,2.5*pitch+step]+y*.5
    v=np.r_[out,np.arange(-7.5,8)*pitch+x*.5,x-out]
    a,b,c,j,d=poses
    k=(j[0],"left",window(8448,6170,3296,.43))

    def row(p,xy,obs,shift=0.):
        world=to_world(t,[[x1,y1,high-shift] for x1,y1 in xy])
        return onto(p,world)-np.array(obs)

    e=[(x,n) for n in u]
    west=[(0,n) for n in reversed(u)]
    north=[(n,y) for n in v]
    south=[(n,0) for n in v]
    return [*errors,
        row(a,e,list(zip(AB[0],AA))),
        row(b,west,list(zip(AB[1],BB))),
        row(c,e[:6],Ctop),row(j,south[:5],Jtop),
        row(d,north[:5],Dtop),
        row(k,south[-12:],Ktop),
        row(a,e,[(360,950),(432,951),(521,952),(610,953),
                 (699,954),(789,955),(875,956),(947,957)],height*2),
        row(c,e[1:6],[(650,820),(774,785),(876,754),(965,728),(1041,705)],height*2),
        row(d,north[:5],[(499,663),(391,655),(270,644),(155,638),(40,628)],height*2),
        onto(a,to_world(t,[[x,0,low],[x,y,low]])) - [[196,997],[1113,1008]],
        onto(b,to_world(t,[[0,y,low],[0,0,low]])) - [[301,907],[1018,986]]]


def solve(keep=None):
    def objective(t):
        data=[(r/s).ravel() for name,r,s in zip(LABELS,residual(t),PIXEL_SCALE,strict=True)
              if keep is None or name in keep]
        return np.concatenate([(t-st)/w,*data])
    fit=least_squares(objective,st,loss="soft_l1",f_scale=1.6,ftol=1e-8)
    if not fit.success:raise ValueError(fit.message)
    return fit.x


def shape(t):
    return np.r_[t[:6],t[30:]]


def metrics(r):
    d=np.linalg.norm(r,axis=-1)
    return dict(points=len(d),rms_px=round(float(np.sqrt(np.mean(d**2))),3),
                max_px=round(float(d.max()),3),xy_px=np.round(r,2).tolist())


def match(t,photos,pixels):
    """At a common elevation, minimise separation of the two roof intercepts.

    Start at the outer wall height. A one metre increment gives the linear
    change of the intersection with Z for each of the two sightlines.
    """
    a,b=[loc(t,back(p,points,t[5])) for p,points in zip(photos,pixels,strict=True)]
    a1,b1=[loc(t,back(p,points,t[5]+1)) for p,points in zip(photos,pixels,strict=True)]
    d=a-b
    delta=a1-b1-d
    dz=-np.sum(d*delta,axis=1)/np.sum(delta**2,axis=1)
    xa=a+dz[:,None]*(a1-a)
    xb=b+dz[:,None]*(b1-b)
    return dict(estimate_m=np.round((xa+xb)*.5,3).tolist(),
                gap_m=np.linalg.norm(xa-xb,axis=1).round(3).tolist())


def report():
    t=solve()
    a,b,c,j,d=params(t)
    if not np.allclose(shape(t),humanities.SHAPE,rtol=0,atol=.001):
        raise ValueError("Review dimensions and sensor windows after new observations")
    for pose,fixed in zip([a,b,c,d],[humanities.GARDEN,humanities.WINTER,
                                     humanities.DRONE,humanities.LIBRARY],strict=True):
        if not np.allclose(pose[0],fixed,rtol=0,atol=.002):
            raise ValueError("Review camera corrections")
    test=solve(LABELS[:5])
    r=residual(t)
    result=dict(shape=shape(t).round(6).tolist(),corners=quad(t).round(5).tolist(),
        camera_changes=t[6:30].reshape(4,6).round(6).tolist(),
        outer_only=shape(test)[:6].round(6).tolist(),
        all=metrics(np.vstack(r)),by_group={k:metrics(v) for k,v in zip(LABELS,r,strict=True)})
    # Not used by either solution. The 1-03 corner on the west is tiny.
    far=frame(crown.HOLD,"right",8704,5135,4669,.64)
    left=frame(aster.LAWN,"left",5120,2621,1125,.53)
    front=frame(aster.LAWN,"front",5120,26,1125,.53)
    def withheld(corners):
        return dict(winter=metrics(onto(far,corners)-[(745,307),(363,289),(385,425),(887,456)]),
            lawn=metrics(np.vstack((onto(left,corners[[0,3]]),onto(front,corners[[1]])))
                         -[(348,65),(86,568),(524,368)]))
    result["holdout"]=withheld(quad(t))
    result["holdout_outer_only"]=withheld(quad(test))
    # Inner parapet, southern entry and east extension were not fitted.
    rim_a=loc(t,back(a,[(552,600),(956,604),(1050,380),(750,377)],t[5]))
    rim_b=loc(t,back(b,[(560,492),(325,476),(403,627),(690,652)],t[5]))
    porch=(j[0],"left",window(8448,4729,3754,.53))
    result["interior_rim"]=dict(a=rim_a.round(3).tolist(),b=rim_b.round(3).tolist(),
        distance_m=np.linalg.norm(rim_a-rim_b,axis=1).round(3).tolist())
    result["raised_strip"]=match(t,[a,b],[
        [(496,555),(588,555),(759,363),(686,362)],
        [(637,499),(577,498),(706,646),(782,650)]])
    result["rim_pair"]=match(t,[a,b],[
        [(552,600),(956,604),(1050,380),(750,377)],
        [(560,492),(325,476),(403,627),(690,652)]])
    result["canopy"]={str(z):loc(t,back(porch,[(568,565),(708,645),(1040,647),(840,570)],
                                        z)).round(3).tolist() for z in (1.32,1.6,1.88)}
    result["glass_base"]={str(z):loc(t,back(a,[(155,1097),(1137,1114),(750,1109),(900,1112)],
                                          z)).round(3).tolist() for z in (-3.16,-3.68)}
    return result


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    doc=report()
    with args.out.open("x") as out:json.dump(doc,out,indent=2,allow_nan=False)
    for k in ["shape","outer_only","holdout","interior_rim"]:print(k,doc[k])
    print(doc["all"]["points"],doc["all"]["rms_px"],doc["all"]["max_px"])
