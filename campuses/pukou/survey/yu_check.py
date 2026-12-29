"""Read the exported east-side geometry in metres.

Probe risers and abutments of the four stairs, soffits in the two open
links and the glazing in the third. No comparison to a render is used
for the height checks. Locations refer to the measured road and courtyard
frame in survey/yu.py. The scene and the walk file are checked separately.
"""
import argparse
from hashlib import sha256
import json
from math import sin,cos
from pathlib import Path
import sys
import numpy as np
from scipy.spatial import cKDTree
from shapely import STRtree,area,intersection,polygons

sys.path.insert(0,str(Path(__file__).resolve().parent))
from monument_check import solid,profile
from plaza_check import sample
import yu as s


def frame(xyz):
    a,b=cos(s.ANGLE),sin(s.ANGLE)
    return (np.asarray(xyz,dtype=float)-[s.X,s.Y,s.Z])@np.array([[a,-b,0.],[b,a,0.],[0.,0.,1.]])


def sameplane(parts,mats):
    """Flag nontrivial overlays of dissimilar materials in the east frame."""
    labels=list(parts)
    ids=np.repeat(np.arange(len(labels)),[len(parts[x]) for x in labels])
    tri=np.concatenate(list(parts.values()))
    material=np.concatenate([mats[x] for x in labels])
    n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    q=np.amax(abs(n),axis=1)>.009
    ids,material,n,tri=ids[q],material[q],n[q],tri[q]
    alarms=[]
    c=tri.mean(axis=1)
    for a in range(3):
        indices=np.where(np.ptp(tri[:,:,a],axis=1)<.00005)[0]
        if not len(indices):continue
        indices=indices[np.argsort(c[indices,a])]
        boundaries=np.diff(c[indices,a])>.00022
        # Pack independent planes into disjoint bands in the 2D index.
        # Never compare hundreds of windows at unrelated depths.
        span=np.ptp(tri.reshape(-1,3),axis=0).max()+1.
        offset=np.cumsum(np.r_[0,boundaries])*span
        pts=tri[indices][:,:,[k for k in range(3) if k!=a]]
        pts[:,:,0]+=offset[:,None]
        poly=polygons(pts)
        i,j=STRtree(poly).query(poly,predicate="intersects")
        u,v=indices[i],indices[j]
        same=((u<v)&(n[u,a]*n[v,a]>0)&(abs(c[u,a]-c[v,a])<.00022)
              &(material[u]!=material[v]))
        x=area(intersection(poly[i[same]],poly[j[same]]))
        for idx in np.flatnonzero(x>.009):
            p,q=u[same][idx],v[same][idx]
            alarms.append([a,round(float(c[p,a]),4),round(float(x[idx]),4),
                           labels[ids[p]],labels[ids[q]],int(material[p]),int(material[q]),
                           c[p].round(3).tolist(),c[q].round(3).tolist(),int(np.sign(n[p,a]))])
    return len(tri),alarms


def check(model):
    scene=json.loads((model/"scene.json").read_text())
    if scene["metadata"]["yu"]!=json.loads(json.dumps(s.META)):
        raise ValueError("Inconsistent navigation heights")
    tri={}
    material={}
    poses=[]
    roads=[]
    count=0
    report={}
    with np.load(model/"meshes.npz",allow_pickle=False) as data:
        for part in scene["parts"]:
            k=part["key"]
            if part["name"] in {"land_tracks","land_walkways"}:
                faces=data[k+"f"]
                points=frame(data[k+"v"])[faces]
                lo,hi=points.min(axis=1),points.max(axis=1)
                roads.append(points[(lo[:,0]<98)&(hi[:,0]>93)&(lo[:,1]<63)&(hi[:,1]>-10)])
            if part["group"]!="yuhui":continue
            tag=part["name"].removeprefix("yuhui_")
            f=data[k+"f"]
            count+=len(f)*max(1,len(part["instances"]))
            if part["instances"]:
                if tag.startswith("sash"):
                    poses.extend(frame(np.array(part["instances"])[:,:3]))
                continue
            v=frame(data[k+"v"])
            tri[tag]=v[f]
            material[tag]=data[k+"m"]
            if tag=="flights":report["stone"]=solid(tag,v,f)
    report["triangles"]=count
    tested,overlaps=sameplane(tri,material)
    if overlaps:raise ValueError(f"Review {len(overlaps)} finish overlaps near {overlaps[0]}")
    report["coincident"]=dict(triangles=tested,plane_tolerance_mm=.22,
                              tolerance_m2=.009,issues=overlaps)
    slab=np.concatenate([tri[k] for k in ("flights","apron","galleries")])
    slab=slab[slab[:,:,2].max(axis=1)<s.LANDING+.033]
    total=0
    steps={}
    for flight in s.FLIGHTS:
        # On each side of a riser, sample ground away from the projecting
        # lip. On the west link the courtyard rises in the reverse direction.
        lane=np.linspace(flight.left+.193,flight.right-.193,61)
        xy=[]
        target=[]
        for i in range(flight.count):
            x=flight.start+flight.going*i
            for delta in (-.015,.015):
                xy.extend([(x+delta,y) for y in lane])
                target.extend([flight.bottom+(i+(delta>0))*flight.rise]*len(lane))
        h=sample(slab,np.asarray(xy),target,flight.key,.0012)
        dz=np.diff(h.reshape(flight.count,2,-1),axis=1)
        error=float(np.max(abs(dz-flight.rise)))
        if np.max(abs(dz))>.181 or error>.0012:raise ValueError(flight.key)
        steps[flight.key]=dict(risers=flight.count,rise_m=round(flight.rise,6),
                                max_error_m=round(error,7),samples=len(xy))
        total+=len(xy)
    report.update(flights=steps,treads=sum(f.count for f in s.FLIGHTS),samples=total)
    report["aprons"]={}
    for key,end,a,b,z in (("south",s.WEST,s.EDGE,s.INNER,s.CARPET),
                           ("lab",s.JOIN,s.BOTTOM,s.ABOVE,s.GRADE)):
        xy=np.array([(x,y) for x in np.linspace(s.ROAD_END+.041,end-.039,151)
                     for y in np.linspace(a+.181,b-.177,25)])
        q=(xy[:,0]-s.ROAD_END)/(end-s.ROAD_END)
        target=s.LANE+(z-s.LANE)*q
        h=sample(slab,xy,target,key,.0012)
        # The calibrated grid is oblique to the avenue. Check the actual
        # road edge at every sampled station, including both far corners.
        ends=np.column_stack([np.full(199,s.ROAD_END),np.linspace(a+.027,b-.027,199)])
        road=profile(np.concatenate(roads),ends,False)
        seam=abs(road-s.LANE)
        if not np.isfinite(road).all() or max(seam)>.032:
            raise ValueError(f"Missing or high curb at {ends[np.argmax(seam)]}")
        report["aprons"][key]=dict(samples=len(h),max_error_m=round(float(max(abs(h-target))),7),
                                   edge_samples=len(road),max_join_m=round(float(max(seam)),6))
    # Actual underside of the bridge plus beams, lighting and end piers.
    # An intersecting column through the sampling area also fails the
    # coverage check below, via the XY projection of the whole pier.
    report["clearance"]={}
    for key,names,x0,x1 in (
        ("entry",("bridge","bridge_detail"),s.BRIDGE+.177,s.REAR-.15),
        ("east",("east_gallery","east_details"),s.BACK+.186,s.END-1.936)):
        solid_links=np.concatenate([tri[name] for name in names])
        above=solid_links[solid_links[:,:,2].min(axis=1)>s.PAD+.052]
        under=solid_links[solid_links[:,:,2].min(axis=1)<=s.PAD+.052]
        for num,mid in enumerate((s.MIDDLE-5.705,s.MIDDLE,s.MIDDLE+5.705)):
            xy=np.array([(x,y) for x in np.linspace(x0,x1,121)
                         for y in np.linspace(mid-.842,mid+.842,17)])
            # Vertical contact with piers whose caps are above the floor.
            base=profile(slab,xy,False)
            inside=profile(under,xy,False)
            space=profile(above,xy,True)-base
            if np.any(inside>base+.061) or not np.isfinite(space).all() or min(space)<2.13:
                raise ValueError(f"{key} {num} headroom {min(space)} intrusion {max(inside-base)}")
            report["clearance"][key+str(num)]=dict(samples=len(xy),minimum_m=round(float(min(space)),5))
    # Looking east at the glass planes from the stone landing. Include
    # both transom and door sheets. Omit the two solid supporting piers.
    yz=np.array([(s.CENTRE+(j-11.5)*.955,h+s.LANDING) for j in range(24)
                 for h in np.linspace(.107,3.269,43) if abs(abs((j-11.5)*.955)-3.902)>.59])
    # Include the connections over the tops of the doors but not the
    # outboard signboard or handles in front of the glass.
    trim=tri["lab_frames"]
    transom=trim[(trim[:,:,2].min(axis=1)>s.LANDING+2.35)&
                  (trim[:,:,2].max(axis=1)<s.LANDING+2.47)]
    face=np.concatenate([tri["laboratory"],transom])[:,:,[1,2,0]]
    front=profile(face,yz,True)
    d=yz[:,1]-s.LANDING
    target=s.GLASS+np.where(d<2.37,.007,np.where(d<2.456,-.089,.0145))
    if not np.isfinite(front).all() or max(abs(front-target))>.00021:
        raise ValueError(f"Missing glass or wall in front of the landing at {yz[np.argmax(abs(front-target))]}")
    report["glass"]=dict(samples=len(yz),max_error_m=round(float(max(abs(front-target))),7))
    # Critical sill positions are independent of masonry tessellation.
    marks=[(x,s.MIDDLE,z) for x in (s.BRIDGE,s.REAR) for z in (3.223,7.643)]
    marks.extend([(s.BACK,s.MIDDLE,z) for z in (3.222,7.598)])
    marks.extend([(s.FACE,s.CENTRE+u,z) for u in (-8.635,8.635) for z in (4.209,8.105)])
    marks.extend([(159.36+6.825*(j+.5),s.INNER+.187,z)
                  for j in range(-5,4) for z in (4.709,8.133,11.557,14.981)])
    dist=cKDTree(poses).query(marks)[0]
    if max(dist)>.0002:raise ValueError(f"Shifted opening at {marks[np.argmax(dist)]}")
    report["windows"]=dict(instances=len(poses),anchors=len(marks),max_error_mm=round(float(max(dist)*1000),6))
    report["sha256"]=sha256((model/"meshes.npz").read_bytes()).hexdigest()
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("model",type=Path)
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    result=check(args.model)
    with args.out.open("x") as f:json.dump(result,f,indent=2)
    print(result["triangles"],"triangles",result["treads"],"risers",
          result["samples"],"stair samples",result["windows"],"windows")
