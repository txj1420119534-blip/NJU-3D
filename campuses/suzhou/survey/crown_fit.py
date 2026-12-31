"""Three oblique views of the south end of the long upper gallery.

Fit the fold and the first glazing axis. Check independent rails and frames
of F that were not used for the gable. Do not re-solve the cameras here.
"""
from pathlib import Path
import argparse
import sys

import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
from stair_frame import require,CAMERAS,MODEL,SCENE
from stair_oblique import CHECKS,projection
from stair_measure import proj,numerics
from stair_replay import write,digest

VIEWS={k:np.array(c) for (k,size,c),_ in CHECKS}
# A13 (1080 x 681), V127 (at half scale), A15 (1080 x 769).
# Front upper left and right; two points on the underside; inner and outer
# toes of the splayed return; RH foot; upper jamb at the plane of the glass;
# first vertical glazing bar measured at the topmost floor.
CONTROL=np.array([
 [[638.5,342.7],[961,300],[645,75]],
 [[670.5,342.7],[1018.5,292],[699,140]],
 [[639,349],[961,313],[645,97]],
 [[664.5,349],[1007,307],[691,152]],
 [[676,441],[1029.5,479],[706.5,414]],
 [[681,435],[1039.5,466],[714,403]],
 [[692.5,441],[1062,478],[730,429]],
 [[637,355],[973,326],[614,129]],
 [[648.5,375.5],[997,355],[638,215]]],float)
WEIGHT=np.array([3.,6.,10.])
# These four points were read at the floor rails and vertical mullions.
# V127 contains bright interior drop ceilings masking some of the rails.
RAILS=np.array([
 [[648.5,410],[997,422],[638,309]],
 [[637,410],[973,423],[614,296]],
 [[648.5,441],[997,488],[638,408]],
 [[637,441],[973,489],[614,394]]],float)
# F69 and F70, both expressed in the 960 x 540 video gate.
# First three observations hit the projecting folded toe; remaining points
# are at the transoms beside the cheek. F70 crops the toe out of frame.
MOTION={0:{4:[805,138],5:[848,102],6:[882,115],
           11:[754,139],12:[726,139],13:[769,208],14:[743,208]},
        3:{11:[867,66],12:[830,67],13:[905,162],14:[864,163]}}

# left x, upper width, depth measured south, crown height, toe height,
# difference in jamb x from top to bottom, visible face thickness,
# projection of the sill past the jamb, reveal depth, pitch.
SEED=np.array([12.5,5.,149.2,25.509,13.28,1.1,.71,1.86,1.14,1.50])
SIGMA=np.array([.94,1.2,.32,.23,.225,.41,.14,.55,.42,.14])
MIN=np.array([11.,3.,148.55,25.19,12.89,.45,.45,.8,.56,1.17])
MAX=np.array([14.,6.65,150.,26.45,13.91,2.34,.98,2.95,2.23,1.93])


def points(p):
    x,w,d,h,z,k,t,r,b,s=p
    y=-d
    X=x+w
    toe=X+k
    front=[[x,y,h],[X,y,h],[x,y,h-t],[X-t,y,h-t],
           [toe-t,y,z],[toe,y,z+t],[toe+r,y,z],[x,y+b,h-t]]
    glass=[[x+s,y+b,22.33]]
    for a in [18.06,13.79,9.52]:
        glass.extend([[x+s,y+b,a],[x,y+b,a]])
    return np.array(front+glass)


def n8():
    front=[[11.841,-149.249,25.509],[17.812,-149.249,25.509],
           [12.334,-149.14,24.637],[17.592,-149.14,24.637],
           [17.459,-149.192,13.338],[17.805,-149.192,13.871],
           [20.86,-149.163,13.28],[12.371,-148.283,24.779]]
    glass=[[13.87,-148.283,22.36]]
    for h in [18.07,13.8,9.57]:
        glass.extend([[13.87,-148.283,h],[12.371,-148.283,h]])
    return np.array(front+glass)


def residual(a):
    uv=np.stack([projection(v,a) for v in VIEWS.values()],axis=1)
    return uv[:9]-CONTROL,uv[9:13]-RAILS


def solve(indices=(0,1,2),lock_height=False):
    def error(p):
        a=residual(points(p))[0]
        e=(a/WEIGHT[None,:,None])[:,indices]
        prior=(p-SEED)/SIGMA
        if lock_height:
            prior[3]*=100
        return np.r_[e.ravel(),prior]
    r=least_squares(error,SEED,bounds=(MIN,MAX),loss='soft_l1')
    require(r.success and min(r.x-MIN)>.002 and min(MAX-r.x)>.002,'restricted fit')
    return r.x


def audit(a):
    fit,rails=residual(a)
    d={'xyz':a.round(6).tolist()}
    for j,k in enumerate(VIEWS):
        d[k]=dict(fit=numerics(np.linalg.norm(fit[:,j],axis=1)),
                  rails=numerics(np.linalg.norm(rails[:,j],axis=1)),
                  errors=np.r_[fit[:,j],rails[:,j]].round(3).tolist())
    flying=proj(CAMERAS,a)
    allpoints=[]
    for i,row in MOTION.items():
        dxy=np.array([flying[i,k]-observed for k,observed in row.items()])
        allpoints.extend(dxy)
        d['F'+str(69 if i==0 else 70)]=dict(errors=dxy.round(3).tolist(),
                                         check=numerics(np.linalg.norm(dxy,axis=1)))
    d['F']=numerics(np.linalg.norm(allpoints,axis=1))
    return d


def diagnosis(landmarks,back):
    """Keep the first click on the return, and compare a second reading.

    The bright edge is in front of the dark inner fold. A first pass used
    the tip of the inner fold as the front. Do not lose this disagreement.
    """
    uv=proj(CAMERAS[:1],landmarks)[0]
    old=MOTION[0][4]
    review=[837.25,116.]
    u=proj(CAMERAS[:1],np.array([back]))[0,0]
    delta=[q for i,items in MOTION.items() for k,q in zip(items,audit_errors(landmarks,i),strict=True)
           if i!=0 or k!=4]
    return dict(first=old,review=review,front=uv[4].round(2).tolist(),back=u.round(2).tolist(),
                reassessed=numerics(np.linalg.norm([*delta,uv[4]-review],axis=1)),
                first_back_px=float(np.linalg.norm(u-old)),without=numerics(np.linalg.norm(delta,axis=1)))


def audit_errors(a,i):
    u=proj(CAMERAS[i:i+1],a)[0]
    return [u[k]-point for k,point in MOTION[i].items()]


def solve_all():
    p=solve()
    trial=points(p)
    original=n8()
    doc=dict(model=MODEL,scene=SCENE,params=p.round(8).tolist(),fixed_top=solve(lock_height=True).tolist(),
             before=audit(original),after=audit(trial),omitted={})
    for k,row,depth in [('before',original,1.33),('after',trial,p[-2])]:
        doc[k]['diagnosis']=diagnosis(row,row[4]+[0.,depth,0.])
    for j,k in enumerate(VIEWS):
        q=solve([i for i in range(3) if i!=j])
        doc['omitted'][k]=dict(params=q.round(8).tolist(),hold=audit(points(q))[k])
    doc['fixed_top_F']=audit(points(np.array(doc['fixed_top'])))['F']
    doc['sources']={k.name:digest(k) for k in
                    [Path(__file__),HERE/'stair_frame.py',HERE/'stair_measure.py',HERE/'stair_oblique.py']}
    return doc


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('file',type=Path)
    args=ap.parse_args()
    report=solve_all()
    write(args.file,report)
    print(report['params'])
    for key in ('before','after'):
        print(key,report[key]['F'],report[key]['diagnosis'])
