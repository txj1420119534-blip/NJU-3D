"""Reconstruct west court stair profiles in the octagon, pending a survey.

1-24 gives the lower two runs. 209-1 may show the corresponding bridge
from the other end. Keep its constraints separate and test alternatives.
All coordinates below are local, relative to the lower atrium floor.
"""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from platform_fit import project,camera_matrix,basis

# Lower stairs, eye from atrium_fit. Coordinates on the 5120 face,
# cropped from (1911,2127), converted to the same sensor as that fit.
EYE=(-.04949,.033435,1.379391,-95.191609,1.597218,-3.113637)
NEAR=np.array([(149,602),(149,566),(166,528),(185,493),(201,457),(218,425),
               (234,392),(250,361),(266,333),(279,302)])
FAR=np.array([(594,297),(600,276),(606,255),(611,235),(617,215),(622,197),
              (628,178),(632,159),(637,142),(641,125),(646,109),(650,92),(655,77)])


def lower(q):
    xw,xr,t,g,u,h,t2,g2,f0=q
    mat=camera_matrix(EYE,"back",(476.16,476.16,793.6))
    obs=lambda p:(p+[1911,2127])*.31-317.44
    a=project(mat,[(t+g*max(j-1,0),xw,j*h+u) for j in range(10)])
    b=project(mat,[(t2+j*g2,xr,9*h+u+(j+1)*f0) for j in range(13)])
    return a-obs(NEAR),b-obs(FAR)


def prior(q):
    xw,xr,t,g,u,h,t2,g2,f0=q
    a,b=lower(q)
    return np.r_[(a/1.07).ravel(),(b/1.84).ravel(),u/.105,(g-.292)/.03,(g2-.292)/.03,
                 (h-.16)/.011,(f0-h)/.012,(xw-3.4435)/.055,(xr-1.80377)/.065,
                 (t-11.95)/.26,(t2-t-g*8-1.95)/.51]


def fit_lower():
    fit=least_squares(prior,[3.44,1.804,11.95,.29,.07,.161,16.011,.289,.155])
    if not fit.success:raise RuntimeError(fit.message)
    return fit.x

# Upper photograph at native 848 x 606. Six top edges on the right,
# start of the landing rail, a transverse beam and the distant guard.
STAIR=[(604,451),(610,471),(618,496),(625,522),(631,549),(643,580)]
FRONT_RAIL=[(193,355),(406,356),(195,382),(405,382),(200,473),(400,474),(192,453),(419,453)]
BEAM=[(226,333),(231,141),(233,398),(514,388),(514,162),(514,327)]
CORNER=[(308,323),(462,323),(462,356)]


def upper(x,n):
    xw,xr,a,b,u,h,c,d,h2=x[:9]
    y,v,eye,yaw,p,r,f,l,g,step,xe,t,k,guard,railing=x[9:]
    z=u+9*h+13*h2+n*step
    mat=camera_matrix((y,-v,eye,-90.+yaw,p,r),"front",(424,303,f))
    nose=project(mat,[(l+j*g,xw-.092,z-j*step) for j in range(6)])
    face=project(mat,[(l,xe,z+guard),(l,xr,z+guard),(l,xe,z+guard-.212),(l,xr,z+guard-.212),
                      (l,xe,z-.169),(l,xr,z-.169),(l,xe,z),(l,xr+.102,z)])
    corners=project(mat,[(k,0,railing),(0,k,railing),(0,k,z)])
    beam=project(mat,[(t,xe,z+.969),(t,xe,7.123),(t,xe,z),(t,xw,z),
                      (t,xw,7.123),(t,xw,z+.969)])
    sensor,right,fwd,up=basis(EYE)
    m=np.stack([460.8*(right+up),460.8*(up+fwd),up])
    zenith=project(np.column_stack((m,-m@sensor)),[(k,0.,railing),(0.,k,railing)])
    return (nose-STAIR,face-FRONT_RAIL,corners-CORNER,beam-BEAM,
            zenith-[(395,27),(866,425)],z)


def residual(x,n):
    a,b,c,d,e,z=upper(x,n)
    y,v,eye,yaw,p,r,f,l,g,step,xe,t,k,guard,railing=x[9:]
    return np.r_[prior(x[:9]),(a/[2.11,1.52]).ravel(),(b/[4.136,3.239]).ravel(),
                 (c/[21.,6.5]).ravel(),(d/[16.,14.]).ravel(),(e/4.5).ravel(),
                 (z-4.04)/.29,(g-.286)/.023,(step-.152)/.01,(xe-.159)/.042,
                 (k-3.579)/.184,(f-737.)/247,(t-10.824)/.632,
                 (r-.056)/.546,(railing-z-.99)/.134,(guard-.802)/.092,
                 (y-23.19)/1.43,(v-1.774)/.331,(eye-z+n*step-1.597)/.16,
                 (l-15.772)/.808,(yaw-2.8)/1.4]


def fit_return(q,n):
    y0=[23.28,1.743,5.293,2.831,.85,.0,929.,15.71,.283,.148,.161,10.817,
        3.675,.812,5.116]
    fit=least_squares(residual,np.r_[q,y0],args=(n,))
    if not fit.success:raise RuntimeError(fit.message)
    return fit


def rms(a):
    return float(np.linalg.norm(a)/np.sqrt(len(a)))


SOUTH_EDGES=np.array([(367,303),(370,280),(375,260),(378,241),(381,222),(385,203)])
def exit_fit():
    target=(SOUTH_EDGES+[2048,2560])*.31-317.44
    mat=camera_matrix(EYE,"front",(476.16,476.16,793.6))
    def val(q):
        x,t,g,z,r=q
        return project(mat,[(-t-max(j-1,0)*g,x,z+j*r) for j in range(6)])-target
    def cost(q):
        x,t,g,z,r=q
        return np.r_[(val(q)/.883).ravel(),(x+2.685)/.31,(t-17.12)/.93,
                     (g-.3)/.016,(z+.041)/.015,(r-.14)/.013]
    fit=least_squares(cost,[-2.67,17.09,.302,-.051,.139])
    if not fit.success:raise RuntimeError(fit.message)
    delta=val(fit.x)
    return dict(picks=SOUTH_EDGES.tolist(),parameters=fit.x.tolist(),rms=rms(delta))


def report():
    names=("west_face divider first_t first_going start_height first_rise second_t "
           "second_going second_rise camera_u camera_v camera_z yaw_offset pitch roll "
           "focal_px top_t return_going return_rise east_face beam_t rim "
           "landing_guard rail_top").split()
    q=fit_lower()
    trials={}
    # Six distinct edges are visible. A longer flight may continue
    # off the bottom edge, so these are hypotheses rather than labels.
    for n in (6,7,8,9):
        result=fit_return(q,n)
        x=result.x
        a,b,c,d,e,z=upper(x,n)
        trials[str(n)]=dict(parameters=dict(zip(names,x,strict=True)),
                cost=result.cost,upper_floor=z,lower_rms=list(map(rms,lower(x[:9]))),
                upper_rms=list(map(rms,[a,b,c,d,e])))
    return dict(south=exit_fit(),independent_lower=q.tolist(),calibrated_camera=EYE,
                rms_groups=["near","far","six_visible_edges",
                            "landing","distant_corner","beam","zenith"],
                trials=trials)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    data=report()
    with args.out.open("x") as f:json.dump(data,f,indent=2)
    for n,t in data["trials"].items():print(n,t["cost"],t["upper_floor"])
