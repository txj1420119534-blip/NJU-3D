"""Index references for 128 m trial streaming cells in East/North coordinates.

The index uses the actual GLB nodes. Large meshes retain one reference in
the resident list. This script does not cut terrain, add UVs, produce new
geometry, or run a game engine. A reference can touch more than one cell.
"""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from math import floor,cos,sin
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE/"survey")]
from glbcheck import open_glb,array,matrix,check
from engines import GLTF
from frame import grid,dump,load

STEP=128


def tile(x,y,*unused):
    return (floor(x/STEP),floor(y/STEP))


def span(bounds):
    a,b=tile(*bounds[0]),tile(*bounds[1])
    for i in range(a[0],b[0]+1):
        for j in range(a[1],b[1]+1):yield (i,j)


def collision_bounds(box):
    angle=box["zRotationRad"]
    c,s=abs(cos(angle)),abs(sin(angle))
    x,y,z=box["size"]
    extent=np.array((c*x+s*y,s*x+c*y,z))*.5
    center=np.asarray(box["center"])
    return np.asarray([center-extent,center+extent])


def mesh_extent(points,transform):
    lo=np.full(3,np.inf);hi=-lo.copy()
    m=GLTF.T@transform[:3,:3]
    t=GLTF.T@transform[:3,3]
    for stream in points:
        for a in range(0,len(stream),65536):
            subset=stream[a:a+65536]@m.T+t
            lo=np.minimum(lo,subset.min(axis=0))
            hi=np.maximum(hi,subset.max(axis=0))
    return np.asarray([lo,hi]),t


def index(root):
    manifest=root/"manifest.json"
    meta=load(manifest)
    records=meta["assets"]
    by_id={a["id"]:k for k,a in records.items()}
    obj,data=open_glb(root/"Pukou.glb")
    points=[[array(obj,data,p["attributes"]["POSITION"]) for p in pset["primitives"]]
            for pset in obj["meshes"]]
    nodes=obj["nodes"]
    stack=[(n,np.eye(4),None) for n in obj["scenes"][obj.get("scene",0)]["nodes"]]
    objects=[]
    cases=[]
    entries=defaultdict(lambda:dict(nodes=[],collision=[],roots=[]))
    resident=[]
    visited=set()
    sizes=defaultdict(list)

    def entry(token,idx,bounds):
        low,high=tile(*bounds[0]),tile(*bounds[1])
        # Never expand a district terrain tile across thousands of cells.
        if (1+high[0]-low[0])*(1+high[1]-low[1])>64:
            if token!="nodes":raise ValueError("Unexpected global collision")
            resident.append(idx)
            return
        for at in span(bounds):entries[at][token].append(idx)

    while stack:
        k,base,group=stack.pop()
        check(k not in visited,"Repeated GLB traversal")
        visited.add(k)
        node=nodes[k];world=base@matrix(node)
        name=node.get("name","")
        if name in by_id:
            group=by_id[name]
            p=tile(*(GLTF.T@world[:3,3]))
            check(tuple(records[group]["tile"])==p,"Root pivot mismatch")
            entries[p]["roots"].append(group)
        stack.extend((child,world,group) for child in node.get("children",[]))
        if "mesh" not in node:continue
        check(group in records,"Mesh missing its asset")
        b,t=mesh_extent(points[node["mesh"]],world)
        sizes[group].append(b)
        entry("nodes",len(objects),b)
        objects.append(dict(asset=group,node=k,name=name,mesh=node["mesh"],pivotTile=tile(*t),
                            bounds=np.round(b,6).tolist()))
    check(len(visited)==len(nodes),"Orphans")
    maximum=0.
    for key,a in records.items():
        arr=np.asarray(sizes[key])
        check(len(arr)==a["meshes"],"Instance count")
        full=np.asarray([arr[:,0].min(axis=0),arr[:,1].max(axis=0)])
        maximum=max(maximum,float(np.max(np.abs(full-a["bounds"]))))
        for i,c in enumerate(a["collision"]):
            b=collision_bounds(c)
            entry("collision",len(cases),b)
            cases.append(dict(asset=key,index=i,bounds=np.round(b,6).tolist()))
    check(maximum<.001,"Per-asset bounds differ")
    check(len(by_id)==sum(len(t["roots"]) for t in entries.values()),"Missing root assignment")
    return dict(cell_m=STEP,projection=meta["gridCRS"],origin=meta["gridOrigin"],
                manifestSha256=sha256(manifest.read_bytes()).hexdigest(),assemblySha256=meta["glbHash"],
                maxWorldBoundsError_m=maximum,
                note="Node indices in Pukou.glb. Refs address the records below. No triangle cutting.",
                nodes=objects,collision=cases,resident=resident,
                cells=[dict(x=x,y=y,**data) for (x,y),data in sorted(entries.items())])


def travel(index,route):
    cells={(t["x"],t["y"]):t for t in index["cells"]}
    results=[]
    for shot in route["shots"]:
        positions=route["frames"][shot["first"]:shot["first"]+shot["count"]]
        previous=None;current=set();current_boxes=set()
        changes=[]
        for i,p in enumerate(positions):
            loc=tile(*grid(*p[:2]))
            if loc==previous:continue
            wanted=set(index["resident"]);collision=set()
            for x in range(loc[0]-1,loc[0]+2):
                for y in range(loc[1]-1,loc[1]+2):
                    desc=cells.get((x,y))
                    if desc:
                        wanted.update(desc["nodes"])
                        collision.update(desc["collision"])
            # Compare the 3x3 references with actual near-camera envelopes.
            # Test the entire current cell, dilated by 32 m in every direction.
            lo=np.array(loc)*STEP-32;hi=lo+STEP+64
            for group,collection in (("nodes",wanted),("collision",collision)):
                b=np.asarray([r["bounds"] for r in index[group]])
                if not len(b):continue
                hits=(np.all(b[:,0,:2]<=hi,axis=1)&np.all(b[:,1,:2]>=lo,axis=1))
                check(set(np.flatnonzero(hits))<=collection,"Missing neighbour near the route")
            changes.append(dict(frame=i+shot["first"],tile=loc,
                                add=len(wanted-current),drop=len(current-wanted),members=len(wanted),
                                collisionAdd=len(collision-current_boxes),
                                collisionDrop=len(current_boxes-collision)))
            current=wanted;current_boxes=collision;previous=loc
        results.append(dict(key=shot["key"],changes=changes))
    return results


def main():
    p=argparse.ArgumentParser()
    p.add_argument("exchange",type=Path)
    p.add_argument("out",type=Path)
    p.add_argument("--routes",nargs="+",type=Path,default=[])
    args=p.parse_args()
    data=index(args.exchange)
    data["travel"]={f.stem:travel(data,load(f)) for f in args.routes}
    dump(args.out,data)
    print({k:len(data[k]) for k in ("nodes","cells","resident","collision")})
    print("Switches including initial cells",sum(len(r["changes"]) for records in data["travel"].values()
                                                 for r in records))


if __name__=="__main__":
    main()
