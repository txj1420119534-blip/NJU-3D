"""Small-scale checks below and in front of the northern dormitories."""
from hashlib import sha256
from pathlib import Path
import argparse
import json
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
import terraces as a
from frame import dump
from monument_check import profile
from platform_fit import project,camera_matrix
from terrace_fit import cameras,BUMP


def supports(read,earth):
    shelves=[]
    joints={}
    for index,row in enumerate(a.SHEDS):
        tri=read(a.COURT+"_shed"+str(index))
        x,u,y,v,z,_,_,_,_=row
        xx,yy=np.meshgrid(np.linspace(x+.005,u-.005,121),np.linspace(y+.015,v-.015,61))
        pts=np.c_[xx.ravel(),yy.ravel()]
        surface=profile(tri[tri[:,:,2].max(1)<z+.005],pts,False)
        floor=profile(earth,pts,False)
        if np.max(abs(surface-z))>.0001 or np.min(surface-floor)<.01 or not np.isfinite(floor).all():
            raise ValueError(("Cut under shelter",index,(surface-floor).min(),(surface-floor).max()))
        shelves.append(dict(points=len(pts),min_m=float(min(surface-floor)),deck_m=float(z)))
    for name,i,l,h,f,z in a.links():
        tri=read(a.KEY+"_"+name)
        normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        slope=np.linalg.norm(normal[:,:2],axis=1)/normal[:,2]
        xy=tri.reshape(-1,3)
        dz=xy[:,2]-profile(earth,xy[:,:2],False)
        if min(normal[:,2])<=1.e-7 or max(slope)>.155 or min(dz)<.037:
            raise ValueError(("Approach",name,float(max(slope)),min(dz)))
        slab=(abs(xy[:,1]-f)<.00005)
        road=read(a.KEY+"_lane"+str(i))
        # Displace the source by 0.2 mm into both sides of the junction.
        from terrace_fit import edges
        pairs=edges(tri)
        ends=pairs[np.all(pairs[:,:,1]>f+.029,axis=1)&(abs(np.diff(pairs[:,:,0],axis=1)[:,0])>.0001)]
        width=np.abs(ends[:,0,0]-ends[:,1,0]).sum()
        t=np.linspace(ends[:,0],ends[:,1],53)[1:-1].reshape(-1,3)
        error=t[:,2]-profile(road,t[:,:2]+[0.,.0002],False)
        if abs(width-(h-l))>.00025 or max(abs(error))>.001 or max(abs(xy[slab,2]-z))>.00006:
            raise ValueError(("Join",name,width,h-l,max(abs(error))))
        joints[name]=dict(samples=len(t),max_mm=float(max(abs(error))*1000),width_m=float(width),
                          min_m=float(min(dz)),slope=float(max(slope)))
    return shelves,joints


def bicycles(d,read):
    decks=[read(a.COURT+"_shed"+str(i)) for i in range(len(a.SHEDS))]
    error=[]
    locations=[]
    for p in d["parts"]:
        k=p["name"]
        if not k.startswith(a.COURT+"_bike"):continue
        tris=read(k)
        vertices=tris.reshape(-1,3)
        u,v,z=vertices.T
        feet=[]
        for mask in ((v<-.34)&(abs(u)<.079),(v>.34)&(abs(u)<.079),
                     (u<-.159)&(abs(v+.277)<.06)):
            subset=vertices[mask]
            feet.append(subset[subset[:,2].argmin()])
        for x,y,h,b,q in p["instances"]:
            c,s=np.cos(b),np.sin(b)
            w=np.array(feet)@np.array([[c,s,0.],[-s,c,0.],[0.,0.,1.]])*q+[x,y,h]
            i=next(j for j,row in enumerate(a.SHEDS) if row[0]<x<row[1] and row[2]<y<row[3])
            tri=decks[i]
            top=profile(tri[tri[:,:,2].max(1)<h+.047],w[:,:2],False)
            error.append(w[:,2]-top)
            locations.append((k,i,x,y))
    dz=np.abs(error)
    if len(dz)!=7 or np.max(dz)>.00051:raise ValueError(("Tyres",locations,error))
    return dict(instances=len(dz),checks=int(dz.size),max_mm=float(np.max(dz)*1000))


def detail(read,earth):
    surface=read(a.KEY+"_lane9")
    bump=read(a.KEY+"_hump")
    n=np.cross(bump[:,1]-bump[:,0],bump[:,2]-bump[:,0])
    # Test vertices and centres on both sides of the speed table.
    t=bump[n[:,2]>1.e-8]
    vertices=np.r_[t.reshape(-1,3),t.mean(1)]
    dz=vertices[:,2]-profile(surface,vertices[:,:2],False)
    if min(dz)<-.008 or max(dz)>.048:raise ValueError(("Hump",min(dz),max(dz)))
    lo,hi=vertices.min(0),vertices.max(0)
    xy=np.c_[np.full(2,(lo[0]+hi[0])/2),[lo[1]+.0001,hi[1]-.0001]]
    top=profile(bump,xy,False)
    V=camera_matrix(*cameras()["V"])
    uv=project(V,np.c_[xy,top])
    distance=np.linalg.norm(uv-np.array(BUMP),axis=1)
    if not np.isfinite(top).all() or max(distance)>7.5:
        raise ValueError(("Bump on 3-01",uv,distance))
    # Both the exposed and inner faces must meet the terrain.
    result={}
    for name in ("ledge","side10"):
        wall=read(a.COURT+"_"+name,"foundation")
        n=np.cross(wall[:,1]-wall[:,0],wall[:,2]-wall[:,0])
        bottom=wall[n[:,2]<-1.e-6]
        if not len(bottom):raise ValueError(("Foot",name))
        edges=bottom[:,[0,1,1,2,2,0]].reshape(-1,2,3)
        probes=np.linspace(edges[:,0],edges[:,1],105).reshape(-1,3)
        bury=profile(earth,probes[:,:2],False)-probes[:,2]
        if min(bury)<.045 or not np.isfinite(bury).all():
            raise ValueError(("Wall footing",name,min(bury),probes[bury.argmin()]))
        result[name]=dict(samples=len(bury),depth_m=float(min(bury)),
                bounds_m=np.r_[wall.min((0,1)),wall.max((0,1))].round(4).tolist())
    return dict(bump_points=len(dz),bump_m=[float(min(dz)),float(max(dz))],
                uv=uv.round(3).tolist(),error_px=distance.tolist(),walls=result)


def audit(root):
    scene=root/"scene.json"
    d=json.loads(scene.read_text())
    lookup={part["name"]:part["key"] for part in d["parts"]}
    with np.load(root/"meshes.npz",allow_pickle=False) as ar:
        def read(name,mat=None):
            k=lookup[name]
            f=ar[k+"f"]
            if mat is not None:
                index=next(i for i,q in enumerate(d["materials"]) if q["name"]==mat)
                f=f[ar[k+"m"]==index]
            return ar[k+"v"].astype(float)[f]
        terrain=read("land_terrain")
        x,y,_=terrain.transpose(2,0,1)
        land=terrain[(x.min(1)<-411.)&(x.max(1)>-492.)&(y.min(1)<117.)&(y.max(1)>29.)]
        slab,ties=supports(read,land)
        bike=bicycles(d,read)
        contact=detail(read,land)
    print("Slabs",min(v["min_m"] for v in slab),"Approach",max(v["max_mm"] for v in ties.values()))
    print("Cycles",bike)
    print("Speed table",contact["error_px"],contact["bump_m"])
    return dict(sha256=sha256(scene.read_bytes()).hexdigest(),slabs=slab,approaches=ties,
                bicycles=bike,detail=contact)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("model",type=Path)
    ap.add_argument("report",type=Path)
    args=ap.parse_args()
    dump(args.report,audit(args.model))
