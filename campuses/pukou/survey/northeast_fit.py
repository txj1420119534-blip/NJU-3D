"""Five outer views, then independent checks along the avenue.

The camera origins are those of the P69 hall. Readings are given at
the displayed crop sizes. All raw photographs stay out of this tree.
"""
from pathlib import Path
import sys
import json

import numpy as np
from scipy.optimize import least_squares

root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/"survey"),str(root/"models")]
from crown_fit import image,plan_scale,PLAN_WINGS,PLAN_LOBBY,project,camera_matrix,backproject
import aster
import crown as g
import star_fit as star


# Id, pose, tip, highest circular frame, lower centreline, half width
# of the upper ring. The lower stem and apparent ring radii are checks.
STATIONS=[
 ("1-07",(g.GARDEN,"front",image(8448,112,4104,.79)),(250,524),(246,658),(251,1144),49),
 ("3-05",(g.MUSIC,"right",image(8448,4776,5387,.66)),(727,39),(727,97),(729,382),20),
 ("3-12",(g.WINTER,"right",image(8704,3213,4656,.85)),(302,122),(302,187),(305,504),24),
 ("1-09",(g.LIBRARY,"right",image(8448,0,3072,.57)),(66,209),(65,322),(66,748),47),
 ("3-13",(g.HOLD,"right",image(8704,3584,4608,.88)),(263,67),(263,115),(264,322),19),
]
PREVIOUS=(-34.1,106.5,48.2)
GARDEN=(g.GARDEN,"front",image(4224,0,2560,.72))
HILL=(g.GARDEN,"front",image(8448,228,7187,.68))
LOOK=(g.GARDEN,"front",image(8448,1536,6144,.74))
RETURN=(g.GARDEN,"front",image(8448,1787,5346,.79))


def rms(values):
    return round(float(np.sqrt(np.mean(np.asarray(values)**2))),5)


def lens(pose,points):
    return project(camera_matrix(*pose),points)


def projected(v):
    x,y,tip,ring=v
    return np.array([lens(c,[(x,y,tip),(x,y,ring)])-np.array([a,b])
                     for _,c,a,b,_,_ in STATIONS])


def fit(mask=None):
    if mask is None:mask=np.ones(len(STATIONS),dtype=bool)
    result=least_squares(lambda v:projected(v)[mask].ravel(),[*PREVIOUS,43.])
    if not result.success:raise ValueError(result.message)
    return result.x


def against_avenue(xyz):
    # Do not float the old cameras to hide a change in the skyline.
    v=np.r_[aster.LAWN,aster.DRONE,aster.AVENUE,aster.EAST,aster.measures()[:6],xyz]
    return {k:q.round(3).tolist() for k,q in star.predict(v).items()
            if k.endswith(".tower") and len(q)}


def check():
    v=fit()
    x,y,tip,ring=v
    # P69 had only a plate 5.16 m below the top. Compare the tips alone.
    old=projected((*PREVIOUS,PREVIOUS[2]-5.16))[:,0]
    predicted=projected(v)
    left_out={}
    for i,(key,c,_,_,(u,w),radius) in enumerate(STATIONS):
        sub=fit(np.arange(len(STATIONS))!=i)
        low,high=lens(c,[(x,y,0.),(x,y,tip)])
        column=low[0]+(high[0]-low[0])*(w-low[1])/(high[1]-low[1])
        theta=np.linspace(0,2*np.pi,201)
        rim=lens(c,[(x+np.cos(a),y+np.sin(a),ring) for a in theta])
        radius_m=radius*2./np.ptp(rim[:,0])
        left_out[key]=dict(tip_xy_old_px=old[i].round(2).tolist(),
            fit_xy_px=predicted[i].round(2).tolist(),
            lower_side_error_px=round(float(column-u),3),radius_m=round(float(radius_m),4),
            fit_without_view=sub.round(4).tolist(),held_rms_px=rms(projected(sub)[i]))
    return dict(solution=v.round(7).tolist(),both_rms_px=rms(predicted),
                tip_before_px=rms(old),tip_after_px=rms(predicted[:,0]),views=left_out,
                avenue_before=against_avenue(PREVIOUS),avenue_after=against_avenue(v[:3]))


def plan():
    # The map is schematic. Test both local scales, then compare with
    # the OSM segment. The arrow icon is not a surveyed gatepost.
    f,b,h=plan_scale()
    mk=np.array([(542.15,172.4),(590.65,188.16),(558.242,192.19),(551.1,215.7)])
    out={}
    for tag,side,base in [("front",f,PLAN_LOBBY),("wings",b,PLAN_WINGS)]:
        x=(mk[:,0]-.5*sum(base[:2]))/side+.5*(g.WEST+g.EAST)
        y=(PLAN_LOBBY[-1]-mk[:,1])/h
        out[tag]=np.column_stack((x,y)).round(3).tolist()
    return out

# The six apex-base pairs and the lower, two-stem patch. These can be
# reprojected on any replacement grade without downloading the imagery.
VEGETATION=[
 (GARDEN,(271,920),(266,1182)),
 (LOOK,(432,444),(411,803)),(LOOK,(599,463),(582,722)),
 (LOOK,(751,54),(729,408)),(LOOK,(905,175),(925,508)),
 (LOOK,(823,368),(800,595)),(LOOK,(891,397),(886,648)),
 (LOOK,(1042,461),(1041,619)),
 (GARDEN,(547,922),(527,1055)),
 (RETURN,(726,423),(667,701)),
]
LIDS=[
 (HILL,(586,489)),(HILL,(716,535)),(HILL,(943,72)),
 (LOOK,(246,646)),(LOOK,(311,646)),(LOOK,(293,582)),(LOOK,(352,593)),
 (LOOK,(385,478)),(LOOK,(486,352)),(LOOK,(48,850)),
]
MARGINS=[(HILL,(568,830)),(HILL,(704,715)),(LOOK,(670,594)),
         (LOOK,(986,186)),(LOOK,(1069,58))]


def foot(c,point,z):
    level=-2.412
    # For the sharp changes beside the inner kerb, intersect along the
    # optical ray. Take the uppermost hit in the plausible vertical range.
    from scipy.optimize import brentq
    def loss(h):
        x,y,_=backproject(*c,[point],2,h)[0]
        return z(x,y)-h
    for stop in np.arange(2.,-4.,-.18):
        if loss(stop-.18)*loss(stop)<=0:
            level=brentq(loss,stop-.18,stop)
            return backproject(*c,[point],2,level)[0]
    raise ValueError(("No surface",point,level))


def ground_measurements(z):
    estimates=[]
    for c,tip,base in VEGETATION:
        v=foot(c,base,z)
        def residual(q):
            u,b,h=q
            return np.r_[lens(c,[(u,b,h)])[0]-tip,(q[:2]-v[:2])*3.0]
        fit=least_squares(residual,[v[0],v[1],v[2]+9.])
        x,y,h=fit.x
        estimates.append(dict(xyh=np.round([x,y,h-z(x,y)],4).tolist(),
                    foot_prior=v.round(4).tolist(),
                    base_offset_m=round(float(np.linalg.norm(v[:2]-fit.x[:2])),4)))
    return dict(planting=estimates,
                circles=[foot(c,p,z).round(4).tolist() for c,p in LIDS],
                path=[foot(c,p,z).round(4).tolist() for c,p in MARGINS])


def crossing(z):
    """Intersections with the estimated asphalt. Keep transverse residuals."""
    from shapely import Point
    import east_road
    south,north,line,_=east_road.profile()
    c=(g.MUSIC,"right",image(8448,4829,5828,1.))
    readings=[]
    for pt in ((99,331),(78,356),(119,308),(269,147)):
        x,y,h=foot(c,pt,lambda a,b:z(a,b)+.116)
        p=Point(x,y)
        q=line.interpolate(line.project(p))
        readings.append(dict(pixel=pt,ray=np.round([x,y,h],4).tolist(),
                             on_road=np.round([q.x,q.y],4).tolist(),
                             lateral_m=round(p.distance(q),4)))
    return readings


def deliver(model,report=None):
    from ground import Site
    f=json.loads((model/"scene.json").read_text())
    step=f["metadata"]["terrain_step"]
    total=f["metadata"]["terrain_nodes"]
    i=next(row["key"] for row in f["parts"] if row["name"]=="land_terrain")
    with np.load(model/"meshes.npz",allow_pickle=False) as store:
        vertices=store[i+"v"][:total].reshape(-1,1440//step+1,3).astype(float)
    s=Site.__new__(Site)
    s.step=step
    x,y,s.zz=vertices.transpose(2,0,1)
    s.X,s.Y=x[0],y[:,0]
    return align(s,report)


def align(s,report=None):
    """Re-measure after draping, and keep the centres clear of the pavement."""
    from shapely import LineString,Point
    import northeast as a
    road=LineString(a.BRANCH)
    def turf(x,y):
        return a.grass(s,x,y)
    values=ground_measurements(turf)
    values["crossing"]=crossing(s.z)
    for i,(v,(cam,tip,base)) in enumerate(zip(values["planting"],VEGETATION)):
        x,y,h=v["xyh"]
        direction=-1. if i in (0,1,2,3,8,9) else 1.
        def cost(f):
            x,y,h=f
            d=road.distance(Point(x,y))-a.WIDTH*.5-.86
            return np.r_[lens(cam,[f])[0]-tip,(f[:2]-v["xyh"][:2])*3.7,min(0.,d)*142.]
        result=least_squares(cost,[x+direction*1.15,y,s.z(x,y)+h])
        u,w,b=result.x
        v.update(adjusted=np.round([u,w,b-turf(u,w)],4).tolist(),
                 tip_residual_px=cost(result.x)[:2].round(2).tolist())
        x,y,h=a.APICES[i]
        z=turf(x,y)
        v["built_foot_tip_px"]=(lens(cam,[(x,y,z),(x,y,z+h)])-[base,tip]).round(3).tolist()
    pairs=np.array([p["built_foot_tip_px"] for p in values["planting"]])
    values["built_foot_rms_px"]=rms(pairs[:,0])
    values["built_tip_rms_px"]=rms(pairs[:,1])
    if report is not None:report["ground"]=values
    return values


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("model",type=Path,nargs="?")
    args=parser.parse_args()
    report=dict(mast=check(),gate=plan())
    if args.model is not None:deliver(args.model,report)
    print(json.dumps(report,indent=2))
