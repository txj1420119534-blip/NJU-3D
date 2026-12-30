"""Measure the exported approach, including both warped end patches.

These are mesh-to-model residuals. No survey of the ground is available.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import numpy as np
import shapely as sh
sys.path.insert(0,str(Path(__file__).resolve().parent))
from plaza_check import frame
from monument_check import solid,profile
import plaza as s


def grade(v,f):
    out=solid("east apron",v,f)
    q=[]
    for a,b,w in [(s.SIDEWAY.hi,s.NORTH_WALL,s.EAVE),
                  (s.NORTH_WALL,s.NORTH_END,s.EAVE),(s.NORTH_END,s.NORTH_TOE,s.NORTH_BOUND)]:
        # Include points just to either side of each break line. A 1 mm
        # clearance keeps the probes away from float32 edge ambiguity.
        x=np.linspace(a+.001,b-.001,99)
        e=np.r_[np.linspace(w+.001,s.END_BANK-.001,131),s.EAVE+.001,
                np.linspace(s.END_BANK+.001,s.PATH_EDGE-.001,17)]
        q.extend((i,-j) for i in x for j in e)
    target=np.array([s.bank(x,-y) for x,y in q])
    h=profile(v[f],np.asarray(q),False)
    err=abs(h-target)
    if not np.isfinite(h).all() or max(err)>.00056:
        i=np.argmax(err)
        raise ValueError(f"Slab mismatch {q[i]} {target[i]} {h[i]}")
    if max(abs(s.level(*p)-t) for p,t in zip(q,target,strict=True))>1.e-6:
        raise ValueError("Wrong camera level at the end of the slab")
    return dict(**out,samples=len(q),peak_mm=round(float(max(err))*1000,5),
                rms_mm=round(float(np.sqrt(np.mean(err*err)))*1000,5))


def check(model):
    scene=json.loads((model/"scene.json").read_text())
    if tuple(scene["metadata"]["teaching_bank"])!=s.BANK:
        raise ValueError("Missing grade coefficients")
    with np.load(model/"meshes.npz",allow_pickle=False) as src:
        key=next(p["key"] for p in scene["parts"] if p["name"]=="teaching_grade")
        apron=grade(frame(src[key+"v"]),src[key+"f"])
        # A membrane patch overhanging the south facade still makes a
        # conspicuous shadow, even though it only has a single face.
        k=next(p["key"] for p in scene["parts"] if p["name"]=="teaching_weathering")
        v=frame(src[k+"v"])
        a=s.NORTH_WALL
        boundary=sh.Polygon([(a,-8.012),(33.821,-8.012),(33.821,-28.731),
                             (42.293,-37.71),(42.293,-48.485),(40.8,-48.485),
                             (40.8,-56.82),(a,-56.82)])
        roof=boundary.difference(sh.box(a,-35.325,26.412,-28.731))
        outside=np.flatnonzero(~sh.contains_xy(roof.buffer(-.061),v[:,0],v[:,1]))
        if len(outside):raise ValueError(f"Felt beyond A {len(outside)} vertices {v[outside[0]]}")
    return dict(sha256=sha256((model/"meshes.npz").read_bytes()).hexdigest(),apron=apron,
                roof_vertices=len(v),south_clearance=round(float(v[:,0].min()-a),5))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("model",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    report=check(args.model)
    with args.output.open("x") as f:json.dump(report,f,indent=2)
    print("Teaching east",report["apron"])
