"""Cross-sections and tyre contacts on the exported triangle surfaces."""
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
from yun_check import meshes
from yun_edge_check import load,extent,range_on
import yun_lane as a
import yun


def road(name,line,w,g,p):
    d=np.linspace(.153,line.length-.153,1+int(np.ceil(line.length/.179)))
    def section(t):return sh.get_coordinates(sh.line_interpolate_point(line,t))
    mid=section(d)
    v=section(np.minimum(d+.759,line.length))-section(np.maximum(d-.759,.0))
    v=v[:,::-1]*[-1.,1.]/np.linalg.norm(v,axis=1)[:,None]
    xy=np.vstack([mid+v*(w*q) for q in (-.443,-.212,0.,.212,.443)])
    z=profile(p,xy,False)
    h=profile(g,xy,False)
    if not np.isfinite(z+h).all():
        raise ValueError(("Missing surface",name,xy[~np.isfinite(z+h)][:5]))
    above=z-h
    z=z.reshape(5,-1)
    run=np.linalg.norm(np.diff(xy.reshape(5,-1,2),axis=1),axis=2)
    slope=np.abs(np.diff(z,axis=1))/run
    cross=np.abs(z[-1]-z[0])/(.886*w)
    if above.min()<.062 or above.max()>.098 or slope.max()>.065 or cross.max()>.04:
        j,k=np.unravel_index(np.argmax(slope),slope.shape)
        raise ValueError((name,above.min(),above.max(),slope.max(),cross.max(),
                          xy[j*len(d)+k],mid[cross.argmax()]))
    return dict(m=round(float(line.length),3),samples=len(xy),
                lift_mm=np.round([above.min()*1000.,above.max()*1000.],3).tolist(),
                longitudinal_max=round(float(slope.max()),6),
                cross_max=round(float(cross.max()),6))


def contact(root,scene,tracks,key,body,count,margin):
    top=extent(tracks)
    touch=[]
    solids=[]
    with np.load(root/"meshes.npz",allow_pickle=False) as src:
        for name,t in meshes(src,scene,key):
            v=t.reshape(-1,3)
            if name in {"wheel","tyre"}:
                z=v[:,2].min()
                # Both ends of the tread's contact line and the centre.
                points=np.unique(v[abs(v[:,2]-z)<1.e-6,:2],axis=0)
                if len(points)!=2:raise ValueError(("Tyre tread",name,len(points)))
                touch.append(np.c_[np.vstack([points.mean(axis=0),points]),[z]*3])
            elif name.startswith(body):
                solids.append(sh.MultiPoint(v[:,:2]).convex_hull)
    if len(solids)!=count or len(touch)!=4*count:raise ValueError((key,len(solids),len(touch)))
    points=np.vstack(touch)
    diff=abs(profile(tracks,points[:,:2],False)-points[:,2])
    centre=float(diff[::3].max())
    dist=min(top.boundary.distance(s) if top.contains(s) else -1. for s in solids)
    if not np.isfinite(diff).all() or centre>.0002 or diff.max()>.0035 or dist<margin:
        raise ValueError(("Contacts",key,centre,diff.max(),dist))
    return dict(bodies=len(solids),wheels=len(touch),contact_mm=round(1000.*centre,4),
                across_tread_mm=round(1000.*float(diff.max()),4),
                edge_m=round(dist,4)),solids


def annexes(root,scene,g,p):
    # Test the low foundations at their actual undersides, including
    # the two shutters facing the nursery lane on the small slope.
    pads={}
    with np.load(root/"meshes.npz",allow_pickle=False) as src:
        def read(key):
            return np.concatenate([v for _,v in meshes(src,scene,key)])
        for k,z in (("yunHut",6.192),("yunStore",a.STORE[-1]),("yunFieldHouse",a.REAR[-1])):
            t=read(k)
            floor=t[:,:,2].min()
            top=t[:,:,2].max()
            base=t[(abs(t[:,:,2]-floor)<.0001).all(axis=1)]
            poly=sh.MultiPoint(base[:,:,:2].reshape(-1,2)).convex_hull
            bottom,high,n=range_on(g,poly)
            if bottom<floor+.233 or abs(z-top)>.1 or poly.area<15:
                raise ValueError((k,z,floor,top,bottom,high,poly.area))
            pads[k]=dict(min_cover_m=round(bottom-floor,4),roof_m=round(float(top),4),samples=n)
        canopy=read("yunBlue")
        bikes=read("yunCycles")
        wall=read("home26")
        wall=wall[wall[:,:,2].min(axis=1)<6.048]
        gap=wall[:,:,0].max()
        gap=canopy[:,:,0].min()-gap
        x,y,w,d,h=a.BLUE
        # Stay to the east of the cycles when crossing the shelter.
        test=sh.LineString([(x+.981,y-d*.5+.067),(x+.981,y+d*.5-.067)])
        clear=test.distance(sh.MultiPoint(bikes[:,:,:2].reshape(-1,2)))
        xy=np.array([(x+.981+i,j) for j in np.linspace(y-d*.5+.04,y+d*.5-.04,178)
                     for i in (-.32,.0,.32)])
        low=profile(p,xy,False)
        head=profile(canopy,xy,True)
        if not np.isfinite(low+head).all() or min(head-low)<2.02 or gap<.141 or clear<.352:
            raise ValueError(("Shelter",gap,clear,min(head-low)))
        posts=np.array([[q,r] for k,q,r,*_ in scene["barriers"] if k=="yunBlue"])
        depth=profile(p,posts,False)-profile(canopy,posts,True)
        if (len(posts)!=11 or not np.isfinite(depth).all() or depth.min()<.025
                or depth.max()>.236):raise ValueError(("Post contact",depth))
        pads["yunBlue"]=dict(samples=len(xy),passage_m=round(float(min(head-low)),4),
                             wall_gap_m=round(float(gap),4),post_count=len(posts),
                             cycle_clearance_m=round(float(clear),4))
    return pads


def portals():
    for n in yun.NUMBERS:
        x,y,_,_=a.portal(n)
        yield str(n),sh.LineString([(x,a.yn(x)),(x,y)]),3.788


def check(root):
    b=(root/"scene.json").read_bytes()
    scene=json.loads(b)
    parts=load(root,scene,east=-442.)
    g=parts["land_terrain"]
    tracks=parts["land_tracks"]
    p=np.concatenate([tracks,parts["land_walkways"]])
    lines=[("curve",a.district(),a.WIDTH),("court",a.court(),a.WIDTH_IN),
           ("north",a.north(),4.71),("row",a.corridor(),3.762),
           ("spur",a.spur(),3.231),("garden",a.garden(),3.284),
           ("join",a.join(),6.1),*portals()]
    rows={n:road(n,r,w,g,p) for n,r,w in lines}
    vans,_=contact(root,scene,tracks,"yunShuttle","coach_",2,.04)
    parked,bodies=contact(root,scene,tracks,"yunCars","vehicle_",11,.057)
    mid=a.court()
    sides=[[],[]]
    for t in bodies:
        q=t.centroid
        sides[int(q.y>a.yn(q.x))].append(t)
    clear=2*min(t.distance(mid) for t in bodies)
    apart=sh.union_all(sides[0]).distance(sh.union_all(sides[1]))
    ends=min(t.distance(u) for group in sides for i,t in enumerate(group) for u in group[:i])
    paths=min(t.distance(line) for _,line,_ in portals() for t in bodies)
    if min(clear,apart)<2.60 or ends<.97 or paths<2.31:
        raise ValueError(("Parking",clear,apart,ends,paths))
    parked.update(through_m=round(clear,4),opposite_m=round(apart,4),
                  end_m=round(ends,4),to_walk_axis_m=round(paths,4))
    return dict(source_sha256=sha256(b).hexdigest(),roads=rows,coaches=vans,cars=parked,
                annexes=annexes(root,scene,g,p))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    val=check(args.root)
    dump(args.out,val)
    print(val)
