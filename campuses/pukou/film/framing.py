"""Visibility report for fixed 16:9 perspective stations in the full campus.

Read compact poses. Look at the first hit of each pixel, including normally
hidden detail layers. Record independent stills, never connect their eyes.
An alert means review the view. A tree, a window or a stage prop may be
the actual subject. Keep survey cameras fixed when comparing versions.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from align import write_cases

WIDTH,HEIGHT=33,19
COUNT=WIDTH*HEIGHT
CORE=np.s_[...,5:14,9:24]


def probes(engine,source,rig,folder):
    poses=folder/"frame.pkv"
    write_cases(source,poses,rig,compact=True)
    # 628 binary (distance, material) pairs per view, including the
    # closest point even if it lies outside the camera's frustum.
    raw=subprocess.check_output([str(engine),"--framing",str(source),"--rig",str(poses)])
    data=np.frombuffer(raw,dtype="<f4").reshape(len(rig),1+COUNT,2)
    if not np.isfinite(data).all() or (data[:,:,0]<0).any():raise ValueError("Depth data")
    closest=data[:,0]
    pixels=data[:,1:].reshape(-1,HEIGHT,WIDTH,2)
    return closest,pixels[...,0],pixels[...,1].astype(np.int32)


def statistics(rig,materials,nearest,depth,indices):
    if indices.min()<-1 or indices.max()>=len(materials):raise ValueError("Material ID")
    greenery=np.array([o["style"]=="leaf" or o["name"].startswith("trunk_") or
                       o["name"] in {"bark","whitewash"}
                       for o in materials]+[False])[indices]
    focus=np.linalg.norm(np.array([row[2] for row in rig])-np.array([row[3] for row in rig]),axis=1)
    early=np.minimum(24.,np.maximum(1.,focus*.72))[:,None,None]
    blocked=greenery&(depth<early)
    def center(a):
        return a[CORE].mean(axis=(-2,-1))
    return dict(nearest=nearest[:,0],focus=focus,front=depth[:,HEIGHT//2,WIDTH//2],
                center=indices[:,HEIGHT//2,WIDTH//2],near=nearest[:,1],
                close=(depth<.8).mean(axis=(1,2)),mid_close=center(depth<.8),
                foliage=blocked.mean(axis=(1,2)),mid_foliage=center(blocked),
                foreground=center(depth<np.minimum(15.,focus*.35)[:,None,None]),
                sky=center(indices==-1))


def rows(engine,source,rig,materials,folder):
    values=statistics(rig,materials,*probes(engine,source,rig,folder))
    def name(index):
        return materials[int(index)]["name"] if index>=0 else ""
    for i,(key,*_) in enumerate(rig):
        yield dict(key=key,**{k:name(v[i]) if k in ("near","center") else round(float(v[i]),5)
                               for k,v in values.items()})


def suspect(o):
    return (o["nearest"]<.18 or o["front"]<.52 or o["close"]>.11 or
            o["mid_foliage"]>.43 or o["foliage"]>.42 or o["foreground"]>.58 or
            o["front"]<min(o["focus"]*.2,8.) or o["sky"]>.69)


def report(engine,model):
    raw=(model/"scene.json").read_bytes()
    scene=json.loads(raw)
    rig=[(k,c["title"],c["eye"],c["target"],c["lens"]) for k,c in scene["cameras"].items()
         if not c["ortho"]]
    with tempfile.TemporaryDirectory() as folder:
        data=list(rows(engine,model/"scene.pk4",rig,scene["materials"],Path(folder)))
    return dict(scene_sha256=sha256(raw).hexdigest(),sensor=[WIDTH,HEIGHT],core=[15,9],
                perspectives=len(rig),rays=len(rig)*COUNT,
                review=[o["key"] for o in data if suspect(o)],views=data)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for field in ("engine","model","output"):parser.add_argument(field,type=Path)
    args=parser.parse_args()
    data=report(args.engine,args.model)
    print(data["perspectives"],"views",len(data["review"]),"for review",data["review"])
    with args.output.open("x") as f:json.dump(data,f,allow_nan=False,separators=(",",":"))
