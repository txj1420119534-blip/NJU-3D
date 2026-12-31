"""Triangulate ring elevations, withhold other stations, estimate base by ratio."""
import argparse
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from platform_fit import camera_matrix,project
import wood_pole as a
import yun

PRIMARY=("poleNorth","poleSouth")


def view(name):
    i,side,x,y,_,_,scale,marks,widths=a.SHEETS[name]
    centre=yun.VIEWS[i][2]*.5
    frame=np.array([centre-x,centre-y,centre])*scale
    return np.array(a.station(i)),side,frame,np.asarray(marks,dtype=float)


def image(name,points,move=(0.,0.,0.)):
    pose,side,frame,marks=view(name)
    pose[:3]+=move
    return project(camera_matrix(pose,side,frame),points)


def residual(name,points,move=(0.,0.,0.)):
    return image(name,points,move)-view(name)[-1]


def centres(q):
    return np.column_stack([np.tile(q[:2],(len(q)-2,1)),q[2:]])


def joint(keys):
    def loss(q):
        return np.concatenate([residual(k,centres(q)).ravel() for k in keys])
    fit=least_squares(loss,[-520.,156.,56.,50.,45.,37.],bounds=(
        [-543.,133.,42.,33.,26.,20.],[-495.,184.,66.,61.,59.,55.]))
    if not fit.success:raise ValueError(fit.message)
    return fit.x


def widths(key,points):
    """Estimate ring diameters from apparent lateral extents."""
    angle=np.arange(360.)*np.pi/180.
    unit=np.c_[np.cos(angle),np.sin(angle),np.zeros(360)]
    return [round(2.*w/float(np.ptp(image(key,pt+unit)[:,0])),3)
            for pt,w in zip(points[1:3],a.SHEETS[key][-1])]


def levels(points):
    """Relative heights in 3-11. Rectify the vertical vanishing point
    before taking proportions. The camera centre need not coincide with
    the one fitted to the vicinity of the court.
    """
    pose,side,_,_=view("poleDetail")
    cy=yun.VIEWS[6][2]*.5
    m=camera_matrix(pose,side,[cy,cy,cy])
    def vertical(key,delta):
        _,_,_,y,_,_,s,uv,_=a.SHEETS[key]
        ordinate=y+(np.asarray(uv)[:,1]+delta)/s-cy
        return ordinate/(1.-ordinate*m[2,2]/(m[1,2]-cy*m[2,2]))
    u=vertical("poleDetail",0.)
    v=vertical("poleFoot",np.array([0.,-12.,15.]))
    line=np.polyfit(u,points[:,2],1)
    return np.polyval(line,v),np.polyval(line,u)-points[:,2]


def stats(delta):
    return dict(component_rms_px=round(float(np.sqrt(np.mean(delta**2))),4),
                max_px=round(float(np.linalg.norm(delta,axis=1).max()),4),
                mean_px=np.mean(delta,axis=0).round(3).tolist())


def measure():
    fit=joint(PRIMARY)
    coords=centres(fit)
    foot,dz=levels(coords)
    a3=joint((*PRIMARY,"poleSummer"))
    # Move just one camera for a diagnostic close-up. Do not use the
    # lower point when estimating the camera position.
    q=least_squares(lambda d:residual("poleDetail",coords,d).ravel(),[0.]*3)
    if not q.success:raise ValueError(q.message)
    known=np.array([a.X,a.Y,a.TIP,a.UPPER,a.LOWER,a.BAND])
    if (np.max(abs(fit-known))>.001 or abs(foot[0]-a.FOOT)>.005 or
            np.max(abs(q.x-a.SHIFT))>.001):
        raise ValueError((fit,foot,q.x))
    checks={}
    for name in a.SHEETS:
        if name=="poleFoot":continue
        checks[name]=dict(**stats(residual(name,coords)),diameters_m=widths(name,coords),
                          fitted=name in PRIMARY)
    base=[(*fit[:2],foot[0])]
    return dict(fit=fit.round(6).tolist(),views=checks,
                third_station_change_m=(a3-fit).round(4).tolist(),
                relative_base_m=foot.round(4).tolist(),residual_z_m=dz.round(5).tolist(),
                near_shift=q.x.round(6).tolist(),near=stats(q.fun.reshape(-1,2)),
                original_foot=stats(residual("poleFoot",base)),
                diagnostic_foot=stats(residual("poleFoot",base,q.x)))


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("output",type=Path)
    result=measure()
    dump(cli.parse_args().output,result)
    print(result)
