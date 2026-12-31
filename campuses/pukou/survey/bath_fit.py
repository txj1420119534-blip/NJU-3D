"""Estimate the service lane at VR 3-09 using the dormitory-group datum.

Only hand readings from the public campus tour. All street views use
the same station. Small aerial angle corrections stay within this
patch. Check the holdouts and the fixed-camera residuals before reusing.
"""
from pathlib import Path
import sys
import argparse
import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
import upper
import gables
from frame import dump
from platform_fit import camera_matrix,project,basis
import palm
import lixing
import laneway


# Side, crop origin in unscaled image, and scale. Observation coordinates
# refer to the scaled crops. VR cube directions are those of fields_fit.
CROPS=((upper.AIR,"floor",8704,1536,4096,.52),
       (gables.BAMBOO,"back",8704,5632,7680,.72),
       (gables.WINTER,"left",8704,3072,5632,.61),
       (gables.LANE,"left",8448,6656,5632,.71),
       (None,"front",2560,1024,0,.63),
       (None,"back",5120,1024,1536,.62))

# Four common corners of the roof equipment, outside face of parapet,
# colour break at the base of its tiled coping and the entrances below.
DATA=(
 dict(anw=(538,176),sw=(399,1153),w1=(623,349),w2=(428,1031),e2=(899,1167),
      tnw=(687,640),tne=(851,682),tse=(818,808),tsw=(651,768)),
 dict(nw=(247,169),sw=(720,615),anw=(163,307),w1=(305,218),
      tnw=(470,248),tse=(607,268),tsw=(539,302)),
 dict(sw=(599,488),w2=(662,494),
      tnw=(897,535),tne=(874,579),tse=(795,572),tsw=(822,525)),
 dict(e2=(308,194),tnw=(622,81),tne=(695,125),tse=(571,122),tsw=(503,77),
      bsw=(536,452),bnw=(753,474),bse=(538,389),bne=(751,408),
      s0=(534,554),centre0=(636,460),centre1=(652,462)),
 dict(bsw=(371,722),bnw=(445,695),bse=(370,648),bne=(444,590),
      centre1=(408,712),s0=(374,846),s1=(446,850)))
HELD=(dict(nw=(664,243)),dict(w2=(625,553),tne=(537,225)),dict(e2=(572,624)),
      dict(s1=(752,570)),dict(centre0=(398,715)))
# x,y in internal axes. Azimuth and rotations in degrees.
SEED=np.array([-408.7,-396.5,-70.1,-94.5,16.85,3.1,
               -404.54,-400.27,-79.39,-82.78,18.50,
               -85.42,-79.86,9.11,10.93,6.04,
               -413.9,11.74,-391.3,65.3,7.06,179.,0.,0.])
SIGMA=np.array([.98,.98,.85,.85,.9,.35,.8,.8,.8,.8,.8,
                .7,.7,.56,.57,.48,.9,.85,1.81,3.5,.65,3.,2.,1.2])
N=len(SEED)


def points(q):
    from bath import POST
    w,e,n,s,h,j,u,v,x,y,z,a,b,lo,top,floor=q[:16]
    return dict(anw=(q[16],n,q[17]),nw=(w,n,h),sw=(w,s,h),se=(e,s,h),ne=(e,n,h),
                w1=(w,n-j,h),w2=(w,s+j,h),e2=(e,s+j,h),e1=(e,n-j,h),
                tnw=(u,x,z),tne=(v,x,z),tse=(v,y,z),tsw=(u,y,z),
                bsw=(e+.138,a,lo),bnw=(e+.138,b,lo),
                bse=(e+.138,a,top),bne=(e+.138,b,top),
                centre0=(e,(a+b)/2.-POST,lo),centre1=(e,(a+b)/2.+POST,lo),
                s0=(e,a,floor),s1=(e,b,floor))


def rig(q,j):
    cam,direction,length,left,up,s=CROPS[j]
    if cam is None:
        cam=q[18:N]
    elif len(q)>N:
        shift=q[N+3*j:N+3*j+3]
        cam=(*cam[:3],*(np.asarray(cam[3:])+shift))
    l=length*.5
    return cam,direction,((l-left)*s,(l-up)*s,l*s)


def delta(q,data=DATA):
    xyz=points(q)
    for j,readings in enumerate(data):
        m=camera_matrix(*rig(q,j))
        a=project(m,[xyz[k] for k in readings])
        yield a-np.asarray(list(readings.values()))


def on_roof(q):
    # Up face side 2560 at (1536,1024), scale .55.
    return top(q,points(q)["ne"])-(242,553)


def top(q,pt):
    e,r,f,u=basis(q[18:N])
    # Camera looking up. screen top points towards the opposite (north) face.
    d=np.array(pt)-e
    return np.array([-140.8,140.8])+704.*np.stack([d@r,d@f],-1)/(d@u)[...,None]


def north(q):
    r=camera_matrix(*rig(q,5))
    p=project(r,np.array(palm.PALMS)[:3,:3])-[(833,729),(718,733),(613,728)]
    s=project(r,[lixing.world(lixing.CENTRE,0.,z) for z in (lixing.DOOR,lixing.SIGN)])-[(735,635),(735,527)]
    return np.vstack((p,s))


def loss(q):
    err=np.concatenate(list(delta(q)))
    return np.r_[err.ravel()/4.,north(q).ravel()/6.,on_roof(q)/8.,
                 (q[20]-q[15]+.714-1.589)/.14,(q[:N]-SEED)/SIGMA,q[N:]/.13]


def solve():
    fixed=least_squares(loss,SEED,loss="soft_l1")
    live=least_squares(loss,np.r_[fixed.x,np.zeros(12)],loss="soft_l1")
    if not fixed.success or not live.success:raise ValueError("Bath fit failed")
    return fixed.x,live.x


def stats(q):
    fit=np.vstack([*delta(q),north(q),on_roof(q)])
    held=np.vstack(list(delta(q,HELD)))

    def metrics(d):
        return dict(count=len(d),rms_px=round(float(np.mean(d**2)**.5),4),
                    max_px=round(float(np.linalg.norm(d,axis=1).max()),4))

    return dict(parameters=np.round(q,8).tolist(),fitted=metrics(fit),held=metrics(held),
                held_gaps=np.linalg.norm(held,axis=1).round(3).tolist(),
                upper_corner=on_roof(q).round(3).tolist(),palms_hall=north(q).round(3).tolist())


# 2-10 rear face. Side 5120, crop origin (2048,1536), scale .42.
# Post stations in three columns. Base, lower display rail, upper
# display rail and the top case. Their apparent centre shifts by depth.
PIX=np.array([[(413.,523.),(539.,557.),(783.,625.)],[(412.,475.),(536.,492.),(780.,529.)],[(408.,351.),(535.,336.),(780.,307.)],[(405.,289.),(527.,249.),(777.,172.)]])
LOOK=camera_matrix(laneway.JUNCTION,"back",(215.04,430.08,1075.2))


def board_points(q):
 ax,ay,bx,by,z,s,u,v,w=q
 return np.stack([np.linspace((ax,ay,z+k),(bx,by,z+k+s),3) for k in (0.,u,v,w)])


def board_loss(p):
    return np.r_[(project(LOOK,board_points(p))-PIX).ravel()/4.7,
                 (p[4]-6.76)/.144,(p[4]+p[5]-6.92)/.093,p[5]/.12,
                 (p[6]-.773)/.134,(p[8]-3.72)/.424,
                 (np.linalg.norm(p[:2]-p[2:4])-8.65)/.611]


def notice():
    import bath
    import verge
    from shapely import Point,LineString
    a=np.array([-399.,-111.,-392.13,-119.8,6.60,.29,.74,2.51,3.42])
    fit=least_squares(board_loss,a)
    if not fit.success or np.max(abs(fit.x-bath.BOARD))>2.e-5:
        raise ValueError("Review the junction fit")
    xyz=board_points(fit.x)
    d=project(LOOK,xyz)-PIX
    def gaps(line):
        return [round(float(Point(u,v).distance(line)),4) for u,v,w in xyz[0]]
    line=verge.axis()
    join=Point(*bath.TRACE[-1]).distance(line)
    if join>.0002 or min(gaps(line))<3.45:raise ValueError("Disconnected corner")
    return dict(count=12,rms_px=round(float(np.mean(d**2)**.5),4),
                max_px=round(float(np.linalg.norm(d,axis=-1).max()),4),
                board=np.round(fit.x,7).tolist(),old_m=gaps(verge.axis(legacy=True)),
                new_m=gaps(line),lane_m=gaps(LineString(bath.TRACE)),crossing_m=join)


def frontage():
    """Unfit rays, including coordinates left out of the entrance solution."""
    import bath
    from platform_fit import backproject
    east=np.array([(489,696),(648,732),(489,486),(648,420)])
    skyline=np.array([(318,275),(431,284),(538,296),(645,301),(752,316),
                      (647,326),(646,277)])
    cam,d,v=rig(bath.dimensions(),4)
    xyz=backproject(cam,d,v,east/.77,0,bath.E)
    cam,d,v=rig(bath.dimensions(),3)
    lights=backproject(cam,d,v,skyline/.91,0,bath.E)
    # Northern return has only a single reliable ground ray. Report
    # both intersections to show why the absolute depth is tentative.
    rays=np.array([[197.6,308.]])/.81
    where=[backproject(bath.EYE,"right",(320.,)*3,rays,0,x)[0] for x in (bath.E,bath.SERVICE[0])]
    return dict(shop=xyz.round(3).tolist(),lights=lights.round(3).tolist(),
                far_corner=np.round(where,3).tolist())


def court():
    """Solve the dark service room separately from the high north return."""
    import bath
    front=camera_matrix(bath.EYE,"right",(320.,)*3)
    air=camera_matrix(*rig(bath.dimensions(),0))
    side=camera_matrix(*rig(bath.dimensions(),1))
    plan=np.array([(84,176),(130,9),(283,50),(235,211)])+[708,0]
    flank=np.array([(137,188),(207,154)])/.91
    # There are two similar roof lines in shadow. Hold the NE end in
    # the western oblique and the ground view out of the adjustment.
    def corners(q):
        w,e,n,s,z=q
        return np.array([[w,s,z],[w,n,z],[e,n,z],[e,s,z]])
    def cost(q):
        pts=corners(q)
        return np.r_[(project(air,pts)-plan).ravel(),
                     project(side,pts)[1]-flank[0]]
    result=least_squares(cost,[-407.,-403.,-63.,-68.,9.48])
    if not result.success:raise ValueError("Unstable service block")
    pts=corners(result.x)
    # Ground pixel at the far edge of the AC ledge. Its extent away
    # from the roof edge is not known. No scale from this point.
    return dict(room=result.x.round(3).tolist(),rms_px=round(float(np.mean(result.fun**2)**.5),4),
                held_oblique_px=(project(side,pts)[2]-flank[1]).round(3).tolist(),
                held_street_px=(project(front,pts)[2]-[381.,258.]).round(3).tolist())


def fence():
    """Centres of the nearest post caps in three cube faces.

    The east-west offset is provisional. With one station it remains
    correlated with the inferred pier pitch and cap height.
    """
    import bath
    from platform_fit import backproject
    marks={"front":(.96,[(7,85,280),(6,169,278),(4,219,287),(2,245,292)]),
           "left":(.71,[(10,68,216),(9,211,199),(8,363,201)]),
           "back":(.71,[(11,405,227)])}
    points={}
    for side,(scale,uv) in marks.items():
        a=np.array(uv)
        where=backproject(bath.EYE,side,(320.,)*3,a[:,1:]/scale,0,bath.TOE)
        piers=np.asarray(bath.PIERS)[a[:,0]]
        xyz=np.c_[np.full(len(uv),bath.TOE),piers]
        err=project(camera_matrix(bath.EYE,side,(320.,)*3),xyz)-a[:,1:]/scale
        points[side]=dict(yz_m=where[:,1:].round(4).tolist(),difference_px=err.round(3).tolist())
    return points


def report():
    import bath
    fixed,local=solve()
    if np.max(np.abs(fixed-bath.dimensions()))>.0001:
        raise ValueError("Review station or dimensions")
    return dict(selected="fixed",fixed=stats(fixed),experimental=stats(local),junction=notice(),frontage=frontage(),court=court(),fence=fence())


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("out",type=Path,nargs="?")
    args=ap.parse_args()
    result=report()
    if args.out:dump(args.out,result)
    print(result["junction"])
    for k in ("fixed","experimental"):
        print(k,result[k]["fitted"],result[k]["held"],result[k]["held_gaps"])
