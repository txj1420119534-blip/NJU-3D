"""Profile the two roads, flower paths, lamp feet and parked wheels on the mesh."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(HERE/"survey"),str(HERE/"models")]
from northeast_check import Site,drape,panel_check,profile
import star_lane as a


def place(points,pose):
    x,y,z,t,s=pose
    u,v=np.cos(t),np.sin(t)
    return (points@np.array([[u,v,0.],[-v,u,0.],[0.,0.,1.]]))*s+[x,y,z]


def paired(mark,road,expected):
    # Vertices shared by multiple triangles cannot measure the
    # underlying support reliably, so also sample every centre.
    n=np.cross(mark[:,1]-mark[:,0],mark[:,2]-mark[:,0])
    tri=mark[n[:,2]>1.e-8]
    points=np.vstack((tri.mean(axis=1),tri.reshape(-1,3)))
    if not len(points):raise ValueError("Missing strip")
    h=points[:,2]-profile(road,points[:,:2],False)
    if np.any(~np.isfinite(h)) or np.max(abs(h-expected))>.0006:
        raise ValueError(("Check paint or inset",points[np.argmax(abs(h-expected))],h.min(),h.max()))
    return dict(samples=len(points),min_m=round(float(h.min()),7),max_m=round(float(h.max()),7))


def sweep(rows):
    # The wall-to-door staircase is tested in stride.py. Restrict these
    # probes to pavement from the flower beds to the first terrace.
    xy=rows[(rows[:,1]>-122.)&(rows[:,1]<-30.0),:2]
    if len(xy)<80 or np.abs(np.diff(xy,axis=0)).max()>.77:
        raise ValueError("Wrong route section")
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))]
    u=np.linspace(0,s[-1],int(s[-1]*32+1))
    v=np.c_[np.interp(u,s,xy[:,0]),np.interp(u,s,xy[:,1])]
    r=np.gradient(v,axis=0)
    n=np.c_[-r[:,1],r[:,0]]/np.linalg.norm(r,axis=1)[:,None]
    return (v[:,None]+n[:,None]*np.linspace(-.22,.22,5)[:,None]).reshape(-1,2)


def check_footing(root,scene,route):
    import northeast
    doc=json.loads(route.read_text())
    tri=[]
    with np.load(root/"meshes.npz",allow_pickle=False) as file:
        for p in scene["parts"]:
            if p["name"] not in ("land_tracks","land_walkways","hall_pavement",
                                northeast.KEY+"_outer_walk","star_apron",a.KEY+"_crossing"):continue
            k=p["key"]
            t=file[k+"v"].astype(float)[file[k+"f"]]
            q=t.mean(axis=1)
            tri.append(t[(q[:,0]> -21.)&(q[:,0]<48.)&(q[:,1]>-140.)&(q[:,1]<-20.)])
    tri=np.vstack(tri)
    result={}
    for shot in doc["shots"]:
        key=shot["key"]
        if key not in ("AvenueWalk","StarReturn","Arrival"):continue
        first=shot["first"]
        q=sweep(np.asarray(doc["frames"][first:first+shot["count"]]))
        # No terrain, markings, individual bricks, actors or tree roots.
        # A visible footpath needs a continuous supporting slab.
        h=profile(tri,q,False)
        lost=q[~np.isfinite(h)]
        if len(lost):raise ValueError(("Missing paving",key,len(lost),lost[0],lost[-1]))
        dz=np.abs(np.diff(h.reshape(-1,5),axis=0))
        if dz.max()>.03:raise ValueError(("Paving discontinuity",key,dz.max()))
        result[key]=dict(probes=len(h),max_delta_m=round(float(dz.max()),6))
    if not result:raise ValueError("Expected a main walk")
    return result


def audit(root):
    data=json.loads((root/"scene.json").read_text())
    mats={r["name"]:i for i,r in enumerate(data["materials"])}
    rows={p["name"]:p for p in data["parts"]}
    meta=data["metadata"]
    s=Site.__new__(Site)
    with np.load(root/"meshes.npz",allow_pickle=False) as npz:
        def verts(name):
            return npz[rows[name]["key"]+"v"].astype(float)
        def faces(name,material):
            k=rows[name]["key"]
            f=npz[k+"f"][npz[k+"m"]==mats[material]]
            if not len(f):raise ValueError((name,material))
            return verts(name)[f]
        s.step=meta["terrain_step"]
        v=verts("land_terrain")[:meta["terrain_nodes"]]
        v=v.reshape(-1,len(np.unique(v[:,0])),3)
        s.X,s.Y,s.zz=v[0,:,0],v[:,0,1],v[:,:,2]
        west=faces("land_tracks","verge_west")
        east=faces("land_tracks","verge_east")
        paths=faces("land_walkways","walk")
        result={}
        roads={}
        for name,(w,axis) in a.PROFILES.items():
            lanes=[q for q in data["lanes"] if q["name"]==name]
            if len(lanes)!=1 or abs(lanes[0]["width"]-w)>.0001 or not np.allclose(
                    lanes[0]["points"],axis,rtol=0.,atol=.0001):raise ValueError(name)
            tri,z={a.EAST:(east,a.EAST_Z),a.WEST:(west,a.WEST_Z)}.get(name,(paths,a.WALK_Z))
            roads[name]=panel_check(s,tri,name,axis,w,z)
        result["roads"]=roads
        # Sample across the path to the driving lane, rather than just
        # along the two centre lines. No wedge of bare turf between them.
        joins={}
        for path,axis,tri in ((a.RIGHT,a.EAST,east),(a.LEFT,a.WEST,west)):
            y=np.linspace(-139.847,-83.323,604)
            def abscissa(pts):
                x,v=np.array(pts).T
                return np.interp(y,v,x)
            x=np.linspace(abscissa(a.PROFILES[path][1]),abscissa(a.PROFILES[axis][1]),73)
            xy=np.column_stack((x.ravel(),np.tile(y,len(x))))
            h=profile(np.vstack((paths,tri)),xy,False)-drape(s,xy)
            bad=~np.isfinite(h)|(h<.068)
            if np.any(bad):raise ValueError((path,xy[bad][0],bad.sum()))
            joins[path]=dict(samples=len(h),min_m=round(float(h.min()),7),max_m=round(float(h.max()),7))
        result["joined"]=joins
        result["lines"]=paired(faces(a.KEY+"_parking","paint"),west,.0036)
        result["repairs"]=[paired(faces(a.KEY+"_seams","verge_slab"+str(i)),east,.005)
                           for i in (0,1)]
        tyre=a.KEY+"_tyre"
        contact=[]
        for instance in rows[tyre]["instances"]:
            points=place(verts(tyre),instance)
            gap=points[:,2]-profile(west,points[:,:2],False)
            if not np.isfinite(gap).all() or abs(gap.min())>.009:
                raise ValueError(("Tyre",instance,gap.min()))
            contact.append(round(float(gap.min()),6))
        if len(contact)!=20:raise ValueError("Tyre count")
        result["wheel_gap_m"]=contact
        line=sh.LineString([(a.parking(y),y) for y in (-116.12,-95.245,-84.874,-43.951)])
        cars=[]
        for k in rows:
            if not k.startswith(a.KEY+"_vehicle_"):continue
            for pose in rows[k]["instances"]:
                points=place(verts(k),pose)
                outline=sh.convex_hull(sh.multipoints(points[:,:2]))
                area=sh.area(outline)
                overlap=sh.area(outline.intersection(sh.box(-7.28,-83.28,12.28,-65.96)))
                edge=outline.distance(line)
                if overlap>.01:raise ValueError(("Car over podium",k,overlap))
                cars.append(dict(area_m2=round(float(area),5),overlap_m2=round(float(overlap),5),
                                 white_line_m=round(float(edge),5)))
        if len(cars)!=5:raise ValueError("Parking poses")
        result["cars"]=cars
        bases=np.asarray(rows[a.KEY+"_disc"]["instances"])
        if len(bases)!=3 or not np.allclose(bases[:,:2],np.array(a.LIGHTS)[:,:2],atol=.001):
            raise ValueError("Lights shifted")
        clearance=bases[:,2]-drape(s,bases[:,:2])
        if np.max(abs(clearance))>.0001:raise ValueError("Check footings")
        result["light_z_error_m"]=np.round(clearance,7).tolist()
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("model",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--walks",type=Path)
    args=p.parse_args()
    result=audit(args.model)
    if args.walks:
        result["support"]=check_footing(args.model,json.loads((args.model/"scene.json").read_text()),args.walks)
    print(result)
    with args.output.open("x") as f:json.dump(result,f,indent=2,ensure_ascii=False,allow_nan=False)
