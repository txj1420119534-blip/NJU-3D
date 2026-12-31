"""Geometry regression for the four roofs and eight end stairs by Yun Lake.

Read serialized triangles, including repeated local components. Geometry
and fit tolerances test the model. They do not quantify survey accuracy.
"""
import argparse
from hashlib import sha256
import json
from math import cos,sin
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from scipy.spatial import cKDTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
import yun as u


def turn(a):
    return np.array([[cos(a),sin(a)],[-sin(a),cos(a)]])


def meshes(src,scene,key):
    for p in scene["parts"]:
        if p["group"]!=key:continue
        k=p["key"]
        v=src[k+"v"].astype(float)
        f=src[k+"f"]
        for x,y,z,a,s in p["instances"] or [(0.,0.,0.,0.,1.)]:
            pts=v*s
            pts[:,:2]=pts[:,:2]@turn(a)
            pts+=[x,y,z]
            yield p["name"].removeprefix(key+"_"),pts[f]


def terrain(src,scene):
    p=next(p for p in scene["parts"] if p["name"]=="land_terrain")
    k=p["key"]
    t=src[k+"v"].astype(float)[src[k+"f"]]
    return t[np.all(t[:,:,:2].min(axis=1)<(-632.,225.),axis=1)&
             np.all(t[:,:,:2].max(axis=1)>(-790.,131.),axis=1)]


def slab(ground,wall):
    # Refine the grid triangles at the exact contour of the plinth
    # before comparing two horizontal surfaces.
    level=u.FINISH
    floor=wall[(abs(wall[:,:,2]-level)<.0001).all(axis=1)]
    plate=sh.union_all(sh.polygons(floor[:,:,:2]))
    cells=sh.polygons(ground[:,:,:2])
    i=sh.intersects(cells,plate)
    xy,k=sh.get_coordinates(sh.intersection(cells[i],plate),return_index=True)
    a,b,c=ground[i].transpose(1,0,2)
    n=np.cross(b-a,c-a)
    z=a[k,2]-np.sum((xy-a[k,:2])*n[k,:2],axis=1)/n[k,2]
    low=wall[:,:,2].min()
    if (not len(z) or not np.isfinite(z).all() or z.min()<low+.162 or
            z.max()>level-.019 or not 529.<plate.area<566.):
        raise ValueError(("Foundation",plate.area,low,z.min(),z.max(),level))
    return dict(vertices=len(z),area_m2=round(float(plate.area),4),
                ground_range_m=np.round([z.min(),z.max()],5).tolist(),
                min_exposure_m=round(float(level-z.max()),6),
                min_cover_m=round(float(z.min()-low),6))


def stairs(tri,west):
    # Sample three lines on each flight and the intervening turn,
    # then intersect upward for the next flight, floor or attic.
    t=tri.copy()
    t[:,:,0]-=u.WEST if west else u.EAST
    if west:t[:,:,:2]*=-1
    t=t[(t[:,:,0].max(axis=1)>-4.8)&(t[:,:,0].min(axis=1)<0.)&
        (t[:,:,1].max(axis=1)>-1.21)&(t[:,:,1].min(axis=1)<1.21)]
    rise=u.HEIGHT/18
    depth=(3.6-1.127)/8
    obs=[]
    for k in range(6):
        for j in range(18):
            side=1 if j<9 else -1
            start=-3.6 if j<9 else -1.127
            delta=depth*(j%9+.5) if j%9<8 else depth*8+.461
            for lateral in (.274,.61,.936):
                obs.append([start+side*delta,side*lateral,u.FINISH+rise*(k*18+j+1)])
    points=np.array(obs)
    a,b,c=t.transpose(1,0,2)
    n=np.cross(b-a,c-a)
    up=(n[:,2]>1.e-7)
    # Tread planes are horizontal. Use the complete geometry above
    # them for headroom (including inclined roof panels).
    tree=sh.STRtree(sh.polygons(t[:,:,:2]))
    i,k=tree.query(sh.points(points[:,:2]),predicate="intersects")
    usable=np.abs(n[k,2])>1.e-7
    i,k=i[usable],k[usable]
    z=a[k,2]-np.sum((points[i,:2]-a[k,:2])*n[k,:2],axis=1)/n[k,2]
    diff=z-points[i,2]
    foot=np.full(len(points),-np.inf)
    head=np.full(len(points),np.inf)
    keep=up[k]&(diff<.102)
    np.maximum.at(foot,i[keep],diff[keep])
    keep=(~up[k])&(diff>.011)
    np.minimum.at(head,i[keep],diff[keep])
    if (not np.isfinite(head).all() or head.min()<2.01 or abs(foot).max()>.0005):
        raise ValueError(("Stair flight",west,points[head.argmin()],head.min(),
                          points[abs(foot).argmax()],abs(foot).max()))
    return dict(probes=len(foot),rise_m=round(rise,6),going_m=round(depth,6),
                max_error_mm=round(float(abs(foot).max())*1000,5),
                min_headroom_m=round(float(head.min()),5))


def building(src,scene,ground,number):
    key=f"home{number}"
    parts={}
    for name,t in meshes(src,scene,key):
        parts.setdefault(name,[]).append(t)
    wall=parts["walls"][0]
    lower=slab(ground,wall)
    all_parts=np.concatenate([t for group in parts.values() for t in group])
    all_parts[:,:,:2]=(all_parts[:,:,:2]-u.world(number))@turn(-u.AZ)
    ridge=parts["pitched_roof"][0]
    tree=cKDTree(ridge.reshape(-1,3))
    corners=[(*u.world(number,x,y),z) for x in (-u.LENGTH,0.)
             for y,z in ((.0,u.RIDGE),(-u.SOUTH,u.EAVE))]
    err=tree.query(corners)[0]
    if np.max(err)>.00015:raise ValueError(("Ridge or eave",err))
    # An early downpipe was placed at the centre height instead of
    # starting at the ground. Reject that error even out of camera.
    services=parts["services"][0]
    top=services[:,:,2].max()
    if top>u.EAVE+.023 or services[:,:,2].min()>u.FINISH:
        raise ValueError(("Rainwater pipes",number,top))
    lights=[]
    for name,wide,count in (("square_light",False,7),("double_dormer",True,3)):
        h=np.array([t.reshape(-1,3) for t in parts[name]])
        p=(h.min(axis=1)+h.max(axis=1))*.5
        x=((p[:,:2]-u.world(number))@turn(-u.AZ))[:,0]
        expected=[x0 for x0,w,*_ in u.openings(number) if (w==u.BROAD)==wide]
        if len(p)!=count or max(abs(np.sort(x)-expected))>.0002:
            raise ValueError(("Aperture",number,name,x,expected))
        lights.append(len(p))
    if len(parts["stair_flights"])!=12:raise ValueError("Incomplete stair")
    return dict(foundation=lower,dormers=lights,pipe_top_m=round(float(top),4),
                roof_max_mm=round(float(np.max(err)*1000),6),
                triangles=len(all_parts),east=stairs(all_parts,False),
                west=stairs(all_parts,True))


def check(root):
    b=(root/"scene.json").read_bytes()
    scene=json.loads(b)
    with np.load(root/"meshes.npz",allow_pickle=False) as src:
        g=terrain(src,scene)
        report={f"home{j}":building(src,scene,g,j) for j in u.NUMBERS}
    return dict(source_sha256=sha256(b).hexdigest(),buildings=report)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    result=check(args.root)
    dump(args.out,result)
    print("Yun Lake residences",result["buildings"]["home26"])
