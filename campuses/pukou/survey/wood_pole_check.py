"""Measure the white mast, its footing and the surrounding slope after export."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from monument_check import profile
from poly_green_check import place
from yun_check import meshes
from yun_edge_check import load,range_on
import wood_pole as w


def span(ground,lines):
    # A difference of two linear surfaces is extremal at vertices of
    # the projected intersections, including edges of the terrain grid.
    def level(t,xy):
        a,b,c=t.transpose(1,0,2)
        n=np.cross(b-a,c-a)
        return a[:,2]-np.sum(n[:,:2]*(xy-a[:,:2]),axis=1)/n[:,2]
    a,b,c=lines.transpose(1,0,2)
    lower=lines[np.cross(b-a,c-a)[:,2]<-1.e-8]
    hull=sh.polygons(lower[:,:,:2])
    terrain=sh.polygons(ground[:,:,:2])
    i,j=sh.STRtree(terrain).query(hull,predicate="intersects")
    xy,k=sh.get_coordinates(sh.intersection(hull[i],terrain[j]),return_index=True)
    gaps=level(lower[i[k]],xy)-level(ground[j[k]],xy)
    if not np.isfinite(gaps).all() or min(gaps)<2.35:
        raise ValueError(("Suspended lines",min(gaps)))
    return round(float(min(gaps)),5)


def body(src,scene,ground):
    parts=dict(meshes(src,scene,w.KEY))
    if set(parts)!={"mast","plinth","upper","lower","panels","lines"}:raise ValueError(parts.keys())
    wall=parts["plinth"]
    base=wall[(wall[:,:,2]<9.121).all(axis=1)]
    if not len(base):raise ValueError("Missing concrete foot")
    outline=sh.MultiPoint(base[:,:,:2].reshape(-1,2)).convex_hull
    centre=sh.Point(w.X,w.Y)
    floor,upper,count=range_on(ground,outline)
    # Compare both ends of the foundation with clipped terrain faces.
    bottom=float(wall[:,:,2].min())
    shaft=parts["mast"].reshape(-1,3)
    top=float(shaft[:,2].max())
    if (outline.centroid.distance(centre)>.0001 or
            abs(outline.bounds[2]-w.X-w.HALF)>.0001 or
            floor<bottom+.165 or upper>w.FOOT-.19 or
            abs(top-w.TIP)>.0001 or abs(shaft[:,2].min()-(w.FOOT-.031))>.0001):
        raise ValueError(("Footing or tip",floor,upper,bottom,top))
    barriers=[b for b in scene["barriers"] if b[0]==w.KEY]
    if len(barriers)!=1:raise ValueError("Missing obstacle")
    _,x,y,d,b,z,h,_=barriers[0]
    if z>bottom or z+h<top-.0001 or not sh.box(x-d/2.-.0001,y-b/2.-.0001,
                                   x+d/2.+.0001,y+b/2.+.0001).covers(outline):
        raise ValueError("Unprotected base")
    spans=[]
    for k,level,diam in zip(("upper","lower"),(w.UPPER,w.LOWER),w.DIAMETERS):
        v=parts[k].reshape(-1,3)
        # Read the outer tubing at the ring level, excluding the
        # slightly projecting bosses on the lower web.
        arc=v[abs(v[:,2]-level)<.0001,:2]
        width=np.ptp(arc,axis=0)
        mid=(arc.min(axis=0)+arc.max(axis=0))/2.
        if np.max(abs(mid-[x,y]))>.0001 or np.max(abs(width-diam))>.003:
            raise ValueError((k,width,mid))
        spans.append(width.round(5).tolist())
    return dict(triangles=sum(map(len,parts.values())),height_above_base_m=round(top-w.FOOT,5),
                line_clearance_m=span(ground,parts["lines"]),
                collars_xy_m=spans,terrain_clips=count,min_cover_m=round(floor-bottom,5),
                concrete_above_ground_m=np.round([w.FOOT-upper,w.FOOT-floor],5).tolist())


def belt(src,scene,ground):
    contact=[]
    centre=sh.Point(w.X,w.Y)
    n=count=winter=0
    separation=[np.inf,np.inf]
    for p in scene["parts"]:
        if not p["name"].startswith(("xishanTrees_grove","xishanTrees_under")):continue
        v=src[p["key"]+"v"].astype(float)
        f=src[p["key"]+"f"]
        for pose in p["instances"]:
            n+=1
            if "Winter" in p["name"]:winter+=1
            x,y,z,t,s=pose
            vv=place(v,*pose)
            # Bottom ring of each shrub trunk or the buried end rings
            # of the tree buttresses. Do not treat low leaves as roots.
            root=vv[:6] if "_under" in p["name"] else vv[vv[:,2]<z-.081]
            if len(root)<5:raise ValueError(("Root",pose))
            contact.append(np.unique(root,axis=0))
            lo,hi=vv[:,:2].min(axis=0),vv[:,:2].max(axis=0)
            closest=np.clip([w.X,w.Y],lo,hi)
            if np.linalg.norm(closest-[w.X,w.Y])>3.:continue
            tri=vv[f]
            # Include triangles that straddle the split in both checks.
            limit=w.FOOT+.14
            for j,(mask,radius) in enumerate(((tri[:,:,2].min(1)<limit,w.HALF),
                                               (tri[:,:,2].max(1)>=limit,.643))):
                if not np.any(mask):continue
                near=tri[mask]
                if near[:,:,2].max()>35.:raise ValueError("Crown at collar level")
                shell=sh.convex_hull(sh.polygons(near[:,:,:2]))
                gap=float(sh.distance(centre,shell).min())-radius
                separation[j]=min(separation[j],gap)
                count+=len(shell)
    q=np.concatenate(contact)
    depth=profile(ground,q[:,:2],False)-q[:,2]
    if n!=99 or winter!=6 or not np.isfinite(depth).all() or np.min(depth)<.01:
        raise ValueError(("Root cover",n,winter,np.min(depth),q[np.argmin(depth)]))
    if min(separation)<.08 or not np.isfinite(separation).all():
        raise ValueError(("Mast clearance",separation))
    return dict(plants=n,winter=winter,root_points=len(q),min_buried_m=round(float(depth.min()),5),
                projected_facets=count,clearance_foot_and_shaft_m=np.round(separation,5).tolist())


def check(root):
    b=(root/"scene.json").read_bytes()
    scene=json.loads(b)
    ground=load(root,scene,east=-430.)["land_terrain"]
    with np.load(root/"meshes.npz",allow_pickle=False) as src:
        pole=body(src,scene,ground)
        wood=belt(src,scene,ground)
    return dict(source_sha256=sha256(b).hexdigest(),pole=pole,belt=wood)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    ap.add_argument("output",type=Path)
    args=ap.parse_args()
    result=check(args.root)
    dump(args.output,result)
    print(result)
