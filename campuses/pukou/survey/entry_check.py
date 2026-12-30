"""North loggia treads on site, and real routes to all exterior doors.

Call film/stride.py on the emitted route for the Embree body/foot tests.
This audit reads the tread mesh, the apron and the remaining upper jamb
independently of the web controls.
"""
from hashlib import sha256
from pathlib import Path
import argparse
import json
import sys

import numpy as np
import shapely as sh
from scipy.interpolate import CubicSpline
sys.path.insert(0,str(Path(__file__).resolve().parent))
import gables as g
import student_entries as e
import student_paths as a
from frame import dump
from monument_check import profile


def locate(i,j,mid,x,y):
    return np.array(g.place(i,j,mid+x,y)).T


def traversals(meta,surface):
    # Use the station of the public way, two radiused turns on the
    # pavement and a stop before the metal sill. Never enter the room.
    desc=dict(shots=[],frames=[])
    for i in e.EXIT:
        for j,k,u in e.ports(i):
            key=f"Entry_{i:02}_{j+1}_{k+1}"
            xy=np.asarray(e.entry(i,j,k,6.527))
            d=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))]
            path=CubicSpline(d,xy,bc_type="natural")
            x,y=path(np.linspace(0.,d[-1],int(np.ceil(d[-1]/.073))+1)).T
            h=[e.height(meta,b,c) for b,c in zip(x,y)]
            mask=np.array([z is None for z in h])
            if mask.any():
                short=np.c_[x[mask],y[mask]]
                if not sh.contains_xy(a.patches()[0].buffer(.001),*short.T).all():
                    raise ValueError(("Off path",key,short[0],short[-1]))
                z=profile(surface,short,False)+a.LEVEL
                for idx,v in zip(np.flatnonzero(mask),z):h[idx]=v
            desc["shots"].append(dict(key=key,first=len(desc["frames"]),count=len(x)))
            desc["frames"].extend(np.c_[x,y,np.array(h)+1.66].round(6).tolist())
    return desc


def flight(tri,apron,row):
    i,j,k,tx,ty,H,count,rise=row
    mid=e.MIDS[k]
    def grid(low,high,steps=21):
        x,y=np.meshgrid(np.linspace(-.761,.761,29),np.linspace(low,high,steps))
        return locate(i,j,mid,x.ravel(),y.ravel())
    if np.linalg.norm([tx,ty]-locate(i,j,mid,0.,e.FOOT))>.0001:
        raise ValueError(("Station",i,j,k))
    if abs(g.plinth(i,j)-H)>1.e-5:raise ValueError(("First floor",i,j,k))
    decks=tri[tri[:,:,2].max(1)<H+.053]
    top=tri[tri[:,:,2].min(1)>H+.163]
    zz=profile(apron,grid(e.FOOT+.008,e.FOOT+.009,1),False)
    elevations=[zz]
    err,clear=[],[]
    for r in range(count):
        far=e.FOOT-r*e.STAIR
        near=far-e.STAIR if r+1<count else 6.132
        xy=grid(near+.022,far-.034,31 if r+1<count else 135)
        z=profile(decks,xy,False)
        overhead=profile(top,xy,True)-z
        # Measure against the separate 6 mm stone sill, its two 2 mm
        # inserts and the two 1.8 mm anti-slip strips on each tread.
        u,v=g.local(i,*xy.T)
        u-=mid+g.offset(i,j)[0]
        v-=g.offset(i,j)[1]
        target=np.full(len(xy),H-(count-1-r)*rise)
        target+=.006*(abs(v-e.BEGIN-.111)<.069)
        target+=.002*((abs(abs(u)-.304)<.007)&(abs(v-e.BEGIN-.114)<.0685))
        for d in (.055,.078):target+=.0018*(abs(far-v-d)<.004)
        err.extend(abs(z-target))
        clear.extend(np.minimum(overhead,4.))
        elevations.append(z[:len(zz)])
    gap=np.diff(np.array(elevations),axis=0)
    if not (np.min(gap)>.034 and np.max(gap)<.201 and min(clear)>2.19 and max(err)<.001):
        raise ValueError(("Entry",row,gap.min(),gap.max(),min(clear),max(err)))
    return dict(block=i,wing=j+1,door=k+1,count=count,foot=len(err),clearance_m=float(min(clear)),
                min_rise_m=float(gap.min()),max_rise_m=float(gap.max()),error_mm=float(1000*max(err)))


def inspect(model,route):
    path=model/"scene.json"
    scene=json.loads(path.read_text())
    meta=scene["metadata"]["student_walk"]
    with np.load(model/"meshes.npz",allow_pickle=False) as archive:
        def triangles(names):
            keys=[p["key"] for p in scene["parts"] if p["name"] in names]
            return np.concatenate([archive[q+"v"][archive[q+"f"]].astype(float) for q in keys])
        earth=triangles(["land_terrain"])
        x,y=earth[:,:,:2].transpose(2,0,1)
        land=earth[(x.max(1)>-404.)&(x.min(1)<-208.)&(y.min(1)<58.)&(y.max(1)>-116.)]
        flights=[]
        grades={}
        for i in e.EXIT:
            apron=triangles([a.KEY+"_approach"+str(i)])
            n=np.cross(apron[:,1]-apron[:,0],apron[:,2]-apron[:,0])
            if not (n[:,2]>1.e-7).all():raise ValueError(("Orientation",i))
            projected=float(n[:,2].sum()*.5)
            planned=e.forecourt(i).difference(a.patches()[0]).area
            if abs(planned-projected)>.009:raise ValueError(("Area",i,planned,projected))
            steep=np.linalg.norm(n[:,:2],axis=1)/n[:,2]
            if steep.max()>.155:raise ValueError(("Grade",i,steep.max()))
            if not np.allclose(apron,meta["aprons"][i-1][-1],rtol=0.,atol=.00003):
                raise ValueError(("Web surface",i))
            toes=apron.reshape(-1,3)
            ground=profile(land,toes[:,:2],False)
            gap=toes[:,2]-ground
            if gap.min()<.037:raise ValueError(("Buried footway",i,gap.min()))
            grades[i]=dict(triangles=len(apron),max_slope=float(steep.max()),
                           min_lift_m=float(gap.min()),max_lift_m=float(gap.max()),area_m2=projected)
            building=triangles([f"home{i:02}_"+k for k in ("stoops","north_core","thresholds")])
            selected=[row for row in meta["ports"] if row[0]==i]
            if [(row[1],row[2]) for row in selected]!=[(j,k) for j,k,u in e.ports(i)]:
                raise ValueError(("Loggia selection",i))
            for row in selected:flights.append(flight(building,apron,row))
    dump(route,traversals(meta,land))
    summary=dict(doors=len(flights),risers=sum(f["count"] for f in flights),
                 samples=sum(f["foot"] for f in flights),min_clearance_m=min(f["clearance_m"] for f in flights),
                 min_rise_m=min(f["min_rise_m"] for f in flights),max_rise_m=max(f["max_rise_m"] for f in flights),
                 max_slope=max(f["max_slope"] for f in grades.values()))
    print(summary)
    return dict(sha256=sha256(path.read_bytes()).hexdigest(),summary=summary,flights=flights,aprons=grades)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    for arg in ("model","route","report"):ap.add_argument(arg,type=Path)
    args=ap.parse_args()
    dump(args.report,inspect(args.model,args.route))
