"""Check the exterior network against the serialized, triangulated terrain."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump,load


def check(root,out):
    scene=load(root/"scene.json")
    tokens={p["name"]:p["key"] for p in scene["parts"]}
    with np.load(root/"meshes.npz",allow_pickle=False) as v:
        def triangles(name):
            k=tokens[name]
            return v[k+"v"].astype(float)[v[k+"f"]]
        # The far field ends with two neutral triangles under the model.
        surface=np.concatenate([triangles("land_terrain"),triangles("city_hills")[:-2]])
        idx=sh.STRtree(sh.polygons(surface[:,:,:2]))
        tests={}
        for name,z in [("city_channels",.051),("city_tracks",.091),("city_streets",.116)]:
            q=triangles(name)
            xy=q[:,:,:2].mean(axis=1)
            i,j=idx.query(sh.points(xy),predicate="covered_by")
            used,first=np.unique(i,return_index=True)
            if len(used)!=len(q):raise ValueError(f"Off-terrain face in {name}")
            t=surface[j[first]]
            n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
            heights=t[:,:1,2]-np.sum((q[:,:,:2]-t[:,:1,:2])*n[:,None,:2],axis=2)/n[:,2:3]
            gap=q[:,:,2]-heights
            err=abs(gap-z)
            norm=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])
            tests[name]=dict(faces=len(q),target_m=z,area_xy_m2=round(float(norm[:,2].sum())*.5,3),
                      max_error_mm=round(float(err.max()*1000),4),minimum_m=round(float(gap.min()),6),
                      reversed=int(np.count_nonzero(norm[:,2]<=0)))
    answer=dict(context=scene["metadata"]["context"],tests=tests)
    dump(out,answer)
    print(json.dumps(tests,indent=1))
    if any(t["max_error_mm"]>5 or t["reversed"] for t in tests.values()):
        raise ValueError("Check slopes, precision and orientation")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path)
    p.add_argument("out",type=Path)
    a=p.parse_args()
    check(a.root,a.out)
