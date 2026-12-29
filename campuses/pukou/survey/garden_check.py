"""Check the emitted monument, the tip centres and the terrain underneath."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from math import sin,cos

import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from monument_check import profile,solid
import century as t
import lawn as s


def check(model):
    path=model/"scene.json"
    scene=json.loads(path.read_text())
    meta=scene["metadata"]["garden"]
    era=meta["era"]
    if meta!=json.loads(json.dumps(s.metadata(era))):raise ValueError("Stale garden settings")
    x,y,z,a=s.BUST[era]
    if len([q for q in scene["barriers"] if q[0]=="gardenStone"])!=1:
        raise ValueError("Expect one monument footprint")
    info=dict(era=era,scene_sha256=sha256(path.read_bytes()).hexdigest())
    palette=[m["name"] for m in scene["materials"]]
    used=set()
    relief=[]
    surfaces=[]
    roof=[]
    with np.load(model/"meshes.npz",allow_pickle=False) as data:
        for p in scene["parts"]:
            if p["group"] not in ("century","gardenStone","land","hill"):continue
            if p["name"] not in ("land_terrain","hill_rise") and p["group"] in ("land","hill"):continue
            k=p["key"]
            v=data[k+"v"].astype(float)
            f=data[k+"f"]
            if p["group"]=="century":
                if p["name"]=="century_canopy":roof=v
                continue
            if p["group"]=="gardenStone":
                used.update(palette[j] for j in np.unique(data[k+"m"]))
                if p["name"].endswith("body") and era!="covered":
                    info["body"]=solid("body",v,f)
                if p["name"].endswith("body") and era=="covered":
                    cloth=v
                relief.append(v)
                continue
            faces=v[f]
            crop=((faces[:,:,0].min(1)<x+2)&(faces[:,:,0].max(1)>x-2)&
                  (faces[:,:,1].min(1)<y+2)&(faces[:,:,1].max(1)>y-2))
            surfaces.append(faces[crop])
    # The end of each terminal ridge has a decorative knob. Project the
    # nominal six centres and check each knob's upper and lower poles.
    tips=[]
    for u in (0.,t.B):
        for j,k in ((-1,-1),(-1,1),(1,1)):
            dx,dy=(1 if not u else -1)*3.142963*j,(1 if not u else -1)*3.142963*k
            tips.append((*t.place(u+dx,-u+dy),16.17436))
    delta=[np.linalg.norm(roof-q-[0.,0.,dz],axis=1).min() for q in tips for dz in (-.069,.069)]
    if max(delta)>.00016:raise ValueError(("Missing roof tips",delta))
    info["tip_pole_error_range_m"]=[round(float(k),5) for k in (min(delta),max(delta))]
    kinds={"cast_oxide":"formal","porphyry":"2018","cloth_cool":"covered"}
    active=[v for k,v in kinds.items() if k in used]
    if active!=[era if era in ("covered","2018") else "formal"]:
        raise ValueError((era,"mixed epochs",used))
    xyz=np.concatenate(relief)
    local=(xyz-[x,y,z])@np.array([[cos(a),-sin(a),0.],[sin(a),cos(a),0.],[0.,0.,1.]])
    if abs(local[:,:2]).max()>1.28:raise ValueError("Detached component")
    if active==["formal"] and abs(local[:,2].max()-s.HIGH)>.002:
        raise ValueError("Crown height")
    uv=np.array([(u,v) for u in np.linspace(-.703,.703,13)
                       for v in np.linspace(-.644,.644,13)])
    xy=uv@np.array([[cos(a),sin(a)],[-sin(a),cos(a)]])+[x,y]
    ground=profile(np.concatenate(surfaces),xy,False)
    above=z-ground
    if not np.isfinite(above).all():raise ValueError("Missing soil")
    if active==["formal"] and (min(above)<.037 or max(above)>.638):
        raise ValueError(("Plinth underside",min(above),max(above)))
    if active==["2018"] and not np.all(abs(above)<.16):
        raise ValueError(("Verify stone contact",min(above),max(above)))
    if era=="covered":
        # Panel corners are emitted separately. Count the undirected
        # edges after welding duplicate coordinates, excluding the rocks.
        from collections import Counter
        corners,idx=np.unique(cloth,axis=0,return_inverse=True)
        edges=Counter()
        for quad in idx.reshape(-1,4):
            edges.update(tuple(sorted(pair)) for pair in zip(quad,np.roll(quad,1)))
        boundary={i for pair,n in edges.items() if n==1 for i in pair}
        if len(boundary)!=2*(47+38):raise ValueError("Open interior cloth edge")
        q=corners[sorted(boundary)]
        lift=q[:,2]-profile(np.concatenate(surfaces),q[:,:2],False)
        if not np.all((-0.011<lift)&(lift<-.007)):raise ValueError("Floating corner")
        info["cloth_contact_points"]=len(lift)
    info.update(samples=len(uv),above_terrain_m=[round(float(k),4) for k in (min(above),max(above))],
                height_above_origin_m=round(float(local[:,2].max()),4))
    return info


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("model",type=Path)
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    result=check(args.model)
    dump(args.out,result)
    print(result)
