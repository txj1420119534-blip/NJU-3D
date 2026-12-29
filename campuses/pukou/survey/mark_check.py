"""Measure every road marking triangle against actual pavement at its centroid."""
import json
from pathlib import Path
import argparse
import numpy as np
from shapely import points,polygons,STRtree


def measure(root):
    scene=json.loads((root/"scene.json").read_text())
    ids=[i for i,m in enumerate(scene["materials"]) if m["name"] in {"paint","yellow"}]
    bases=[]
    stripes=[]
    with np.load(root/"meshes.npz",allow_pickle=False) as meshes:
        for p in scene["parts"]:
            key=p["key"]
            if p["name"] not in {"land_tracks","land_walkways","land_marks","lighting_roadlines","land_apron","land_inlets"}:
                continue
            tri=meshes[key+"v"].astype(float)[meshes[key+"f"]]
            mark=np.isin(meshes[key+"m"],ids)
            if p["name"] in {"land_tracks","land_walkways","land_marks"}:
                bases.append(tri[~mark])
            if mark.any():
                stripes.append(tri[mark])
    def normal(t):
        return np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    tri=np.concatenate(bases)
    tri=tri[normal(tri)[:,2]>1.e-7]
    n=normal(tri)
    tree=STRtree(polygons(tri[:,:,:2]))
    stripes=np.concatenate(stripes)
    sides=normal(stripes)[:,2]<1.e-8
    centers=stripes[~sides].mean(axis=1)
    i,j=tree.query(points(centers[:,:2]),predicate="intersects")
    support=tri[j,0,2]-((centers[i,:2]-tri[j,0,:2])*n[j,:2]).sum(axis=1)/n[j,2]
    dist=np.full(len(centers),np.inf)
    np.minimum.at(dist,i,np.abs(centers[i,2]-support))
    def stats(mask):
        values=dist[mask]
        finite=values[np.isfinite(values)]
        return dict(triangles=len(values),unsupported=int(len(values)-len(finite)),
                    max_mm=round(float(finite.max())*1000,3) if len(finite) else None,
                    median_mm=round(float(np.median(finite))*1000,3) if len(finite) else None)
    gate=(np.abs(centers[:,0])<11)&(np.abs(centers[:,1]+391)<2.02)
    return dict(skirt_triangles=int(sides.sum()),south=stats(gate),all=stats(np.ones(len(dist),bool)))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    ap.add_argument("output",type=Path)
    o=ap.parse_args()
    data=measure(o.root)
    print(data)
    with o.output.open("x") as f:
        json.dump(data,f,indent=2)
    row=data["all"]
    if data["skirt_triangles"] or row["unsupported"] or not row["triangles"] or row["max_mm"]>4.0:
        raise SystemExit("Review raised or unsupported paint")
