"""One photograph of the former setting, three aerial views of the lawn.

Do not infer dates from the ordering of the three panoramas. The reference
photograph has a 2012 EXIF date. The camera fit is conditional on the
dimensions of the adjoining pavilion established in century_fit.py.
"""
import argparse
from math import radians,cos,sin
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0,str(Path(__file__).resolve().parent))
from platform_fit import camera_matrix,project
from yuhui_fit import Observation,station,fit
from frame import dump
import century as c
from century_fit import point,supports,STREET
from orchard_fit import HILL
import orchard as o

# xqfj / 教而有训 4256 x 2832, preview 799 x 532. 24 mm on 36 mm.
PILLARS=supports([c.X,c.Y,c.DECK,c.CAP,c.BEAM,c.R,c.B,.109484])
# Three independent source crops. 2_d and 2-04_f show a low cover where
# 2-17_l shows a bust on a tall pedestal. Do not assign the tarp a name.
DOWN=(o.GARDEN,'floor',(2074.,285.,4224.))
FRONT=(o.ORCHARD,'front',(3200.,-1408.,4224.))
LEFT=(HILL,'left',(758.,-3343.,4352.))
COVER=((190,192),(371,364))


def view(v):
    return camera_matrix(v[:6],'front',(399.5,266.,v[6]))


def pose(v):
    m=view(v)
    s=Observation()
    for k,j,p,w,held in [
            ("cap",[0,1],[(400,136),(465,73)],6.,False),
            ("plinth",[6,7],[(543,454),(583,432)],6.,False),
            ("beam",[13,14,11],[(347,224),(531,201),(309,267)],6.,False),
            ("deck",[3,4],[(303,418),(402,426)],9.,True),
            ("column",[12,15],[(403,259),(574,237)],9.,True)]:
        s.points(k,m,PILLARS[j],p,w,held)
    s.add("equivalent_mm",v[6]*36/799-24,.75)
    s.add("roll",v[5],3.1)
    return s


def plinth(v):
    s=pose(v)
    m=view(v)
    x,y,z,angle,a,b,h,w,d,top,px,py,pz,yaw=v[7:]
    def corners(x,y,z,angle,w,d):
        sn,cs=sin(radians(angle)),cos(radians(angle))
        return np.array([(x+cs*u-sn*t,y+sn*u+cs*t,z)
                        for u,t in [(-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2)]])
    def px799(uv):
        return (np.array(uv)/.51+[1230,1880])*[799/4256,532/2832]
    for key,dz,uv in [("lower",0.,[(170,412),(344,432),(431,399)]),
                      ("upper",h,[(187,48),(352,48),(434,56)])]:
        s.points(key,m,corners(x,y,z+dz,angle,a,b)[:3],px799(uv),1.74)
    s.points("black",m,corners(x,y,z,angle,w,d)[:3],px799([(39,422),(385,467),(539,395)]),2.6)
    s.points("head",m,[(x,y,z+top)],[(350,271)],4.6)
    # Independent view of the lawn, base observed obliquely.
    other=camera_matrix(*LEFT)
    slab=corners(px,py,pz,yaw,w,d)
    s.points("lawn.slab",other,slab,[(158,212),(195,191),(173,174),(139,192)],4.6)
    s.points("lawn.head",other,[(px,py,pz+top)],[(164,121)],3.7)
    s.points("lawn.seam",other,[(px,py,pz+h)],[(166,154)],3.7,True)
    # The rise may have changed since the 2012 picture. The two slabs
    # are not known to be identical, so size gets broad regularization.
    s.add("soil",[z-11.15,pz-3.97],.371)
    s.add("azimuth",angle,8.)
    s.add("size",[top-2.811,h-1.586],.384)
    return s


def eaves(v):
    # The tips project beyond the main run of barrel tiles. Constrain
    # three exterior corners in the old photo, check four in 2-09.
    def corners(a):
        w,z=a
        return np.array([(*c.place(k+i*w,-k+j*w),z) for k in (0.,c.B)
                         for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))])
    def close(a):
        return project(view(v),corners(a)[[4,5,0]])-[(209,145),(643,44),(208,208)]
    def check(a):
        m=camera_matrix(c.JUNCTION,"front",STREET)
        return project(m,corners(a)[[2,3,0,4]])-[(115,218),(271,177),(548,221),(571,243)]
    initial=np.array([c.B*1.108,c.BEAM+.205+.432+.315])
    opt=least_squares(lambda a:close(a).ravel(),initial)
    if not opt.success:raise RuntimeError(opt.message)
    def report(a):
        return dict(half_tip_m=round(float(a[0]),5),height_m=round(float(a[1]),5),
                    photo_rms_px=round(float(np.mean(close(a)**2)**.5),4),
                    junction_rms_px=round(float(np.mean(check(a)**2)**.5),4),
                    junction_xy_px=check(a).round(3).tolist())
    return dict(previous=report(initial),updated=report(opt.x))


def solve():
    names=station("historic")+["lens_px"]
    start=np.array([-289,230.7,11.476,-25.,12.,0.,532.7])
    radius=np.array([12.,9.,5.,42.,32.,16.,151.])
    v0,q0=fit(pose,names,start,start-radius,start+radius)
    names+=("x y z angle width depth h coping_w coping_d height lawnx lawny lawnz lawnyaw").split()
    v=np.r_[v0,-293.76,-225.34,11.1,1.,.812,.756,1.61,1.642,1.29,2.85,-377.,-222.,3.94,-74.]
    delta=np.r_[radius,5.,7.,2.,33.,.49,.49,1.27,1.12,1.08,1.82,4.,4.,1.53,95.]
    result,record=fit(plinth,names,v,v-delta,v+delta)
    cover=point(DOWN,COVER[0],FRONT,COVER[1])
    pred=np.r_[project(camera_matrix(*DOWN),cover)-COVER[0],
               project(camera_matrix(*FRONT),cover)-COVER[1]]
    return result,dict(pillars=q0,composite=record,eaves=eaves(result),cover_m=cover.round(5).tolist(),
                      cover_rms_px=round(float(np.mean(pred**2)**.5),4),
                      horizontal_gap_m=round(float(np.linalg.norm(result[-4:-2]-cover[:2])),4))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("output",type=Path)
    a=ap.parse_args()
    v,report=solve()
    dump(a.output,report)
    print(report["composite"]["values"])
    print(report["composite"]["observations"])
    print(report["cover_m"],report["horizontal_gap_m"])
