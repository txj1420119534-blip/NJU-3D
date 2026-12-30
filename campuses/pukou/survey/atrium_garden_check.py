"""Conservative plan clearances of the instance hulls exported at the west court."""
import argparse
from hashlib import sha256
import json
from math import degrees
from pathlib import Path
import sys
import numpy as np
import shapely as sh
from shapely import affinity

sys.path.insert(0,str(Path(__file__).resolve().parent))
import octagon as o
import plaza as s


def buildings():
    octagon=sh.union_all([sh.Polygon(o.chamber(i,o.CELL)) for i in range(4)]+[
        sh.box(-o.M,-o.M,o.M,o.M),sh.box(o.SOUTH_END,-o.M,-3*o.M,0),
        sh.box(3*o.M,0,o.NORTH_END,o.M)])
    return sh.union_all([affinity.translate(octagon,o.U,o.V),
                         sh.box(0.,13.,33.821,78.813),sh.box(69.08,-7.948,87.482,33.545),
                         sh.box(79.468,33.545,97.041,78.025)])


def clearance(footprint,xy,instances):
    # Project the entire crown including twigs, and test edges as well as
    # vertices. A convex hull overestimates the extent of a real crown.
    hull=sh.convex_hull(sh.multipoints(xy))
    for x,y,z,yaw,k in instances:
        u,v=s.local(x,y)
        if not (33.821<u<79.468 and 10.<v<85.):continue
        t=affinity.scale(hull,k,k,origin=(0.,0.))
        t=affinity.rotate(t,degrees(yaw-s.ANGLE),origin=(0.,0.))
        dist=affinity.translate(t,u,v).distance(footprint)
        yield tuple(round(q,5) for q in (u,v,k,dist))


def check(path):
    scene=json.loads((path/"scene.json").read_text())
    area=buildings()
    data={}
    with np.load(path/"meshes.npz",allow_pickle=False) as archive:
        for p in scene["parts"]:
            if not p["name"].startswith(("teaching_lane_tree","teaching_west_spire")):continue
            v=archive[p["key"]+"v"]
            data[p["name"]]=list(clearance(area,v[:,:2],p["instances"]))
    n=sum(len(pts) for k,pts in data.items() if k.startswith("teaching_lane_tree"))
    m=sum(map(len,data.values()))-n
    nearest=min((q for pts in data.values() for q in pts),key=lambda p:p[3])
    if n!=37 or m!=18 or nearest[3]<.20:
        raise ValueError((n,m,nearest))
    return dict(sha256=sha256((path/"meshes.npz").read_bytes()).hexdigest(),lane=n,spire=m,
                closest=nearest,uv_scale_clearance=data)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("model",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    data=check(args.model)
    with args.output.open("x") as f:json.dump(data,f,indent=2)
    print(data["lane"],data["spire"],data["closest"])
