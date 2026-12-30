"""Joint 2-02 parking stud fit. Solve the gap before reading the last tile.

The right/left count is sensitive to the ground slope. Compare alternative
counts and a held strip to avoid forcing the colours into a straight bay.
"""
import argparse
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from yuhui_fit import Observation,fit
from platform_fit import camera_matrix,project
from backcourt_fit import crop
from laneway_fit import XR
import twin as t

XB=crop(t.EYE,"back",5184,0,2048,.32)
CHECK=crop(t.EYE,"right",5184,3584,2560,.94)
HOLD=[(662,374),(854,398),(1090,426),(1376,463)]

rb=[(866,232),(885,234),(904,236),(925,238),(949,241),(976,244),(1001,247),(1032,250),(1060,253),(1093,257),(1130,261),(1169,266),(1212,271),(1258,278),(1309,284)]
bb=[(58,324),(154,319),(240,314),(320,310),(397,306),(466,303),(533,300),(595,297),(652,294),(717,291),(769,289),(818,286),(868,284),(913,282),(952,281),(991,279)]


def line(v,t):
    x,y,z,d,a,b,s,h=v
    u=d*np.asarray(t,dtype=float)
    # Circular arc in plan. Use the continuous form at b = 0.
    chord=np.sinc(.5*b*u/np.pi)*u
    q=a+.5*b*u
    return np.stack([x+chord*np.cos(q),y+chord*np.sin(q),z+u*s+h*u*u],axis=-1)


SEED=np.r_[-302.,-117.75,4.953,.585,.06,-.035,-.022,-.00035]
SIG=np.r_[.69,.54,.047,.059,.13,.0151,.014,.00079]


def lines(v,unknown=4):
    o=Observation()
    for k,cam,pr,start in [('right',XR,rb,0),('back',XB,bb,len(rb)+unknown)]:
        p=line(v,start+np.arange(len(pr)))
        o.points(k,camera_matrix(*cam),p,pr,1.94)
    o.add("prior",(v-SEED)/SIG,1.)
    return o


F0=np.r_[-298.16,-110.96,4.897,3.551,2.055,.012,-.011]
FS=np.r_[1.52,1.641,.341,.419,.241,.069,.045]


def fence_pts(v,ids):
    x,y,z,d,h,yaw,slope=v
    u=d*np.array(ids)
    return np.c_[x+u*np.cos(yaw),y+u*np.sin(yaw),z+u*slope]


def rail(v):
    a=Observation()
    for s,m,ii,b,top,mask in [
        ('right',XR,[-2,-1,0],[(928,201),(1044,210),(1192,226)],
         [(928,139),(1046,138),(1194,134)],[2]),
        ('back',XB,[3,4,5],[(262,230),(454,218),(588,212)],
         [(262,121),(453,126),(588,130)],[0,1])]:
        q=fence_pts(v,ii)
        a.points(s+".heads",camera_matrix(*m),q+[0,0,v[4]],top,2.66)
        e=project(camera_matrix(*m),q)-b
        a.add(s+".feet",e[mask],2.91)
        a.add(s+".hidden",np.delete(e,mask,0),3.,True)
    a.add("scale",(v-F0)/FS,1.)
    return a


def solve():
    names="x y z pitch yaw curvature grade quadratic".split()
    fits={}
    for missing in range(3,8):
        f=lambda v:lines(v,missing)
        fits[missing]=fit(f,names,SEED,SEED-4*SIG,SEED+4*SIG)
    chosen=min(fits,key=lambda k:fits[k][1]["cost"])
    if chosen!=len(HOLD):raise ValueError(("Inspect last column of tiles",chosen,len(HOLD)))
    v,r=fits[chosen]
    err=project(camera_matrix(*CHECK),line(v,len(rb)+np.arange(chosen)))-HOLD
    r["held94"]=dict(delta=err.round(3).tolist(),rms_px=round(float(np.mean(err*err)**.5),4))
    _,posts=fit(rail,"x y z pitch high angle slope".split(),F0,F0-4*FS,F0+4*FS)
    return dict(arc=r,gap=chosen,costs={str(k):m[1]["cost"] for k,m in fits.items()},posts=posts)


if __name__=="__main__":
    from frame import dump
    p=argparse.ArgumentParser()
    p.add_argument("out",type=Path)
    r=solve()
    dump(p.parse_args().out,r)
    print(r["gap"],r["costs"],r["arc"]["values"],r["arc"]["held94"],r["posts"]["values"])
