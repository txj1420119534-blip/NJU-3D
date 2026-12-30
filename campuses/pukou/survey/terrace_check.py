"""Verify the exported hill pavement, both junctions and every doorstep.

The routes emitted for film/stride.py start on a public way and approach
the closed doors from outside. This test makes no accessibility claim.
"""
import argparse
from pathlib import Path
from hashlib import sha256
import json
import sys

import numpy as np
from scipy.interpolate import CubicSpline
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
import terraces as a
import student_entries as e
import palm
import terrace_fit
from entry_check import flight
from monument_check import profile


def traversals(data):
    output=dict(shots=[],frames=[])
    for i in a.LINES:
        for j,k,_ in e.ports(i):
            name=f"Ridge_{i:02}_{j+1}_{k+1}"
            path=np.asarray(a.entry(i,j,k))
            ds=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
            spline=CubicSpline(ds,path,bc_type="natural")
            X,Y=spline(np.linspace(0.,ds[-1],int(np.ceil(ds[-1]/.069))+1)).T
            H=[e.height(data,x,y) for x,y in zip(X,Y)]
            if None in H:raise ValueError(("Off pavement",name,X[H.index(None)],Y[H.index(None)]))
            output["shots"].append(dict(key=name,first=len(output["frames"]),count=len(X)))
            output["frames"].extend(np.c_[X,Y,np.array(H)+1.66].round(6).tolist())
    return output


def junctions(i,tri,through):
    # Sample along the actual boundary inside and outside the turn.
    # The 0.2 mm offset avoids testing on two floating-point edges.
    links={}
    sides=terrace_fit.edges(tri)[:,:,:2]
    for name,road,sign in (("west",a.WEST,1.),("east",palm.road(),-1.)):
        d=sh.distance(sh.points(sides),road.boundary)
        tie=sides[np.all(d<.00005,axis=1)]
        span=np.sum(np.linalg.norm(tie[:,0]-tie[:,1],axis=1))
        # The splay is wider than the common running width, while corner
        # rounding moves the far curb by a few mm. Compare both boundaries
        # with the clipped CAD outline down to 0.1 mm.
        blueprint=sh.get_coordinates(a.pavement(i).exterior)
        joins=sh.distance(sh.points(blueprint),road.boundary)<1.e-7
        design=np.linalg.norm(np.diff(blueprint,axis=0),axis=1)[joins[1:]&joins[:-1]].sum()
        if design<a.WIDTH[i]-.005 or abs(design-span)>.0001:
            raise ValueError(("Missing tie",i,name,design,span))
        xy=np.linspace(tie[:,0],tie[:,1],47)[1:-1].reshape(-1,2)
        offset=np.array([sign*.0002,0.])
        diff=profile(tri,xy+offset,False)-profile(through,xy-offset,False)
        if not np.isfinite(diff).all() or max(abs(diff))>.001:
            raise ValueError(("Gap",name,i,xy[np.argmax(abs(diff))],diff.min(),diff.max()))
        links[name]=dict(span_m=float(span),samples=len(diff),max_mm=float(max(abs(diff))*1000.))
    return links


def audit(root,out):
    path=root/"scene.json"
    d=json.loads(path.read_text())
    keys={q["name"]:q["key"] for q in d["parts"]}
    data=d["metadata"]["student_walk"]
    web=np.concatenate([row[-1] for row in data["aprons"]])
    known=set(map(bytes,web.astype("f4")))
    flights=[]
    surfaces={}
    with np.load(root/"meshes.npz",allow_pickle=False) as mesh:
        def read(*names):
            values=[]
            for name in names:
                k=keys[name]
                arr=mesh[k+"v"].astype(float)[mesh[k+"f"]]
                if name.startswith("land_"):
                    x,y,_=arr.transpose(2,0,1)
                    arr=arr[(x.min(1)<-240.)&(x.max(1)>-510.)&(y.min(1)<153.)&(y.max(1)>15.)]
                values.append(arr)
            return np.concatenate(values)
        earth=read("land_terrain")
        through=read("land_tracks","land_walkways",palm.KEY+"_ridge")
        for i in a.LINES:
            tri=read(a.KEY+"_lane"+str(i))
            cross=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
            area=cross[:,2].sum()*.5
            if np.any(cross[:,2]<=1.e-7) or abs(area-a.pavement(i).area)>.004:
                raise ValueError(("Winding or area",i,area))
            tilt=np.linalg.norm(cross[:,:2],axis=1)/cross[:,2]
            foot=tri.reshape(-1,3)
            lift=foot[:,2]-profile(earth,foot[:,:2],False)
            if tilt.max()>.155 or lift.min()<.036 or not np.isfinite(lift).all():
                raise ValueError(("Grade",i,tilt.max(),lift.min(),lift.max()))
            if any(bytes(t) not in known for t in tri.astype("f4")):
                raise ValueError(("Missing browser face",i))
            surfaces[i]=dict(triangles=len(tri),area_m2=float(area),max_slope=float(tilt.max()),
                             lift_m=[float(lift.min()),float(lift.max())],joints=junctions(i,tri,through))
            if i==9:
                curb=terrace_fit.check(tri)
                if curb["rms_px"]>3.1 or curb["max_px"]>6.:
                    raise ValueError(("Curb discrepancy",curb))
            build=read(*[f"home{i:02}_"+k for k in ("stoops","north_core","thresholds")])
            selected=[row for row in data["ports"] if row[0]==i]
            if [(row[1],row[2]) for row in selected]!=[(j,k) for j,k,u in e.ports(i)]:
                raise ValueError(("Missing steps",i))
            for row in selected:flights.append(flight(build,tri,row))
    dump(out,traversals(data))
    summary=dict(doors=len(flights),risers=sum(f["count"] for f in flights),
                 samples=sum(f["foot"] for f in flights),min_m=min(f["clearance_m"] for f in flights),
                 rise_m=[min(f["min_rise_m"] for f in flights),max(f["max_rise_m"] for f in flights)],
                 slope=max(t["max_slope"] for t in surfaces.values()),
                 joint_mm=max(j["max_mm"] for t in surfaces.values() for j in t["joints"].values()))
    print("Terraces",summary)
    print("West VR",curb["count"],curb["rms_px"],curb["max_px"])
    return dict(scene_sha256=sha256(path.read_bytes()).hexdigest(),summary=summary,surfaces=surfaces,
                flights=flights,curbs=curb)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    for arg in ("model","route","report"):ap.add_argument(arg,type=Path)
    args=ap.parse_args()
    dump(args.report,audit(args.model,args.route))
