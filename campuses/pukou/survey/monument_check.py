"""Inspect the built monument in the serialized campus, without a renderer.

Check each intended solid as an oriented, closed triangle mesh. Measure
the underside of all four arches from actual walking surfaces on concentric
rings. Open lettering overlays and pavement joints are not structural.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse
import sys
import json

import numpy as np
from shapely import polygons,points,STRtree
from shapely.geometry import Point,LineString

sys.path.insert(0,str(Path(__file__).resolve().parent))
from aster import X,Y,Z,TIP,COLLAR,MAST,RINGS


def solid(name,v,f):
    edges=Counter((a,b) for face in f.tolist() for a,b in zip(face,face[1:]+face[:1]))
    if any(n!=1 or edges[b,a]!=1 for (a,b),n in edges.items()):
        raise ValueError(f"Open or inconsistent boundary: {name}")
    a,b,c=v[f].transpose(1,0,2)
    vol=float(np.sum(np.cross(b-a,c-a)*a)/6)
    if vol<1.e-6:raise ValueError(f"Non-positive oriented volume: {name}")
    return dict(triangles=len(f),signed_volume_m3=round(vol,4))


def profile(tri,xy,ceiling):
    n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    keep=n[:,2]<-1.e-8 if ceiling else n[:,2]>1.e-8
    t,n=tri[keep],n[keep]
    tree=STRtree(polygons(t[:,:,:2]))
    i,k=tree.query(points(xy),predicate="intersects")
    z=np.full(len(xy),np.inf if ceiling else -np.inf)
    update=np.minimum if ceiling else np.maximum
    update.at(z,i,t[k,0,2]-((xy[i]-t[k,0,:2])*n[k,:2]).sum(axis=1)/n[k,2])
    return z


def check(model):
    scene=json.loads((model/"scene.json").read_text())
    stats={}
    tri={}
    with np.load(model/"meshes.npz",allow_pickle=False) as src:
        for p in scene["parts"]:
            if p["group"]!="star":continue
            name=p["name"].removeprefix("star_")
            k=p["key"]
            v=src[k+"v"].astype(float)-(X,Y,Z)
            f=src[k+"f"]
            tri[name]=v[f]
            if name in {"plinth","axis","arches","courses","relief"}:
                stats[name]=solid(name,v,f)
    if set(stats)!={"plinth","axis","arches","courses","relief"}:raise ValueError("Missing parts")
    if (abs(tri["axis"][:,:,2].max()-TIP)>.001 or abs(tri["arches"][:,:,2].max()-COLLAR)>.001
            or np.max(tri["relief"][:,:,1])>-.6):
        raise ValueError("Check the crown, shoulder or relief side")
    base=tri["plinth"]
    # The rings are 144-sided. Avoid the 14 mm edge bevel and the contact.
    a=np.linspace(0,2*np.pi,720,endpoint=False)
    direction=np.column_stack((np.cos(a),np.sin(a)))
    steps=[]
    for r,h in RINGS:
        z=profile(base,(r-.061)*direction,False)
        if not np.all(np.isfinite(z)) or np.max(np.abs(z-h))>.001:
            raise ValueError(f"Discontinuous ring at {r}")
        steps.append((r,round(float(z.min()),5),round(float(z.max()),5)))
    circles=[]
    arches=np.concatenate([tri["arches"],tri["courses"]])
    for r in (2.58,2.76,2.906,3.06,3.22):
        xy=direction*r
        z=profile(base,xy,False)
        gap=profile(arches,xy,True)-z
        sectors=np.min(gap.reshape((4,-1)),axis=1)
        if not np.all(np.isfinite(z)) or not np.all(np.isfinite(sectors)) or sectors.min()<2.16:
            raise ValueError(f"Missing arch or insufficient headroom at {r}")
        circles.append(dict(radius_m=r,min_by_quadrant_m=sectors.round(5).tolist()))
    pole=(scene["metadata"].get("hall_grove") or {}).get("pole",MAST)
    near=min(LineString(lane["points"]).distance(Point(*pole[:2]))-lane["width"]/2
             for lane in scene["lanes"])
    if near<2.5:raise ValueError("Mast too close to traffic")
    return dict(source_sha256=sha256((model/"meshes.npz").read_bytes()).hexdigest(),
                closed_parts=stats,step_r_min_max_m=steps,headroom=circles,
                mast_to_closest_lane_edge_m=round(near,4),
                angular_samples_per_circle=len(a),samples=len(a)*(len(circles)+len(steps)))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("model",type=Path)
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    report=check(args.model)
    with args.out.open("x") as f:json.dump(report,f,indent=2)
    print(report["samples"],"samples",report["headroom"][-1],report["mast_to_closest_lane_edge_m"])
