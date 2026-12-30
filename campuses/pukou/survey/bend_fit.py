"""Connect two separately fixed blocks. Report co-registration errors explicitly.

Inputs are cropped pixel coordinates only. See notes/bend.md for the windows
and their different roles. The free 2-02 observation is diagnostic.
"""
from pathlib import Path
import json
import sys
import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from platform_fit import camera_matrix,project,backproject
import lion_site as t
import octagon as o
import twin
import gallery_site as g
import bend_site as b

D=(2618.88,2618.88,2618.88)
EDGE=[(708,445),(843,519),(931,565),(1004,599),(1081,628),(1141,646),(1210,659),(1268,670)]
DESK=(3168.,2784.,3168.)
LEFT=tuple(k*.84 for k in (381.,394.,2560.))
FRONT=[(171,127),(437,124),(444,275),(171,278),(227,344),(390,340)]
ROOF=[(25,589),(106,158)]


def section(p):
    x,y,z,yaw,span,height,clearance,shift=p
    def location(u,v,h):
        return [x+u*np.sin(yaw)+v*np.cos(yaw),y+u*np.cos(yaw)-v*np.sin(yaw),z+h]
    a=span/2
    b=span*.3
    h=height+clearance
    return [location(u,0.,k) for u,k in ((-a,h),(a,h),(a,clearance),(-a,clearance))]+[
            location(u,-shift,0.) for u in (-b,b)]


def cabinet(p):
    xyz=section(p)
    eye=project(camera_matrix(t.CAM,"left",LEFT),xyz)-FRONT
    air=project(camera_matrix(o.AIR,"floor",DESK),xyz[:2])-ROOF
    return eye,air


def objective(p):
    eye,air=cabinet(p)
    # The two horizontal coordinates constrain range. The uncertain roof
    # ends are a weak prior only, their large residual is reported.
    return np.r_[eye.ravel()/3.4,(air/[7.,94.]).ravel(),(p[-1]-.294)/.193]


# Independent reverse sightline, from the steps. Lens scale includes two
# resizes. No correction from this fit is applied to either main station.
RETURN=np.array([770.,110.,1944.])*1.68
FAR=[(249,226),(329,232),(411,242),(500,248),(594,257)]
EAVES=[(114,118),(283,125),(398,133),(516,144)]


def reverse(cam):
    pts=[g.world(i*g.PITCH,-.184,0.) for i in [1.5,2.5,3.5,4.5,5.5]]
    top=[g.world(i*g.PITCH,-g.LIP,g.HEIGHT) for i in [-.1,.5,1.5,2.5,3.5,4.5]]
    lens=camera_matrix(cam,'left',RETURN)
    return project(lens,pts)-FAR,project(lens,top)


def free(cam):
    p,eave=reverse(cam)
    d=eave[:,1]-np.interp(eave[:,0],*np.array(EAVES).T)
    prior=(cam-twin.EYE)/(6.73,6.429,2.471,12.,.446,.316)
    return np.r_[p.ravel()/3.67,d/3.98,(eave[0,0]-114.)/9.,prior]


def flight():
    # Turf and bushes overlap all four ends. Keep the full residuals,
    # without using the apparent width as a constraint on the screen.
    prism=[(*b.stair(x,side*b.STAIR_WIDTH*.5),h) for x,h in
           [(0.,b.CZ),(b.HOLD,b.CZ+b.N*b.DZ)] for side in (1,-1)]
    frame=camera_matrix(t.CAM,"left",(1216.8,319.8,3993.6))
    picks=[(503,375),(817,371),(519,304),(722,302)]
    return project(frame,prism)-picks


def solve():
    screen=least_squares(objective,[-229.,-154.,-1.16,.01,7.654,4.211,1.958,.312]).x
    eye,air=cabinet(screen)
    remote=least_squares(free,twin.EYE).x
    def rms(e):return float(np.sqrt((e**2).sum()/len(e)))
    return dict(cabinet=screen.tolist(),eye_rms_px=rms(eye),
                roof_residual_px=air.tolist(),
                stair_residuals_px=flight().tolist(),
                north_line=backproject(o.AIR,"floor",D,EDGE,2,-2.).tolist(),
                west_fixed_rms_px=rms(reverse(twin.EYE)[0]),
                west_trial_rms_px=rms(reverse(remote)[0]),
                west_trial_delta=(remote-twin.EYE).tolist())


if __name__=="__main__":print(json.dumps(solve(),indent=2))
