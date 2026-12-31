"""Measured image-space evidence around 3901 and the forecourt.

Re-fit from numeric readings only. Pixels are conditional on the camera
registrations, including the nominal width assigned to the Science Hall.
There is deliberately no access to panorama tiles here.
"""
from pathlib import Path
import argparse
import json
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
import aster as a
import crown
from forecourt import VANTAGE,APRON
from hall_fit import project
from crown_fit import image
from platform_fit import camera_matrix,project as pixel


# VR 1-18, 2560 square faces normalised to 640. Each successful line
# has x(y)=x395+slope*(y-395). Include rejected observations to make
# the sample cutoff auditable. Last columns: count, Q75 |dx| in px.
PAVING={
 "f":[(209.44196,-1.13249,88,.86),(250.75136,-.65776,255,.51),
      (290.92540,-.19145,330,.27),(331.54917,.23285,334,.22),
      (371.47774,.66107,305,.23),(412.67824,1.12549,136,.30)],
 "b":[(218.9,-1.2166,73,1.82),(256.75128,-.68336,221,1.14),
      (296.01210,-.24216,294,1.25),(333.73344,.20404,330,.93),
      (371.81376,.65951,266,.58),(411.85326,1.07787,133,.82)],
 "l":[(201.05415,-1.15883,94,.33),(228.66346,-.89021,160,.39),
      (257.70222,-.56840,244,.42),(285.84125,-.25256,332,.30),
      (314.01381,.03069,332,.34),(341.28086,.34270,303,.48),
      (369.76384,.63001,285,1.26),(395.60163,.96279,121,1.09)],
 "r":[(222.06067,-.92722,123,.94),(249.67505,-.62247,223,1.22),
      (278.78636,-.33766,326,.24),(307.15415,-.03128,330,.18),
      (332.65755,.23012,333,.20),(360.46403,.54638,330,.23),
      (388.76915,.86087,210,.22),(417.23645,1.18113,125,.17)]}
CORNERS={
 "f":[(57.125,126),(58.125,146),(59.125,164),(59.625,179),
      (60.375,194),(60.375,215),(61.625,236),(62.375,249)],
 "b":[(601.625,158),(601.625,167),(601.625,179),(601.625,194),
      (601.375,203),(601.375,215),(601.375,225)]}  # tree beyond this
# Disjoint checks on the tip. Stations fitted to hall features in P69.
SIGHTS=[
 ("1-07_l",crown.GARDEN,"left",8448,2757,5795,.62,443.,342.),
 ("3-12_r",crown.WINTER,"right",8704,5655,5132,.85,383.5,200.),
 ("3-13_r",crown.HOLD,"right",8704,5163,4730,.86,531.6,318.5)]


def rms(values):
    return round(float(np.nanmean(np.square(values))**.5),5)


def intersect(lines):
    def errors(q):
        return lines[:,0]+(q[1]-395.)*lines[:,1]-q[0]
    res=least_squares(errors,[315.,302.],loss="soft_l1",f_scale=1.2)
    if not res.success:raise ValueError(res.message)
    return res.x,errors(res.x)


def pitch(y):
    return np.degrees(np.arctan2(320.-y,320.))


def paving():
    data={}
    for face,rows in PAVING.items():
        lines=np.array([(x,m) for x,m,n,r in rows if n>54 and r<1.40])
        q,err=intersect(lines)
        loo=np.array([intersect(np.delete(lines,i,axis=0))[0] for i in range(len(lines))])
        # Effective spacing near the camera only. Uneven joints, roll,
        # possible crossfall and the unknown camera height limit precision.
        spacing=(VANTAGE[2]-APRON-.012)*np.diff(lines[:,0])/(395.-q[1])
        data[face]=dict(n=len(lines),point=q.round(5).tolist(),rms_px=rms(err),
                        leave_one_out=loo.round(4).tolist(),
                        min_pitch_deg=round(float(pitch(loo[:,1].max())),5),
                        max_pitch_deg=round(float(pitch(loo[:,1].min())),5),
                        approx_spacing_m=round(float(np.median(spacing)),5))
    return data


def rear_camera(data):
    return (*VANTAGE[:4],float(pitch(data["b"]["point"][1])),VANTAGE[5])


def vertical(cam,face):
    x,y=np.asarray(CORNERS[face]).T
    slope=np.polyfit(y,x,1)[0]
    vp=project(cam,[[cam[0],-cam[1],10.]],reverse=face=="b")[0]
    predicted=(x.mean()-vp[0])/(y.mean()-vp[1])
    return dict(dx_dy=round(float(slope),6),pinhole=round(float(predicted),6))


THETA=np.arange(0.,2.*np.pi,.005)
CIRCLE=np.column_stack([np.sin(THETA),np.cos(THETA),np.zeros(len(THETA))])


def ring(r,h):
    return [a.X,a.Y,a.Z+h]+CIRCLE*r


def back_check(cam):
    # Same 6 scalar components as in star_fit: tip, shoulder and
    # rightmost/bottommost visible base. Caution: not a single point.
    q=project(cam,[[a.X,a.Y,a.Z+z] for z in (a.TIP,a.COLLAR)],reverse=True)
    rim=project(cam,ring(a.RADIUS,0.),reverse=True)
    obs=np.array([[301.,81.],[306.,310.],[480.,545.]])/4.+(256.,188.5)
    residual=np.vstack([q,rim.max(axis=0)])-obs
    return dict(rms_px=rms(residual),residual_px=residual.round(3).tolist(),
                vertical=vertical(cam,"b"))


def other_stations():
    data={}
    for key,cam,face,n,u,v,k,x,y in SIGHTS:
        m=camera_matrix(cam,face,image(n,u,v,k))
        delta=pixel(m,[a.X,a.Y,a.Z+a.TIP])-(x,y)
        data[key]=dict(residual_px=delta.round(2).tolist(),
                       residual_640_px=(delta*640/(n*k)).round(3).tolist())
    return data


# Four rows on 421451 (8064 x 4536) and 1-08_f (8448 side, crop
# starting at x=4134 y=5124 and scaled by .91). Leftmost x, rightmost x,
# bottom of tread in image y, bottom of the same riser in image y.
# The inner edge under the arches is only observable on the front.
NA=np.nan
PHOTO=(a.DRONE,6.30,(0.,0.))
DRONE_READ=np.array([[3184,5413,4372,NA],[3401,5188,4192,4234],
                     [NA,NA,3968,4008],[3943,4640,3814,3860]])
SIGMA=np.array([[16,16,7,8],[10,8,6,6],[10,10,6,6],[16,14,9,9]])
VIEW=(a.AVENUE,13.2*.91,np.array([4134.,5124.])*.91)
HIGH_READ=np.array([[87,1042,302,NA],[174,951,253,273],
                    [NA,NA,192,211],[407,711,145,165]])
OLD=((7.54,.064),(6.107,.216),(3.854,.366),(3.691,.501),
     (2.342,.651),(2.221,.795))
PROPOSED=((7.54,.053),(6.077,.367),(3.811,.681),(2.356,.995))


def elevations(t):
    sill,rise,r1,r2,r3=t
    return [(r,sill+rise*j) for j,r in enumerate((a.RADIUS,r1,r2,r3))]


def outline(drums,camera):
    cam,k,origin=camera
    last=0.
    points=[]
    for r,z in drums:
        x,y=(project(cam,ring(r,z))*k-origin).T
        edge=(project(cam,ring(r,last))*k-origin)[:,1]
        points.append((x.min(),x.max(),y.max(),edge.max()))
        last=z
    return np.array(points)


def fit_drums():
    # Equally high risers, conditioned on the outer radius and one
    # prior on the small step up from the surrounding rectangular paving.
    sel=np.isfinite(DRONE_READ)
    def solve(mask):
        def residual(t):
            raw=(outline(elevations(t),PHOTO)-DRONE_READ)/SIGMA
            return np.r_[raw[mask],(t[0]-.06)/.026]
        sol=least_squares(residual,[.06,.26,6.,3.86,2.21],
                          bounds=([.01,.12,5.6,3.1,1.5],[.15,.45,6.5,4.6,2.9]))
        if not sol.success:raise ValueError(sol.message)
        return sol.x
    params=solve(sel)
    leave=[]
    for i,j in np.argwhere(sel):
        take=sel.copy()
        take[i,j]=False
        leave.append(solve(take))
    return dict(fit=np.round(elevations(params),5).tolist(),
                readings=int(sel.sum()),rise_m=round(float(params[1]),5),
                leave_one_out_rise_m=np.round(np.array(leave)[:,1],5).tolist())


def check_drums(drums):
    data={"main_rises":len(drums)-1}
    for station,camera,read in (("421451",PHOTO,DRONE_READ),("1-08_f",VIEW,HIGH_READ)):
        p=outline(drums,camera)
        # For a split riser use the top of the last tread and the foot of
        # the first. Do not charge old geometry twice for intermediate edges.
        if len(p)==6:
            p[3,3],p[5,3]=p[2,3],p[4,3]
            p=p[[0,1,3,5]]
        err=p-read
        data[station]=dict(rms_px=rms(err),horizontal_px=rms(err[:,:2]),
                           vertical_px=rms(err[:,2:]),components=int(np.isfinite(err).sum()))
    return data


def report():
    data=paving()
    rear=rear_camera(data)
    return dict(paving=data,front_vertical=vertical(VANTAGE,"f"),
                rear_local_pose=rear,back_p19=back_check(VANTAGE),back_paving=back_check(rear),
                aerial_tips=other_stations(),risers=fit_drums(),
                P19=check_drums(OLD),P72=check_drums(PROPOSED))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    result=report()
    with args.out.open("x") as f:
        json.dump(result,f,indent=2,allow_nan=False)
    print("1-18_b",result["back_p19"]["rms_px"],result["back_paving"]["rms_px"])
    print("421451 rise",result["risers"]["rise_m"],"1-08_f",result["P72"]["1-08_f"])
