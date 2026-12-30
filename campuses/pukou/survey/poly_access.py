"""Check the contact between the new driveways and the old avenue.

Read the actual pavement, earth and kerb. Keep geometric heights separate
from the limits on the smoothed eye in film/stride.py.
"""
from hashlib import sha256
from pathlib import Path
import argparse
import json
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from monument_check import profile
import poly_site as a
import poly_green as g


def inspect(model):
    scene=json.loads((model/"scene.json").read_text())
    key={p["name"]:p["key"] for p in scene["parts"]}
    data=np.load(model/"meshes.npz")
    def mesh(name):
        k=key[name]
        t=data[k+"v"].astype(float)[data[k+"f"]]
        if name.startswith("land"):
            x,y,_=t.transpose(2,0,1)
            t=t[(x.max(1)>-437.)&(x.min(1)<-337.)&(y.min(1)<402.)&(y.max(1)>300.)]
        return t
    road=mesh("land_tracks")
    kerb=mesh("land_marks")
    soil=mesh("land_terrain")
    paving=mesh("polyRoad_paving")
    centre=mesh("northCourt_body")
    parts=mesh("northCourt_porch")
    roof=np.vstack([parts,centre])
    roof=roof[roof[:,:,2].min(1)>5.12]
    report={"model_sha256":sha256((model/"meshes.npz").read_bytes()).hexdigest()}
    joint=[]
    crossings=[]
    field=[]
    samples=0
    curb_points=0
    for x,w,z in a.RANGES:
        u=np.linspace(x-w+.246,x+w-.246,137)
        y=a.limit(u)
        def xy(u,v):return np.column_stack(a.world(u,v))
        outside=profile(road,xy(u,y-.002),False)
        inside=profile(paving,xy(u,y+.002),False)
        if not np.isfinite([outside,inside]).all():raise ValueError(("Pavement gap",x))
        joint.extend(abs(outside-inside))
        crossings.append(float(np.max(abs(outside-inside))))
        for d in (.013,.104,.229):
            tested=profile(kerb,xy(u,y-d),False)
            curb_points+=len(tested)
            if np.any(tested>outside+.012):raise ValueError(("Curb in crossing",x,d,tested.max()))
        for r in np.linspace(0.,1.,264):
            v=y+.03+(r*(a.CROSS if x else a.FOOT)-r*y)-r*.061
            field.extend(zip(u[::3],v[::3]))
        samples+=len(u)
    for y in np.arange(a.CROSS+.003,34.815,.117):
        field.extend((u,y) for u in np.arange(a.WEST-a.WK+.041,a.OUTER-.045,.147)
                     if all(max(abs(u-x0),abs(y-y0))>g.BED for x0,y0 in g.PITS))
    centres=np.array([a.world(x,y) for x,y in g.PITS])
    if np.isfinite(profile(paving,centres,False)).any():raise ValueError("Paved over a pit")
    # Compare all strokes with the surface that is shipped to the viewer.
    world=xy(*np.array(field).T)
    floor=profile(paving,world,False)
    earth=profile(soil,world,False)
    web=np.array([a.top(x,y) for x,y in field],float)
    if not np.isfinite([floor,earth,web]).all():raise ValueError("Yard coverage")
    lane=dict(samples=len(floor),clearance_m=float(np.min(floor-earth)),
              web_m=float(np.max(abs(floor-web))),joints=samples,
              rise_m=float(np.max(joint)),crossings_m=crossings,kerb_checks=curb_points)
    # Include the inside return of the lobby which is lower than the canopy.
    pts=np.array([a.world(x,y) for x in np.arange(-2.53,2.571,.083)
                  for y in np.arange(a.TOE-.179,.972,.062)])
    steps=np.vstack([paving,parts[parts[:,:,2].max(1)<3.04]])
    z=profile(steps,pts,False)
    ceiling=profile(roof,pts,True)
    occupied=np.isfinite(ceiling)
    if not occupied.any() or not np.isfinite(z).all():raise ValueError("Step gap")
    lane.update(under_lobby=int(occupied.sum()),lobby_m=float(np.min(ceiling-z)))
    print(lane)
    if (lane["clearance_m"]<.035 or lane["web_m"]>.0001 or lane["rise_m"]>.008
            or lane["lobby_m"]<3.45):raise ValueError(("Forecourt",lane))
    report.update(lane)
    return report


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("model",type=Path)
    ap.add_argument("out",type=Path)
    arg=ap.parse_args()
    dump(arg.out,inspect(arg.model))
