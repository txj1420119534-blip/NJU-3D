"""Quantify how long the star stays framed on a continuous approach.

Image margins test geometry in the 16:9 gate. Five separate centre rays
test line of sight on the actual expanded campus at the original eye
positions. Neither check alone guarantees a fully unobstructed silhouette.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/"survey")]
from framing import probes,WIDTH,HEIGHT
from aster import X,Y,Z,TIP


def geometry(root,scene):
    parts={}
    with np.load(root/"meshes.npz",allow_pickle=False) as src:
        for part in scene["parts"]:
            if part["group"]!="star":continue
            key=part["name"].removeprefix("star_")
            if key in {"plinth","axis","arches","relief","courses"}:
                parts[key]=src[part["key"]+"v"]
    if set(parts)!={"plinth","axis","arches","relief","courses"}:raise ValueError(parts.keys())
    return dict(full=np.vstack(list(parts.values())),summit=parts["axis"][parts["axis"][:,2]>Z+TIP-.04],
                inscription=parts["relief"])


def unit(x):
    return x/np.linalg.norm(x,axis=1)[:,None]


def clearance(rows,points):
    eye=rows[:,:3]
    forward=unit(rows[:,3:6]-eye)
    right=unit(np.cross(forward,[0.,0.,1.]))
    top=np.cross(right,forward)
    margin=[]
    for i in range(len(rows)):
        p=points-eye[i]
        d=p@forward[i]
        if d.min()<=0.:
            margin.append(-1.)
            continue
        x=np.abs((p@right[i])/d)
        y=np.abs((p@top[i])/d)
        margin.append(.5-rows[i,6]/36.*max(x.max(),y.max()*16./9.))
    return np.asarray(margin)


def distances(rows,points,s):
    edge=clearance(rows,points)
    def first(threshold):
        bad=np.flatnonzero(edge<threshold)
        if not len(bad):return None
        k=bad[0]
        return dict(frame=int(k),metres=round(float(s[k]),4))
    return dict(vertices=len(points),initial_margin=round(float(edge[0]),5),
                below_four_percent=first(.04),first_cut=first(0.))


def rays(cpu,root,scene,rows,s,margins):
    points=dict(summit=[(X,Y,Z+TIP-.123)],
                inscription=[(X,Y-.656,Z+4.614-j*.681) for j in range(4)])
    jobs=[]
    readings=[]
    for key,targets in points.items():
        count=(margins[key]["first_cut"] or dict(frame=len(rows)))["frame"]
        for i,eye in enumerate(rows[:count,:3]):
            for j,xyz in enumerate(targets):
                jobs.append((key,i,eye,xyz,22.))
                readings.append((key,i,j,np.linalg.norm(xyz-eye)))
    with tempfile.TemporaryDirectory() as d:
        _,ranges,materials=probes(cpu,root/"scene.pk4",jobs,Path(d))
    result={k:dict(rays=0,max_error_m=0.,incident_materials=set(),review=[]) for k in points}
    for k,(key,i,j,expected) in enumerate(readings):
        row=result[key]
        row["rays"]+=1
        distance=float(ranges[k,HEIGHT//2,WIDTH//2])
        idx=materials[k,HEIGHT//2,WIDTH//2]
        mat=scene["materials"][idx]["name"] if idx>=0 else "miss"
        row["incident_materials"].add(mat)
        error=round(abs(float(expected)-distance),4)
        row["max_error_m"]=max(row["max_error_m"],error)
        choices={"brushed","rail","chrome"} if key=="summit" else {"alabaster","pearl"}
        if error>(.25 if key=="summit" else .113) or mat not in choices:
            row["review"].append([i,j,round(float(s[i]),3),mat,error])
    for row in result.values():row["incident_materials"]=sorted(row["incident_materials"])
    return result


def report(engine,root,route):
    source=(root/"scene.json").read_bytes()
    scene=json.loads(source)
    doc=json.loads(route.read_text())
    shot=next(b for b in doc["shots"] if b["key"]=="StarWalk")
    rows=np.array(doc["frames"][shot["first"]:shot["first"]+shot["count"]])
    s=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(rows[:,:2],axis=0),axis=1))]
    if len(rows)!=shot["count"] or len(rows)<2 or s[-1]<35.:raise ValueError("Incomplete traverse")
    margins={k:distances(rows,p,s) for k,p in geometry(root,scene).items()}
    sight=rays(engine,root,scene,rows,s,margins)
    return dict(scene_sha256=sha256(source).hexdigest(),route_sha256=sha256(route.read_bytes()).hexdigest(),
                fps=doc["fps"],samples=len(rows),ratio="16:9",margins=margins,visibility=sight)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for k in ("cpu","model","route","out"):parser.add_argument(k,type=Path)
    args=parser.parse_args()
    data=report(args.cpu,args.model,args.route)
    with args.out.open("x") as f:json.dump(data,f,allow_nan=False,indent=2)
    for name,row in data["margins"].items():print(name,row["first_cut"])
    for key,row in data["visibility"].items():print(key,row["rays"],"for review",len(row["review"]))
    if any(row["review"] for row in data["visibility"].values()):
        raise SystemExit("Inspect the first mesh contacts")
