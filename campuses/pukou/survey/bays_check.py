"""Measure the exported sloped forecourts, flight geometry and road ties.

The optional extra paths let film/stride.py visit all exterior entrances.
No part of that check certifies a real-world accessible route.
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
from entry_check import flight
from monument_check import profile
from terrace_fit import edges
import gables as g
import student_entries as e
import bays as b


def paths(data,blocks):
    shots=[]
    frames=[]
    for i,entry in blocks.items():
        for j,k,_ in e.ports(i):
            key=f"Porch_{i}_{j+1}_{k+1}"
            way=np.array(entry(j,k))
            def toe(t):return e.height(data,*g.place(i,j,e.MIDS[k],e.FOOT+t))
            if abs(toe(-.0002)-toe(.0002))>=.001:raise ValueError(("Riser snap",key))
            d=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(way,axis=0),axis=1))]
            pts=CubicSpline(d,way,bc_type="natural")(np.linspace(0.,d[-1],int(d[-1]/.035)+2))
            z=[e.height(data,x,y) for x,y in pts]
            if None in z:raise ValueError(("Off pavement",key,pts[z.index(None)]))
            shots.append(dict(key=key,first=len(frames),count=len(pts)))
            frames.extend(np.c_[pts,np.array(z)+1.66].round(7).tolist())
    return dict(shots=shots,frames=frames)


def surface(mesh,shape,earth,known):
    n=np.cross(mesh[:,1]-mesh[:,0],mesh[:,2]-mesh[:,0])
    area=n[:,2].sum()*.5
    if np.any(n[:,2]<1.e-7) or abs(area-shape.area)>.004:
        raise ValueError(("Pavement area",shape.area,area))
    slope=np.linalg.norm(n[:,:2],axis=1)/n[:,2]
    pts=mesh.reshape(-1,3)
    raise_by=pts[:,2]-profile(earth,pts[:,:2],False)
    if slope.max()>.145 or raise_by.min()<.036 or not np.isfinite(raise_by).all():
        raise ValueError(("Pavement grade",slope.max(),raise_by.min(),pts[raise_by.argmin()]))
    if any(t.tobytes() not in known for t in mesh.astype("f4")):raise ValueError("Missing browser faces")
    return dict(triangles=len(mesh),area_m2=float(area),max_slope=float(slope.max()),
                height_m=[float(raise_by.min()),float(raise_by.max())])


def junction(mesh,shape,through,road,delta):
    sides=edges(mesh)[:,:,:2]
    tied=sh.distance(sh.points(sides),road.boundary)<.00006
    tie=sides[tied.all(axis=1)]
    length=np.linalg.norm(tie[:,0]-tie[:,1],axis=1).sum()
    plan=sh.get_coordinates(shape.exterior)
    connect=sh.distance(sh.points(plan),road.boundary)<1.e-7
    span=np.linalg.norm(np.diff(plan,axis=0),axis=1)[connect[:-1]&connect[1:]].sum()
    if span<3. or abs(length-span)>.0004:raise ValueError(("Junction width",length,span))
    xy=np.linspace(tie[:,0],tie[:,1],53)[1:-1].reshape(-1,2)
    diff=profile(mesh,xy-delta,False)-profile(through,xy+delta,False)
    if not np.isfinite(diff).all() or max(abs(diff))>.001:
        raise ValueError(("Junction levels",xy[abs(diff).argmax()],diff.min(),diff.max()))
    return dict(width_m=float(length),n=len(diff),maximum_mm=float(max(abs(diff))*1000.))


def audit(root,out=None):
    raw=root/"scene.json"
    d=json.loads(raw.read_text())
    data=d["metadata"]["student_walk"]
    known=set(map(bytes,np.concatenate([a[-1] for a in data["aprons"]]).astype("f4")))
    keys={p["name"]:p["key"] for p in d["parts"]}
    blocks={11:b.enter11}
    surfaces={}
    flights=[]
    with np.load(root/"meshes.npz",allow_pickle=False) as z:
        def read(*labels):
            result=[]
            for name in labels:
                k=keys[name]
                v=z[k+"v"].astype(float)[z[k+"f"]]
                if name.startswith("land_"):
                    x,y,_=v.transpose(2,0,1)
                    v=v[(x.min(1)<-240.)&(x.max(1)>-510.)&(y.min(1)<150.)&(y.max(1)>27.)]
                result.append(v)
            return np.concatenate(result)
        earth=read("land_terrain")
        roads=read("land_tracks","land_walkways")
        shape,street=b.landing()
        high=read(b.KEY+"_apron11")
        surfaces["11"]=surface(high,shape,earth,known)
        surfaces["11"]["junction"]=junction(high,shape,roads,street,[0.,.0002])
        for i in blocks:
            apron=high
            units=read(*[f"home{i:02}_"+k for k in ("stoops","north_core","thresholds")])
            rows=[q for q in data["ports"] if q[0]==i]
            if [(t[1],t[2]) for t in rows]!=[(j,k) for j,k,_ in e.ports(i)]:
                raise ValueError(("Missing entry",i))
            for row in rows:flights.append(flight(units,apron,row))
    extra=paths(data,blocks)
    if out is not None:dump(out,extra)
    report=dict(doors=len(flights),risers=sum(f["count"] for f in flights),
                samples=sum(f["foot"] for f in flights),
                min_m=min(f["clearance_m"] for f in flights),
                rise_m=[min(f["min_rise_m"] for f in flights),max(f["max_rise_m"] for f in flights)])
    print("Approaches",report)
    return dict(scene=sha256(raw.read_bytes()).hexdigest(),flights=flights,pavements=surfaces,summary=report)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("source",type=Path)
    parser.add_argument("record",type=Path)
    parser.add_argument("--paths",type=Path)
    a=parser.parse_args()
    dump(a.record,audit(a.source,a.paths))
