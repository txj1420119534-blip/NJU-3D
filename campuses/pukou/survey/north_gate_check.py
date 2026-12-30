"""Check the removed stadium crossings, road surfaces and gate opening."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
from banks_check import normal
from monument_check import profile
from frame import dump,shapes
from oval_check import footprint
from district import context,LOCAL
import lanshan as q


def test(model):
    sc=json.loads((model/"scene.json").read_text())
    parts={p["name"]:p for p in sc["parts"]}
    fit="northGate" in sc["assets"]
    data=np.load(model/"meshes.npz",allow_pickle=False)
    def up(name):
        k=parts[name]["key"]
        a=data[k+"v"].astype(float)[data[k+"f"]]
        return a[normal(a)[:,2]>1.e-8]
    north=shapes()[89782182][1]
    stand=footprint(up("track_stands"))
    pitch=footprint(up("track_arena"))
    if fit:
        north=q.perimeter(north)
        wall=footprint(up("northGate_wall"))
    else:
        wall=footprint(up("fences_wall")).union(footprint(up("fences_entries")))
    v=sh.Point(*q.LIP)
    road=min(sh.LineString(r["points"]).distance(v)
             for r in sc["lanes"] if r["name"].startswith("金陵大道"))
    result=dict(model_sha256=sha256((model/"meshes.npz").read_bytes()).hexdigest(),
                revised=fit,outside_m2=stand.difference(north).area,
                gate_to_axis_m=float(road),wall_to_stands_m=stand.distance(wall),
                over_stands_m2=stand.intersection(wall).area,
                over_apron_m2=pitch.intersection(wall).area)
    if not fit:return result
    if not north.covers(stand.union(pitch)) or stand.distance(wall)<12. or road>.005:
        raise ValueError(("Placement",result))
    gyms=footprint(up("northCourt_body"))
    if "northWorks" in sc["assets"]:
        for name in ("northCourt_tiles","northWorks_body","northWorks_roof"):
            gyms=gyms.union(footprint(up(name)))
    if not north.covers(gyms) or gyms.distance(wall)<1.01:
        raise ValueError(("Northern buildings",gyms.distance(wall)))
    street={t["name"]:r.buffer(LOCAL[t["name"]]*.5) for k,t,r in context()
            if k in (884840076,582799600)}
    clearance={k:w.distance(wall) for k,w in street.items()}
    if min(clearance.values())<.33:raise ValueError(("Outer streets",clearance))
    x,y=q.LIP
    width=[]
    for dx in np.arange(-.4,.401,.05):
        across=sh.LineString([(x+dx,y-9.),(x+dx,y+9.)])
        path=next(r for r in sh.get_parts(across.difference(wall))
                  if r.distance(sh.Point(x+dx,y))<1.e-4)
        width.append(path.length)
    line=sh.LineString(q.LANE)
    bed=line.buffer(.5*q.WIDTH,cap_style="flat")
    if min(width)<6.71 or bed.distance(wall)<.19:
        raise ValueError(("Gate passage",width,bed.distance(wall)))
    h=up("land_tracks")
    h=h[(h[:,:,1].max(1)>304.)&(h[:,:,0].min(1)<-196.)&(h[:,:,0].max(1)>-376.)]
    roads=footprint(h)
    exposed=bed.buffer(-.002).difference(roads)
    if exposed.area>.001:raise ValueError(("Approach gaps",exposed.area))
    # 11 offsets including both outer wheel paths. Also sample every
    # 25 cm throughout the final 7 m, up to the outside roadway.
    s=np.r_[np.arange(0.,line.length,.25),line.length]
    rows=sh.get_coordinates(sh.line_interpolate_point(line,s))
    tangent=np.gradient(rows,axis=0)
    tangent/=np.linalg.norm(tangent,axis=1)[:,None]
    coords=rows[:,None,:]+tangent[:,None,::-1]*[-1.,1.]*np.linspace(-2.85,2.85,11)[None,:,None]
    xy=coords.reshape(-1,2)
    dz=profile(h,xy,False)-profile(up("land_terrain"),xy,False)
    if not np.isfinite(dz).all() or dz.min()<.05 or dz.max()>.177:
        raise ValueError(("Surface elevation",dz.min(),dz.max(),xy[dz.argmin()]))
    result.update(visible_m2=north.area,opening_m=[min(width),max(width)],
                  paved_gap_m=bed.distance(wall),uncovered_m2=exposed.area,
                  surface_points=len(dz),offset_range_m=[float(dz.min()),float(dz.max())],
                  road_clearance_m=clearance,wall_to_halls_m=gyms.distance(wall),
                  length_m=line.length)
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("model",type=Path)
    parser.add_argument("report",type=Path)
    args=parser.parse_args()
    doc=test(args.model)
    print(doc)
    dump(args.report,doc)
