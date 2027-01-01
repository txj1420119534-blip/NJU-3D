"""Check the two walking strips and the separate tree and pole ranks."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from shapely.affinity import rotate

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/"models"),str(HERE.parent)]
import avenue_posts as g
from avenue_garden import beds,LIFT
from avenue_surface import outline,lips
from park_turn import world
import post_observe
from monument_check import profile


def verify(folder):
    raw=(folder/"scene.json").read_bytes()
    scene=json.loads(raw)
    out=dict(scene=sha256(raw).hexdigest())
    parts={p["name"]:p for p in scene["parts"]}
    pads=beds()
    with np.load(folder/"meshes.npz",allow_pickle=False) as pack:
        def read(name):
            k=parts[name]["key"]
            t=pack[k+"v"][pack[k+"f"]].astype(float)
            low=t.min(1)
            high=t.max(1)
            return t[(low[:,0]<37.)&(high[:,0]>-33.)&(low[:,1]<-190.)&(high[:,1]>-389.)]
        terrain=read("land_terrain")
        bank=read("minghu_bank") if "minghu_bank" in parts else None
        deck=np.vstack([read("land_"+k) for k in ("tracks","walkways","marks")])
        strips=np.vstack([read(g.GREEN+"_"+k) for k in pads])
        mulch=read(g.GREEN+"_litter").mean(1)
        branches={}
        for key in parts:
            if key.startswith(g.GREEN+"_") and parts[key]["instances"]:
                branches[key]=pack[parts[key]["key"]+"v"].astype(float)

    def level(x,y):return float(profile(terrain,np.array([[x,y]]),False)[0]+LIFT)
    out["side_views"]=post_observe.across(level)
    paths=[sh.LineString(k["points"]) for k in scene["lanes"] if k["name"]=="南段步道"]
    if len(paths)!=2:raise ValueError("Missing walkway")
    path=sh.union_all(paths)
    out["planting"]={}
    barriers=[]
    for key,x,y,w,d,z,h,angle in scene["barriers"]:
        if key not in (g.GREEN,g.HARD,g.PARKED):continue
        p=rotate(sh.box(x-.5*w,y-.5*d,x+.5*w,y+.5*d),angle,use_radians=True)
        barriers.append(p)
    shell=sh.union_all(barriers)
    avenue=sh.union_all([outline(),*map(world,lips())])
    for tag,prefixes,n in (("trees",("crown","fork"),36),("clipped",("clipped",),24),
                           ("hedge",("hedge",),255)):
        bases=[]
        clear=100.
        low=100.
        for key,v in branches.items():
            if not any(key.startswith(g.GREEN+"_"+k) for k in prefixes):continue
            for x,y,z,a,r in parts[key]["instances"]:
                bases.append((x,y,z))
                if tag!="trees":continue
                xx,yy,zz=(v*r).T
                w=np.array([xx*np.cos(a)-yy*np.sin(a)+x,yy*np.cos(a)+xx*np.sin(a)+y]).T
                # The path has a slight grade. Collect any low branch tips
                # over a 1.30 m corridor and sample the finished pavement.
                clear=min(clear,sh.Point(x,y).distance(avenue))
                if not (-21.<x<22. and y<-287.):continue
                candidate=zz<3.15
                near=candidate.copy()
                near[candidate]=sh.distance(sh.points(w[candidate]),path)<.65
                if near.any():
                    h=profile(deck,w[near],False)
                    if not np.isfinite(h).all():raise ValueError((tag,"missing deck"))
                    low=min(low,float(min(zz[near]+z-h)))
        if len(bases)!=n:raise ValueError((tag,len(bases)))
        b=np.asarray(bases)
        gap=abs(profile(strips,b[:,:2],False)-b[:,2])
        if not np.isfinite(gap).all() or gap.max()>.0002:raise ValueError((tag,"root",max(gap)))
        out["planting"][tag]=dict(n=n,root_mm=round(float(max(gap)*1000),4))
        if tag=="trees":
            if low<2.22 or clear<.43:raise ValueError(("Inner stems",low,clear))
            out["tree_street_m"]=round(clear,4)
            out["above_paths_m"]=None if low==100. else round(low,4)
    pieces=mulch[:,2]-profile(strips,mulch[:,:2],False)
    if min(pieces)<.002 or max(pieces)>.026:raise ValueError(("Mulch",min(pieces),max(pieces)))
    out["soil_detail"]=len(pieces)
    out["paths"]={}
    for lane in paths:
        side="west" if lane.centroid.x<0. else "east"
        n=int(np.ceil(lane.length/.12))
        s=np.linspace(.018,lane.length-.044,n)
        def samples(dist):
            return sh.get_coordinates(sh.line_interpolate_point(lane,dist))
        direction=samples(s+.01)-samples(s-.01)
        normal=np.c_[-direction[:,1],direction[:,0]]/np.linalg.norm(direction,axis=1)[:,None]
        xy=samples(s)[None,:,:]+np.linspace(-.638,.638,7)[:,None,None]*normal[None,:,:]
        h=profile(deck,xy.reshape(-1,2),False).reshape(-1,n)
        turf=profile(terrain,xy.reshape(-1,2),False).reshape(-1,n)
        if bank is not None:
            turf=np.fmax(turf,profile(bank,xy.reshape(-1,2),False).reshape(-1,n))
        diff=h-turf
        step=abs(np.diff(h,axis=1)).max()
        clearance=shell.distance(lane)
        if not np.isfinite(diff).all() or min(diff.ravel())<.048 or step>.033 or clearance<.729:
            raise ValueError((side,"Walkway",step,clearance,diff.min(),diff.max()))
        out["paths"][side]=dict(length_m=round(lane.length,3),n=h.size,
            min_above_turf_mm=round(float(diff.min())*1000,3),
            max_rise_mm=round(float(step)*1000,3),centre_clearance_m=round(clearance,4))
    return out


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("model",type=Path)
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    report=verify(args.model)
    with args.out.open("x") as f:json.dump(report,f,indent=2,allow_nan=False)
    for k,v in report.items():print(k,v)
