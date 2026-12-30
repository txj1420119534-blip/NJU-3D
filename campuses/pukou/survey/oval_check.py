"""Read track widths, lettering, jumper boards and the dark north extension.

The independent 400 m annulus and encroachment checks remain in play_check.
This script operates on expanded positions in scene.json and meshes.npz.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from banks_check import normal,extrema
from banks_fit import stats
from platform_fit import camera_matrix,project
import fields as f
import oval_fit as fit

# Pit corners in 3-05_d and 3-05_f, 1024 and 4224 faces respectively.
# The roof hides neither of the southern sand trays.
PITS=[(331,300),(351,304),(325,337),(346.5,339.5),
      (779,394),(800,397),(772,430),(793,434),
      (856,23),(877,26),(850,60),(871,64)]
NORTH_BOX=np.array([(57,469),(115,480),(8,567),(67,578)])/.82+[135.,337.]


def local(t):
    q=t.copy()
    q[...,:2]=(t[...,:2]-[f.X,f.Y])@fit.rotation(f.AZ)
    q[...,2]-=f.Z
    return q


def footprint(t):
    return sh.union_all(sh.polygons(t[:,:,:2]))


def pit_check(apron,pits,sand,paint):
    rims=sorted(sh.get_parts(footprint(pits)),key=lambda q:(q.centroid.x>0,q.centroid.y))
    fill=footprint(sand)
    if len(rims)!=4 or len(sh.get_parts(fill))!=4 or fill.intersection(footprint(apron)).area>1.e-5:
        raise ValueError("Four separate sand trays must interrupt the apron")
    corners=[]
    for rim in rims:
        x,y,a,b=rim.bounds
        if abs(a-x-5.168)>.001 or abs(b-y-9.07)>.001 or len(rim.interiors)!=1:
            raise ValueError(("Rim",rim.bounds))
        corners.append([(x,b),(a,b),(x,y),(a,y)])
        if sh.Polygon(rim.interiors[0]).symmetric_difference(fill.intersection(sh.box(x,y,a,b))).area>.001:
            raise ValueError(("Sand edge",rim.bounds))
    drop=np.min(pits[:,:,2])-np.max(sand[:,:,2])
    if abs(drop-.028)>.0001:raise ValueError(("Recess",drop))
    xy=np.asarray(corners)@fit.rotation(f.AZ).T+[f.X,f.Y]
    def pixel(cam,points):
        return project(camera_matrix(*cam),np.c_[points,np.full(len(points),f.Z+.012)])
    a=stats(pixel(fit.CAM["D"],xy[[0,2,3]].reshape(-1,2))-PITS)
    b=stats(pixel(fit.Q,xy[1])-NORTH_BOX)
    if a["maximum"]>3. or b["maximum"]>12.:raise ValueError(("Pit projection",a,b))
    h=paint.mean(axis=1)
    found=(np.abs(h[:,0])>50.2)&(np.abs(h[:,2]-.0235)<.0002)
    boards=sh.get_parts(footprint(paint[found]))
    if len(boards)!=8:raise ValueError(("Take-off boards",len(boards)))
    return dict(pits=len(rims),sand_m2=fill.area,recess_m=float(drop),corners_D=a,corners_Q=b,
                boards=len(boards))


def marks(lines):
    # Intersect the actual long paint strips, excluding short pace marks.
    t=lines[np.ptp(lines[:,:,1],axis=1)>128.]
    shape=footprint(t)
    rows=[]
    for side,count in ((-1,10),(1,8)):
        for v in (-31.,0.,33.):
            cut=shape.intersection(sh.LineString([(side*37.,v),(side*50.15,v)]))
            centres=sorted(abs(z.centroid.x) for z in sh.get_parts(cut))
            if len(centres)!=count+1:raise ValueError(("Stripe count",side,v,centres))
            e=centres-(f.INNER+np.arange(count+1)*f.LANE)
            if np.max(abs(e))>.0001:raise ValueError(("Stripe spacing",side,v,e))
            rows.append(dict(side=side,v=v,count=count,max_m=float(max(abs(e)))))
    tag=lines[(np.ptp(lines[:,:,0],axis=1)<1.19)&(np.ptp(lines[:,:,1],axis=1)<.9)]
    xy=tag[:,:,:2].mean(1)
    titles=[]
    for v in (-39.5,69.5):
        for j in range(10):
            keep=(abs(xy[:,0]+f.INNER+f.LANE*(j+.5))<.583)&(abs(xy[:,1]-v)<.448)
            if not keep.any():raise ValueError(("Missing number",j,v))
            area=footprint(tag[keep]).area
            if not .047<area<.373:raise ValueError(("Number area",j,v,area))
            titles.append(area)
    if max(abs(np.subtract(titles[:10],titles[10:])))>.0001:
        raise ValueError("Starting and finish stencils differ")
    return dict(sections=rows,numerals=len(titles),paint_m2=sum(titles))


def audit(root):
    sc=json.loads((root/"scene.json").read_text())
    p={part["name"]:part for part in sc["parts"]}
    names=[m["name"] for m in sc["materials"]]
    with np.load(root/"meshes.npz",allow_pickle=False) as src:
        def top(name,*mats):
            key=p[name]["key"]
            t=src[key+"v"].astype(float)[src[key+"f"]]
            if mats:t=t[np.isin(src[key+"m"],[names.index(m) for m in mats])]
            return t[normal(t)[:,2]>1.e-8]
        def surface(*m):return local(top("track_arena",*m))
        red=surface("track")
        fill=surface("pit_sand")
        pits=surface("pit_apron")
        apron=surface("runoff")
        stands=local(top("track_stands"))
        if "press_levels" in p:stands=np.vstack((stands,local(top("press_levels"))))
        lamps=np.asarray(p["track_lights"]["instances"])
        feet=(lamps[:,:2]-[f.X,f.Y])@fit.rotation(f.AZ)
        if np.max(abs(feet-f.MASTS))>.001 or np.max(abs(lamps[:,2]-f.Z))>.001:
            raise ValueError("Track light origins")
        lines=local(top("track_lanes","field_line","field_fade"))
        cap=surface("track_ext")
        dem=top("land_terrain")
        x,y,_=dem.transpose(2,0,1)
        near=dem[(x.min(1)<-212.)&(x.max(1)>-358.)&(y.min(1)<316.)&(y.max(1)>106.)]
        if not sh.coverage_is_valid(sh.polygons(near[:,:,:2])):
            raise ValueError("Cracks in west terrain strip")
        cut=sh.box(-356.,124.,-328.,294.)
        miss=cut.difference(footprint(near)).area
        if miss>1.e-6:raise ValueError(("Hole under stands",miss))
        clearance=extrema(top("track_arena","runoff","track","pit_sand","pit_apron"),near)
        if clearance["min_m"]<.01:raise ValueError(("Intrusion",clearance))
    a=marks(lines)
    b=pit_check(apron,pits,fill,lines)
    # Check the full rectangle inside both extensions, including the
    # four tiny wedges formerly missing at the outside of the bend.
    dry=sh.box(-49.885,-75.075,47.445,75.075).difference(footprint(red))
    if dry.area>.001:raise ValueError(("Exposed corner",dry.area))
    seats=footprint(stands)
    fouled=seats.intersection(footprint(red)).area
    if fouled>.001:raise ValueError(("Grandstand across sprint lanes",fouled))
    lamps=sh.points(feet)
    if not sh.contains(footprint(apron),lamps).all():
        raise ValueError("Light mast off apron")
    gaps=np.stack([sh.distance(lamps,s) for s in
                   (seats,footprint(red),footprint(pits),footprint(apron).boundary)],axis=1)
    if gaps.min()<.35:raise ValueError(("Light base clearance",gaps))
    peaks=fit.invert([f.X,f.Y,f.Z+.016,f.AZ,f.INNER],fit.Q,fit.RIM)
    d=stats(sh.distance(footprint(cap).boundary,sh.points(peaks)))
    if d["maximum"]>.35:raise ValueError(("North apron",d))
    if np.max(abs(np.array([f.X,f.Y,f.Z+.025,f.AZ,f.INNER])-fit.NEW))>.00001:
        raise ValueError("Layout changed, repeat optical registration")
    return dict(scene_sha256=sha256((root/"scene.json").read_bytes()).hexdigest(),
                arrays_sha256=sha256((root/"meshes.npz").read_bytes()).hexdigest(),
                marks=a,jumps=b,ground=clearance,uncovered_m2=dry.area,northern_rim_m=d,
                encroachment_m2=fouled,lamp_clearance_m=(gaps-.34).tolist())


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("model",type=Path)
    cli.add_argument("report",type=Path)
    args=cli.parse_args()
    record=audit(args.model)
    print(record)
    dump(args.report,record)
