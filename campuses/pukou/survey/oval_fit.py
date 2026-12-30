"""Recover the western sprint lanes and fit both straights to the 3-05 survey.

Coordinates are before the final turn to grid north. All observations are
pixel positions or optical estimates. Repeated measurements on one image
are correlated. No external imagery is needed or distributed.
"""
import argparse
from math import copysign,cos,pi,radians,sin
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from backcourt_fit import crop
from banks_fit import stats
from frame import dump
from platform_fit import backproject,camera_matrix,project
import gables
import upper

# Working track surface, including the 25 mm running layer.
OLD=(-283.89,205.58,-.665,-.28,36.50)
NEW=(-286.259255,208.919167,-.665,-.495828,37.70)
LANE=1.22
WEST,EAST=10,8
P=crop(upper.WEST,"floor",4224,1024,0,1.)
Q=crop(upper.WEST,"front",4224,1536,3072,1.)
CAM={"D":crop(upper.WEST,"floor",1024,0,0,1.),
     "U":crop(upper.WEST,"front",1024,0,0,1.),
     "H":crop(gables.WINTER,"front",8704,4608,5120,.576),
     "T":crop(gables.GYM,"right",4224,0,2713,1.)}

# White line centres in P. Average across 72 rows, dX/dY about -0.201,
# then read local maxima of a 0.6 versus 2.7 px difference of Gaussians
# on the mean of the green and blue channels. Omit indistinct peaks.
# On the west side the numbering is reversed in the image.
XW={244.:[705.,727.,749.1,770.8,792.6,814.2,836.1,857.7,879.8,901.6,923.3],
    720.:[606.4,628.6,650.2,672.2,693.9,715.6,737.4,759.3,781.2,803.,824.9],
    1100.:[527.2,549.3,None,592.9,614.8,636.4,658.4,680.1,702.2,723.8,745.9],
    1460.:[451.8]+[None]*10}
XE={244.:[2272.1,2293.9,2315.8,2337.7,2359.8,2381.6,2403.5,2425.4,2447.7],
    720.:[2173.4,None,None,None,2261.2,2283.1,2304.9,2327.2,2349.],
    1100.:[2095.1,2116.8,None,2160.9,2182.6,2204.5,2226.4,None,2270.3],
    1460.:[2022.4,2044.5,2066.5,2088.4,2110.3,2132.2,2154.,None,2195.7]}
# P southern transition to the dark apron, then Q northern transition
# from a darker red crescent onto the 8 racing lanes. Keep the entire
# northern arc out of the optimisation.
SOUTH=[(686.21,1946.),(788.12,2058.3),(896.02,2144.7),(1008.66,2205.7),
       (1125.42,2248.1),(1246.06,2272.8),(1370.59,2278.6),(1499.3,2265.4),
       (1632.84,2229.1),(1772.61,2163.2)]
NORTH=[(786,618),(881,600),(973,595),(1065,598),(1159,615),(1255,636),
       (1358,675),(1468,727)]
RIM=[(686,643),(786,597),(881,573),(973,563),(1065,566),(1159,581),
     (1255,607),(1358,647),(1468,707),(1593,798)]
SIDES=np.array([(244.,993.4,2202.6),(720.,894.2,2103.7),
                (1100.,815.4,2026.6),(1460.,740.1,1952.6)])

# P21 goal and penalty area observations. In 3-12_f the lower left
# corner and the goal centres are less distinct than the penalty marks.
# Signs here refer to the field itself, positive v to the north.
GOALS=[(-34,0),(34,0),(-34,-50.5),(34,-50.5),(0,0),(0,-50.5)]
BOXES=[(-20.16,-34),(20.16,-34),(-20.16,34),(20.16,34),(-9.16,-45),(9.16,-45)]
FAR=[(-34,50.5),(0,50.5)]
PITCH={
    "D":(GOALS+BOXES,[(468,154),(750,213),(426,362),(707,420),(610,183),(566,394),
                      (497,306),(665,340),(555,26),(722,61),(532,360),(608,375)]),
    "U":(FAR,[(511,977),(646,1003)]),
    "T":([(34,50.5),(34,0),(34,-50.5),(-34,0),(20.16,-34),(-20.16,-34),
          (9.16,-45),(-9.16,-45),(20.16,34),(9.16,45),(-20.16,-50.5),(0,0),(-34,-50.5)],
         [(506,150),(1198,160),(1908,172),(338,806),(1618,247),(1364,614),(1756,326),
          (1675,490),(578,229),(255,298),(1733,623),(889,381),(1648,844)]),
    "H":(GOALS+BOXES+FAR+[(34,50.5),(-20.16,-50.5),(20.16,-50.5),(-20.16,50.5),(20.16,50.5)],
         [(307,280),(1023,345),(239,448),(1131,546),(653,312),(660.6,499),
          (420,402),(910,451),(461,209),(838,240),(546,458),(780,482),(351,166),
          (640,187),(953,212),(408,466),(934,524),(468,175),(825,203)])}


def rotation(deg):
    a=radians(deg)
    return np.array([[cos(a),-sin(a)],[sin(a),cos(a)]])


def invert(base,cam,pts):
    x,y,z,angle,r=base
    xy=backproject(*cam,np.asarray(pts),2,z)[:,:2]
    return (xy-[x,y])@rotation(angle)


def pitch(base,length):
    x,y,z,angle,r=base
    out={}
    for key,(points,obs) in PITCH.items():
        uv=np.array([(u,v+copysign(1.,v)*(length/2-50.5) if abs(v)>33 else v)
                     for u,v in points])
        xy=uv@rotation(angle).T+[x,y]
        camera=CAM[key]
        p=project(camera_matrix(*camera),np.c_[xy,np.full(len(xy),z+.016)])
        out[key]=stats((p-obs)*(512./camera[2][2]))
    return out


def offsets(base,lane=LANE):
    r=base[4]
    half=100.-pi*(r+.3)*.5
    out={}
    for name,side,lines in (("west",-1,XW),("east",1,XE)):
        data=np.array([(x,y,i if side>0 else WEST-i) for y,row in lines.items()
                       for i,x in enumerate(row) if x is not None])
        err=invert(base,P,data[:,:2])[:,0]-side*(r+lane*data[:,2])
        hold=data[:,1]==1100.
        out[name]=err[~hold]
        out[name+"_hold"]=err[hold]
    def radial(cam,pts,y):
        xy=invert(base,cam,pts)-[0.,y]
        return np.linalg.norm(xy,axis=1)-r-EAST*lane
    a=radial(P,SOUTH,-half)
    hold=np.arange(len(a))%3==2
    out.update(south=a[~hold],south_hold=a[hold],north_hold=radial(Q,NORTH,half))
    return out


def fit(radius=None,free_z=False):
    def coords(a):
        return [a[0],a[1],a[3] if free_z else OLD[2],a[2],
                a[-1] if radius is None else radius]
    def objective(a):
        e=offsets(coords(a))
        return np.r_[e["west"]/.105,e["east"]/.105,e["south"]/.146]
    start=[-286.,209.,-.5]
    if free_z:start.append(OLD[2])
    if radius is None:start.append(37.9)
    a=least_squares(objective,start,loss="soft_l1",ftol=1.e-12)
    if not a.success:raise RuntimeError(a.message)
    return coords(a.x)


def sensitivity():
    # Different assumptions from the main calculation. Use a nominal
    # 68 m pitch width as a scale, include the two cross sections at
    # row 1100, and release both elevation and lane width.
    def residual(a):
        e=offsets(a[:5],a[5])
        other=[]
        for i,sign in ((1,-1),(2,1)):
            u=invert(a[:5],P,SIDES[:,[i,0]])[:,0]
            other.extend((u-sign*34.)/.058)
        return np.r_[other,e["west"]/.058,e["east"]/.058,e["west_hold"]/.058,
                     e["east_hold"]/.058,e["south"]/.071,e["south_hold"]/.071,
                     (a[2]+.66)/.62,(a[5]-LANE)/.013]
    a=least_squares(residual,[*NEW,LANE],loss="soft_l1")
    if not a.success:raise RuntimeError(a.message)
    return dict(pose=a.x[:5].tolist(),spacing=a.x[5],
                north_hold=stats(offsets(a.x[:5],a.x[5])["north_hold"]))


def describe(base,length=100.):
    e=offsets(base)
    hold=np.concatenate([a for k,a in e.items() if k.endswith("_hold")])
    return dict(pose=list(base),length=length,half_straight=100.-pi*(base[4]+.3)*.5,
                distance_m={k:stats(a) for k,a in e.items()},hold_m=stats(hold),
                pitch_1024=pitch(base,length))


def solve():
    drawn=fit(NEW[-1])
    if np.max(np.abs(np.array(drawn)-NEW))>.0001:raise ValueError(("Layout",drawn))
    result=dict(previous=describe(OLD,101.),same_radius=describe(fit(36.5)),
                radius_379=describe(fit(37.9)),variable=describe(fit()),
                free_height=describe(fit(free_z=True)),adopted=describe(NEW))
    earlier=result["previous"]["pitch_1024"]
    adopted=result["adopted"]
    if any(m["rms"]>=earlier[k]["rms"] for k,m in adopted["pitch_1024"].items()):
        raise ValueError("Review pitch",adopted)
    if adopted["hold_m"]["maximum"]>.65:raise ValueError(("Check lanes",adopted))
    return result


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("out",type=Path)
    opt=ap.parse_args()
    result=solve()
    for label,d in result.items():
        print(label,np.round(d["pose"],5),d["hold_m"])
    result["pitch_scale_test"]=sensitivity()
    print(result["pitch_scale_test"])
    dump(opt.out,result)
