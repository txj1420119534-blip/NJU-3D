"""Tie the field, south courts and training square to a third oblique view.

Measurements on the two 1024 px faces of 3-05. South is positive for
the second camera parameter in this module. Use the same pose for both.
"""
import argparse
import json
import sys
from pathlib import Path
from math import sin,cos,radians
import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from vault import (X,Y,Z,BACK,SPAN,CROWN,REACH,SPRING,EAVE,OUTSIDE,INSIDE,DEPTH,
                   HEIGHT,AIR,nominal,LEGACY as SCALE)

BASE=(-298,-134,120,-11.8,0,0,-291,214,.15,68,105,46.27,42.195,-246,85,.1,17.37,1.)
LOW=(-318,-155,95,-16.3,-4,-5,-313,193,-4,59,90,41.5,36,-272,65,-5,14.9,.76)
HIGH=(-258,-106,149,-3,5,5,-265,237,4,77,116,52,48,-204,104,5,20.4,1.15)
NAMES="x south z yaw pitch roll track_x track_y angle w l r straight south_x south_y south_angle spacing g".split()
CENTER=[(555,716),(636,729),(711,742),(787,754),(862,766)]
TRAIN=[(-421.23,151.28),(-382.25,151.47),(-382.03,119.10),(-421.66,118.70)]


def axes(cam,down):
    x,s,z,az,elev,bank=cam
    h,p,r=map(radians,(az,elev,bank))
    f=np.array([cos(p)*sin(h),cos(p)*cos(h),sin(p)])
    u=np.array([cos(h),-sin(h),0.])
    v=np.cross(u,f)
    a,b=u*cos(r)+v*sin(r),v*cos(r)-u*sin(r)
    return np.array([x,-s,z]),a,(-b if down else f),(f if down else b)


def project(camera,q,down=True):
    eye,r,f,u=axes(camera,down)
    t=np.asarray(q)-eye
    return 512.+512.*np.stack([t@r,-t@u],axis=-1)/(t@f)[...,None]


def invert(camera,pix,h=-.62,down=True):
    eye,r,f,u=axes(camera,down)
    a=(np.array(pix)-512.)/512.
    ray=f+a[...,0,None]*r-a[...,1,None]*u
    return eye+ray*((h-eye[2])/ray[...,2,None])


def rotated(x,y,alpha,q,h=-.622):
    a=radians(alpha)
    return [(x+cos(a)*u-sin(a)*v,y+sin(a)*u+cos(a)*v,h) for u,v in q]


def scale_gym(xyz,g):
    anchor=np.array([X,Y+BACK/2,Z])
    return anchor+(np.asarray(xyz)-anchor)*g


def right_screen(q,g):
    eye,r,f,u=axes(nominal(AIR),False)
    v=np.asarray(q)-scale_gym(eye,g)
    return 512.+512.*np.stack([-v@f,-v@u],axis=-1)/(v@r)[...,None]


def residuals(values):
    camera=values[:6]
    x,y,alpha,w,l,r,span,s,t,beta,dx,g=values[6:]
    results=[]
    def add(label,q,readings,sigma,keep=True,down=True):
        if label in ("square","canopy","wing","spaces"):q=scale_gym(q,g)
        diff=project(camera,q,down)-np.asarray(readings,float)
        for i,d in enumerate(diff.ravel()):
            if np.isfinite(d):results.append((label+"."+str(i),d,sigma,keep))
    add("square",[(u,v,Z) for u,v in TRAIN],[(6,271),(155,300),(129,421),(None,None)],6.6)
    # Roof peaks are apparent contours, with parallax along X.
    add("canopy",[(X-SPAN,Y-EAVE,Z+SPRING),
                  (X+SPAN,Y+BACK+EAVE,Z+SPRING)],
        [(26,1015),(364,834)],5.5,down=False)
    add("wing",[(X+i,Y-DEPTH,Z+HEIGHT)for i in (-OUTSIDE,-INSIDE,INSIDE,OUTSIDE)],
        [(28,16),(100,30),(178,47),(254,61)],3.4)
    # The northwest vertical edge of the library runs downwards on
    # screen *towards its roof* in a nadir view. Both ends have one XY.
    add("siyuan",[(-244.3,56.54,-2.83),(-244.3,56.54,17.66)],
        [(638,835),(677,927)],9.9,False)
    # Farthest visible stripes need not terminate the row. Measure pitch
    # optically and keep the first and last visible stripe as checks.
    add("spaces",[(u,v,Z) for u,v in [(-404.71,202.32),(-374.57,202.32),(-377.31,207.19)]],
        [(110,89),(226,113),(213,91)],5.4,False)
    def station(label,p,uv,sig=2.1,keep=True,down=True):
        add(label,rotated(x,y,alpha,p),uv,sig,keep,down=down)
    station("goals",[(-w/2,0),(w/2,0),(-w/2,-l/2),(w/2,-l/2),(0,0),(0,-l/2)],
            [(468,154),(750,213),(426,362),(707,420),(610,183),(566,394)])
    station("penalty",[(-20.16,16.5-l/2),(20.16,16.5-l/2),(-20.16,l/2-16.5),(20.16,l/2-16.5)],
            [(497,306),(665,340),(555,26),(722,61)],3.6)
    station("box",[(-9.16,5.5-l/2),(9.16,5.5-l/2)],[(532,360),(608,375)],2.67,False)
    station("north_goal",[(-w/2,l/2),(0,l/2),(w/2,l/2)],[(511,977),(646,1003),(None,None)],4.2,True,False)
    station("oval",[(0,span+r)],[(None,882)],3.9,True,False)
    station("southern_arc",[(-r,-span),(r,-span)],[(387,313),(765,390)],5.7,False)
    # The circle projects to an ellipse. Intersect the apparent contour
    # at the measured image abscissae, away from the tangent endpoints.
    a=np.linspace(-np.pi+.1,-.1,361)
    q=rotated(x,y,alpha,list(zip(r*np.cos(a),r*np.sin(a)-span)))
    u,v=project(camera,q).T
    xx=np.arange(421,678,16)
    edge=[479.76,496.73,510.30,521.94,530.67,537.94,543.76,547.64,550.55,
          552.,552.,551.03,548.61,544.73,539.88,533.09,524.36]
    for j,(p,q) in enumerate(zip(xx,edge)):
        results.append((f"outer.{j}",np.interp(p,u,v)-q,2.36,j%4!=2))
    # 3_r is the adjacent cube face to the calibrated 3_f (no refit).
    # 4224 face, original crop begins at (0, 2713). The western end
    # of the south goal line is hidden behind a tree. Where the two
    # visible edges would meet is only a low-weight review estimate.
    pitch=rotated(x,y,alpha,[(w/2,l/2),(w/2,0),(w/2,-l/2),(-w/2,0),
        (20.16,16.5-l/2),(-20.16,16.5-l/2),(9.16,5.5-l/2),(-9.16,5.5-l/2),
        (20.16,l/2-16.5),(9.16,l/2-5.5),(-20.16,-l/2),(0,0),(-w/2,-l/2)])
    other=right_screen(pitch,g)
    observed=(np.array([(506,150),(1198,160),(1908,172),(338,806),
        (1618,247),(1364,614),(1756,326),(1675,490),(578,229),(255,298),
        (1733,623),(889,381),(1648,844)])+[0.,2713.])/4.125
    for j,d in enumerate((other-observed).ravel()):
        results.append((f"3_right.{j}",d,4.2,j//2 not in (6,8,11,12)))
    add("courts",rotated(s,t,beta,[(j*dx,0)for j in range(-2,3)]),CENTER,2.8)
    for name,d,a0,sigma in (("utm_x",x,-291.75,4.),("utm_y",y,213.4,4.4),
                            ("w",w,68.,1.42),("l",l,105.,2.31),("r",r,46.26,1.01),
                            ("span",span,42.195,1.4),("spacing",dx,17.37,1.44),
                            ("az",alpha,0.,1.6),("court_az",beta,0.,1.6),("gym_scale",g,1.,.055)):
        results.append(("prior."+name,d-a0,sigma,True))
    return results


def solve():
    def fun(v):return [e/s for _,e,s,k in residuals(v)if k]
    fit=least_squares(fun,BASE,bounds=(LOW,HIGH),loss="soft_l1",x_scale="jac",max_nfev=200)
    if not fit.success:raise ValueError(fit.message)
    return fit.x


def report(values):
    records={}
    prior={}
    for k,v,s,keep in residuals(values):
        if k.startswith("prior."):prior[k.split(".")[1]]=round(float(v),6)
        else:records.setdefault("fit" if keep else "review",{})[k]=round(float(v),5)
    stats={}
    for k,row in records.items():
        v=np.array(list(row.values()))
        stats[k]=dict(n=len(v),rms_px=round(float(np.sqrt((v*v).mean())),4),
                      worst=max(row,key=lambda p:abs(row[p])),peak_px=max(abs(v)))
    return dict(parameters=dict(zip(NAMES,np.round(values,6))),stats=stats,
                deltas_px=records,delta_priors=prior)


def assembled():
    """Evaluate installed controls including the fieldhouse adjustment."""
    import fields as field
    return report((*field.MUSIC,field.X,field.Y,field.AZ,field.WIDTH,field.LENGTH,
                   field.OUTER,field.SPAN,field.CX,field.CY,field.CA,field.PITCH,SCALE))


def metric(values,g):
    import fields as field
    q=np.array(values)
    q[9:13]=[field.WIDTH,field.LENGTH,field.OUTER,field.SPAN]
    q[-1]=g
    free=[*range(9),13,14,15,16]
    def fun(p):
        base=q.copy()
        base[free]=p
        return [e/s for _,e,s,k in residuals(base) if k]
    fit=least_squares(fun,q[free],bounds=(np.array(LOW)[free],np.array(HIGH)[free]),
                      loss="soft_l1",x_scale="jac",max_nfev=200)
    if not fit.success:raise ValueError(fit.message)
    q[free]=fit.x
    return report(q)


if __name__=="__main__":
    cmd=argparse.ArgumentParser()
    cmd.add_argument("out",type=Path)
    a=cmd.parse_args()
    values=solve()
    doc=report(values)
    doc["nominal_joint"]=metric(values,1.)
    doc["metric"]=metric(values,round(float(values[-1]),3))
    doc["as_drawn"]=assembled()
    with a.out.open("x") as fp:json.dump(doc,fp,indent=2)
    print(doc["parameters"],doc["stats"])
    print("Nominal installed controls",doc["as_drawn"]["stats"])
