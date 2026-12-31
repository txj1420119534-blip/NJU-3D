"""Check all new stand positions against the exported surface triangles."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse
import json
import sys

import numpy as np
import shapely as sh
from shapely.affinity import rotate

sys.path.insert(0,str(Path(__file__).resolve().parent))
import glade as g
import dining as d
from dining_check import frame
from monument_check import profile
from trail_check import span


def corner(vertices,faces,nodes,xy):
    """The new soil colours must change neither grade nor connectivity."""
    u,v=xy.T
    use=(u>50.)&(u<90.)&(v>132.)&(v<188.)
    f=faces[use[faces].any(1)]
    edges=np.unique(np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),
                    axis=0,return_counts=True)
    i,j=xy[edges[0]].mean(1).T
    local=(i>56.)&(i<82.5)&(j>140.)&(j<181.)
    if not np.all(edges[1][local]==2):raise ValueError("Open or duplicated nursery edge")
    grid=vertices[:nodes]
    nx=len(np.unique(grid[:,0]))
    ramp=grid[:,2].reshape(-1,nx)
    step=grid[1,0]-grid[0,0]
    # New nodes inside the local refinement, plus triangle interiors,
    # sampled on the diagonal of the original regular DEM where needed.
    ix=np.flatnonzero((u>57.)&(u<81.)&(v>142.)&(v<178.5)&(np.arange(len(u))>=nodes))
    if len(ix)<250:raise ValueError("Missing soil refinement")
    t=vertices[f].mean(1)
    points=np.vstack([vertices[ix],t[np.isin(f,ix).any(1)]])
    x,y=((points[:,:2]-grid[0,:2])/step).T
    a,b=x.astype(int),y.astype(int)
    x,y=x-a,y-b
    expected=(ramp[b,a]*(1.-np.maximum(x,y))+ramp[b,a+1]*np.maximum(0.,x-y)+
              ramp[b+1,a]*np.maximum(0.,y-x)+ramp[b+1,a+1]*np.minimum(x,y))
    dz=span(points[:,2]-expected,"soil grade",-.0001,.0001)
    return dict(extra_nodes=len(ix),interior_edges=int(local.sum()),samples=len(points),offset_m=dz)


def check(model):
    source=model/"scene.json"
    scene=json.loads(source.read_text())
    groups={g.WOOD,g.YARD,g.STREET}
    counts=Counter()
    expected=[(k,x,y,h,a) for k,x,y,h,a,*_ in g.TREES+g.stands()]
    positions=[]
    actual=[]
    ground=[]
    mats=Counter()
    shapes={}
    with np.load(model/"meshes.npz",allow_pickle=False) as v:
        for p in scene["parts"]:
            name,k=p["name"],p["key"]
            site=name in ("land_terrain","hillPaths_soil")
            if not site and p["group"] not in groups:continue
            vertices=v[k+"v"].astype(float)
            f=v[k+"f"]
            if site:
                points=frame(vertices)
                if name=="land_terrain":
                    soil=corner(vertices,f,scene["metadata"]["terrain_nodes"],points[:,:2])
                u,w=points[:,:2].T
                use=(u>23.)&(u<145.)&(w>-153.)&(w<242.)
                ground.append(points[f[use[f].any(axis=1)]])
                continue
            A,B,C=vertices[f].transpose(1,0,2)
            sizes=np.linalg.norm(np.cross(B-A,C-A),axis=1)
            if sizes.min()<1.e-10:raise ValueError((name,"degenerate",sizes.min()))
            size=max(1,len(p["instances"]))
            mats[p["group"]]+=size*len(f)
            counts[p["group"]]+=len(f)
            shapes[name]=dict(faces=len(f),copies=len(p["instances"]),min_area_m2=float(sizes.min()/2.))
            if name==g.YARD+"_fallen" or p["group"]==g.STREET:continue
            stem=name.split("_",1)[1]
            for x,y,z,a,scale in p["instances"]:
                if not scale>0.:raise ValueError(name)
                u,w=d.local(x,y)
                positions.append((u,w,z-d.Z))
                actual.append((stem,u,w,vertices[:,2].max()*scale,a-d.ANGLE))
    if len(actual)!=len(expected):raise ValueError((len(actual),len(expected)))
    locs=np.asarray(positions)
    err=locs[:,2]-profile(np.vstack(ground),locs[:,:2],False)
    xyz=span(err,"root elevation",-.0012,.0012)
    # These poses are matched by position, with explicit units on the
    # independent validation of species, azimuth and scaled height.
    def order(items):
        return sorted(items,key=lambda r:(r[0],round(r[1],4),round(r[2],4)))
    errors=[]
    for a,b in zip(order(actual),order(expected)):
        if a[0]!=b[0]:raise ValueError((a,b))
        errors.append(np.subtract(a[1:],b[1:]))
    errors=np.asarray(errors)
    maximum=np.abs(errors).max(0)
    if np.max(maximum)>.00051:raise ValueError(("pose",maximum))
    rem=g.paving()
    access={}
    spans={}
    cells=Counter()
    for key,x,y,width,depth,z,h,a in scene["barriers"]:
        if key not in groups:continue
        u,w=d.local(x,y)
        shape=rotate(sh.box(u-width*.5,w-depth*.5,u+width*.5,w+depth*.5),
                     a-d.ANGLE,origin=(u,w),use_radians=True)
        if shape.intersection(rem).area>1.e-6:
            raise ValueError(("paving",key,u,w))
        cells[key]+=1
        access[key]=min(access.get(key,100.),float(shape.distance(rem)))
        spans[key]=min(spans.get(key,100.),float(rem.distance(sh.Point(u,w))))
    if cells[g.YARD]+cells[g.WOOD]!=len(positions):raise ValueError("Missing barriers")
    return dict(scene=sha256(source.read_bytes()).hexdigest(),roots=len(actual),
                root_error_m=xyz,max_pose_error_m_rad=maximum.tolist(),
                corner=soil,parts=shapes,counts=Counter(row[0] for row in actual),
                clearance_to_paving_m=access,centre_to_paving_m=spans,
                unique=counts,evaluated=mats,barriers=cells)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("model",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    result=check(args.model)
    with args.output.open("x") as doc:json.dump(result,doc,indent=2)
    print(result["roots"],"roots",result["root_error_m"],"metres",
          result["barriers"],result["clearance_to_paving_m"])
