"""Independent checks against instantiated floor, columns, seats and trellis."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
import vine_walk as g
import pergola_fit as fit
from monument_check import profile


def sampled(line):
    result=[]
    for i,(a,b) in enumerate(zip(line,line[1:])):
        n=max(3,int(np.ceil(np.linalg.norm(a-b)/.048)))
        result.append(np.linspace(a,b,n+1)[int(i>0):])
    return np.vstack(result)


def box_centres(t,z,expected):
    # Unique upper corners of the flat, outward-facing rectangles.
    fit=np.all(abs(t[:,:,2]-z)<.0002,axis=1)
    xy=t[fit,:,:2]
    if len(xy)!=2*expected:raise ValueError(("rectangles",z,len(xy)))
    pair=xy.reshape(-1,6,2)
    return (pair.min(1)+pair.max(1))*.5


def areas(model,scene):
    # Keep the terrain and local stock separate from the swept 3-D test
    # in film/stride.py. Decode the obstacle geometry, including hanging
    # tips of the individual instanced sprays.
    triangles={}
    counts=Counter()
    lowest=[]
    with np.load(model/"meshes.npz",allow_pickle=False) as data:
        for part in scene["parts"]:
            key=part["group"]
            terrain=part["name"] in ("land_terrain","land_walkways","clinic_apron","clinic_side_flight")
            if not terrain and key not in (g.KEY,g.GREEN,g.SHED):continue
            name,k=part["name"],part["key"]
            v=data[k+"v"].astype(float)
            f=data[k+"f"]
            if terrain:
                q=v[f]
                mask=((q[:,:,0].max(1)>-583.)&(q[:,:,0].min(1)<-502.)&
                      (q[:,:,1].max(1)>20.)&(q[:,:,1].min(1)<112.))
                triangles[name]=q[mask]
                continue
            a,b,c=v[f].transpose(1,0,2)
            if np.linalg.norm(np.cross(b-a,c-a),axis=1).min()<1.e-10:
                raise ValueError((name,"degenerate"))
            instances=part["instances"]
            counts[key]+=len(f)*max(1,len(instances))
            if name.startswith(g.GREEN+"_twigs"):
                for x,y,z,angle,scale in instances:
                    lowest.append(z+v[:,2].min()*scale-g.FLOOR-.009)
                continue
            if not instances:triangles[name]=v[f]
            else:
                world=[]
                for x,y,z,angle,scale in instances:
                    u,w=np.cos(angle),np.sin(angle)
                    pose=np.array([[u,w,0.],[-w,u,0.],[0.,0.,1.]])
                    world.append(((v@pose)*scale+(x,y,z))[f])
                triangles[name]=np.vstack(world)
    if not lowest or min(lowest)<2.08:raise ValueError(("twig envelope",min(lowest,default=None)))
    return triangles,counts,lowest


def slope(scene,grade):
    from scipy.spatial import cKDTree
    groups=Counter()
    rows=[]
    others=[]
    for part in scene["parts"]:
        if part["group"]==g.SLOPE:
            rows.extend(part["instances"])
            groups[part["name"]]+=len(part["instances"])
        if part["group"] in ("woodGrove","hillBamboo","hillGarden") or part["name"]=="vineGarden_gardenTree":
            others.extend(part["instances"])
    roots=np.asarray(rows)[:,:3]
    xy=roots[:,:2]
    miss=profile(grade,xy,False)-roots[:,2]
    a=float(cKDTree(xy).query(xy,k=2)[0][:,1].min())
    b=float(cKDTree(np.asarray(others)[:,:2]).query(xy)[0].min())
    if len(roots)!=366 or not (abs(miss).max()<.0005 and a>1.53 and b>1.65):
        raise ValueError(("Bamboo slope",len(roots),abs(miss).max(),a,b))
    return dict(groups=groups,count=len(roots),root_error_m=float(abs(miss).max()),
                nearest_culms_m=a,nearest_neighbour_m=b)


def flight(tri):
    # Middle and both sides of the 2.41 m stoop. Include the last
    # centimetres of the old upper step at 1 mm intervals.
    from clinic import SIDE,SIDE_TOE,SIDE_RUN,SIDE_WIDTH,SIDE_Z,NS,ROAD,rear_level
    slab=tri["clinic_side_flight"]
    floor=np.vstack([slab,tri["clinic_apron"]])
    x=np.linspace(SIDE-SIDE_WIDTH*.47,SIDE+SIDE_WIDTH*.47,23)
    y=np.arange(SIDE_TOE-.0615,NS-.043,.001)
    p=np.stack(np.meshgrid(x,y),axis=-1).reshape(-1,2)
    actual=profile(floor,p,False)
    expected=np.array([rear_level(*pt) for pt in p])
    err=float(abs(actual-expected).max())
    if not err<.002:raise ValueError(("Rear steps",err))
    # Recover the four risers from the rendered mesh, ignoring the
    # 1.5 mm anti-slip ribs and the entry pavement.
    levels=actual.reshape(-1,len(x))
    jumps=np.diff(levels,axis=0)
    edges=np.flatnonzero((jumps>.04).all(axis=1))
    if (len(edges)!=4 or np.max(abs(np.diff(y[edges])-SIDE_RUN))>.001 or
        abs(levels[-1].mean()-SIDE_Z)>.0002 or abs(levels[0].mean()-ROAD)>.0002):
        raise ValueError("Check rear landing profile")
    return dict(samples=len(actual),worst_m=err,
                rises_m=jumps[edges,len(x)//2].round(6).tolist(),
                edge_y_m=(y[edges]+.0005).round(5).tolist(),
                landing_m=round(float(NS-y[edges[-1]]-.0005),5))


def checks(model):
    doc=(model/"scene.json").read_bytes()
    scene=json.loads(doc)
    if not scene["metadata"].get("vine_walk"):raise ValueError("Missing vine walk")
    tri,counts,tips=areas(model,scene)
    posts=box_centres(tri[g.KEY+"_supports"],g.FLOOR+.19,43)
    pts=np.vstack([g.OUTER,[row for i,row in enumerate(g.INNER) if i not in g.OMIT]])
    fiterr=np.linalg.norm(posts-pts,axis=1)
    if np.max(fiterr)>.00015:raise ValueError(("columns",fiterr.max()))
    seats=box_centres(tri[g.KEY+"_seating"],g.FLOOR+.462,30)
    err=np.linalg.norm(seats-np.array([row[2:4] for row in g.seats()]),axis=1)
    if np.max(err)>.00015:raise ValueError(("seats",err.max()))
    seen=fit.plan(fit.POSTS[:8])
    offset=np.linalg.norm(seen[:,:2]-posts[[0,1,2,3,4,8,9,10]],axis=1)
    # Intersect placed roads with the gallery, including the original
    # diagonal line even when its surface is hidden by the new path.
    intrusion={}
    paths=[]
    for row in scene["lanes"]:
        if row["name"] not in ("竹山径","校医院东侧","校医院北侧"):continue
        strip=sh.LineString(row["points"]).buffer(.5*row["width"],cap_style="flat")
        paths.append(row["name"])
        overlap=g.footprint().intersection(strip).area
        intrusion[row["name"]]=round(overlap,6)
        if overlap>.0001:raise ValueError(("road",row["name"],overlap))
    if len(set(paths))!=3:raise ValueError("Missing one of the three nearby roads")

    # Independent body-sized strip along the individual straight
    # segments, in addition to the three continuous curved camera paths.
    floor=tri[g.KEY+"_plinth"]
    target=g.FLOOR+.009
    samples=np.vstack([sampled(g.AXIS+t*g.INSET) for t in np.linspace(-.44,.44,11)])
    levels=profile(floor,samples,False)
    grade=profile(tri["land_terrain"],samples,False)
    overhead=np.vstack([tri[g.KEY+"_"+k] for k in ("lintel","purlins")])
    inside=np.isfinite(levels)&np.isfinite(grade)
    if not inside.all() or abs(levels-target).max()>.002 or (levels-grade).min()<.018:
        raise ValueError(("surface",inside.sum(),len(levels),np.nanmin(levels-grade)))
    head=profile(overhead,samples,True)-levels
    if np.isnan(head).any() or not 2.19<np.min(head)<2.84:raise ValueError("Lintel clearance")
    # Horizontal distance in the body band. The exact 3-D sample and
    # support rays are in film/stride.py. An overhanging branch entirely
    # above the band cannot close the floor.
    passage=sh.LineString(g.AXIS)
    distance={}
    for k,q in tri.items():
        if not k.startswith(("vineWalk","vineGarden","vineCourt")):continue
        body=(q[:,:,2].max(1)>target+.147)&(q[:,:,2].min(1)<target+2.05)
        if not np.any(body):continue
        nearest=float(sh.distance(sh.polygons(q[body,:,:2]),passage).min())
        if not np.isfinite(nearest) or nearest<.447:raise ValueError(("body",k,nearest))
        distance[k]=round(nearest,5)
    return dict(scene_sha256=sha256(doc).hexdigest(),triangles=counts,
                posts=len(posts),max_post_error_m=float(fiterr.max()),benches=len(seats),
                max_bench_error_m=float(err.max()),eight_photo_offsets_m=offset.round(3).tolist(),
                path_overlap_m2=intrusion,grade_samples=len(levels),
                max_floor_error_m=float(np.max(abs(levels-target))),
                min_above_grade_m=float((levels-grade).min()),minimum_head_m=float(head.min()),
                branches=len(tips),minimum_tip_m=round(min(tips),5),
                horizontal_space_m=distance,flight=flight(tri),
                slope=slope(scene,tri["land_terrain"]))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("model",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    result=checks(args.model)
    with args.output.open("x") as doc:json.dump(result,doc,indent=2)
    print(json.dumps(result,ensure_ascii=False))
