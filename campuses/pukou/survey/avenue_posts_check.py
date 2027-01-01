"""Re-read the lamps, bins, rail, three parked cars and pedestrian gaps."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from shapely.affinity import rotate,translate

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent),str(HERE.parent/"models")]
import avenue_posts as g
import avenue_bays as b
import yu
import post_observe
from avenue_garden import beds
from avenue_surface import outline,lips
from monument_check import profile
from park_turn import world


def check(root):
    scene=json.loads((root/"scene.json").read_bytes())
    parts={p["name"]:p for p in scene["parts"]}
    def poses(key,n):
        data=np.array(parts[key]["instances"])
        if data.shape!=(n,5):raise ValueError((key,data.shape,n))
        return data

    def footprint(points,pose):
        x,y,_,yaw,scale=pose
        hull=sh.MultiPoint(points[:,:2]*scale).convex_hull
        return translate(rotate(hull,yaw,(0.,0.),use_radians=True),x,y)

    with np.load(root/"meshes.npz",allow_pickle=False) as pack:
        def read(name):
            k=parts[name]["key"]
            return pack[k+"v"][pack[k+"f"]].astype(float)
        road=read("land_tracks")
        road=road[(road[:,:,0].min(1)<36.)&(road[:,:,0].max(1)>-26.)&
                  (road[:,:,1].min(1)<-190.)&(road[:,:,1].max(1)>-390.)]
        supports={key:read(g.GREEN+"_"+key) for key in beds()}
        supports["stairs"]=read("teaching_roadsideGrass")
        railing=read(g.HARD+"_railing")
        light=read(g.HARD+"_paired")
        wheel=read(g.PARKED+"_tyre")
        bodies=[read(g.PARKED+"_vehicle_"+str(i)).reshape(-1,3) for i in range(3)]
        trees=[]
        for k in ("teaching_lane_tree0","teaching_lane_tree1"):
            points=pack[parts[k]["key"]+"v"]
            trees.extend(footprint(points,v) for v in parts[k]["instances"]
                         if np.linalg.norm(np.subtract(v[:2],g.LAMPS[0][:2]))<10.)

    out={}
    def errors(key,dz,limit=.00011):
        if not np.isfinite(dz).all() or max(abs(dz))>limit:
            raise ValueError(("Off support",key,dz.min(),dz.max()))
        out[key]=dict(n=len(dz),max_mm=round(float(max(abs(dz))*1000),4))

    lamps=poses(g.HARD+"_paired",len(g.LAMPS))
    banners=poses(g.HARD+"_banners",sum(v[-1] for v in g.LAMPS))
    allow=np.array([v[-1] for v in g.LAMPS])
    errors("banners",(banners-lamps[allow]).ravel())
    short=poses(g.HARD+"_bow",1)
    all_posts=np.vstack((lamps,short))
    base=[profile(supports[name],p[None,:2],False)[0]
          for p,name in zip(all_posts,(*g.LAMP_BEDS,"bow"))]
    errors("footings",all_posts[:,2]-base)
    taps=poses(g.HARD+"_twins",4)
    errors("bins",taps[:,2]-profile(road,taps[:,:2],False))
    tyres=poses(g.PARKED+"_tyre",12)
    errors("tyres",tyres[:,2]+tyres[:,4]*wheel[:,:,2].min()-profile(road,tyres[:,:2],False))
    # Check all seven posts, using the upper rail and the surface under it.
    l,r,v=g.RAIL
    xy=np.array([yu.world(t,v) for t in np.linspace(l,r,7)])
    height=profile(railing,xy,False)-profile(road,xy,False)
    errors("rail",height-1.017,.001)
    pad=np.array([profile(road,np.array([yu.world(t,v)]),False)[0] for t in (l,r)])
    out["rail_change_m"]=round(float(pad[1]-pad[0]),5)
    # Check the placements against the original photo controls, not the
    # snapped coordinates on the planting pocket or the hedge line.
    data=post_observe.survey()
    top=lamps[0,2]+float(light[:,:,2].max())
    out["head_m"]=round(float(top),5)
    out["estimated_top_delta_m"]=round(top-data["lamp"][1]["xyz"][2],4)
    if abs(out["estimated_top_delta_m"])>.152:raise ValueError("Head height")
    out["photo"]=data
    lens=light.reshape(-1,3)
    head=footprint(lens[lens[:,2]>6.65],lamps[0])
    if len(trees)!=2:raise ValueError(("Tree count near teaching lamp",len(trees)))
    gap=head.distance(sh.union_all(trees))
    if gap<.12:raise ValueError(("Foliage at lamp",gap))
    out["lamp_tree_clearance_m"]=round(gap,4)

    street=outline()
    pads=beds()
    deck=sh.union_all([street,*map(world,lips())])
    gap=sh.union_all(list(pads.values())).intersection(deck).area
    if gap>1.e-5:raise ValueError(("Bed covers street",gap))
    out["overlap_m2"]=gap
    rows=iter((b.WEST,b.EAST,b.SIDE))
    parcels=[]
    shells=[]
    stops=[]
    walk=sh.union_all([sh.LineString(k["points"]) for k in scene["lanes"] if k["name"]=="南段步道"])
    for key,x,y,w,d,z,h,angle in scene["barriers"]:
        if key not in (g.PARKED,g.HARD,g.GREEN):continue
        shape=rotate(sh.box(x-w*.5,y-d*.5,x+w*.5,y+d*.5),angle,use_radians=True)
        stops.append(shape)
        if key==g.PARKED:
            row=next(rows)
            bay=sh.Polygon([row.point(0),row.point(1),row.point(1,row.depth),row.point(0,row.depth)])
            i=len(parcels)
            pose=poses(g.PARKED+"_vehicle_"+str(i),1)[0]
            if max(abs(tyres[i*4:i*4+4,4]-pose[4]))>1.e-6:raise ValueError("Axle scale")
            car=footprint(bodies[i],pose)
            if not bay.covers(car) or not shape.covers(car):
                raise ValueError(("Body outside",row.name,car.difference(bay).area))
            shells.append(round(car.distance(bay.boundary),4))
            if not bay.covers(shape):raise ValueError(("Outside bay",row.name))
            parcels.append(round(shape.distance(bay.boundary),4))
        if key==g.HARD and h>6. and not deck.disjoint(shape):
            raise ValueError(("Lamp in road",x,y))
    if len(parcels)!=3:raise ValueError(("Vehicles",parcels))
    out["bay_clearance_m"]=parcels
    out["body_clearance_m"]=shells
    objects=sh.union_all(stops)
    routes=[walk,sh.LineString([(-34.,-310.51),(2.,-310.51)]),
            sh.LineString([(-13.,-269.411),(24.,-269.411)]),
            sh.LineString([(1.,-380.),(1.,-197.)])]
    out["centre_clearance_m"]=[round(objects.distance(t),4) for t in routes]
    if min(out["centre_clearance_m"])<.67:raise ValueError(("Pinch",out["centre_clearance_m"]))
    return out


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    data=check(args.root)
    with args.out.open("x") as f:json.dump(data,f,indent=2,allow_nan=False)
    for k,v in data.items():
        if k!="photo":print(k,v)
