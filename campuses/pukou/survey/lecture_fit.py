"""1-22. Common optical fit to room 109 with a diagonal return on either side.

The camera is at local y=0 here. Subtract gap to convert y to lecture_site.
All absolute sizes are assumptions informed by the door and desk scale.
The classroom association is based on the building guide, not this fit.
"""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares as fit
sys.path.insert(0,str(Path(__file__).resolve().parent))
from platform_fit import camera_matrix,project
import lecture_site as hall

NAMES="""shift height heading pitch roll side door_location door_width door_height
side_bench first_bench first_rail pitch_m rise short_start short_end_y short_base
short_depth short_rise rear_corner screen_width screen_y screen_z screen_h gallery
gallery_base back ceiling fascia stage deck desk desk_level pedestal bench_depth
bench_height gap window_sum outer_window desk_offset""".split()
CAMS=[(554.976,406.476,554.976),(525.712,401.083,548.683),(422.4,422.4,422.4),(313.68,401.08,548.68)]
CTRL=[
    [(431,355),(496,321),(574,286),(644,247),(715,211),(789,172)],
    [(548,357),(484,327),(424,298),(365,261),(298,232),(244,206),(187,178)]]


def proj(x,report=None):
    (a,h,yaw,p,r,xw,yw,wd,dh,xc,yc,z1,going,rise,px,py,pz,ps,pt,
     dx,sy,st,bo,sh,front,rail,back,lam,ledge,sill,slope,desk,desk_h,spacing,frontseat,back_h,gap,reach,xclip,arm)=x
    cam=(a,0.,h,yaw,p,r)
    M=[camera_matrix(cam,k,d) for k,d in zip(('front','right','back','left'),CAMS)]
    out=[]
    def chk(tag,i,xyz,obs,sig=5.2):
        est=project(M[i],xyz)
        if report is not None:
            report[tag+"_"+str(i)]=np.linalg.norm(est-obs,axis=1).tolist()
        out.extend(((np.array(est)-obs)/sig).ravel())
    for k,side in enumerate([-1,1]):
        i=3 if k==0 else 1
        obs=[(201,466),(281,459),(200,314),(281,319)] if k==0 else [(827,477),(724,471),(821,301),(721,315)]
        chk("door",i,[(xw*side,yw+v*wd*.5,z) for z in (0.,dh) for v in (-1,1)],obs)
        chk('risers',i,[(xc*side,yc+j*going,z1+j*rise) for j in range(len(CTRL[k]))],CTRL[k],4.)
        chk('short',i,[((px+1.353*v)*side,py+v*ps,pz+z) for z in (0.,pt) for v in (0,1)],[(395,192),(514,225),(396,125),(514,168)] if k==0 else [(583,185),(472,233),(579,119),(471,180)],7.)
    chk('rear',0,[(side*dx,front,rail+t) for t in (0.,1.25) for side in (-1,1)],
    [(454,277),(787,263),(454,225),(787,211)],4.)
    chk('fascia',0,[(side*(dx+.517),back,ledge) for side in (-1,1)],[(446,320),(806,310)],6.)
    chk('ledge',0,[(side*(dx+.517),back,lam) for side in (-1,1)],[(470,183),(782,171)],5.)
    chk('screen',2,[(side*sy*.5,st,bo+z) for z in (0,sh) for side in (1,-1)],
    [(336,416),(655,405),(331,191),(661,164)],4.)
    def line(name,a,b,y,pixels):
        aa,bb=project(M[2],[(-4,a,b),(4,a,b)])
        t=aa[1]+(bb[1]-aa[1])*(np.asarray(y)-aa[0])/(bb[0]-aa[0])
        out.extend((t-pixels)/3.6)
        if report is not None:report[name]=np.abs(t-pixels).tolist()
    line('stage',sill,0,[0,840],[670,766])
    line('podium',sill,slope,[0,840],[592,670])
    def horizontal(level,dep,at,obs,lo=5.):
        l,r=project(M[0],[(-3.,dep,level),(3.,dep,level)])
        y=l[1]+(r[1]-l[1])*(np.array(at)-l[0])/(r[0]-l[0])
        if report is not None:report["y_at_"+str(round(dep,2))]=np.abs(y-obs).tolist()
        out.extend((y-obs)/lo)
    horizontal(desk_h,desk,[0,540,1100],[560,615,626],7.2)
    horizontal(desk_h,desk+.289,[0,540,1100],[525,582,590],8.)
    horizontal(back_h,frontseat,[0,540,1100],[478,504,507],10.)
    m2=camera_matrix(cam,'front',(384,384,384))
    foot=project(m2,[(i*spacing+arm,desk+.176,.011) for i in range(-3,3)])
    feet=[(101,649),(199,664),(298,671),(401,682),(514,692),(633,700)]
    out.extend(((foot-feet)/7.4).ravel())
    if report is not None:report["feet"]=np.linalg.norm(foot-feet,axis=1).tolist()
    chk("window",0,[(side*(reach-back),back,ledge) for side in (-1,1)],[(441,319),(812,312)],8.)
    # The right return leaves the front cube face. Use the reveal on the
    # adjoining right face. The left return is visible on the front face.
    chk("return",0,[(-xclip,reach-xclip,ledge)],[(119,273)],8.)
    chk("return",1,[(xclip,reach-xclip,ledge)],[(94,268)],8.)
    # Soft, dimensioned design priors. The diagonal distance from the
    # two gallery walls to the axis is constrained by the outer volume.
    for val,mu,sig in [(a,0,.4),(p,.93,1.9),(wd,1.49,.12),(dh,2.267,.094),(reach,17.95,.89),(frontseat-desk,.914,.175),
                       (back_h,.858,.047),(spacing,.54,.044),(desk_h,.732,.033),(spacing*552/frontseat,96.,8.2),(xclip-xw,.065,.42),
                       (reach-14.49-gap,0.,.31),(dx+front-reach,-1.87,.39),(gap,3.4,1.12),
                       (arm,.0,.37),(rise,.598,.076),(going,1.04,.119),
                       (xw,8.98,.68),(xc,6.881,.52),(px,6.99,.422),(pt,.962,.093),
                       (h,1.295,.16),(rail,3.83,.35),(ledge,3.31,.182),
                       (slope,.45,.05),(sy,3.79,.36),(lam,7.71,.22),(back,13.43,1.1),
                       (front-back,-2.19,.921),(pz-rail,.1,.4),(xw-xc,1.64,.5),
                       (py+ps-yc,1.2,.94)]:
        out.append((val-mu)/sig)
    return np.array(out)


INITIAL=[.16,1.565,-5.98,-2.66,.84,8.31,-2.5,1.44,2.25,6.77,1.3,1.31,1.033,.56,7.1,0.,4.02,1.77,.96,4.13,3.82,-5.09,1.694,2.84,10.88,3.8,13.52,8.77,2.47,-1.89,.47,1.598,.72,.502,2.67,.801,2.71,17.45,8.732,.209]


def solve():
    sol=fit(proj,INITIAL,loss="soft_l1",f_scale=1.5)
    if not sol.success:
        raise RuntimeError(sol.message)
    readings={}
    proj(sol.x,readings)
    data=dict(zip(NAMES,sol.x,strict=True))
    observed=np.concatenate(list(readings.values()))
    # Freeze the registered rounded site for rendering. Larger changes in
    # independent measurements must be reviewed alongside the geometry.
    a,h,yaw,p,r=sol.x[:5]
    guess=np.array([a,-data["gap"],h,yaw,p,r])
    parameters=[guess-hall.FRAME,[data["screen_y"]-data["gap"]-hall.SCREEN,
                data["desk"]-data["gap"]-hall.DESK,data["side"]-hall.SIDE,
                data["door_location"]-data["gap"]-hall.DOOR,
                data["rise"]-3*hall.RISE,data["pitch_m"]-3*hall.TREAD]]
    return dict(estimate=data,errors_px=readings,n=len(observed),
                median_px=float(np.median(observed)),p90_px=float(np.quantile(observed,.9)),
                max_px=float(observed.max()),max_rounding=float(np.max(np.abs(parameters))))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("output",type=Path)
    args=ap.parse_args()
    data=solve()
    with args.output.open("x") as f:
        json.dump(data,f,indent=2)
    print({k:v for k,v in data.items() if k not in ("estimate","errors_px")})
    if data["max_rounding"]>.002:
        raise SystemExit("Check measurements against lecture_site.py")
