"""Check the assembled Xing Lake at both banks, on steps and on the bed."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
import dining as d
import xinghu as x
from monument_check import profile,solid
from plaza_check import sample


def local(v):
    a,b=d.local(v[:,0].astype(float),v[:,1].astype(float))
    return np.c_[a,b,v[:,2]-d.Z]


def data(path):
    scene=json.loads((path/"scene.json").read_text())
    if scene["metadata"]["xinghu"]!=json.loads(json.dumps(x.META)):
        raise ValueError("Lake/walk data changed")
    t={}
    solids={}
    total=0
    with np.load(path/"meshes.npz",allow_pickle=False) as mesh:
        for part in scene["parts"]:
            if part["name"] not in ("land_terrain","land_water") and part["group"]!="xinghu":continue
            name=part["name"].removeprefix("xinghu_")
            k=part["key"]
            v,f=local(mesh[k+"v"]),mesh[k+"f"]
            if name=="land_terrain":
                q=v[f]
                t[name]=q[(q[:,:,0].max(1)>-47.)&(q[:,:,0].min(1)<134.)&
                          (q[:,:,1].max(1)>-277.)&(q[:,:,1].min(1)<-174.)]
                continue
            if name=="land_water":
                t[name]=v[f]
                continue
            total+=len(f)*max(1,len(part["instances"]))
            if name in ("basin","islet","north_steps","south","east","mosaic","entry","slopes"):
                solids[name]=solid(name,v,f)
            if name=="red_seats":
                coords=[d.local(i,j) for i,j,*_ in part["instances"]]
                np.testing.assert_allclose(coords,x.SEATS,atol=.0001)
            if not part["instances"]:t[name]=v[f]
    return t,dict(source_sha256=sha256((path/"scene.json").read_bytes()).hexdigest(),
                  local_triangles=total,closed=solids,seats=len(coords))


def exposed(t,points,z):
    terrain=profile(t["land_terrain"],points,False)
    if not np.isfinite(terrain).all():raise ValueError("Terrain does not cover check")
    i=np.argmax(terrain-z)
    return dict(samples=len(points),min_clearance_m=round(float((z-terrain)[i]),5),
                worst_m=points[i].round(4).tolist())


def check(path):
    t,report=data(path)
    # All triangulated bed vertices including the corners, not a small
    # rectangular patch. Check an additional sample inside every triangle.
    tri=t["basin"]
    surface=tri[tri[:,:,2].min(axis=1)>x.BED-.001]
    pts=np.unique(np.vstack([surface.reshape(-1,3),surface.mean(axis=1)])[:,:2],axis=0)
    report["bed"]=exposed(t,pts,x.BED)
    if np.any(np.isfinite(profile(t["land_water"],pts,False))):
        raise ValueError("Old water still inside the basin")
    u,v,z,r1,r2,yaw=x.RING
    coords=[(u+r*np.cos(a),v+r*np.sin(a))
            for r in (r1,r2) for a in yaw-np.arange(6)*np.pi/3]
    top=profile(t["islet"],np.array(coords),False)
    # Each cap is a box over the post, within 2 mm of the control Z.
    if np.max(np.abs(top-z))>.0021:raise ValueError(("Post elevation",top.tolist()))
    report["posts_m"]=top.round(5).tolist()
    a,b,end,low,go,rise,flat=x.DECK
    line=np.linspace(a+.145,b-.145,89)
    front=x.rim(line)
    samples=0
    for k in range(3):
        for side in (-1,1):
            p=np.c_[line,front+flat+k*go+.027*side]
            h=low+rise*(k+(side>0))
            sample(t["north_steps"],p,h,"north step",.001)
            sample(np.concatenate([t["north_steps"],t["north_noses"]]),p,h,"anti slip",.008)
            samples+=len(p)
    report["noses"]=dict(steps=3,samples=samples)
    east=np.array([x.point(a,s) for a in np.linspace(x.MINUS+.012,x.PLUS-.012,173)
                   for s in (.71,1.171,2.442,3.45,4.646)])
    sample(t["east"],east,x.DISK[2],"promenade",.001)
    report["east"]=exposed(t,east,x.DISK[2])
    rail=np.array([x.point(a,.144) for a in np.linspace(x.MINUS+.01,x.PLUS-.01,159)])
    z=profile(t["east_rail"],rail,False)-x.DISK[2]
    report["rail"]=dict(samples=len(z),lowest_m=round(float(np.min(z)),4))
    if z.min()<.991:raise ValueError(("Railing gap",np.where(z<.991)))
    bench=np.array([(u,v+1.017) for u,v in x.SEATS])
    sample(t["south"],bench,x.SEAT_Z,"bench",.001)
    u=np.linspace(x.TRACK[0]+.065,x.TRACK[1]-.08,911)
    mid,zz=x.footpath(u)
    p=np.vstack([np.c_[u,mid+s] for s in (-.661,0.,.661)])
    expected=x.crown(*p.T)+.006
    top=sample(t["entry"],p,expected,"approach",.021)
    report["path"]=exposed(t,p,top)
    report["path"]["max_height_error_m"]=round(float(abs(top-expected).max()),5)
    for key in ("bed","east","path"):
        if report[key]["min_clearance_m"]<-.002:
            raise ValueError(("DEM breakthrough",key,report[key]))
    return report


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    ap.add_argument("out",type=Path)
    options=ap.parse_args()
    result=check(options.root)
    with options.out.open("x") as f:json.dump(result,f,indent=2)
    print(json.dumps(result))
