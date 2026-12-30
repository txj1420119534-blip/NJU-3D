"""Intersect installed furniture meshes with architectural shells in bpy.

This is a triangle contact test. It cannot prove freedom from containment
or replace a test with a person in the space. The height filter removes
the first centimetre of contact at each floor.
"""
import argparse
import json
from hashlib import sha256
from pathlib import Path
from math import cos,sin
from itertools import combinations
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree


def move(xyz,instance):
    x,y,z,a,k=instance
    return (xyz*k)@np.array([[cos(a),sin(a),0.],[-sin(a),cos(a),0.],[0.,0.,1.]])+[x,y,z]


def tree(tri):
    ids=np.arange(len(tri)*3).reshape(-1,3)
    return BVHTree.FromPolygons(tri.reshape(-1,3).tolist(),ids.tolist(),all_triangles=True)


def detect(root,key,base,components,fixtures):
    data=json.loads((root/"scene.json").read_text())
    mesh=root/"meshes.npz"
    trace=[]
    seen={}
    with np.load(mesh,allow_pickle=False) as src:
        static={}
        moving={}
        for p in data["parts"]:
            if p["group"]!=key:continue
            tag=p["name"][len(key)+1:]
            block=tag in components or (tag.endswith("_glazing") and tag.rsplit("_",2)[0] in components)
            if not block and tag not in fixtures:continue
            code=p["key"]
            xyz,faces=src[code+"v"].astype(float),src[code+"f"]
            seen[tag]=max(1,len(p["instances"]))
            if block:
                if p["instances"]:raise ValueError("shell must be static")
                tri=xyz[faces]
                static[tag]=tri[tri[:,:,2].max(axis=1)>base+.01]
            else:
                if not p["instances"]:raise ValueError("missing placement "+tag)
                for i,pos in enumerate(p["instances"]):
                    moving[(tag,i)]=move(xyz,pos)[faces]
    missing=set(components+fixtures)-seen.keys()
    if missing:raise ValueError("missing fixtures or walls "+str(missing))
    all_parts={**static,**moving}
    trees={k:tree(q) for k,q in all_parts.items() if len(q)}
    pairs=0
    for a,b in combinations(trees,2):
        if a not in moving and b not in moving:continue
        if a in moving and b in moving and {a[0],b[0]}=={"mesh","badminton"} and a[1]==b[1]:
            continue
        pairs+=1
        hits=trees[a].overlap(trees[b])
        if hits:
            u=[i for i,j in hits];v=[j for i,j in hits]
            lo=np.maximum(all_parts[a][u].min(axis=1),all_parts[b][v].min(axis=1))
            hi=np.minimum(all_parts[a][u].max(axis=1),all_parts[b][v].max(axis=1))
            trace.append([a,b,len(hits),lo.min(axis=0).round(4).tolist(),hi.max(axis=0).round(4).tolist()])
    return dict(asset=key,sha256=sha256(mesh.read_bytes()).hexdigest(),floor_z=base,
                static_parts=len(static),placed=len(moving),pairs=pairs,contacts=trace)


if __name__=="__main__":
    cmd=argparse.ArgumentParser()
    cmd.add_argument("root",type=Path)
    cmd.add_argument("out",type=Path)
    args=cmd.parse_args()
    gym=json.loads((args.root/"scene.json").read_text())["metadata"]["gym"]
    doc=detect(args.root,"gym",gym[2]+gym[9],
               ["walls","mullions","wings","gym_floor","forecourt","canopy","plant",
                "interior","fitness","changing"],
               ["badminton","mesh","pingpong","ac","benches","weight_rack"])
    with args.out.open("x") as f:json.dump(doc,f,indent=2)
    print(doc["placed"],doc["pairs"],len(doc["contacts"]),doc["contacts"][:2])
    if doc["contacts"]:raise SystemExit("Check fixture contacts")
