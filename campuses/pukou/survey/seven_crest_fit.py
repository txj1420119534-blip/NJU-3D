"""Reverse tie at the *top* of the stair. The ring road controls the datum.

The fitted relative pose is a diagnostic for this precinct. The Yuying
camera itself and the control at the granite spheres remain unchanged.
"""
from pathlib import Path
from math import radians,sin,cos
import argparse
import sys
import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0,str(Path(__file__).resolve().parent))

import laneway
import seven as b
import seven_rise_fit as f
from platform_fit import camera_matrix,project
from frame import dump

# 2-10 right. Cube side 5120, crop from x=1024, y=2048, scale .72.
FAC={"se":(638.,218.),"sFin":(640.,430.),"c0":(669.,550.),"c1":(839.,556.)}
P=b.points(b.MODEL)
for k,x,z,xy in [
    ("e01",1.412,11.687,(677.,270.)),("e02",3.846,11.687,(734.,268.)),
    ("e08",10.465,11.687,(910.,263.)),("s01",1.412,8.704,(676.,369.)),
    ("s02",3.846,8.704,(734.,369.))]:
    P[k]=np.r_[b.world(0.,x),z]
    FAC[k]=xy
# At the last post, including a less certain foot partly hidden by
# the paving. Then two points on the return, facing away from the road.
# The last point (upper end of the previous run) stays out of the fit.
UPPER=np.array([[545.,450.],[549.,589.],[258.,494.],[262.,662.],[708.,577.]])
# 2-17 down. Approximate edge-to-edge span at the lower landing in the
# crop from (614,6511), scale 1.01. Local estimates include curb blocks.
PLAN=np.array([[600.,238.],[710.,324.],[491.,367.],[599.,446.]])
RIG=(1.0,.98,.085,1.23,1.18,1.23)
# Western road z ~6.92. Small fall along about 9 m after the platform.
# The 2-18 view by itself gives too high a crest for the Yuying spheres.
GRADE=7.041


def readings(v):
    x,y,a,low,go,up,pad,width,h,extra=v[:10]
    c,t=cos(radians(a)),sin(radians(a))
    def pt(L,d,z):
        return x+L*c-d*t,y+L*t+d*c,z
    end=30*go+2*pad
    d=.144-.5*width
    z=low+33*up
    post=[pt(end+.036,d,z+h),pt(end+.036,d,z),
          pt(end+extra,d,z+h-.009),pt(end+extra,d,z),
          pt(end-10*go,d,z+h-10*up)]
    corners=[pt(go*j,w*width*.5,low+(j+1)*up) for j in (0,10) for w in (-1.,1.)]
    return post,corners


def delta(q):
    poses=np.asarray(laneway.JUNCTION)+q[10:]
    m=camera_matrix(poses,"right",(1105.92,368.64,1843.2))
    hi=camera_matrix(b.air()[0],"floor",((4352-614)*1.01,(4352-6511)*1.01,4352*1.01))
    post,corners=readings(q)
    return (project(m,[P[k] for k in FAC])-list(FAC.values()),
            project(m,post)-UPPER,project(hi,corners)-PLAN)


def constraints(q):
    z=q[3]+33*q[5]
    return [(q[3]-b.FOOT-.01)/.022,(z-GRADE)/.039,(q[9]-3.415)/.48]


def loss(q):
    face,rail,edge=delta(q)
    return np.r_[f.loss(q[:9]),constraints(q),q[10:]/RIG,face.ravel()/5.,
                 (rail[:4]/np.array([[6.],[8.],[6.],[8.]])).ravel(),edge.ravel()/6.91]


def solve(constrain=True):
    seed=np.r_[f.solve(),3.415,np.zeros(6)]
    lo,hi=np.full(len(seed),-np.inf),np.full(len(seed),np.inf)
    # Keep half a millimetre for the graded approach below the first
    # nosing inside the 122 to 166 mm working interval.
    if constrain:lo[5],hi[5]=.1225,.1655
    result=least_squares(loss,seed,bounds=(lo,hi),loss="soft_l1",f_scale=1.6)
    if not result.success:raise ValueError(result.message)
    return result.x


def check():
    import seven_rise as r
    q=solve()
    diff=float(max(abs(q-np.r_[r.DIMENSIONS,r.RETURN,r.SHIFT])))
    if diff>.0001:raise ValueError(("Crest tie changed",diff))
    face,rail,corner=delta(q)
    def rms(a):return round(float(np.mean(a*a)**.5),5)
    def review(v):
        d,t,u,w=f.delta(v[:9])
        return [rms(a) for a in (d,t,u,w)]
    before=np.r_[r.BEFORE,3.415,np.zeros(6)]
    def upper(v):
        a,h,p=delta(v)
        return dict(facade=rms(a),control=rms(h[:4]),held_px=round(float(np.linalg.norm(h[-1])),4))
    peak=max(float(np.linalg.norm(x,axis=1).max()) for x in f.delta(q[:9])[-2:])
    free=solve(False)
    return dict(free_rise_m=float(free[5]),free_crest_m=float(free[3]+33*free[5]),
                dimensions=q[:10].round(9).tolist(),local_rig_delta=q[10:].round(9).tolist(),
                start_m=r.point(0.),end_m=r.point(r.END),rise_m=r.TOP-r.BASE,crest_m=r.TOP,
                stair_before=review(before),stair_after=review(q),peak_oblique_px=round(peak,4),
                upper_before=upper(before),upper_after=upper(q),upper_fixed_camera=upper(np.r_[q[:10],np.zeros(6)]),
                plan_control_px=rms(corner),max_change=diff)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    result=check()
    dump(args.out,result)
    print(result)
