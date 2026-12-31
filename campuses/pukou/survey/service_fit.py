"""Re-register two distinct service roofs and reproject annotated pixels.

Observations are manual coordinates in the working crops in service_green.
Retain the local Hall 15 cameras and solve two nuisance poses. A new
yaw is applied only to the paired roofs. Values are in metres and radians
except the camera yaw corrections in degrees. No image input is required.
"""
import json
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from platform_fit import camera_matrix,project,backproject
import service_green as g

# Flat SW, size, top, rotation. Sloping NW, size, edges, awning and return.
START=np.array([-97.24,-17.65,18.24,8.14,5.,.012,-68.85,-11.79,18.61,6.14,4.63,
                3.081,1.877,2.627,.41,4.75,5.51,3.61]+[0.]*8)
SCALE=np.array([4.,3.,1.4,.8,.59,.029,2.,1.,1.7,.55,.69,.41,.39,.32,.29,.87,.6,.48,
                4.4,3.,1.1,.181,8.,9.,1.,.31])

# Control number, corner or foot in working pixels, separate uncertainty
# for obvious marks, painted plinth, distant edges and partly hidden tips.
DATA=[
    ('flat',[0,1,2,3,4,5,8],[(524,118),(818,122),(289,570),(687,574),(681,821),(808,314),(680,768)],[3,3,11,3,10,14,9]),
    ('high',[0,1,2,3,4,9,12,13,14],[(567,380),(686,352),(587,554),(715,512),(713,585),(701,642),(614,929),(557,717),(576,980)],[3,3,3,3,4,4,5,7,5]),
    ('winter',[0,1,6,9,11,12,13,14],[(335,236),(352,219),(335,284), (612,254),(612,288),(793,308),(605,298),(795,319)],[2,2,4,7,9,5,4,4]),
    ('wing',[9],[(977,430)],[4]),
    ('roof',[12,14,16],[(801,718),(851,806),(510,376)],[5,5,4]),
    ('east',[17,19],[(1299,314),(1306,32)],[9,21])]

# Shape and end of the ochre path. Neither the path nor the rail along
# its sides is used as a survey control.
WALK=[(257,951),(497,872),(499,837),(531,823),(528,801),(562,789),
      (572,954),(535,967),(535,934),(497,949),(497,916),(257,1005)]
# Shed corners on 2-06_b and in a closer inset of 2-20_f. The left edge
# is partly masked by a tree. Do not fit the roofs to these observations.
BIKE=[(307,492),(644,504),(781,686),(291,661)]
COLD=[(585,422),(635,426),(640,449),(583,444)]
YARD=[(343,303),(320,517),(315,588),(704,182),(393,329),(591,267),(379,611)]
POLE=[(301,566),(301,355),(230,359),(230,376),(301,399)]


def grid(q):
    """Metric corners in the existing Hall 15 grid.

    The first roof is given by its SW corner, the second by its NW one.
    Rotate around (-70,-14), never take either corner for a centre.
    """
    x,y,w,d,h,turn,a,b,width,run,top,eave,depth,rim,base,north,l,cap=q[:18]
    r,s=np.cos(turn),np.sin(turn)
    def pt(u,v,z):
        return (-70.+r*(u+70.)-s*(v+14.),-14.+s*(u+70.)+r*(v+14.),z)
    # 0–3 parapet, 4–6 wall feet, 7–8 painted plinth.
    flat=[pt(u,v,h) for u in (x,x+w) for v in (y,y+d)]
    flat.extend([pt(x+w-.036,y+d-.025,.04),pt(x+.038,y+d-.03,.127),pt(x+.033,y+.03,.0),
                 pt(x+w,y,1.04),pt(x+w-.036,y+d-.025,1.13)])
    # 9–12 upper and lower red edges, 13–14 awning, 15–19 return.
    pump=[pt(a,b,top),pt(a+width,b,top),
          pt(a,b-run,eave),pt(a+width,b-run,eave),
          pt(a+.1,b-run-depth,rim),pt(a+width+1.,b-run-depth,rim),
          pt(a+width-l,b+north,cap),pt(a+width-l,b,cap),
          pt(a+width-.18,b+north-.2,base),pt(a+width-.18,b-.12,base),
          pt(a+width-.18,b+north-.2,cap-.23)]
    return np.array(flat+pump)


def views(q):
    stations=g.stations(q[18:])
    result={}
    for k,f,n,x,y,w,h,t,label in g.VIEWS.values():
        face=dict(f="front",r="right",l="left",d="floor",b="back")[f]
        crop=((n/2-x)*t,(n/2-y)*t,n*.5*t)
        if label in result:raise ValueError(("Duplicate crop",label))
        result[label]=(stations[k],face,crop)
    result["cold"]=stations["2-20"],"front",((4352-5148)*.96,(4352-5272)*.96,4352*.96)
    return result


def parking(poses):
    report=[]
    for z in (2.1,2.5,2.9):
        corners=[backproject(*poses[k],uv,2,z)[:,:2] for k,uv in (("bike",BIKE),("cold",COLD))]
        centres=np.array([q.mean(0) for q in corners])
        edges=np.array([np.linalg.norm(q-np.roll(q,1,axis=0),axis=1) for q in corners])
        report.append(dict(level_m=z,centres_xy=centres.round(3).tolist(),
                           edges_m=edges.round(3).tolist(),
                           discrepancy_m=round(float(np.linalg.norm(centres[1]-centres[0])),3)))
    return report


def roadside(poses):
    """Intersect one image with a range of possible vertical planes.

    The other high views show foliage at this location. Given a Y value,
    the post and its arm span the plane parallel to X through the foot.
    """
    pose=poses["pole"]
    x,y,head,arm=g.MAST
    points=[[x,y,.05],[x,y,head],[x+arm,y,head-.167],
            [x+arm,y,head-.731],[x,y,head-.908]]
    offsets=project(camera_matrix(*pose),points)-POLE
    planes=[]
    for v in (y-1.1,y,y+2.2):
        a,b,c,*_=backproject(*pose,POLE,1,v)
        planes.append(dict(y=round(v,3),height=round(float(b[2]-a[2]),3),
                           reach=round(float(c[0]-b[0]),3)))
    return dict(post_rms_px=rms(offsets),plane_sensitivity=planes)


def errors(q):
    cameras=views(q)
    points=grid(q)
    for key,ids,uv,scale in DATA:
        mat=camera_matrix(*cameras[key])
        yield key,project(mat,points[ids])-uv,np.array(scale)[:,None]


def solve(skip=()):
    def residual(q):
        e=[(r/w).ravel() for k,r,w in errors(q) if k not in skip]
        return np.hstack(e+[(q-START)/SCALE])
    fit=least_squares(residual,START,x_scale="jac",loss="soft_l1",f_scale=1.3)
    if not fit.success:raise ValueError(fit.message)
    return fit.x


def rms(x):
    return round(float(np.mean(np.sum(x**2,axis=1))**.5),3)


def old_flat(q):
    import xiping
    a,b,w,d,h=xiping.UTILITY_P27
    original=np.array([[a+x*w,b+y*d,h] for x in (-.5,.5) for y in (-.5,.5)])
    adjusted=original+[w/2,d/2,0.]
    mat=camera_matrix(*views(q)["flat"])
    pts=np.array(DATA[0][2][:4])
    return dict(original=rms(project(mat,original)-pts),
                corner_only=rms(project(mat,adjusted)-pts),new=rms(project(mat,grid(q)[:4])-pts))


def report():
    q=solve()
    np.testing.assert_allclose(q,g.FIT,atol=3.e-5,rtol=0.)
    poses=views(q)
    path=backproject(*poses["high"],WALK,2,.05)
    yard=backproject(*poses["yard"],YARD,2,.09)
    groups={}
    for k,r,_ in errors(q):
        groups[k]=dict(points=len(r),rms_px=rms(r),
                       worst_px=round(float(np.linalg.norm(r,axis=1).max()),3))
    # Remove a complete station. Expose how strongly a local roof depends
    # on the near station. Report the old, uncorrected pose for distant
    # stations that have had all their measurements removed.
    holdout={}
    for name,keys in [("2-03",["east"]),("2-06",["flat","wing","roof"]),
                      ("2-17",["high"]),("2-20",["winter"])]:
        v=solve(keys)
        change=np.linalg.norm(grid(q)-grid(v),axis=1)
        holdout[name]=dict(rms_px={k:rms(e) for k,e,_ in errors(v) if k in keys},
                           max_flat_corner_m=round(float(max(change[:4])),4),
                           max_roof_corner_m=round(float(max(change[9:15])),4))
    return dict(parameters=q.round(6).tolist(),views=groups,holdout=holdout,
                flat_corner_rms_px=old_flat(q),path_xy=path[:,:2].round(4).tolist(),
                yard_xy=yard[:,:2].round(4).tolist(),parking=parking(poses),
                roadside=roadside(poses))


if __name__=="__main__":
    print(json.dumps(report(),indent=2))
