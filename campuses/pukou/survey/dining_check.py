"""Verify actual treads, support, finishes and overhead surfaces of Dining Hall 15.

The camera path is independently tested by film/stride.py. None of these
construction checks asserts a survey or compliance with a building code.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from monument_check import solid,profile
from plaza_check import sample
from yu_check import sameplane
import dining as s


def frame(v):
    return (v.astype(float)-[s.X,s.Y,s.Z])@np.array([[s.C,-s.S,0.],[s.S,s.C,0.],[0.,0.,1.]])


def meal_frame(v):
    return frame(v)-[s.DX,s.DY,0.]


def grid(x,y):
    return np.stack(np.meshgrid(x,y),axis=-1).reshape(-1,2)


def opened(t,xy,z,label,minimum):
    """Vertical clearance with any ceiling or solid obstructing it."""
    h=profile(t[t[:,:,2].min(1)>z+.03],xy,True)
    delta=h-z
    if delta.min()<minimum or not np.isfinite(delta).all():
        index=np.argmin(np.where(np.isfinite(delta),delta,-np.inf))
        raise ValueError(f"{label} {xy[index]} obstruction or missing ceiling {delta[index]}")
    return dict(samples=len(xy),head_m=round(float(delta.min()),5),highest_m=round(float(delta.max()),5))


def check(model):
    path=model/"scene.json"
    scene=json.loads(path.read_text())
    if scene["metadata"]["dining"]!=json.loads(json.dumps(s.META)):
        raise ValueError("Inconsistent navigation heights")
    report=dict(scene_sha256=sha256(path.read_bytes()).hexdigest())
    parts,mats={},{}
    count=0
    loose=[]
    road=[]
    tables=[]
    with np.load(model/"meshes.npz",allow_pickle=False) as data:
        for part in scene["parts"]:
            k=part["key"]
            # P26 added a full-width Jinling deck above the generic lane.
            if part["name"] in ("land_tracks","land_walkways","land_terrain","jinling_avenue"):
                t=meal_frame(data[k+"v"])[data[k+"f"]]
                lo,hi=t.min(1),t.max(1)
                road.append(t[(lo[:,0]<s.PEDESTRIAN+.72)&(hi[:,0]>s.PEDESTRIAN-8.)&
                              (lo[:,1]<36)&(hi[:,1]>-36)])
            if part["group"]!="dining15":continue
            label=part["name"].removeprefix("dining15_")
            f,v=data[k+"f"],data[k+"v"]
            count+=len(f)*max(len(part["instances"]),1)
            if part["instances"]:
                if not label.startswith(("table","square_light","stall")):continue
                for x,y,z,a,b in part["instances"]:
                    sin,cos=np.sin(a)*b,np.cos(a)*b
                    m=np.array([[cos,sin,0.],[-sin,cos,0.],[0.,0.,b]])
                    t=meal_frame(v@m+[x,y,z])[f]
                    loose.append(t)
                    if label.startswith("table"):tables.append(t)
                continue
            v=meal_frame(v)
            parts[label]=v[f]
            mats[label]=data[k+"m"]
            if label in ("stone_steps","porch","forecourt","delivery"):report[label]=solid(label,v,f)
    report["triangles"]=count
    n,alarms=sameplane(parts,mats)
    if alarms:raise ValueError(alarms[:5])
    report["plane_triangles"]=n
    approach=np.concatenate([parts[k] for k in ("stone_steps","porch","forecourt")])
    treads=0
    for lo,hi in s.BANDS:
        y=np.linspace(lo+.18,hi-.18,53)
        for j in range(s.RISERS):
            x=s.TOE+j*s.GO
            for k,dx in enumerate((-.016,.016)):
                xy=grid(x+dx,y)
                sample(approach,xy,s.RISE*(j+k),"stone step",.001)
                treads+=len(xy)
        xy=grid([s.HEAD+s.GO+dx for dx in (-.018,.018)],y)
        sample(approach,xy,s.TOP,"upper landing",.001)
        treads+=len(xy)
    report["front_tread_and_landing"]=treads
    splay=grid(np.linspace(s.PEDESTRIAN-.53,s.PEDESTRIAN+.53,42),np.linspace(-26.18,26.18,163))
    h=sample(np.concatenate([*road,parts["forecourt"]]),splay,0.,"Jinling Avenue",.053)
    report["junction"]=dict(samples=len(h),low_m=round(float(h.min()),5),high_m=round(float(h.max()),5))
    if "jinling" in scene["assets"]:
        seam=grid([s.PEDESTRIAN-.009,s.PEDESTRIAN+.009],np.linspace(-35.609,35.26,823))
        sample(np.concatenate([*road,parts["forecourt"]]),seam,0.,"Jinling deck seam",.001)
        report["seam_samples"]=len(seam)
    service=parts["delivery"]
    service=service[service[:,:,2].max(1)<s.TOP+.01]
    for j in range(10):
        for k,dy in enumerate((-.014,.014)):
            xy=grid(41.36+np.linspace(-2.39,2.39,37),-s.HALF-4.717+.3193*j+dy)
            sample(service,xy,s.RISE*(j+k),"service step",.001)
    report["service_tread"]=740
    interior=np.concatenate([*parts.values(),*loose])
    usable=interior[interior[:,:,2].max(1)<s.TOP+.05]
    def floor(xy,label):
        z=sample(usable,xy,s.TOP,label,.019)
        if z.min()<s.TOP-.002:raise ValueError(label+" sink")
        return len(xy)
    # Keep the central 1.68 m clear through the opened door and its pulls.
    # Floor support is checked over a wider swath, including the two jambs.
    u=grid(np.linspace(-5.433,21.443,486),np.linspace(-1.342,1.342,49))
    report["central_floor"]=floor(u,"central axis")
    for x,lo,hi,y,label in ((10.45,-.732,.732,20.968,"cross"),
                            (19.923,-1.269,1.329,19.316,"queue")):
        v=grid(x+np.linspace(lo,hi,25),np.linspace(-y,y,401))
        report[label+"_floor"]=floor(v,label)
        report[label]=opened(interior,v,s.TOP,label,2.34)
    report["entrance"]=opened(interior,grid(np.linspace(s.DOOR-.17,21.44,521),
                              np.linspace(-.84,.84,47)),s.TOP,"entrance",2.34)
    feet=np.array([t[:,:,2].min() for t in tables])
    if len(feet)!=48 or np.max(abs(feet-s.TOP))>.037:raise ValueError(f"Table supports {feet}")
    report["table_units"]=len(feet)
    return report


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("model",type=Path)
    ap.add_argument("out",type=Path)
    a=ap.parse_args()
    result=check(a.model)
    with a.out.open("x") as stream:json.dump(result,stream,indent=2)
    print(json.dumps(result))
