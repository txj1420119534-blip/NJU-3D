"""Compare the fork to 2-08 and 2-02. Check the actual base rings against the street."""
import argparse
from pathlib import Path
from hashlib import sha256
import json
from math import cos,sin
import sys

import numpy as np
from shapely import get_coordinates,line_interpolate_point
sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from laneway_fit import crop,pix
from monument_check import profile
from orchard_check import meshes
from green_check import stats
import century
import twin as t
import green as g
import laneway as l


def registration(land,lids):
    from shapely.geometry import LineString
    # The hand reads are in the resized crops, including the first
    # 125 pixels of the 52% cut. These are fit residuals, not holdouts.
    down=crop(century.COMMERCIAL,"floor",8448,6144,4608,.52)
    left=crop(t.EYE,"left",2624,1024,0,.48)
    lip=LineString(g.SOIL[:5])
    report={}
    for key,cam,line,obs,field,rise in [
        ("air_north",down,g.border()[1],
         [(524,210),(535,253),(573,306),(605,341),(669,568),(722,630),(747,655)],land,.176),
        ("eye_south",left,lip,
         [(36,688),(78,688),(163,684),(214,681),(288,677)],land,.148)]:
        xy=get_coordinates(line_interpolate_point(line,np.arange(0.,line.length,.009)))
        z=profile(field,xy,False)
        uv=pix(cam,np.c_[xy,z+rise])
        distance=np.linalg.norm(np.array(obs)[:,None,:]-uv[None,:,:],axis=-1).min(1)
        report[key+"_px"]=stats(distance)
    # Read the physical centres of the three top plates from the mesh.
    # A cover crossing a terrain diagonal can be split into more pieces.
    # Partition vertices spatially instead of assuming equal face counts.
    vertices=lids.reshape(-1,3)
    pt=[]
    for x,y,r in g.LIDS:
        body=vertices[np.linalg.norm(vertices[:,:2]-[x,y],axis=1)<r]
        if len(body)<99:raise ValueError(("Inspection cover missing",x,y))
        pt.append((body.min(0)+body.max(0))*.5)
    pt=np.asarray(pt)
    err=np.linalg.norm(pix(down,pt)-np.array([(349,456),(444,466),(691,778)]),axis=1)
    report["covers_px"]=stats(err)
    return report


def bases(items,data,road,land,soil):
    report={}
    for key,need in [("crown",34),("shrub",26),("canes",189)]:
        samples=[]
        for p in items:
            if not p["name"].startswith("rowgarden_"+key):continue
            if not p["instances"]:raise ValueError(("Unplaced prototype",p["name"]))
            v=data[p["key"]+"v"].astype(float)
            # In the crown the buttress is built from panels. The clipped shrubs
            # have one primary stem. Canes are tubes with 7 vertices at each end.
            if key=="crown":lo=v[v[:,2]<-.23][None]
            elif key=="shrub":lo=v[:6][None]
            else:lo=v[v[:,2]<-.217].reshape(9,7,3)
            for x,y,z,a,scale in p["instances"]:
                turn=np.array([[cos(a),sin(a),0.],[-sin(a),cos(a),0.],[0.,0.,1.]])
                samples.append(lo@turn*scale+[x,y,z])
        low=np.concatenate(samples)
        if len(low)!=need:raise ValueError((key,len(low)))
        base=low.reshape(-1,3)
        floor=profile(soil if key=="canes" else land,base[:,:2],False)
        min_depth=min(floor-base[:,2])
        if not np.isfinite(floor).all() or min_depth<.046:
            raise ValueError(("Root above ground",key,min_depth,base[np.argmin(floor-base[:,2])]))
        mask=np.isfinite(profile(road,base[:,:2],False))
        if mask.any():raise ValueError(("Stem reaches asphalt",key,int(mask.sum()),base[mask][:3]))
        report[key]=dict(stems=len(low),samples=len(base),min_buried_m=round(float(min_depth),5))
    return report


def lane_height(road,land,parts):
    # A 1.2 m-wide strip from the existing walk through the new bend.
    course=l.roadway()
    d=np.linspace(course.length-55.,course.length-.117,682)
    def line(t):return get_coordinates(line_interpolate_point(course,t))
    step=line(d+.06)-line(d-.06)
    left=step[:,[1,0]]*[-1.,1.]/np.linalg.norm(step,axis=1)[:,None]
    xy=(line(d)[:,None,:]+left[:,None,:]*np.linspace(-.60,.60,17)[None,:,None]).reshape(-1,2)
    z=profile(road,xy,False)
    paving=z-profile(land,xy,False)
    if not np.isfinite(paving).all() or abs(paving-g.ROAD).max()>.0004:
        raise ValueError(("Inspect pavement",np.min(paving),np.max(paving)))
    all_trees=np.concatenate([q for k,q in parts.items() if not k.endswith("_soil")])
    low,high=all_trees.min(1),all_trees.max(1)
    band=all_trees[(low[:,0]<-250.)&(high[:,0]>-304.)&(low[:,1]<-116.)&
                   (high[:,1]>-158.)&(low[:,2]<np.max(z)+7.5)]
    # Some open leaf blades face up, some down. Count both sides.
    # Reject triangles whose projected bounds cannot touch the strip.
    from scipy.spatial import cKDTree
    centre=band[:,:,:2].mean(1)
    radius=np.max(np.linalg.norm(band[:,:,:2]-centre[:,None,:],axis=-1),axis=1)
    band=band[cKDTree(line(d)).query(centre)[0]<radius+.643]
    ceiling=profile(np.r_[band,band[:,::-1]],xy,True)
    gap=ceiling-z
    cover=np.isfinite(gap)
    if not cover.any() or min(gap)<2.12:raise ValueError(("Check canopy",cover.sum(),min(gap)))
    return dict(samples=len(gap),roof_hits=int(cover.sum()),minimum_clearance_m=round(float(min(gap)),5),
                paving_max_error_mm=round(float(abs(paving-g.ROAD).max()*1000),4))


def walls(scene,plants):
    """Test whole branches in plan. A clear stem alone misses the canopy."""
    import shapely as sh
    from shapely.affinity import rotate
    names={f"home{i:02}" for i in range(1,12)}
    parts=[rotate(sh.box(x-w/2,y-d/2,x+w/2,y+d/2),a,use_radians=True)
           for key,x,y,w,d,z,h,a in scene["barriers"] if key in names]
    if not parts:return {}
    index=sh.STRtree(parts)
    bounds=sh.bounds(parts)
    total=tested=0
    minimum=1.2
    for key,tri in plants.items():
        if key.endswith("_soil"):continue
        xy=tri[:,:,:2]
        lo,hi=xy.min(1),xy.max(1)
        total+=len(xy)
        # Broad phase on triangle bounds, including long edge strips.
        wide=sh.box(*(lo.min(0)-1.2),*(hi.max(0)+1.2))
        mask=np.zeros(len(xy),dtype=bool)
        for k in index.query(wide):
            x,y,u,v=bounds[k]
            mask|=(hi[:,0]>x-1.2)&(lo[:,0]<u+1.2)&(hi[:,1]>y-1.2)&(lo[:,1]<v+1.2)
        if not mask.any():continue
        shapes=sh.polygons(xy[mask])
        tested+=len(shapes)
        gap=sh.distance(shapes,index.geometries[index.nearest(shapes)])
        if not np.min(gap)>.121:raise ValueError(("envelope",key,np.min(gap),shapes[gap.argmin()]))
        minimum=min(float(np.min(gap)),minimum)
    return dict(triangles=total,near_wall=tested,min_plan_m=round(minimum,5))


def check(model):
    path=model/"scene.json"
    scene=json.loads(path.read_text())
    items=scene["parts"]
    out=dict(scene_sha256=sha256(path.read_bytes()).hexdigest())
    names=[q["name"] for q in scene["materials"]]
    with np.load(model/"meshes.npz",allow_pickle=False) as data:
        plants,_=meshes(items,data,"rowgarden")
        works,mat=meshes(items,data,"yuying")
        def ground(key):
            k=next(p["key"] for p in items if p["name"]==key)
            tri=data[k+"v"].astype(float)[data[k+"f"]]
            lo,hi=tri.min(1),tri.max(1)
            return tri[(lo[:,0]<-240)&(hi[:,0]>-399)&(lo[:,1]<-83)&(hi[:,1]>-168)]
        road,land=ground("land_tracks"),ground("land_terrain")
        soil=plants["rowgarden_soil"]
        out["bases"]=bases(items,data,road,land,soil)
        out["walls"]=walls(scene,plants)
        name="yuying_covers"
        plates=works[name][mat[name]==names.index("rail")]
        out["residuals"]=registration(land,plates)
        out["overhead"]=lane_height(road,land,plants)
    return out


if __name__=="__main__":
    p=argparse.ArgumentParser()
    for arg in ("model","out"):p.add_argument(arg,type=Path)
    args=p.parse_args()
    result=check(args.model)
    dump(args.out,result)
    print(result)
