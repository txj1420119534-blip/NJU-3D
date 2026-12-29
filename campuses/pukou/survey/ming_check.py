"""Inspect the baked banks, deck soffits, water, piles and path support."""
import argparse
import json
from hashlib import sha256
from pathlib import Path
import sys

import numpy as np
from shapely import contains_xy

sys.path.insert(0,str(Path(__file__).resolve().parent))
import minghu as m
from monument_check import profile,solid
from plaza_check import sample


def data(path):
    scene=json.loads((path/"scene.json").read_text())
    metadata=dict(scene["metadata"]["minghu"])
    season=metadata.pop("season")
    if season not in ("late","june") or metadata!=json.loads(json.dumps(m.META)):
        raise ValueError("Stale Minghu navigation")
    solids={}
    ts={}
    count=0
    with np.load(path/"meshes.npz",allow_pickle=False) as mesh:
        for part in scene["parts"]:
            name=part["name"]
            if not name.startswith("minghu_") and name not in ("land_terrain","land_water"):continue
            name=name.removeprefix("minghu_")
            k=part["key"]
            f=mesh[k+"f"]
            if part["group"]=="minghu":count+=len(f)*max(1,len(part["instances"]))
            if part["instances"]:continue
            v=mesh[k+"v"].astype(float)
            t=v[f]
            if name.startswith("land_"):
                t=t[(t[:,:,0].max(1)>-177)&(t[:,:,0].min(1)<-11)&
                    (t[:,:,1].max(1)>-386)&(t[:,:,1].min(1)<-314)]
            if name in ("water","bank","wall","coping","paths","entry","discs","piles","paving",
                        "apron_paving","rail","rim","sill","rockery","balusters"):
                solids[name]=solid(name,v,f)
            ts[name]=t
    return ts,dict(source_sha256=sha256((path/"scene.json").read_bytes()).hexdigest(),
                   season=season,evaluated=count,solids=solids)


def grid(area,step):
    a,b,c,d=area.bounds
    x,y=np.meshgrid(np.arange(a+step*.55,c,step),np.arange(b+step*.55,d,step))
    keep=contains_xy(area,x,y)
    return np.column_stack([x[keep],y[keep]])


def difference(ts,xy,z):
    top=profile(ts,xy,False)
    if not np.any(np.isfinite(top)):return None
    i=int(np.argmax(top-z))
    return dict(points=len(xy),min_gap_m=round(float((z-top)[i]),5),at_m=xy[i].round(4).tolist())


def check(path):
    t,report=data(path)
    for i,lake in enumerate(m.WATERS):
        xy=grid(lake.buffer(-.254),.32)
        sample(t["water"],xy,m.LEVEL,"pond",.0002)
        terrain=difference(t["land_terrain"],xy,m.LEVEL)
        if terrain is None or terrain["min_gap_m"]<.27:raise ValueError(terrain)
        if np.isfinite(profile(np.vstack([t["land_water"],t["bank"]]),xy,False)).any():
            raise ValueError("Old surface or bank in water")
        report["water"+str(i)]=dict(terrain=terrain,area_m2=round(lake.area,2))
    # The two circles share a single connected slab. Survey across the
    # contact as well as radially and over the full platform.
    xy=grid(m.DECK.buffer(-.02),.116)
    sample(t["discs"],xy,m.LANDING-.009,"deck",.00015)
    p=profile(t["discs"],xy,True)
    if np.max(abs(p-m.LANDING+.359))>.0002:raise ValueError("Missing soffit")
    top=profile(np.vstack([t[k] for k in ("discs","paving","rim")]),xy,False)
    out=difference(np.vstack([t[k] for k in ("bank","coping","wall","sill","land_terrain")]),xy,p)
    report["slab"]=dict(points=len(xy),underside=out,top_m=np.round([top.min(),top.max()],4).tolist())
    if (out is None or out["min_gap_m"]<.01 or top.max()>m.LANDING+.004
            or top.min()<m.LANDING-.010):raise ValueError(report["slab"])
    pile=[]
    for j,(x,y,r) in enumerate(m.DECKS):
        a=(np.arange(12-2*j)+.334)*(2*np.pi/(12-2*j))
        pile.extend([(x,y),*zip(x+(r-.681)*np.cos(a),y+(r-.681)*np.sin(a))])
    pile=np.array(pile)
    post=profile(t["piles"],pile,False)
    if (post<m.LANDING-.359).any() or (post>m.LANDING-.081).any():raise ValueError("Pile joint")
    report["piles"]=dict(n=len(pile),min_overlap_m=round(float((post-m.LANDING+.359).min()),5))
    for key,line,w in (("north",m.TRACK,m.TRACK_W),("west",m.BACK,1.505)):
        g=line.buffer(.5*w-.034,cap_style="flat").difference(m.DECK.buffer(.11)).difference(m.APRON.buffer(.11))
        xy=grid(g,.119)
        top=profile(t["paths"],xy,False)
        expected=m.profile(*xy.T)+.046
        diff=abs(top-expected)
        report[key]=dict(samples=len(xy),offset_m=round(float(diff.max()),5),
                         min_water_distance_m=round(g.distance(m.SHORE),4),
                         bank=difference(t["bank"],xy,top))
        if (not np.isfinite(diff).all() or diff.max()>.029 or
                report[key]["bank"]["min_gap_m"]<0 or report[key]["min_water_distance_m"]<.5):
            raise ValueError((key,xy[diff.argmax()],diff.max(),report[key]))
    a=grid(m.APRON.difference(m.DECK.buffer(.04)).buffer(-.08),.12)
    levels=profile(np.vstack([t["entry"],t["apron_paving"]]),a,False)
    error=abs(levels-m.plaza(*a.T))
    report["apron"]=dict(samples=len(a),offset_m=round(float(error.max()),5),
                         bank=difference(np.vstack([t["bank"],t["land_terrain"]]),a,levels))
    if (not np.isfinite(error).all() or error.max()>.041 or report["apron"]["bank"]["min_gap_m"]<0):
        raise ValueError((a[error.argmax()],error.max(),report["apron"]))
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("model",type=Path)
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    result=check(args.model)
    with args.out.open("x") as fh:json.dump(result,fh,indent=2)
    print({k:v for k,v in result.items() if k not in ("solids","source_sha256")})
