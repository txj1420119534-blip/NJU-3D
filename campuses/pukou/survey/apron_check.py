"""Read back the assembled planting, parking and edge furniture at South Gate."""
from hashlib import sha256
from pathlib import Path
from math import cos,sin
import argparse
import json
import sys

import numpy as np
from shapely import MultiPoint,LineString,box,union_all

here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent/"models")]
from orchard_check import meshes
from yu_check import sameplane
from monument_check import solid
from stations import ENTRY,GATE
import gate_square as sq
import gate_house as g
import gate_portico as arch


def hits(tri,lo,hi):
    """Separating axes between a triangle and an axis-aligned solid."""
    low,high=np.array(lo),np.array(hi)
    mask=((tri.min(axis=1)<high)&(tri.max(axis=1)>low)).all(axis=1)
    if not mask.any():return 0
    q=tri[mask]-.5*(low+high)
    half=.5*(high-low)
    edges=q[:,[1,2,0]]-q
    normal=np.cross(edges[:,0],edges[:,1])
    axes=[normal]
    for unit in np.eye(3):
        for j in range(3):axes.append(np.cross(edges[:,j],unit))
    keep=np.ones(len(q),bool)
    for axis in axes:
        reach=abs(axis)@half
        proj=(q*axis[:,None,:]).sum(axis=2)
        keep&=(proj.min(axis=1)<=reach)&(proj.max(axis=1)>=-reach)
        if not keep.any():break
    return int(keep.sum())


def boxes():
    for sign in (-1,1):
        x=sign*g.X
        y=GATE+g.Y
        z=ENTRY+g.DECK
        yield "canopy",(x-g.W/2,y,ENTRY+arch.CAP),(x+g.W/2,y+g.D,ENTRY+g.H)
        yield "arcade",(x-5.86,y+.91,z+.036),(x+5.86,y+2.458,ENTRY+3.944)
        l,r=sorted((x+sign*arch.INNER,x+sign*arch.OUTER))
        yield "pavilion",(l,y+arch.FRONT,z),(r,y+arch.REAR,ENTRY+arch.CAP)
        u=12.*sign
        yield "tower",(u-1.836,GATE-1.836,ENTRY+.173),(u+1.836,GATE+1.836,ENTRY+g.s.TOP)
        for a in (-1.5,-.5,.5,1.5):
            for b in (g.SET,g.D-g.SET):
                t=x+a*g.PITCH
                yield "column",(t-.313,y+b-.313,z),(t+.313,y+b+.313,ENTRY+arch.CAP)


def plants(scene,src):
    count=0
    total=0
    tested=0
    collisions=[]
    for p in scene["parts"]:
        if p["group"] not in ("grove","garden","lighting","copse","cars",sq.TREE):continue
        close=[pose for pose in p["instances"] if 3.<abs(pose[0])<49. and -413.<pose[1]<-378.]
        if not close:continue
        k=p["key"]
        vert=src[k+"v"].astype(float)
        faces=src[k+"f"]
        for u,v,z,rad,scale in close:
            c,s=cos(rad),sin(rad)
            mat=np.array([[c,s,0.],[-s,c,0.],[0.,0.,1.]])
            points=vert@mat*scale+[u,v,z]
            low=points.min(axis=0)
            high=points.max(axis=0)
            count+=1
            for name,a,b in boxes():
                if (high<a).any() or (low>b).any():continue
                n=hits(points[faces],a,b)
                if n:collisions.append([p["name"],round(u,3),round(v,3),name,n])
                tested+=1
            total+=len(faces)
    if collisions:raise ValueError(("Objects in gate",collisions[:8]))
    return dict(instances=count,triangles=total,narrow_tests=tested,overlaps=0)


def parking(scene,src):
    cars=[]
    below=[]
    for p in scene["parts"]:
        if p["group"]!="cars":continue
        for pose in p["instances"]:
            x,y,z,a,scale=pose
            if abs(x)>37 or not -430.<y<-400.:continue
            tri,_=meshes([dict(p,instances=[pose])],src,"cars")
            points=tri[p["name"]].reshape(-1,3)
            cars.append(MultiPoint(points[:,:2]).convex_hull)
            below.append(float(points[:,2].min()))
    if not cars:return None
    if len(cars)!=12:raise ValueError(("Parking count",len(cars)))
    edges=[]
    approaches=[]
    for side,end in ((-1,sq.WEST),(1,sq.EAST)):
        line=LineString([(side*sq.RAIL,sq.RETURN),(side*33.86,-411.712),end])
        edges.append(line.buffer(.134))
        x=side*(g.X-g.PITCH)
        y=GATE+g.Y
        approaches.append(box(x-g.RAMP,y+g.RAMP_BOTTOM[0],x+g.RAMP,y+g.PAD[1]))
    d=min(a.distance(b) for i,a in enumerate(cars) for b in cars[i+1:])
    f=union_all(edges).distance(union_all(cars))
    r=union_all(approaches).distance(union_all(cars))
    dz=max(abs(h-ENTRY-.071) for h in below)
    if d<.09 or f<.12 or r<2. or dz>.007:
        raise ValueError(("Cars",d,f,r,dz))
    return dict(count=len(cars),between_m=round(d,5),rail_m=round(f,5),
                ramp_m=round(r,5),wheel_gap_m=round(dz,5))


def fixtures(scene,src):
    parts,mats=meshes(scene["parts"],src,sq.KEY)
    n,errors=sameplane(parts,mats)
    if errors:raise ValueError(("Overlaid materials",errors[:3]))
    for p in scene["parts"]:
        if p["group"]!=sq.KEY:continue
        k=p["key"]
        solid(p["name"],src[k+"v"].astype(float),src[k+"f"])
    anchors=[]
    # Both ends must marry to actual south perimeter masonry, when present.
    wall=next((p for p in scene["parts"] if p["name"]=="fences_wall"),None)
    if wall:
        v=src[wall["key"]+"v"]
        ring=parts[sq.KEY+"_railings"].reshape(-1,3)
        for end in (sq.WEST,sq.EAST):
            q=np.asarray(end)
            def near(p):
                d=p[np.linalg.norm(p[:,:2]-q,axis=1)<.45]
                d=d[(d[:,2]>ENTRY-.1)&(d[:,2]<ENTRY+1.995)]
                if len(d)<4:raise ValueError(("Missing fence end",end))
                return MultiPoint(d[:,:2]).convex_hull
            gap=near(v).distance(near(ring))
            if gap>.02:raise ValueError(("Fence",end,gap))
            anchors.append(round(gap,6))
    return dict(faces=sum(map(len,parts.values())),checked_material_faces=n,perimeter_gaps_m=anchors)


def check(root):
    scene=json.loads((root/"scene.json").read_text())
    with np.load(root/"meshes.npz",allow_pickle=False) as src:
        result=dict(planting=plants(scene,src),vehicles=parking(scene,src),
                    yard=fixtures(scene,src),sha256=sha256((root/"meshes.npz").read_bytes()).hexdigest())
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("model",type=Path)
    args=parser.parse_args()
    print(json.dumps(check(args.model),indent=2))
