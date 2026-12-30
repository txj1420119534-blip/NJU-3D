"""Read back the lane and the concrete apron at the basketball hill."""
from hashlib import sha256
from pathlib import Path
import argparse
import json
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from monument_check import profile
import sentry_site as q


def roadway(earth,road,edge,yard):
    yy=np.arange(90.,q.TURN[1]-.095,.05)
    xx=np.interp(yy,*np.array(q.WAY).T[::-1])
    tracks=[]
    for w in [-2.94,-1.472,0.,1.472,2.94]:
        xy=np.c_[xx+w,yy]
        road_z=profile(road,xy,False)
        dirt_z=profile(earth,xy,False)
        trim=profile(edge,xy,False)
        if not np.isfinite([road_z,dirt_z]).all():raise ValueError("Break in road")
        if abs(road_z-dirt_z-q.APRON).max()>.001:raise ValueError(("Road relief",w))
        if np.any(trim>road_z+.009):raise ValueError(("Curb across road",w,xy[trim>road_z+.009][:2]))
        slope=abs(np.diff(road_z)/np.diff(yy))
        if max(slope)>.105:raise ValueError(("Longitudinal grade",w,max(slope)))
        start=yy>136.
        if np.diff(road_z[start]).max()>.00015:raise ValueError("Hollow on forecourt approach")
        tracks.append(dict(offset=w,peak=float(max(slope)),north=float(max(slope[start[:-1]])),
                           at=float(yy[np.argmax(slope)])))
    offsets=q.THROAT+np.linspace(-3.31,3.31,333)
    def near(d):return np.column_stack(q.world(offsets,q.MOUTH+d))
    from_south=profile(road,near(-.004),False)
    from_yard=profile(yard,near(.004),False)
    joint=abs(from_south-from_yard)
    if not np.isfinite(joint).all() or max(joint)>.0003:raise ValueError(("Joint",max(joint)))
    # Sample the ground below the slab, including the plateau corners.
    u,v=np.mgrid[-30.69:-.62:.153,-9.821:24.72:.148]
    xy=np.column_stack(q.world(u.ravel(),v.ravel()))
    surface=profile(yard,xy,False)
    valid=np.isfinite(surface)
    if valid.sum()<39000:raise ValueError("Insufficient paving")
    residual=abs(surface[valid]-q.patio(v.ravel()[valid]))
    clear=surface[valid]-profile(earth,xy[valid],False)
    if residual.max()>.0002 or clear.min()<.021 or not np.isfinite(clear).all():
        raise ValueError(("Apron",clear.min(),residual.max()))
    print("Xishan",len(yy)*len(tracks),max(r["peak"] for r in tracks),
          "last",max(r["north"] for r in tracks),"joint",max(joint),"yard",sum(valid),min(clear))
    return dict(samples=len(yy)*len(tracks),tracks=tracks,seam_samples=len(joint),
                seam_m=float(max(joint)),patio_samples=int(sum(valid)),min_clearance_m=float(min(clear)),
                levelling_m=float(residual.max()))


def building(parts,data,solid,earth,yard):
    from monument_check import solid as closed
    volumes={}
    for k in ("pitched","tiles","caps","facades","thresholds","pipes","annex",
              "eaves","posts","sheds","smallDoor","darkDoor"):
        name="xishan_"+k
        a=parts[name]["key"]
        # These assemblies can have multiple intersecting closed pieces.
        # Open awning glass and soft curtains are intentionally excluded.
        volumes[k]=closed(name,data[a+"v"].astype(float),data[a+"f"])
    def frame(t):
        a,b,z=t.transpose(2,0,1)
        u,v=q.local(a,b)
        return np.stack([u,v,z],2)
    main=frame(solid("xishan_pitched"))
    walls=frame(solid("xishan_facades"))
    levels=[]
    for x,y,h in ((np.linspace(-q.W+.02,-.02,803),q.H-q.SPAN/2,q.RIDGE),
                  (-q.W+q.WEST*.5,np.linspace(q.SHORT+.004,q.H-q.SPAN/2,352),q.RIDGE),
                  (-.5*q.EAST,np.linspace(.005,q.KNOT-.005,589),q.LOW)):
        xy=np.column_stack(np.broadcast_arrays(x,y))
        crown=profile(main,xy,False)
        soffit=profile(main,xy,True)
        bearing=profile(walls,xy,False)
        if not np.isfinite([crown,soffit]).all():raise ValueError("Roof opening")
        if max(abs(crown-h))>.0002:raise ValueError(("Ridge",max(abs(crown-h))))
        contact=np.isfinite(bearing)
        if sum(contact)<len(xy)*.93:raise ValueError("Lost roof support")
        error=abs(soffit[contact]-bearing[contact])
        if max(error)>.0001:raise ValueError("Gap above wall")
        levels.append(dict(points=len(xy),ridge_m=h,contact=int(sum(contact)),gap_m=float(max(error))))
    # Face east. Cast through the bare masonry with window components removed.
    u=walls[:,:,[1,2,0]]
    ports=[]
    for v in q.CENTRES:
        z=q.FLOOR+1.536
        y=np.linspace(v-.855,v+.855,172)
        xyz=np.column_stack([y,y*0+z])
        section=profile(u,xyz,False)
        jamb=section[0]
        depth=jamb-section
        visible=depth>.321
        if not np.isfinite(depth).all() or sum(visible)!=168 or abs(jamb+.437)>.0001:
            raise ValueError(("Window width",v,sum(visible),jamb))
        if max(abs(depth[visible]-.372))>.0001:raise ValueError(("Window reveal",v,float(min(depth[visible]))))
        ports.append(dict(v=v,reveal_m=float(depth[85]),on_recess=int(sum(visible))))
    # Include tie beams, not just the sloping roof. Sample three tracks
    # through the open eastern shelter between the two rows of supports.
    u,v=np.mgrid[1.96:3.77:.9,-2.661:22.05:.023]
    xy=np.column_stack(q.world(u.ravel(),v.ravel()))
    surface=profile(yard,xy,False)
    ground=profile(earth,xy,False)
    ceiling=profile(np.concatenate([solid("xishan_sheds"),solid("xishan_posts")]),xy,True)
    clear=ceiling-surface
    if not np.isfinite([surface,ground,clear]).all() or min(clear)<2.19 or min(surface-ground)<.025:
        raise ValueError(("East passage",min(clear),min(surface-ground)))
    print("Ridges",sum(s["points"] for s in levels),"recesses",len(ports),
          "covered passage",len(clear),min(clear),min(surface-ground))
    return dict(volumes=volumes,roof=levels,east=ports,shelter_samples=len(clear),
                headroom_m=float(min(clear)),under_pavement_m=float(min(surface-ground)))


def garden(parts,data,solid,earth,yard):
    import shapely as sh
    from poly_green_check import place
    edge=solid("xishanTrees_edging")
    surroundings=["xishan_annex","xishan_facades","xishan_posts"]
    fixed=np.concatenate([solid(k) for k in surroundings])
    fixed=fixed[fixed[:,:,2].min(1)<5.8]
    barrier=sh.union_all(sh.convex_hull(sh.polygons(fixed[:,:,:2])))
    park=[]
    patches=[]
    belt=[]
    wheels=[]
    for k,p in parts.items():
        if not k.startswith(("xishanTrees_","xishanCars_")) or k.endswith(("_edging","_drain")):continue
        geom=data[p["key"]+"v"].astype(float)
        for pose in p["instances"]:
            vertices=place(geom,*pose)
            a,b,h=vertices[np.argmin(vertices[:,2])]
            x,y,z,t,scale=pose
            if k.endswith("_tyre"):
                wheels.append((a,b,h))
            elif k.startswith("xishanCars_vehicle"):
                park.append(sh.MultiPoint(vertices[:,:2]).convex_hull)
            elif k.startswith(("xishanTrees_grove","xishanTrees_under")):
                belt.append((x,y,z,z-h))
            else:
                patches.append((x,y,z,z-h))
    def errors(points,t,max_height):
        a=np.asarray(points)
        level=profile(t,a[:,:2],False)
        gap=abs(a[:,2]-level)
        if not np.isfinite(gap).all() or max(gap)>max_height:
            raise ValueError(("Garden grade",max(gap),a[np.argmax(gap)]))
        if a.shape[1]>3 and min(a[:,3])<.061:raise ValueError(("Root",min(a[:,3])))
        return float(max(gap))
    totals=[len(row) for row in (patches,belt,park,wheels)]
    if totals!=[103,99,5,20]:raise ValueError(("Missing small parts",totals))
    parking=min([a.distance(barrier) for a in park]+
                [a.distance(b) for i,a in enumerate(park) for b in park[:i]])
    if parking<.116:raise ValueError(("Parked cars",parking))
    print("Garden and vehicles",totals,"parking separation",round(parking,3))
    return dict(bed=len(patches),grove=len(belt),cars=len(park),wheels=len(wheels),
                wheel_gap_m=errors(wheels,yard,.001),grove_gap_m=errors(belt,earth,.0001),
                planting_gap_m=errors(patches,edge,.008),parking_gap_m=parking)


def audit(model):
    scene=json.loads((model/"scene.json").read_text())
    parts={p["name"]:p for p in scene["parts"]}
    data=np.load(model/"meshes.npz")
    def solid(name):
        k=parts[name]["key"]
        t=data[k+"v"].astype(float)[data[k+"f"]]
        if name.startswith("land_"):
            x,y,z=t.transpose(2,0,1)
            t=t[(x.min(1)<-455)&(x.max(1)>-530)&(y.max(1)>82)&(y.min(1)<276)]
        return t
    arms=[a for a in scene["lanes"] if a["name"]=="西山路"]
    if len(arms)!=1 or not np.allclose(arms[0]["points"],q.WAY,rtol=0.,atol=.0001):
        raise ValueError("Missing road geometry")
    earth=solid("land_terrain")
    road=solid("land_tracks")
    marks=solid("land_marks")
    patio=solid("xishan_yard")
    report=dict(sha256=sha256((model/"meshes.npz").read_bytes()).hexdigest())
    report["road"]=roadway(earth,road,marks,patio)
    report["buildings"]=building(parts,data,solid,earth,patio)
    report["garden"]=garden(parts,data,solid,earth,patio)
    return report


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("model",type=Path)
    p.add_argument("out",type=Path)
    a=p.parse_args()
    dump(a.out,audit(a.model))
