"""Check the serialized gate itself. Work in local metres before grid rotation."""
from hashlib import sha256
from pathlib import Path
import argparse
import json
import sys

import numpy as np
from shapely.geometry import MultiPoint,LineString

sys.path.insert(0,str(Path(__file__).resolve().parent))
from entrance import corners
from stations import ENTRY,GATE,RADIUS,SLAB,STONE


def check(root,out):
    desc=json.loads((root/"scene.json").read_text())
    names={p["name"]:p["key"] for p in desc["parts"] if p["group"]=="south"}
    with np.load(root/"meshes.npz",allow_pickle=False) as src:
        curbs=src[names["south_island"]+"v"].astype(float)-(0,STONE,ENTRY)
        slabs=src[names["south_stela"]+"v"].astype(float)-(0,STONE,ENTRY)
        towers=src[names["south_towers"]+"v"].astype(float)-(0,GATE,ENTRY)
        faces=src[names["south_towers"]+"f"]
    # Geometry is serialized per slab. The first and last cap stones are
    # inset slightly for the joints. Validate actual corners to 12 mm.
    w,z0,z1,rb,rt,_=SLAB
    cap=[]
    toe=[]
    errors=[]
    for j,block in enumerate(np.split(slabs,3)):
        cap.append(MultiPoint(block[np.isclose(block[:,2],z1),:2]).convex_hull)
        toe.append(MultiPoint(block[np.isclose(block[:,2],z0),:2]).convex_hull)
        for corner in corners(SLAB,j):
            errors.append(np.linalg.norm(block-corner,axis=1).min())
    def gaps(hulls):
        return np.array([a.distance(b) for a,b in zip(hulls,hulls[1:]+hulls[:1])])
    data=dict(source_sha256=sha256((root/"meshes.npz").read_bytes()).hexdigest(),
              curb_radius_m=round(float(np.linalg.norm(curbs[:,:2],axis=1).max()),5),
              gaps_bottom_m=gaps(toe).round(5).tolist(),gaps_top_m=gaps(cap).round(5).tolist(),
              max_joint_to_control_m=round(float(np.max(errors)),6),
              thickness_bottom_m=round(rb*2,4),thickness_upper_before_coping_m=round(rt+rb,4),
              grade_m=ENTRY)
    # Two perpendicular axes per tower. Project the triangles whose height
    # range intersects a standing adult. Test both full 1.25 m strips.
    tri=towers[faces]
    section=tri[(tri[:,:,2].min(axis=1)<2.07)&(tri[:,:,2].max(axis=1)>.32)]
    obstructed=[]
    for s in (-1,1):
        for axis in range(2):
            a=np.array([12*s,0.])
            d=np.eye(2)[axis]*2.25
            strip=LineString([a-d,a+d]).buffer(.625,cap_style="flat")
            for face in section:
                if strip.intersects(MultiPoint(face[:,:2]).convex_hull):
                    obstructed.append((s,axis))
                    break
    data["unobstructed_1p25m_portal_axes"]=4-len(obstructed)
    with out.open("x") as f:
        json.dump(data,f,indent=2)
    print(data)
    if (abs(data["curb_radius_m"]-RADIUS)>.001 or obstructed or
        np.max(errors)>.012 or min(gaps(toe))<.064 or min(gaps(cap))<.064):
        raise ValueError("Check actual meshes against gate controls")


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    ap.add_argument("output",type=Path)
    opt=ap.parse_args()
    check(opt.root,opt.output)
