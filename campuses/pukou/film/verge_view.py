"""Projected footprint and first-surface tests for the two moving glances.

A turn deliberately takes the camera away from the monument. Outside the
specified interval only the first crop is recorded. A projection test is
independent of intervening branches, other parts of the star, and vehicles.
Report those separately for the metal crown and four raised figures.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from meridian_check import geometry,clearance,distances,rays


def intervals(items,origin):
    # Keep the metre limits and material names of runs under review.
    data=[]
    for i,j,s,mat,error in items:
        if not data or i+origin>data[-1]["last"]+1:
            data.append(dict(first=i+origin,start_m=s,materials=set(),rays=0))
        segment=data[-1]
        segment.update(last=i+origin,end_m=s)
        segment["materials"].add(mat)
        segment["rays"]+=1
    for segment in data:segment["materials"]=sorted(segment["materials"])
    return data


def inspect(cpu,root,scene,points,doc):
    result=[]
    for shot in doc["shots"]:
        name=shot["key"]
        if name not in ("AvenueWalk","StarReturn","Arrival"):continue
        i=shot["first"]
        rows=np.asarray(doc["frames"][i:i+shot["count"]])
        s=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(rows[:,:2],axis=0),axis=1))]
        start,end,horizon=(32.,62.,76.) if name=="StarReturn" else (320.,374.2,403.)
        if len(rows)!=shot["count"] or s[-1]<horizon or not np.isfinite(rows).all():
            raise ValueError("Incomplete pass")
        lo,hi,stop=s.searchsorted((start,end,horizon))
        view=rows[lo:hi]
        edges=clearance(rows[lo:stop],points["full"])
        cut=np.flatnonzero(edges<0.)
        margin={k:distances(view,p,s[lo:hi]) for k,p in points.items() if k!="full"}
        blocked=rays(cpu,root,scene,view,s[lo:hi],margin)
        for v in blocked.values():v["review"]=intervals(v["review"],int(lo))
        result.append(dict(key=name,range_m=[start,end],first=int(lo),samples=len(view),
                min_margin=round(float(edges[:len(view)].min()),5),
                last_before_crop_m=round(float(s[lo+cut[0]-1]),3) if len(cut) and cut[0]>0 else None,
                crop_before_m=horizon,projection=margin,visibility=blocked))
    if not result:raise ValueError("Missing walk")
    return result


def report(engine,root,route):
    payload=(root/"scene.json").read_bytes()
    scene=json.loads(payload)
    shapes=geometry(root,scene)
    camera=scene["cameras"]["Star"]
    still=np.array([[*camera["eye"],*camera["target"],camera["lens"]]])
    static={k:distances(still,p,[0.])["initial_margin"] for k,p in shapes.items()}
    doc=json.loads(route.read_text())
    return dict(scene_sha256=sha256(payload).hexdigest(),route_sha256=sha256(route.read_bytes()).hexdigest(),
                fps=doc["fps"],ratio="16:9",Star=static,
                shots=inspect(engine,root,scene,shapes,doc))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    for key in ("cpu","model","route","out"):p.add_argument(key,type=Path)
    args=p.parse_args()
    out=report(args.cpu,args.model,args.route)
    with args.out.open("x") as f:json.dump(out,f,allow_nan=False,indent=2)
    print("Star",out["Star"])
    for row in out["shots"]:
        print(row["key"],row["min_margin"],row["last_before_crop_m"],
              {k:sum(q["rays"] for q in v["review"]) for k,v in row["visibility"].items()})
