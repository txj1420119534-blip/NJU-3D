"""Verify the distinct floors of block III using float32 interchange inputs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
from monument_check import profile,solid
import octagon as o


def local(v):
    a=np.asarray(v,dtype=float)-o.world(0.,0.,o.FLOOR)
    c,s=o.s.C,o.s.S
    return a@np.array([[c,-s,0.],[s,c,0.],[0.,0.,1.]])


def positions(a,b,c,d,n,m):
    xy=np.mgrid[a:b:complex(0,n),c:d:complex(0,m)]
    return xy.reshape(2,-1).T


def check(path):
    scene=json.loads((path/"scene.json").read_text())
    if scene["metadata"].get("octagon")!=json.loads(json.dumps(o.plate())):
        raise ValueError("Stair levels in the guide differ from the model")
    report={"sha256":sha256((path/"meshes.npz").read_bytes()).hexdigest()}
    solids={}
    parts={}
    with np.load(path/"meshes.npz",allow_pickle=False) as archive:
        for p in scene["parts"]:
            if p["group"]!=o.KEY or p["instances"]:continue
            k=p["key"]
            name=p["name"].removeprefix("octagon_")
            v=local(archive[k+"v"])
            f=archive[k+"f"]
            parts[name]=v[f]
            if name in ("flight","north_bridge","south_bridge","terrazzo","stair_guard") or name.startswith("room_"):
                solids[name]=solid(name,v,f)
    if len(solids)!=9:raise ValueError("Missing editable volumes")
    report["closed"]=solids
    stats=[]
    for s in o.STEPS:
        stone=parts["south_bridge" if s.key=="south_link" else "flight"]
        across=np.linspace(s.left+.097,s.right-.097,71)
        err=[]
        for j in range(s.n):
            nose=s.lo+j*s.tread
            for dir in (-1,1):
                top=s.z1+(j+(dir>0))*s.rise
                select=stone[stone[:,:,2].max(axis=1)<=top+abs(s.rise)+.001]
                xy=np.array([(nose+d*dir,v) for d in (.004,.071) for v in across])
                h=profile(select,xy,False)
                error=abs(h-top)
                if max(error)>.00014 or not np.isfinite(h).all():
                    i=np.argmax(error)
                    raise ValueError(f"{s.key}/{j} at {xy[i]} expected {top}, measured {h[i]}")
                err.extend(error)
        stats.append(dict(key=s.key,n=s.n,rise=s.rise,going=s.tread,samples=len(err),
                          maximum_mm=round(max(err)*1000.,6)))
    report["stair"]=stats
    report["edges"]=sum(row["n"] for row in stats)
    report["points"]=sum(row["samples"] for row in stats)
    decks=np.concatenate([parts[k] for k in solids])
    # These swaths use the same XY coordinates on TWO storeys, never
    # relying on the highest surface or a precomputed collision box.
    sections=[]
    for label,xy,low in [
        ("gallery",positions(4.275,8.681,.642,2.65,77,24),0.),
        ("external",positions(-15.995,-11.983,-2.233,-.773,103,38),None),
        ("north",positions(14.644,15.166,.59,1.414,21,17),o.MIDDLE)]:
        if low is None:low=o.DROP*(xy[:,0]+o.MOUTH)/(o.GATE_START+o.MOUTH)
        near=profile(decks[decks[:,:,2].max(axis=1)<=np.max(low)+.041],xy,False)
        high=profile(decks[decks[:,:,2].max(axis=1)<=o.HEIGHT+.055],xy,False)
        roof=profile(decks[decks[:,:,2].min(axis=1)>=np.max(low)+.052],xy,True)
        delta=max(abs(near-low).max(),abs(high-o.HEIGHT).max())
        gap=(roof-near).min()
        if not np.isfinite(np.r_[near,high,roof]).all() or gap<2.002 or delta>.0005:
            raise ValueError((label,delta,gap))
        sections.append(dict(name=label,n=len(xy),peak_mm=round(delta*1e3,6),
                             clearance_m=round(gap,6)))
    report["stacked"]=sections
    # A grid over the centre must see clear sky through a sloping
    # triangle of the lantern, with a continuous terrazzo floor below.
    centre=positions(-1.223,1.223,-1.223,1.223,63,64)
    panes=np.concatenate([q for name,q in parts.items() if name.startswith("lantern_") and
                          name.endswith("_glazing")])
    target=o.TOP-o.FLOOR
    edge=o.ROOF-o.FLOOR-.015
    a=profile(panes,centre,False)
    b=profile(parts["terrazzo"],centre,False)
    e=abs(a-(target-(target-edge)*np.abs(centre).sum(axis=1)/o.M))
    if not np.isfinite(e).all() or e.max()>.0002 or abs(b).max()>.00011:
        raise ValueError("Check lantern or light well")
    report["well"]=dict(n=len(centre),sky_delta_mm=round(e.max()*1e3,6),
                         lower_delta_mm=round(abs(b).max()*1e3,6))
    roofs=sh.union_all([sh.Polygon(o.chamber(i,o.CELL)) for i in range(4)])
    report["roof_m2"]=round(roofs.area,5)
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("model",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    data=check(args.model)
    with args.output.open("x") as f:json.dump(data,f,indent=2)
    print(data["edges"],data["points"],data["well"])
