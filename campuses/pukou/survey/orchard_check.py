"""Independent tread, lobby and facade checks on the assembled geometry."""
import argparse
from pathlib import Path
from hashlib import sha256
from math import sin,cos
import json
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from dining_check import grid,opened
from yu_check import sameplane
from plaza_check import sample
from frame import dump
import orchard as o


def meshes(items,data,group):
    parts,mats={},{}
    for part in items:
        if part["group"]!=group:continue
        k,name=part["key"],part["name"]
        v=data[k+"v"].astype(float)
        f=data[k+"f"]
        col=data[k+"m"]
        if part["instances"]:
            def world(x,y,z,a,scale):
                turn=np.array([[cos(a),sin(a),0.],[-sin(a),cos(a),0.],[0.,0.,1.]])
                return (v@turn*scale+[x,y,z])[f]
            parts[name]=np.concatenate([world(*q) for q in part["instances"]])
            mats[name]=np.tile(col,len(part["instances"]))
        else:parts[name]=v[f];mats[name]=col
    return parts,mats


def entrance(tri,apron,index):
    cy,z,top=o.ANNEX[index]
    floor=tri[tri[:,:,2].max(1)<z+.059]
    t=np.concatenate((floor,apron))
    n=0
    tread,rise,width=o.FLIGHTS[index]
    for k in range(o.STEPS):
        half=(o.DOOR if k==o.STEPS-1 else width)*.5-.064
        for side in (-1,1):
            xy=grid([o.bottom(index)-k*tread+side*.072],cy+np.linspace(-half,half,101))
            design=z-(o.STEPS-k-(side<0))*rise
            sample(t,xy,design,"tread",.034 if k==0 and side>0 else .0011)
            n+=len(xy)
    xy=grid(np.linspace(o.FRONT+tread-.048,o.FRONT+.021,71),cy+np.linspace(-2.171,2.171,95))
    values=sample(floor,xy,z,"landing",.004)
    hall=grid(np.linspace(o.FRONT-7.312,o.FRONT-.013,293),
              cy+np.r_[np.linspace(-1.328,-.169,47),np.linspace(.169,1.328,47)])
    interior=sample(floor,hall,z,"lobby",.004)
    clearance=opened(tri,hall,z,"inside openings",2.01)
    return dict(riser_samples=n,landing_samples=len(xy),
                maximum_error_m=float(abs(np.r_[values,interior]-z).max()),**clearance)


def check(model):
    path=model/"scene.json"
    scene=json.loads(path.read_text())
    if scene["metadata"]["orchard"]!=json.loads(json.dumps(o.META)):
        raise ValueError("Orchard parameters have changed. Assemble again.")
    items=scene["parts"]
    stats=dict(scene_sha256=sha256(path.read_bytes()).hexdigest())
    with np.load(model/"meshes.npz",allow_pickle=False) as data:
        k=next(p["key"] for p in items if p["name"]=="land_walkways")
        v=data[k+"v"].astype(float)[data[k+"f"]]
        apron=v[(v[:,:,0].max(1)>-424)&(v[:,:,0].min(1)<-416)]
        for i in o.ANNEX:
            key=f"lobby{i}"
            parts,mats=meshes(items,data,key)
            tri=np.concatenate(list(parts.values()))
            report=entrance(tri,apron,i)
            total,overdraw=sameplane(parts,mats)
            if overdraw:raise ValueError((key,len(overdraw),overdraw[:3]))
            stats[key]=dict(facets_checked=total,**report)
        for i,(x,y,roof) in o.BLOCKS.items():
            key=f"home{i}"
            group=[p for p in items if p["group"]==key]
            for item in group:
                if item["name"].split("_",1)[1].startswith(("room","tiled_head","condenser")):
                    if not item["instances"]:raise ValueError("Unplaced module "+item["name"])
            bays=sum(len(p["instances"]) for p in group if p["name"].startswith(key+"_room"))
            covers=next(len(p["instances"]) for p in group if p["name"]==key+"_tiled_head")
            assert bays==covers==14
            parts,mats=meshes(items,data,key)
            orientation=np.array([[o.C,-o.S,0.],[o.S,o.C,0.],[0.,0.,1.]])
            local={k:(a-[x,y,roof])@orientation for k,a in parts.items()}
            for label,tri in local.items():
                if np.any(abs(tri)>[28.25,9.14,22.56]):raise ValueError("Outlier "+label)
            parapet=local[key+"_wings"].reshape(-1,3)
            assert abs(parapet[:,2].max())<.00005
            contour=parapet[abs(parapet[:,2])<.00005,:2]
            delta=[np.linalg.norm(contour-p,axis=1).min() for p in o.outline(i)]
            if max(delta)>.051:raise ValueError(("wrong gable",i,delta))
            total,overdraw=sameplane(local,mats)
            if overdraw:raise ValueError((key,len(overdraw),overdraw[:3]))
            stats[key]=dict(bays=bays,facets_checked=total,maximum_coping_offset_m=float(max(delta)))
    return stats


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("model",type=Path)
    ap.add_argument("report",type=Path)
    args=ap.parse_args()
    record=check(args.model)
    dump(args.report,record)
    print(record)
