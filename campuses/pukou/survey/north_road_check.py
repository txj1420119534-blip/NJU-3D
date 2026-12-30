"""Five actual contact tracks at the Lixing junction.

Read array triangles after assembly. Compare to the terrain independently
of the navigation grid. The sloping road is not an accessibility claim.
"""
import argparse
from hashlib import sha256
from pathlib import Path
import json
import sys

import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
from monument_check import profile
from frame import dump
import lixing as a


def sample(row,field,street):
    w=row["width"]
    name=row["name"]
    route=sh.LineString(row["points"])
    at=lambda t:sh.get_coordinates(sh.line_interpolate_point(route,t))
    t=np.arange(.251,route.length-.25,.113)
    xy=at(t)
    # Only include the common approach and the north part of the ring.
    include=(xy[:,1]<136.)&(xy[:,1]>15.)
    t,xy=t[include],xy[include]
    axis=at(t+.14)-at(t-.14)
    normals=np.c_[-axis[:,1],axis[:,0]]/np.linalg.norm(axis,axis=1)[:,None]
    pts=xy[:,None,:]+np.linspace(.30-w*.5,w*.5-.30,5)[None,:,None]*normals[:,None,:]
    query=pts.reshape(-1,2)
    grade=profile(field,query,False)
    top=profile(street,query,False)
    dz=top-grade
    if not np.isfinite(dz).all() or dz.min()<.0825 or dz.max()>.108:
        raise ValueError(("Check road cover",name,query[dz.argmin()],dz.min(),dz.max()))
    z=top.reshape(-1,5)
    # At a bend the outer shoulder travels farther than the centre.
    length=np.linalg.norm(np.diff(pts,axis=0),axis=2)
    slope=abs(np.diff(z,axis=0))/np.maximum(.03,length)
    cross=abs(z[:,0]-z[:,-1])/(w-.6)
    if max(slope.max(),cross.max())>.167:
        raise ValueError(("Review grade",name,pts[:-1].reshape(-1,2)[slope.argmax()],
                          slope.max(),cross.max()))
    return dict(samples=len(query),min_m=float(dz.min()),max_m=float(dz.max()),
                centre=float(slope[:,2].max()),including_edges=float(slope.max()),
                across=float(cross.max()))


def check(root):
    path=root/"scene.json"
    sc=json.loads(path.read_text())
    lanes={row["name"]:row for row in sc["lanes"]}
    keys={p["name"]:p["key"] for p in sc["parts"]}
    def field(name):
        k=keys["land_"+name]
        triangles=m[k+"v"].astype(float)[m[k+"f"]]
        x,y,_=triangles.transpose(2,0,1)
        return triangles[(x.max(1)>-501.)&(x.min(1)<-355.)&(y.max(1)>9.)&(y.min(1)<146.)]
    with np.load(root/"meshes.npz",allow_pickle=False) as m:
        terrain=field("terrain")
        street=np.vstack([field("walkways"),field("tracks")])
        edges=field("marks")
    results={}
    on=sh.LineString(lanes["力行馆北"]["points"])
    if on.hausdorff_distance(sh.LineString(a.BACK))>.0003:raise ValueError("Old back lane")
    junctions={}
    for name in ["力行馆北","宿舍环道",*a.LINKS]:
        if name not in lanes and name in a.LINKS and "sportAnnex" not in sc["assets"]:continue
        row=lanes[name]
        results[name]=sample(row,terrain,street)
        if name not in a.LINKS:continue
        i,_=a.LINKS[name]
        p=np.array(row["points"][i])
        error=sh.Point(p).distance(on)
        if error>.0003:raise ValueError((name,"Missed intersection",error))
        pts=(p+np.mgrid[-1.10:1.11:.05,0.:4.72:.051].reshape(2,-1).T)
        curb=profile(edges,pts,False)
        pavement=profile(street,pts,False)
        if np.any(curb>pavement+.016) or not np.isfinite(pavement).all():
            raise ValueError((name,"Curb across entrance",pts[np.argmax(curb-pavement)]))
        dz=pavement-profile(terrain,pts,False)
        if np.ptp(dz)>.0031:raise ValueError((name,"Junction lip",np.ptp(dz)))
        junctions[name]=dict(endpoint=p.tolist(),plan_error_m=float(error),samples=len(pts),
                             lip_mm=float(np.ptp(dz)*1000.))
    return dict(sha256=sha256(path.read_bytes()).hexdigest(),lanes=results,junctions=junctions,
                samples=sum(r["samples"] for r in [*results.values(),*junctions.values()]))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("model",type=Path)
    parser.add_argument("report",type=Path)
    args=parser.parse_args()
    report=check(args.model)
    dump(args.report,report)
    print(len(report["lanes"]),"lanes",len(report["junctions"]),"openings",report["samples"],"points")
