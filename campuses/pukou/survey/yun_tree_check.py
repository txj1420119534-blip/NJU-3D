"""Lower canopy clearances, planted roots and solid footprints in the exported scene."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from monument_check import profile
from yun_check import meshes
from yun_edge_check import load,extent,range_on
from yun_lane_check import contact
import yun_trees as b


def project(t):
    return sh.MultiPoint(t[:,:,:2].reshape(-1,2)).convex_hull


def space(t,outline,ceiling):
    """Conservative vertical separation over the inflated outline.

    Include the lowest vertex of each triangle that touches or crosses
    the protected footprint even if the vertex itself lies outside it.
    """
    x,y,u,v=outline.bounds
    z=t[:,:,:2]
    mask=np.all(z.min(1)<(u+.01,v+.01),axis=1)&np.all(z.max(1)>(x-.01,y-.01),axis=1)
    if not mask.any():return None
    faces=sh.convex_hull(sh.polygons(z[mask]))
    low=t[mask][sh.intersects(outline,faces)]
    if len(low):return float(low[:,:,2].min())-ceiling
    return None


def exercise(src,scene,land,lanes):
    roots=[]
    trees=[]
    pavement=extent(lanes)
    for group in ("yunAvenue","yunPoles"):
        for k,t in meshes(src,scene,group):
            xy=t[t[:,:,2].min(axis=1)<t[:,:,2].min()+.272]
            under=xy[xy[:,:,2].min(axis=1)<t[:,:,2].min()+.003]
            heel=project(under)
            z0,z1,_=range_on(land,heel)
            base=float(t[:,:,2].min())
            roots.append((group,heel.distance(pavement),z0-base,heel.centroid.x,heel.centroid.y))
            trees.append(t)
    for k,t in meshes(src,scene,"clinicGreen"):
        if k=="shade" and t[:,:,1].max()>68.:trees.append(t)
    if (sum(q[0]=="yunPoles" for q in roots)!=6 or
            sum(q[0]=="yunAvenue" for q in roots)!=22):
        raise ValueError(("Missing planted row",len(roots)))
    for key,_,_,x,y in roots:
        if key=="yunAvenue" and sh.box(-665.,63.5,-659.,69.1).covers(sh.Point(x,y)):
            raise ValueError("Blocked path north of house 25")
    # One common convex hull per parked body, including projecting mirrors.
    targets=[]
    for key in ("yunShuttle","yunSaloon","yunBlue"):
        for k,t in meshes(src,scene,key):
            if k in ("tyre","wheel"):continue
            targets.append((key+"_"+k,project(t).buffer(.076),float(t[:,:,2].max())))
    air={}
    for name,outline,ceiling in targets:
        readings=[v for t in trees if (v:=space(t,outline,ceiling)) is not None]
        air[name]=round(min(readings),4) if readings else None
    print("Clearances",air,"closest",min(roots,key=lambda q:q[1]),
          "shallowest",min(roots,key=lambda q:q[2]),flush=True)
    if (any(v is not None and v<.08 for v in air.values()) or
            min(a[1] for a in roots)<.083 or min(a[2] for a in roots)<.04):
        raise ValueError(("Paving, cover or branches",air))
    return dict(clearance_m=air,planting={k:dict(n=len(a),paving_m=round(min(z[1] for z in a),4),
                cover_m=round(min(z[2] for z in a),4)) for k in ("yunAvenue","yunPoles")
                if (a:=[q for q in roots if q[0]==k])})


def check(root):
    raw=(root/"scene.json").read_bytes()
    scene=json.loads(raw)
    parts=load(root,scene,east=-540.)
    ground=parts["land_terrain"]
    tracks=parts["land_tracks"]
    walk=np.vstack([tracks,parts["land_walkways"]])
    car,_=contact(root,scene,tracks,"yunSaloon","vehicle_",1,.22)
    with np.load(root/"meshes.npz",allow_pickle=False) as src:
        result=exercise(src,scene,ground,walk)
    for p in scene["parts"]:
        if p["group"] in ("grove","copse","lighting","bikes","walkers","bamboo","garden","cars"):
            for x,y,*_ in p["instances"]:
                if b.within(x,y):raise ValueError(("Relocated stock",p["name"],x,y))
    return dict(source_sha256=sha256(raw).hexdigest(),saloon=car,**result)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    data=check(args.root)
    dump(args.out,data)
    print(data)
