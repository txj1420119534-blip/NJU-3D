"""Both ends of 11-building drainage, using the exported vertices."""
from hashlib import sha256
from pathlib import Path
import json
import sys
import argparse

import numpy as np
import shapely as sh
sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from monument_check import profile
import gables as g


def material_at(points,t):
    """Count oriented crossings from each point vertically to the sky."""
    n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    keep=np.abs(n[:,2])>1.e-8
    t,n=t[keep],n[keep]
    index=sh.STRtree(sh.polygons(t[:,:,:2]))
    i,k=index.query(sh.points(points[:,:2]),predicate="intersects")
    z=t[k,0,2]-np.sum((points[i,:2]-t[k,0,:2])*n[k,:2],axis=1)/n[k,2]
    count=np.zeros(len(points),int)
    np.add.at(count,i,np.sign(n[k,2]).astype(int)*(z>points[i,2]+.00001))
    return count>0


def anchors(i,v,metal):
    out=[]
    j=0
    for a in range(g.count(i)):
        for k in range(11+int(a+1<g.count(i))):
            ring=v[j,1]
            p=ring.mean(0)
            if 3<=k<=6 or k==11:
                # Top return through the masonry. Check the outlet itself
                # extends from the real pipe to the back of the bracket.
                dx=0. if k==11 else (-.137 if k%2 else .137)
                dy=.155 if k==11 else 0.
                q=p+[g.C*dx-g.S*dy,g.S*dx+g.C*dy,-.04 if k==11 else -.042]
                dist=np.linalg.norm(metal-q,axis=1)
                near=metal[dist<(.053 if k==11 else .057)]
                if len(near)<8:raise ValueError(("Missing return",i,a,k,q,len(near)))
                out.append(near.mean(0))
            else:
                # Sample on the inside half of the cap, where it bites
                # into the gutter. The whole section need not be inside.
                d=.032 if k<3 else -.021
                out.append(p+[-g.S*d,g.C*d,-.002])
            j+=1
    if j!=len(v):raise ValueError(("Conduit count",i,j,len(v)))
    return np.array(out)


def inspect(model):
    path=model/"scene.json"
    scene=json.loads(path.read_text())
    ids={p["name"]:p["key"] for p in scene["parts"]}
    samples=[]
    with np.load(model/"meshes.npz",allow_pickle=False) as bundle:
        def triangles(label):
            key=ids[label]
            return bundle[key+"v"][bundle[key+"f"]].astype(float)
        land=triangles("land_terrain")
        for i in range(1,12):
            prefix=f"home{i:02}_"
            v=bundle[ids[prefix+"leaders"]+"v"].reshape(-1,2,10,3).astype(float)
            metal=bundle[ids[prefix+"ferrules"]+"v"].astype(float)
            if not np.array_equal(v[:,0,:,:2],v[:,1,:,:2]):raise ValueError(("Stack lean",i))
            samples.extend(v[:,0])
            points=anchors(i,v,metal)
            casing=np.concatenate([triangles(prefix+tag) for tag in
                ("north_core","links","tiles","attic")])
            passed=material_at(points,casing)
            if not passed.all():raise ValueError(("Top",i,np.where(~passed)[0],points[~passed]))
    feet=np.array(samples).reshape(-1,3)
    depth=profile(land,feet[:,:2],False)-feet[:,2]
    if depth.min()<.101 or depth.max()>.257:raise ValueError(("Depth",depth.min(),depth.max()))
    return dict(sha256=sha256(path.read_bytes()).hexdigest(),leaders=len(samples),
                foot_samples=len(depth),min_buried_m=float(depth.min()),max_buried_m=float(depth.max()))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("model",type=Path)
    parser.add_argument("report",type=Path)
    args=parser.parse_args()
    result=inspect(args.model)
    dump(args.report,result)
    print(result)
