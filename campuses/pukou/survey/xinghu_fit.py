"""Visible west pond furniture and shore controls, dining grid.

Observations only. The 2-20 and 2-17 models use the fixed cameras solved
for dining/residences. Rescale residuals to equivalent 1024 cube pixels.
"""
from math import pi,cos,sin,hypot
from pathlib import Path
import argparse
import json
import sys
import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from platform_fit import camera_matrix,project,backproject
import dining
from residence import WINTER

# Refer to unresampled 8704 face pixels inside the named work areas.
# Principal points = half face - crop origin.
R=WINTER,"right",(3840,-1792,4352)      # (512,6144)
H=dining.HILL,"front",(3328,-1792,4352) # (1024,6144)
D=WINTER,"floor",(-2304,4352,4352)      # (6656,0)
RX=np.array([(183,210),(375,75),(581,82),(623,216),(450,362),(204,351),
             (263,211),(391,120),(522,125),(552,215),(434,303),(289,300)])+(2030,1126)
HX=np.array([(286,218),(125,246),(56,178),(138,81),(278,58),(357,121),
             (248,185),(157,212),(107,175),(161,105),(255,90),(307,132)])+(1715,1038)
# Five unobstructed benches. The sixth has a palm in front of it in D.
HD=np.array([(716,215),(638,248),(551,276),(459,295),(367,294)])+(2025,385)
DD=np.array([(189,234),(370,263),(550,314),(716,408),(835,537)])/.75+(882,2415)
SCALE=512/4352


def ground(c,q,z):
    return backproject(*c,np.array(q,dtype=float).reshape(-1,2),2,z)[:,:2]


def errors(a,q,xyz):
    return (project(camera_matrix(*a),xyz)-q)*SCALE


def pair(a,xy,b,uv):
    def fun(p):
        xyz=p.reshape(-1,3)
        return np.c_[errors(a,xy,xyz),errors(b,uv,xyz)].ravel()
    guess=np.c_[ground(a,xy,-3.4),np.full(len(xy),-3.4)]
    opt=least_squares(fun,guess.ravel())
    if not opt.success:raise RuntimeError(opt.message)
    return opt.x.reshape(-1,3),opt.fun.reshape(-1,4)


def corners(v):
    x,y,z,r1,r2,turn=v
    angles=turn-np.arange(6)*pi/3
    rays=np.c_[np.cos(angles),np.sin(angles)]
    return np.c_[np.vstack([r1*rays,r2*rays])+(x,y),np.full(12,z)]


def ring(keep):
    def residual(v):
        xyz=corners(v)
        return np.c_[errors(R,RX,xyz),errors(H,HX,xyz)][keep].ravel()
    fit=least_squares(residual,[62.,-227.,-4.2,6.43,4.21,1.945],loss="soft_l1",f_scale=2.1)
    if not fit.success:raise RuntimeError(fit.message)
    return fit.x


def circle(v,view,pixels):
    x,y,z,r=v
    return np.linalg.norm(ground(view,pixels,z)-(x,y),axis=1)-r

# The inset pale circle, inside the mosaic coping.
RC=(np.array([(769,165),(779,134),(816,118),(864,114),(918,125),(942,151),
              (930,178),(891,202),(853,208),(803,196)])+(982,191))/.52
HC=(np.array([(205,141),(217,110),(251,85),(295,65),(335,58),(369,65),
              (383,86),(367,111),(346,129),(294,152),(258,163)])+(219,601))/.57


def mosaic():
    def fun(v):return np.r_[circle(v,R,RC),circle(v,H,HC)]
    opt=least_squares(fun,[102.,-241.,-3.3,5.72],loss="soft_l1",f_scale=.32)
    if not opt.success:raise RuntimeError(opt.message)
    return opt.x,opt.fun

# R, H and D crop controls. Offset first, then undo the working scale.
rwall=(np.array([(332,46),(381,42),(424,43),(465,47),(507,54),(547,67),(583,82),(619,99),(645,116)])+(982,191))/.52
hwall=(np.array([(269,551),(255,521),(238,480),(234,449),(236,411),(240,380),(253,341),(273,304),(307,246)])+(219,601))/.57
rdeck=(np.array([(82,266),(321,102),(466,160),(206,331),(138,303),(225,289),(168,267),(216,329)])+(225,586))/.52
hdeck=(np.array([(587,198),(409,239),(434,306),(599,226)])+(958,570))/.57
dwall=(np.array([(39,60),(153,90),(285,117),(382,128),(533,166),(644,228),(771,298),(872,381)])/.75+(882,2415))

def rms(q):
    return float(np.sqrt(np.mean(np.square(q))))


def survey():
    reg=ring(slice(None))
    valid=np.arange(12)
    kept=[0,2,4,7,9,11]
    blind=ring(kept)
    hidden=np.setdiff1d(valid,kept)
    def score(v,ids):
        q=corners(v)
        e=np.c_[errors(R,RX,q),errors(H,HX,q)][ids]
        return dict(component_rms_px=rms(e),max_image_distance_px=float(
            np.linalg.norm(e.reshape(-1,2),axis=1).max()))
    seats,e=pair(D,DD,H,HD)
    # Two ends of the foot of the three-step deck. The rear section
    # of the platform is hidden behind trees from the hill.
    toe,t=pair(R,rdeck[[3,2]],H,hdeck[:2])
    disk,j=mosaic()
    rim=np.vstack([ground(R,rwall,disk[2]),ground(H,hwall,disk[2])])
    fit=least_squares(lambda v:np.linalg.norm(rim-v[:2],axis=1)-v[2],[75.,-211.,30.])
    if not fit.success:raise ValueError("Promenade radius")
    angle=np.degrees(np.arctan2(*(rim-fit.x[:2])[:,::-1].T))
    import xinghu as model
    for observation,param in ((reg,model.RING),(disk,model.DISK),(fit.x,model.CURVE),
                              (seats[:,:2],model.SEATS[1:]),(toe[:,:2],model.TOE),
                              (ground(D,dwall,-3.79),model.WALL)):
        np.testing.assert_allclose(observation,param,rtol=0,atol=.00051)
    return dict(units="Dining grid m, radians, equivalent 1024 px",
        ring=reg.round(6).tolist(),check=score(reg,valid),
        half_ring=blind.round(6).tolist(),held_check=score(blind,hidden),
        benches=seats.round(4).tolist(),seat_rms_px=rms(e),
        toe=toe.round(4).tolist(),toe_rms_px=rms(t),
        mosaic=disk.round(6).tolist(),circle_rms_m=rms(j),
        promenade=fit.x.round(6).tolist(),wall_rms_m=rms(fit.fun),
        limits_deg=[float(angle.min()),float(angle.max())],
        inside_wall=ground(D,dwall,-3.79).round(3).tolist(),
        hidden_bench=ground(H,[(2817,573)],np.median(seats[:,2]))[0].round(3).tolist())


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    data=survey()
    with args.out.open("x") as f:json.dump(data,f,indent=2)
    print(json.dumps(data))
