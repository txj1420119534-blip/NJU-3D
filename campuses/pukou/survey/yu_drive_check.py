"""Verify the parked bicycles and their drive against exported surfaces."""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent)]
from monument_check import profile
import yu
import yu_drive as d


def read(root):
    scene=json.loads((root/"scene.json").read_text())
    if scene["metadata"].get("yu_turn")!=d.META:
        raise ValueError("Stale turn profile")
    parts={p["name"]:p for p in scene["parts"]}
    lanes={l["name"]:sh.LineString(l["points"]) for l in scene["lanes"]}
    join={}
    for a,b in (("孔子路","中央大道"),(d.DRIVE,d.END),(d.END,"东环路")):
        key=a+" / "+b
        join[key]=round(lanes[a].distance(lanes[b]),5)
    last=sh.Point(lanes["孔子路"].coords[-1])
    if last.distance(lanes["中央大道"])>.001:raise ValueError("Road should end on Central Avenue")
    if max(join.values())>.001:raise ValueError(("Junction",join))

    with np.load(root/"meshes.npz",allow_pickle=False) as src:
        def xyz(name):
            k=parts[name]["key"]
            v=src[k+"v"].astype(float)
            return v[src[k+"f"]]
        def section(name):
            g=xyz(name)
            a,b=g.min(1),g.max(1)
            return g[(b[:,0]>7.)&(a[:,0]<124.)&(b[:,1]>-327.)&(a[:,1]<-262.)]
        ground=section("land_terrain")
        paved=np.vstack([section(q) for q in ("land_walkways","land_tracks","yuhui_apron")])
        public=np.array(scene["metadata"]["yu_floor"],float).reshape(-1,3,3)
        samples=public.mean(axis=1)
        err=samples[:,2]-profile(paved,samples[:,:2],False)
        if not np.isfinite(err).all() or max(abs(err))>.0003:
            raise ValueError(("Visitor surface",samples[np.argmax(abs(err))],err.min(),err.max()))
        # Foot of each tyre, based on vertices of individual rims after
        # applying the exported instance, including rotation and scale.
        tyres=[]
        for name,part in parts.items():
            if not name.startswith("yuhui_parkCycle"):continue
            v=xyz(name).reshape(-1,3)
            tips=[v[(v[:,1]*k>.25)&(v[:,2]<-.008)] for k in (-1.,1.)]
            if any(len(a)==0 for a in tips):raise ValueError("Both contact points required")
            bottom=np.array([a[np.argmin(a[:,2])] for a in tips])
            for x,y,z,a,r in part["instances"]:
                c,s=np.cos(a),np.sin(a)
                tyres.extend((bottom*r)@np.array([[c,s,0],[-s,c,0],[0,0,1]])+[x,y,z])
        tyres=np.array(tyres)
        diff=tyres[:,2]-profile(paved,tyres[:,:2],False)
        if len(tyres)!=2*len(d.BICYCLES) or not np.all(np.abs(diff)<.001):
            raise ValueError(("Tyre grade",len(diff),diff.min(),diff.max()))

        # Measure the physical live strip rather than just the nominal
        # centre. Stop short of the broad turn into the east ring.
        runs={}
        for which in (d.DRIVE,d.END):
            line=lanes[which]
            along=np.arange(.075,line.length-.06,.11)
            e=sh.get_coordinates(sh.line_interpolate_point(line,along))
            delta=sh.get_coordinates(sh.line_interpolate_point(line,along+.038))-e
            normal=np.c_[-delta[:,1],delta[:,0]]/np.linalg.norm(delta,axis=1)[:,None]
            road=e[:,None]+np.linspace(-1.6,1.6,9)[None,:,None]*normal[:,None]
            uv=road.reshape(-1,2)
            z=profile(paved,uv,False)
            base=profile(ground,uv,False)
            h=np.array([d.ground(b,x,y) for (x,y),b in zip(uv,base)])
            worst=np.argmax(np.abs(z-h))
            rise=np.max(abs(np.diff(z.reshape(-1,9),axis=0)))
            if not np.isfinite(z-h).all() or abs(z[worst]-h[worst])>.043 or rise>.051:
                raise ValueError(("Drive",which,uv[worst],z[worst],h[worst],rise))
            runs[which]=dict(samples=len(h),width_m=3.2,peak_grade_error_m=round(float(max(abs(z-h))),6),
                             max_step_m=round(float(rise),6))
        x,y=np.meshgrid(np.linspace(d.LEFT+.016,d.RIGHT-.016,43),
                        np.linspace(d.LOW+.002,yu.EDGE-.004,84))
        pts=np.array([yu.world(u,v) for u,v in zip(x.flat,y.flat)])
        ramp=profile(paved,pts,False)
        expected=d.ROAD+(d.LIP-d.ROAD)*(y.ravel()-d.LOW)/(yu.EDGE-d.LOW)
        error=max(abs(ramp-expected))
        if not np.isfinite(error) or error>.0003:raise ValueError(("Ramp",error))
    return dict(tyres=len(diff),min_tyre_m=round(float(diff.min()),6),
                visitor_triangles=len(public),centroid_error_m=round(float(max(abs(err))),7),
                max_tyre_m=round(float(diff.max()),6),links_m=join,
                ramp_samples=len(pts),ramp_error_m=round(float(error),7),runs=runs)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    result=read(args.root)
    with args.out.open("x") as stream:json.dump(result,stream,ensure_ascii=False,indent=2,allow_nan=False)
    print(result)
