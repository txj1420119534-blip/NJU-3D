"""P29. Resection of the eastern art court and an oblique from the north.

2-15 has a common horizon displacement on all four walls of the cube.
Compare a vertical correction on the unit sphere with a rigid pinhole.
No photographic samples are needed to reproduce either solution.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from platform_fit import camera_matrix,project,basis

FACES=dict(l="left",r="right",b="back",f="front",d="floor")
# crop scale, full horizontal coordinate on corresponding 5376 px face
SRC=dict(b=(0,1024,4096/1884),l=(0,1536,3072/1751),r=(0,1024+280*2560/1178,2560/1178),
         f=(512,1024,3584/950),d=(0,0,5376/860))


def ray(p,code,points):
    dx,dy,k=SRC[code]
    # A small empirical elevation correction, expressed as tangent units.
    # The azimuth of each ray stays fixed and no Z or XY relief is inferred
    # by shifting individual image landmarks.
    offset,slope=p[6:8]
    st=(np.asarray(points)*k+(dx,dy))/2688.-1.
    _,r,f,u=basis(p[:6],FACES[code])
    v=f+st[...,0,None]*r-st[...,1,None]*u
    h=np.hypot(v[...,0],v[...,1])
    v[...,2]=v[...,2]*slope-offset*h
    return v


def intersect(p,code,points,axis=2,value=0):
    v=ray(p,code,points)
    e=np.array([p[0],-p[1],p[2]])
    return e+v*((value-e[axis])/v[...,axis,None])


def observations(p):
    rows=[]
    def add(key,obs,sig,hold=False):
        for d in np.asarray(obs).ravel():
            rows.append((key,d,sig,hold))
    # X/Y planes from the footprint plus assumed setback at columns.
    # These are hypotheses in a frame whose local Z zero is the paving.
    fg=intersect(p,"l",[(6,653),(706,654),(890,710),(305,635),(514,635),
                      (386,324),(377,637),(387,58)],1,-341.679)
    bg=intersect(p,"r",[(76,507),(531,498),(72,172),(523,211)],1,-371.031)
    h=intersect(p,"b",[(276,769),(679,768),(277,466),(682,516),(275,77),(684,192),
                      (71,252),(815,398),(991,449),(1158,480)],0,-254.612)
    g=intersect(p,"f",[(382,444),(654,433),(538,129),(382,204),(656,248)],0,-218.61)
    # Alignment of gates on the central axis.
    add("gate.axis",bg[:2,0].mean()+241,.11)
    add("moon.axis",fg[:2,0].mean()+241,.11)
    add("gate.width",np.ptp(bg[:2,0])-4.02,.36)
    add("gate.ground",bg[:2,2],.104)
    add("moon.deck",fg[:2,2]-.72,.084)
    add("moon.foot",fg[2,2]-.05,.14,True)
    bottom=intersect(p,"l",[(248,777),(773,757)],1,-342.71)
    add("moon.bottom",bottom[:,2],.096)
    add("hall.deck",h[:2,2]-.39,.073)
    add("salon.ground",g[0,2],.21)
    add("salon.west",g[0,1]+361.84,.92,True)
    add("salon.tip",g[2,1]+370.21,.795)
    add("salon.sw",g[1,1]+378.57,.85,True)
    add("hall.bay",np.mean(h[[0,1],1])+354.25,1.95,True)
    add("salon.eaves",g[3:,2]-7.34,.7)
    add("hall.beam",h[2:4,2]-3.04,.25)
    add("hall.eaves",h[4:6,2]-6.912,.45,True)
    add("moon.sheet",fg[7,2]-4.31,.402,True)
    add("gate.soffit",bg[2:,2]-3.27,.341,True)
    # Long line directions. Impose no particular horizontal elevation.
    for name,pair,axis in (("r",bg,1),("b",h,0),("l",fg,1)):
        for i in (range(0,6,2) if name=="b" else (0,2) if name=="r" else (0,)):
            add("level."+name,pair[i+1,2]-pair[i,2],.082)
    add("elevation.b",np.ptp(h[[6,7],2]),.077)
    dd=intersect(p,"d",[(0,415),(553,0),(860,452),(322,860)])
    add("d.parallel",dd[[0,2],0]-dd[[1,3],0],.033)
    add("d.midpoint",dd[:,0].mean()+241,.108)
    add("prior.height",p[2]-1.61,.125)
    add("prior.scale",p[7]-1.,.035)
    add("prior.rotation",np.array(p[4:6]),1.4)
    add("prior.X",p[0]+241,.163)
    add("prior.Y",p[1]-355.7,2.8)
    return rows


START=[-241,355.7,1.61,126.,0.,0.,.06,1.]


def fit(locked=False):
    def objective(p):
        return [d/s for _,d,s,hold in observations(p) if not hold]
    bounds=([-242.,350.,1.32,113.,-4.,-4.,-.01,.91],
            [-240.,361.,1.92,136.,4.,4.,.142,1.14])
    if locked:
        return least_squares(lambda p:objective([*p,0.,1.]),START[:6],
                bounds=[v[:6] for v in bounds],loss="soft_l1").x.tolist()+[0.,1.]
    return least_squares(objective,START,bounds=bounds,loss="soft_l1").x.tolist()

# VR 2-04_b. Uncorrected 1024 px view. North wing, western gables, power, salon.
AIR29=np.array([
 [-284.88,-337.58,7.8,306,624],[-284.88,-332.2,5.46,281,662],
 [-284.88,-342.95,5.22,326,645],
 [-319.53,-351.75,5.46,548,635],[-311.67,-351.82,8.0,506,614],
 [-319.66,-379.8,5.46,557,607],[-311.67,-379.8,8.0,530,588],
 [-367.51,-326.1,2.32,945,703],[-367.6,-346.52,2.32,887,682],
 [-330.15,-326.1,2.32,595,687],[-330.39,-346.72,2.32,590,659],
 [-218.64,-370.2,7.93,127,578],
 [-218.74,-361.8,5.4,103,600],[-218.48,-378.6,5.4,151,591],
 [-254.38,-372.66,8.,262,584]])


def afit(a,control):
 return (project(camera_matrix(a,'back',(512,512,512)),control[:,:3])-control[:,3:]).ravel()

def aerial():
    # Hold out the two east power corners. Much of the parapet is hidden.
    active=AIR29[[0,1,2,3,4,5,6,7,8,11,12,13,14]]
    def obj(a):
        return np.r_[afit(a,active),a[4]*4.,a[5]*4.]
    return least_squares(obj,[-320.,255.,22.,-7.,0.,0.],loss="soft_l1",f_scale=6.).x

def report(p):
    center=intersect(p,"b",[(276,769),(679,768)],0,-254.612)
    screen=intersect(p,"l",[(6,653),(706,654)],1,-341.679)
    pavement=intersect(p,"d",[(0,415),(553,0),(860,452),(322,860)])
    rows=observations(p)
    return dict(camera=p,clear_span_centres_m=float(np.ptp(center[:,1])),
                gallery_axis_m=float(center[:,1].mean()),porch_centres_m=float(np.ptp(screen[:,0])),
                path_m=float(pavement[:2,0].mean()-pavement[2:,0].mean()),
                fit_rms_m=float(np.mean([d**2 for k,d,_,hold in rows if not hold
                                     and not k.startswith("prior.")])**.5),
                errors=[dict(key=k,residual=float(d),assumed_sigma=s,held_out=t) for k,d,s,t in rows])


def run(out):
    a=report(fit())
    b=report(fit(True))
    cam=aerial()
    d=afit(cam,AIR29).reshape(-1,2)
    keep=np.ones(len(d),bool)
    keep[[9,10]]=False
    air=dict(camera=cam.tolist(),residual_px=d.tolist(),
             rms_px=float(np.mean(np.sum(d[keep]**2,axis=1))**.5),
             hold_east_parapet_px=np.linalg.norm(d[~keep],axis=1).tolist())
    dump(out,dict(local=a,pinhole=b,air=air,station="2-15 vs. 2-04_b",
                  provenance="Hand readings on university VR tiles. Dimensions conditional on footprint planes."))
    print("2-15", {k:v for k,v in a.items() if k!="errors"})
    print("pinhole rms",b["fit_rms_m"],"aerial rms px",air["rms_px"],air["hold_east_parapet_px"])


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("out",type=Path)
    run(ap.parse_args().out)
