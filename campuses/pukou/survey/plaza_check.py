"""Independent samples on the teaching block's exported triangles.

Measure every physical riser on both sides of the edge. The synthetic
camera follows a half-tread transition. Its profile and camera clearance
are tested separately in film/stride.py.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import numpy as np
from scipy.spatial import cKDTree
from shapely import STRtree,area,intersection,polygons

sys.path.insert(0,str(Path(__file__).resolve().parent))
from monument_check import solid,profile
import plaza as s


def frame(xyz):
    v=np.asarray(xyz,dtype=float)-[s.X,s.Y,s.Z]
    return v@np.array([[s.C,-s.S,0.],[s.S,s.C,0.],[0.,0.,1.]])


def sample(t,xy,expected,name,limit=.009):
    h=profile(t,xy,False)
    e=abs(h-expected)
    if max(e)>limit or not np.isfinite(h).all():
        i=np.argmax(e)
        raise ValueError(f"{name} {xy[i]} height {h[i]} error {e[i]}")
    return h


def coincident(tri,material):
    """Different finishes on the same plane can shimmer from the court.

    Scope is the large, axis-aligned surfaces in the portico above the
    walking floor. The 0.22 mm plane window tolerates float32 packing.
    Ignore intersections up to 90 square cm and buried opposing faces.
    """
    n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    c=tri.mean(axis=1)
    use=((np.amax(abs(n),axis=1)>.008)&(c[:,2]>2.2)&(abs(c[:,0])<18.)
         &(tri[:,:,1].min(axis=1)<14.))
    tri,n,c,material=tri[use],n[use],c[use],material[use]
    alarms=[]
    for a in range(3):
        sub=np.where(np.ptp(tri[:,:,a],axis=1)<.00005)[0]
        poly=polygons(tri[sub][:,:,[k for k in range(3) if k!=a]])
        i,j=STRtree(poly).query(poly,predicate="intersects")
        u,v=sub[i],sub[j]
        same=((u<v)&(n[u,a]*n[v,a]>0)&(abs(c[u,a]-c[v,a])<.00022)
              &(material[u]!=material[v]))
        x=area(intersection(poly[i[same]],poly[j[same]]))
        for idx in np.flatnonzero(x>.009):
            alarms.append([a,float(c[u[same][idx],a]),float(x[idx])])
    if alarms:raise ValueError(f"Review {len(alarms)} overlapping triangles near {alarms[0]}")
    return dict(triangles=len(tri),tolerance_m2=.009,plane_tolerance_mm=.22,issues=alarms)


def check(model):
    scene=json.loads((model/"scene.json").read_text())
    if scene["metadata"]["plaza"]!=json.loads(json.dumps(s.META)):
        raise ValueError("Inconsistent navigation heights")
    tri={}
    material={}
    poses=[]
    report={}
    with np.load(model/"meshes.npz",allow_pickle=False) as src:
        for p in scene["parts"]:
            if p["group"]!="teaching":continue
            k=p["key"]
            name=p["name"].removeprefix("teaching_")
            if p["instances"]:
                if name.startswith("sash"):
                    poses.extend(frame(np.array(p["instances"])[:,:3]))
                continue
            v=frame(src[k+"v"])
            f=src[k+"f"]
            tri[name]=v[f]
            material[name]=src[k+"m"]
            if name=="flights":report["steps"]=solid(name,v,f)
    slab=np.concatenate([tri[k] for k in ("flights","tiers","lawn","portal","east_floor","garden_gallery")])
    slab=slab[slab[:,:,2].max(axis=1)<s.DECK+.037]
    count=0
    stairs={}
    for flight in s.FLIGHTS:
        # Test each side of all risers. The side landings slope toward
        # the turf and the approach lane, hence samples just 14 mm back.
        line=np.linspace(flight.left+.382,flight.right-.382,61)
        xy=[]
        target=[]
        for j in range(flight.n):
            a=flight.lo+flight.tread*j
            for fraction in (-.014,.014):
                xy.extend([(q,a+fraction) if flight.axis else (a+fraction,q) for q in line])
                target.extend([flight.z1+(j+(fraction>0))*flight.rise]*len(line))
        h=sample(slab,np.asarray(xy),target,flight.key)
        dz=np.diff(h.reshape(flight.n,2,-1),axis=1)
        err=np.max(abs(dz-flight.rise))
        if max(abs(dz.flatten()))>.18 or err>.009:raise ValueError(flight.key)
        stairs[flight.key]=dict(risers=flight.n,rise_m=round(flight.rise,6),
                                 max_error_m=round(float(err),5),samples=len(xy))
        count+=len(xy)
    report.update(flights=stairs,treads=sum(a.n for a in s.FLIGHTS),samples=count)
    # Physical supports, including joints either side of the short returns.
    land={}
    for a in s.EXITS:
        u=np.linspace(a.left+.18,a.right-.18,13)
        xy=np.array([(x,v) for x in u for v in np.linspace(a.hi+.002,s.RAMP+.201,103)])
        target=s.RIGHT+np.clip((xy[:,1]-a.hi)/(s.RAMP-a.hi),0.,1.)*(s.LAWN-s.RIGHT)
        h=sample(slab,xy,target,a.key,.012)
        land[a.key]=dict(samples=len(h),max_error_m=round(float(max(abs(h-target))),6))
    report["slopes"]=land
    # Retaining wall. Project X/Z coordinates, taking the most westerly
    # stone face, so a hole exposing the inner structure cannot pass.
    xy=np.array([(u,z) for u in np.linspace(-s.INNER_EDGE+.015,s.INNER_EDGE-.015,198)
                 for z in np.linspace(s.LAWN+.017,s.DECK-.01,33)])
    guard=tri["portal"][:,:,[0,2,1]].copy()
    guard=guard[guard[:,:,2].max(axis=1)<s.LIP+.18]
    guard[:,:,2]*=-1
    cover=profile(guard,xy,False)
    near=profile(guard,xy,True)
    if not np.isfinite(near).all() or max(abs(-near-s.LIP-.045))>.02:
        raise ValueError("Interrupted retaining wall")
    if not np.isfinite(cover).all():raise ValueError("No return to portal floor")
    report["retaining_wall"]=len(xy)
    structural=["portal","lintels","wings"]
    report["face_check"]=coincident(np.concatenate([tri[k] for k in structural]),
                                    np.concatenate([material[k] for k in structural]))
    # Clear, covered longitudinal walks below the inner bridge. Include
    # soffit, couplings and light fittings. Keep away from the columns.
    tr=np.concatenate([tri[k] for k in ("portal","lintels","wings","drainage")])
    over=tr[tr[:,:,2].min(axis=1)>s.DECK+.116]
    report["clearance"]={}
    for key,x,y1,y2 in (("deck",0.,.33,12.842),("left",-14.278,.57,13.17),
                        ("right",14.278,.57,13.17),("west_left",-14.41,s.REAR+.58,s.FAR-.13),
                        ("west_right",14.41,s.REAR+.58,s.FAR-.13)):
        xy=np.array([(u,v) for u in np.linspace(x-.95,x+.95,21) for v in np.linspace(y1,y2,133)])
        ground=profile(slab,xy,False)
        space=profile(over,xy,True)-ground
        if not np.isfinite(space).all() or min(space)<2.12:
            i=np.argmin(space)
            raise ValueError(f"{key} at {xy[i]} headroom {space[i]}")
        report["clearance"][key]=dict(samples=len(xy),minimum_m=round(float(min(space)),5))
    # Measured window centres at the rear and sill heights at each wing.
    aims=[(x,s.REAR,s.SILL+j*3.824) for j in range(3) for x in (-s.SPAN,0.,s.SPAN)]
    for j in range(4):
        aims.extend([(-s.INSIDE,s.SOUTH+k*s.SPAN,s.SILL+3.824*j) for k in range(1,7)])
        aims.extend([(s.INSIDE,s.NORTH+k*s.SPAN+t,s.SILL+3.824*j)
                     for t in (-1.86,1.86) for k in range(7)])
    delta=cKDTree(poses).query(aims)[0]
    if max(delta)>.0002:raise ValueError(f"Window location error {max(delta)}")
    report["windows"]=dict(instances=len(poses),anchors=len(delta),max_error_mm=round(float(max(delta)*1000),6))
    report["sha256"]=sha256((model/"meshes.npz").read_bytes()).hexdigest()
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("model",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    report=check(args.model)
    with args.output.open("x") as f:json.dump(report,f,indent=2)
    print("Teaching",report["treads"],"steps",report["samples"],"samples",report["windows"])
