"""Check the new shoreline, fence and water mask in a serialized assembly."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump,shapes
from monument_check import profile
import yun_edge as e
import lanshan


def load(root,scene,east=-557.):
    parts={}
    with np.load(root/"meshes.npz",allow_pickle=False) as src:
        for m in scene["parts"]:
            k,name=m["key"],m["name"]
            if name not in ("land_terrain","yunLake_water","yunLake_bank",
                            "yunFence_wall","land_tracks","land_walkways"):continue
            if m["instances"]:raise ValueError(name)
            t=src[k+"v"].astype(float)[src[k+"f"]]
            mask=np.all(t[:,:,:2].max(axis=1)>(-815.,-92.),axis=1)
            mask&=np.all(t[:,:,:2].min(axis=1)<(east,354.),axis=1)
            parts[name]=t[mask]
    return parts


def up(t):
    n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    return t[n[:,2]>1.e-8]


def extent(mesh):
    return sh.union_all(sh.polygons(up(mesh)[:,:,:2]))


def range_on(terrain,shape):
    # For each triangle clip against the polygon. The maximum
    # and minimum interpolated level occur on the resulting vertices.
    poly=sh.polygons(terrain[:,:,:2])
    keep=sh.intersects(poly,shape)
    xy,i=sh.get_coordinates(sh.intersection(poly[keep],shape),return_index=True)
    a,b,c=terrain[keep].transpose(1,0,2)
    n=np.cross(b-a,c-a)
    z=a[i,2]-np.sum((xy-a[i,:2])*n[i,:2],axis=1)/n[i,2]
    if not np.isfinite(z).all() or not len(z):raise ValueError("Terrain")
    return float(z.min()),float(z.max()),len(z)


def pond(parts,meta):
    g=parts["land_terrain"]
    water=parts["yunLake_water"]
    top=up(water)
    level=e.WATER
    shape=extent(water)
    nominal=e.bank()
    mask=sh.Polygon(meta["yun_water"]["water"])
    if abs(float(meta["yun_water"]["level"])-level)>1.e-6:
        raise ValueError("Mask level")
    err=max(sh.hausdorff_distance(a.boundary,shape.boundary) for a in (nominal,mask))
    gap=abs(top[:,:,2]-level).max()
    area=sh.area(sh.polygons(top[:,:,:2])).sum()
    if (err>.00016 or gap>.0001 or not shape.is_valid
            or abs(shape.area-area)>.001 or abs(shape.area-nominal.area)>.011):
        raise ValueError(("Water plane",err,gap,area,shape.area))
    low,high,count=range_on(g,shape)
    if high>level-.038:raise ValueError(("Exposed soil",high))
    rim=parts["yunLake_bank"]
    line=sh.get_coordinates(sh.segmentize(nominal.boundary,.077))
    border=profile(rim,line,False)-level
    if not np.isfinite(border).all() or np.max(abs(border-.219))>.0002:
        raise ValueError(("Discontinuous cap",border.min(),border.max()))
    # The first schematic road crossed the water here. Require clear
    # separation from the actual road triangles, not just centrelines.
    lanes=[extent(parts[k]) for k in ("land_tracks","land_walkways") if k in parts]
    pavement=sh.union_all(lanes)
    clearance=shape.distance(pavement)
    if not np.isfinite(clearance) or clearance<1.:raise ValueError(("Wet pavement",clearance))
    return dict(area_m2=round(float(area),4),mask_max_mm=round(err*1000.,5),
                clipped_vertices=count,min_depth_m=round(level-high,5),max_depth_m=round(level-low,5),
                rim_samples=len(line),pavement_distance_m=round(clearance,5))


def edge(scene,parts):
    outer=sh.Polygon(scene["metadata"]["outline"])
    result=e.perimeter(lanshan.perimeter(shapes()[89782182][1]))
    if not outer.is_valid or result.symmetric_difference(outer).area>.0002:
        raise ValueError("Wrong displayed perimeter")
    wall=parts["yunFence_wall"]
    g=parts["land_terrain"]
    pts=[]
    for key,x,y,w,d,z,h,a in scene["barriers"]:
        if key!="yunFence":continue
        for t in (-.42,-.15,.0,.16,.42):
            pts.append([x+t*w*np.cos(a),y+t*w*np.sin(a)])
    samples=np.array(pts)
    top=profile(wall,samples,False)
    floor=profile(g,samples,False)
    off=sh.distance(outer.boundary,sh.points(samples))
    height=top-floor
    if (len(samples)<800 or not np.isfinite(height).all() or off.max()>.0001 or
        np.min(height)<1.62 or np.max(height)>2.65):
        raise ValueError(("Fence",off.max(),height.min(),height.max()))
    return dict(samples=len(samples),height_m=np.round([height.min(),height.max()],4).tolist(),
                max_to_line_mm=round(float(off.max()*1000.),5))


def check(root):
    b=(root/"scene.json").read_bytes()
    scene=json.loads(b)
    lake=next(p for p in scene["parts"] if p["name"]=="yunLake_water")
    with np.load(root/"meshes.npz",allow_pickle=False) as src:
        ids=np.unique(src[lake["key"]+"m"])
    assignments=[(scene["materials"][i]["name"],scene["materials"][i]["style"]) for i in ids]
    if assignments!=[("yun_pool","water")]:raise ValueError(("Lake material",assignments))
    parts=load(root,scene)
    return dict(source_sha256=sha256(b).hexdigest(),pond=pond(parts,scene["metadata"]),
                pool=assignments,closed_edge=edge(scene,parts))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    val=check(args.root)
    dump(args.out,val)
    print(val)
