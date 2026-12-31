"""Local bundle for the roof and window rhythm just south of Yun Lake.

Only offsets estimated from No.24 may enter the two extra views. Compare
both with the previous unadjusted cameras as a sensitivity check.
Image axes in the table are local to each crop. No input rasters required.
"""
import argparse
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
import dining as d
import end_house as e
from frame import dump
from platform_fit import project,camera_matrix
import residence
import yun

# 25: south parapet, higher ridge, lower ridge and north parapet, east
# before west. 24: neighbouring eaves give a common scale. X/Y positions
# and Z of both blocks are in the unchanged local frame used by dining.
MARKS={
    2:(5673,5880,1.,[(1062,551),(1186,458),(1213,468),(1289,481),
                     (154,127),(271,59),None,None]),
    0:(3309,4948,1.18,[(923,400),(1061,368),(1085,392),(1164,414),
                       (1090,228),(1202,198),(1222,218),(1296,237)]),
    6:(2419,4292,1.03,[None,None,None,(416,346),None,None,(815,252),(888,283)]),
    5:(3020,3462,1.,[(253,222),(467,137),(519,207),(621,345),None,None,None,None]),
    4:(3436,4446,1.,[(354,202),(385,117),None,(411,162),None,(-1038,119),None,None]),
    3:(5021,4651,1.,[(924,298),(924,263),None,None,None,(334,231),None,None])}
CORNERS={
    2:([0,2],[(295.,647.),(-379.,251.)]),
    0:([0,1,3],[(395.,325.),(615.,343.),(790.,207.)]),
    6:([1,3],[(-300.,346.),(209.,267.)]),
    4:([0,2],[(-116.,315.),(-1774.,326.)]),
    3:([0,2],[(805.,334.),(240.,310.)])}
BARS={
    5:{1:1462,2:1334,3:1214,4:1086,5:973,6:843,7:738,8:613},
    2:{0:1061,1:986,2:920,3:850,4:790,5:726,6:673,7:613,8:560,
       9:506,10:456,11:401,12:353,13:299,14:257,15:205,16:155}}
FIT=(2,0,3)
HELD=(4,6)
SIGMA={2:5.7,0:5.2,3:6.,5:4.31,4:10.,6:14.8}
SIGMA_M={2:[3.92,3.92,2.97],0:[7.,6.5,4.],3:[3.85,5.71,3.78],
         4:[1.93,2.79,1.49],6:[6.,6.,4.]}
PRIOR=np.array(residence.END25)
SD=np.array([2.45,4.17,3.5,1.83,1.46,1.57,.916,.71,1.381,.821])


def camera(i,delta):
    _,face,n,*_=yun.VIEWS[i]
    x,y,s,_=MARKS[i]
    q=e.station(i)
    return camera_matrix(np.r_[q[:3]+np.asarray(delta),q[3:]],face,
                         np.array([n*.5-x,n*.5-y,n*.5])*s)


def anchors(i,delta):
    x,y,h,side,_,l,w=residence.wing(24)
    points=[d.world(a,y+b,h) for a in (x,x+side*l) for b in (-w/2,w/2)]
    keep,picks=CORNERS[i]
    return project(camera(i,delta),points)[keep]-picks


def regularize(i,delta):
    return np.r_[delta/SIGMA_M[i],anchors(i,delta).ravel()/SIGMA[i]]


def roof(i,m,p):
    pts=e.outline(p)
    actual=[d.world(*q) for k,q in enumerate(pts) if MARKS[i][3][k] is not None]
    picks=[q for q in MARKS[i][3] if q is not None]
    if i==5:
        # The low end of the tiled pitch is behind the parapet corner.
        actual.append(d.world(p[0],p[1]+e.STEP,p[4]-e.SET))
        picks.append((292,233))
    return project(m,actual)-picks


def bars(i,m,p,n=e.BAYS):
    a=BARS[i]
    points=[d.world(e.grid(j,p,n),p[1]+e.RECESS,p[4]-1.14) for j in a]
    u=project(m,points)
    if i==5:u=(u+[3020,-22])*.49
    return u[:,0]-list(a.values())


def residual(q):
    p=q[:10]
    deltas=dict(zip(FIT,q[10:].reshape(-1,3)))
    terms=list((p-PRIOR)/SD)
    for i in (5,*FIT):
        v=deltas.get(i,np.zeros(3))
        m=camera(i,v)
        if i in FIT:terms.extend(regularize(i,v))
        terms.extend(roof(i,m,p).ravel()/SIGMA[i])
        if i in BARS:terms.extend(bars(i,m,p)/(4.4 if i==2 else 5.))
    return np.array(terms)

def stats(values):
    v=np.abs(values)
    return dict(n=len(v),rms=round(float(np.mean(v**2)**.5),4),max=round(float(v.max()),4))


def solve(check=True):
    refs={i:least_squares(lambda v:regularize(i,v),np.zeros(3)).x for i in (*FIT,*HELD)}
    init=np.r_[PRIOR,*[refs[i] for i in FIT]]
    opt=least_squares(residual,init,x_scale="jac",loss="soft_l1",f_scale=1.5)
    if not opt.success:raise ValueError(opt.message)
    p=opt.x[:10]
    shifts=dict(zip(FIT,opt.x[10:].reshape(-1,3)))
    shifts[5]=np.zeros(3)
    shifts.update({i:refs[i] for i in HELD})
    if check:
        np.testing.assert_allclose(p,e.ROOF,atol=.00008,rtol=0)
        for i,v in shifts.items():np.testing.assert_allclose(v,e.DELTA[i],atol=.00008,rtol=0)
    summary={}
    for i,v in shifts.items():
        m=camera(i,v)
        orig=camera(i,np.zeros(3))
        item=dict(delta=v.round(7).tolist(),held=i in HELD,roof=stats(roof(i,m,p)))
        if i!=5:item["control_24"]=stats(anchors(i,v))
        if i in BARS:item["columns"]=stats(bars(i,m,p))
        if i in HELD:
            item.update(previous_on_original=stats(roof(i,orig,PRIOR)),
                        current_on_original=stats(roof(i,orig,p)),
                        previous_on_adjusted=stats(roof(i,m,PRIOR)))
        if i==5:
            # Same eight east-to-west intervals. Distinguish 16 from
            # alternative periods without requiring extra edge matches.
            item["periods"]={str(n):stats(bars(i,m,p,n)) for n in (14,15,16,17,18)}
        summary[yun.VIEWS[i][0]]=item
    return dict(estimate=p.round(7).tolist(),cases=summary)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    data=solve()
    dump(args.out,data)
    print(data)
