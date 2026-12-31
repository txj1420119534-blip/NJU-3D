"""Measure the rebuilt terrace from the model, without reading reference files."""
from pathlib import Path
import argparse
import json
import sys
import numpy as np
import shapely as sh
from shapely.affinity import rotate

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent)]
from monument_check import profile
from plaza_check import frame
import plaza as s


def summary(x):
    if not np.isfinite(x).all():raise ValueError("Uncovered bank")
    return dict(n=len(x),min_m=float(x.min().round(6)),max_m=float(x.max().round(6)))


def box(u,v,w,d):
    return sh.box(u-w/2,v-d/2,u+w/2,v+d/2)


def check(root):
    graph=json.loads((root/"scene.json").read_text())
    parts={p["name"]:p for p in graph["parts"]}
    west,=[q for q in graph["lanes"] if q["name"]=="南段步道" and q["points"][0][0]<0.]
    path=sh.LineString(west["points"])
    cross=sh.LineString(next(q["points"] for q in graph["lanes"] if q["name"]=="孔子路"))
    last=sh.Point(path.coords[-1])
    if last.distance(cross)>.36:raise ValueError(("Disconnected path",last.distance(cross)))
    overlaps=[]
    for key,x,y,w,d,z,h,a in graph["barriers"]:
        if key!="teaching":continue
        hit=rotate(box(x,y,w,d),a,origin="center",use_radians=True)
        overlaps.append(hit.intersection(path.buffer(.5*west["width"])).area)
    if sum(overlaps)>.0002:raise ValueError(("Planting over access",sum(overlaps)))
    out=dict(overlap_m2=sum(overlaps),join_m=round(last.distance(cross),6))

    with np.load(root/"meshes.npz",allow_pickle=False) as arr:
        def raw(name):
            k=parts[name]["key"]
            return arr[k+"v"].astype(float)[arr[k+"f"]]
        # Compare turf against actual terrain triangles. Random locations
        # alone can miss a split edge, so also test the vertices.
        lawn=raw("teaching_roadsideGrass")
        a,b=lawn[:,1]-lawn[:,0],lawn[:,2]-lawn[:,0]
        upper=lawn[np.cross(a,b)[:,2]>.00000001]
        sample=np.r_[upper.reshape(-1,3),upper.mean(axis=1)]
        land=raw("land_terrain")
        lo,hi=land.min(axis=1),land.max(axis=1)
        idx=((hi[:,0]>-36.)&(lo[:,0]<-8.)&(hi[:,1]>-303.)&(lo[:,1]<-248.))
        gap=sample[:,2]-profile(land[idx],sample[:,:2],False)
        out["turf"]=summary(gap)
        if abs(gap-.163).max()>.00025:raise ValueError(("Grading",out["turf"]))
        origins=np.array([inst[:3] for k,p in parts.items() if k.startswith((
            "teaching_apronHedge","teaching_curtainTree","teaching_lowBall"))
            for inst in p["instances"]])
        if len(origins)<65:raise ValueError("Missing hedge modules")
        delta=origins[:,2]-profile(upper,origins[:,:2],False)
        out["planted"]=summary(delta)
        if abs(delta).max()>.0002:raise ValueError(("Plant grade",out["planted"]))

        turf=frame(raw("teaching_flag_bank"))
        stone=frame(raw("teaching_flag_margin"))
        xy=np.array([(u,v) for u in np.linspace(-12.973,-12.473,9)
                     for v in np.linspace(-52.924,-51.872,19)])
        top=profile(stone,xy,False)
        diff=top-profile(turf,xy,False)
        out["cover"]=summary(diff)
        if min(diff)<.012 or max(diff)>.325:raise ValueError(("Sunken or suspended cover",out["cover"]))
        # The grass bank and its inner stone border follow the two
        # inclined parts. Compare plain turf just inside the coping with
        # the elevation interpolated from the two flights.
        pos=[]
        ref=[]
        for run in (s.BOTTOM,s.MIDDLE):
            for v in np.linspace(run.lo,run.hi,101):
                pos.append((s.EDGE+.381,v))
                ref.append(run.z1+(v-run.lo)*(run.z2-run.z1)/(run.hi-run.lo))
        diff=profile(turf,np.array(pos),False)-ref
        out["inside"]=summary(diff)
        if max(abs(diff))>.118:raise ValueError(("Bank above stair",out["inside"]))
        # Check all paving, including the underlying support beneath the
        # freestanding letters and the raised strip behind them. Then check
        # the actual top face outside both surveyed footprints.
        slab=frame(raw("teaching_tiers"))
        xy=np.array([(u,v) for u in np.linspace(-28.765,-.25,91)
                     for v in np.linspace(s.FLAG_E+.207,s.CENTRE-.3,59)
                     if u<s.NOTCH-.22 or u>s.ELBOW+.22 or v>s.NOTCH_E+.212])
        key=parts["teaching_tiers"]["key"]
        mat=np.array([m["name"] for m in graph["materials"]])[arr[key+"m"]]
        diff=profile(slab[mat=="plaza"],xy,False)-s.MID
        out["landing"]=summary(diff)
        if max(abs(diff))>.0003:raise ValueError(("Missing tiled landing",out["landing"]))
        x,y=xy.T
        letters=(abs(x+23.073)<.333)&(abs(y+47.78)<3.01)
        hedge=(x>=-29.15)&(x<=-23.391)&(y>=-43.771)
        diff=profile(slab,xy,False)-s.MID
        clear=diff[~letters&~hedge]
        out["open"]=summary(clear)
        if max(abs(clear))>.0003:raise ValueError(("Blocked landing",out["open"]))
        out["raised_letters_m"]=round(float(max(diff[letters])),6)
        out["raised_hedge_m"]=round(float(max(diff[hedge])),6)
        if not (1.15<out["raised_letters_m"]<1.69 and .65<out["raised_hedge_m"]<.67):
            raise ValueError("Lost lettering or planting border")
    return out


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    data=check(args.root)
    with args.out.open("x") as f:json.dump(data,f,indent=2,allow_nan=False)
    print(data)
