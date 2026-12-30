"""Geometry and route checks for the source bundle, before visual review."""
import argparse
import json
from math import cos, sin, hypot, pi
from pathlib import Path
import sys

import numpy as np
from shapely.geometry import box, LineString, Point, Polygon
from shapely.affinity import rotate
from shapely.ops import unary_union

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/"survey"))
from frame import dump,load,shapes,grid,avenue,ORIGIN
sys.path.insert(0,str(ROOT/"models"))
from siting import Limits


def audit(root):
    scene=load(root/"scene.json")
    assets=scene["assets"]; mode=scene["metadata"]["variant"]
    if mode not in ("axis","campus","blocks","art","orchard","gables","north"):raise ValueError("Unknown construction scope")
    whole=mode in ("campus","blocks")
    if mode=="axis" or whole:
        assert {"land","teaching","scholar","south","porterEast","porterWest","star","hall"}<=assets.keys()
        assert scene["metadata"]["porters"]
        assert {"scholar_plinth","scholar_robe","scholar_hands","scholar_head"}<=set(assets["scholar"]["parts"])
    if mode=="gables" or whole:
        assert all(f"home{i:02}" in assets for i in range(1,12))
    if mode in ("north","gables") or whole:
        assert "lixing" in assets
        assert all(f"home{i:02}" in assets for i in range(7,12))
    if mode=="orchard" or whole:
        assert {"home12","home13","home14","home15","lobby13","lobby14"}<=assets.keys()
    if mode=="art":
        assert {"atelier","porch","salon","kiln","power","land"}<=assets.keys()
        assert {"atelier_gallery","atelier_portal","porch_posts"}<={p["name"] for p in scene["parts"]}
    errors=[];counts={};overlap=[];conflicts=[];unique=0;evaluated=0;zero={}
    paint=scene["metadata"].get("markings")
    if whole and paint and paint["strokes"]!=paint["supported"]:
        errors.append(["Road markings without pavement",paint.get("missing"),
                       paint["strokes"]-paint["supported"]])
    with np.load(root/"meshes.npz",allow_pickle=False) as bundle:
        for part in scene["parts"]:
            g=part["group"];k=part["key"]
            assert g in assets and part["name"] in assets[g]["parts"]
            v=bundle[k+"v"];f=bundle[k+"f"];m=bundle[k+"m"]
            assert np.isfinite(v).all() and f.min()>=0 and f.max()<len(v)
            assert m.max()<len(scene["materials"]) and len(m)==len(f)
            q=v[f];a=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])
            z=int(np.count_nonzero(np.linalg.norm(a,axis=1)<1e-9))
            if z: zero[part["name"]]=z
            unique+=len(f)
            copies=part["instances"]
            # A dormant template with no copies becomes static geometry at
            # world zero. In this campus that is the science hall entrance.
            if not copies and np.max(np.abs(v[:,:2]))<3. and hypot(*assets[g]["xy"])>40.:
                errors.append([part["name"],"remote asset at the science hall origin"])
            assert all(len(u)==5 and u[4]>0 for u in copies)
            evaluated+=max(1,len(copies))*len(f)
            counts[g]=counts.get(g,0)+max(1,len(copies))
    assert unique==scene["unique_triangles"] and evaluated==scene["evaluated_triangles"]
    assert len({a["id"] for a in assets.values()})==len(assets)
    if whole:assert sum(g.startswith("home") for g in assets)==29
    benches={tuple(p) for part in scene["parts"] if part["name"]=="lighting_bench" for p in part["instances"]}
    for part in scene["parts"]:
        if part["name"].startswith("walkers_reader_"):
            if any(tuple(p) not in benches for p in part["instances"]):
                errors.append([part["name"],"missing bench"])
    limits=Limits(scene["lanes"],scene["barriers"])
    for part in scene["parts"]:
        for q in part["instances"]:
            problem=limits.conflict(part["group"],part["name"],q)
            if problem:errors.append([part["name"],problem,q[:3]])
    angle_error=0
    for x,y in ((0,0),(-785,-431),(161,256),(32,-201)):
        gx,gy=grid(x,y)
        ax,ay=avenue(ORIGIN[0]+gx,ORIGIN[1]+gy)
        angle_error=max(angle_error,hypot(ax-x,ay-y))
    assert angle_error<1.e-6
    reserved={}
    for k,x,y,w,d,z,h,a in scene["barriers"]:
        if k in ("south","star") or assets[k]["kind"]!="bld": continue
        assert w>0 and d>0 and h>0 and np.isfinite([x,y,z,w,d,h,a]).all()
        p=rotate(box(x-w/2,y-d/2,x+w/2,y+d/2),a,use_radians=True)
        reserved.setdefault(k,[]).append(p)
    floor={k:unary_union(g) for k,g in reserved.items()}
    for i,p in floor.items():
        for j,q in floor.items():
            if i>=j or not p.intersects(q):continue
            a=p.intersection(q).area
            if a>2:overlap.append([i,j,round(a,3)])
    for lane in scene["lanes"]:
        assert lane["width"]>0 and len(lane["points"])>=2
        g=LineString(lane["points"]).buffer(max(.17,lane["width"]*.5-.15))
        for k,p in floor.items():
            if not g.intersects(p):continue
            q=g.intersection(p)
            if q.area>3: conflicts.append([lane["name"],k,round(q.area,3),[round(a,2) for a in q.centroid.coords[0]]])
    for key,v in scene["cameras"].items():
        eye=np.asarray(v["eye"])
        if np.linalg.norm(eye-v["target"])<.2:errors.append("degenerate camera "+key)
    edges=scene["metadata"].get("outline")
    b=Polygon(edges) if edges else shapes()[89782182][1]
    if not b.is_valid:errors.append("Invalid terrain outline")
    outside=[k for k,g in assets.items() if g["kind"]=="bld" and not b.contains(Point(g["xy"]))]
    outdoors=None
    if whole and "track" in scene["metadata"]:
        import play_check
        outdoors=play_check.check(root)
        errors.extend(outdoors["overlap"]+outdoors["issues"])
    return dict(mode=scene["metadata"]["variant"],assets=len(assets),unique_triangles=unique,
        outdoor_surfaces=outdoors,
        evaluated_triangles=evaluated,parts=len(scene["parts"]),objects=sum(counts.values()),
        lanes=len(scene["lanes"]),barriers=len(scene["barriers"]),viewpoints=len(scene["cameras"]),
        max_frame_roundtrip_m=angle_error,road_intrusions=conflicts,cross_asset_overlap=overlap,
        buildings_outside=outside,degenerate=zero,errors=errors,objects_by_asset=counts)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("root",type=Path)
    parser.add_argument("output",type=Path)
    a=parser.parse_args()
    result=audit(a.root)
    dump(a.output,result)
    print(json.dumps({k:v for k,v in result.items() if k!="objects_by_asset"},ensure_ascii=False,indent=2))
    if any(result[k] for k in ("road_intrusions","cross_asset_overlap","buildings_outside","degenerate","errors")):
        raise SystemExit("Review exceptions before release")
