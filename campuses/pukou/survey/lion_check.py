"""Geometry-only checks on the saved stone, verge and footpath.

The pixels are shape controls, not independent validation of scale.
See notes/lion.md. No photograph is needed to build or run this file.
"""
from pathlib import Path
from hashlib import sha256
import argparse
import json
import sys
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
import lion_site as t
import xingzhi as x
from monument_check import profile,solid
from lion_fit import camera_matrix,project,S

# Top y at fixed x, and eastern x at fixed y. Coordinates in the same
# front window as the plate and muzzle measurements in lion_fit.py.
SKY=[(470,264),(494,249),(532,227),(567,209),(597,198),(624,202),(652,160),
     (689,132),(717,81),(751,59),(784,56),(813,43),(837,37),(858,45),(887,54),
     (918,57),(946,68),(970,81)]
RIGHT=[(101,984),(127,978),(159,982),(182,991),(211,992),(234,975),(253,947),
       (278,922),(325,964),(351,974),(374,978),(402,948)]


def trace(edges,controls,maximum=False):
    values=[]
    for at,expected in controls:
        q=edges[(edges[:,0,0]-at)*(edges[:,1,0]-at)<0.]
        t=(at-q[:,0,0])/(q[:,1,0]-q[:,0,0])
        b=q[:,0,1]*(1-t)+q[:,1,1]*t
        value=(max if maximum else min)(b)
        values.append([at,expected,round(float(value),2)])
    f=np.diff(np.array(values)[:,1:],axis=1)
    return dict(n=len(values),rms=round(float(np.sqrt(np.mean(f*f))),3),
                worst=round(float(np.max(abs(f))),3),points=values)


def envelope(vertices,faces):
    frame=project(camera_matrix(t.CAM,"front",S),vertices)
    edges=frame[faces[:,[0,1,1,2,2,0]].reshape(-1,2)]
    return dict(top=trace(edges,SKY),east=trace(edges[:,:,::-1],RIGHT,True))


def stone(v,f):
    stats=solid("lion_rock",v,f)
    a,b,c=f.T
    graph=coo_matrix((np.ones(2*len(a)),(np.r_[a,b],np.r_[b,c])),shape=(len(v),len(v)))
    stats["components"]=int(connected_components(graph,directed=False,return_labels=False))
    stats["edges"]=3*len(f)//2
    stats["euler"]=len(v)-stats["edges"]+len(f)
    stats["bounds"]=[v.min(0).tolist(),v.max(0).tolist()]
    stats["residuals"]=envelope(v,f)
    if stats["components"]!=1:raise ValueError("Loose stone pieces")
    if any(k["rms"]>10. for k in stats["residuals"].values()):
        raise ValueError(stats["residuals"])
    # Rays through the mouth and the smaller perforation under its brow.
    # Cast against this mesh only. The crown of a tree can be visible beyond.
    frame=project(camera_matrix(t.CAM,"front",S),v)
    holes=[(922,157),(924,165),(926,173),(767,325)]
    hits,_=sh.STRtree(sh.polygons(frame[f])).query(sh.points(holes),predicate="intersects")
    if len(hits):raise ValueError(("Closed eye",hits))
    stats["open_rays"]=len(holes)
    return stats


def section(xyz):
    q=sh.LineString(t.TRAIL)
    stations=np.arange(.26,q.length-.26,.18)
    def positions(offset):
        return sh.get_coordinates(sh.line_interpolate_point(q,stations+offset))
    delta=positions(.1)-positions(-.1)
    side=delta[:,::-1]*np.array([-1,1])/np.linalg.norm(delta,axis=1)[:,None]
    xy=positions(0.)[:,None,:]+side[:,None,:]*np.linspace(-.84,.84,9)[None,:,None]
    feed=xy.reshape(-1,2)
    path=profile(xyz["walk"],feed,False)
    soil=profile(xyz["ground"],feed,False)
    dif=path-soil-.061
    if not np.isfinite(dif).all() or np.max(abs(dif))>.0002:
        raise ValueError(("Paving",int(np.argmax(abs(dif))),np.max(abs(dif))))
    centers=path.reshape(len(stations),9)[:,4]
    rise=abs(np.diff(centers)/.18)
    i=int(np.argmax(rise))
    if rise[i]>.2:raise ValueError(("Rise",i,rise[i]))
    # Retain the across-path diagnostic in addition to centreline grade.
    bank=(stations>28.)&(stations<96.)
    cross=np.abs(np.diff(path.reshape(len(stations),9)[bank],axis=1))/.21
    if cross.max()>.18:raise ValueError(("Side slope",cross.max()))
    return dict(length=float(q.length),samples=len(path),maximum_slope=float(rise[i]),
                bank_cross_slope=float(cross.max()),
                near=positions(0.)[i].round(3).tolist(),max_error_mm=float(np.max(abs(dif))*1000.))


def check(model):
    scene=json.loads((model/"scene.json").read_bytes())
    parts={}
    out={}
    names=[m["name"] for m in scene["materials"]]
    with np.load(model/"meshes.npz",allow_pickle=False) as src:
        for rec in scene["parts"]:
            name,key=rec["name"],rec["key"]
            if name not in ("lion_rock","land_walkways","land_terrain","land_tracks","land_marks"):
                continue
            v=src[key+"v"].astype(float)
            f=src[key+"f"]
            if name=="lion_rock":
                out["rock"]=stone(v,f)
                continue
            tri=v[f]
            lo,hi=tri[:,:,:2].min(1),tri[:,:,:2].max(1)
            near=(lo[:,0]<-131.)&(hi[:,0]>-252.)&(lo[:,1]<-36.)&(hi[:,1]>-182.)
            if name=="land_terrain":
                parts["ground"]=[tri[near]]
                continue
            for m in ("walk","turf2","asphalt","service"):
                keep=near&(src[key+"m"]==names.index(m))
                if keep.any():parts.setdefault(m,[]).append(tri[keep])
    if "rock" not in out:raise ValueError("Missing lion")
    xyz={k:np.concatenate(v) for k,v in parts.items()}
    out["trail"]=section(xyz)
    anchors=np.array([t.LAMP,*t.POSTS])
    levels=profile(xyz["turf2"],anchors,False)
    ground=profile(xyz["ground"],anchors,False)
    delta=np.max(abs(levels-ground-.144))
    if not np.isfinite(delta) or delta>.00016:raise ValueError(("Verge",delta))
    road=sh.LineString(x.lane()).buffer(x.WIDTH/2)
    wall=sh.box(t.X-2.01,t.Y-.02,t.X+5.48,t.Y+3.69)
    free=wall.distance(road)
    shoulder=wall.distance(sh.LineString(t.TRAIL))-t.PATH_WIDTH/2
    if min(free,shoulder)<.67:raise ValueError((free,shoulder))
    out["junction"]=dict(delta_mm=float(delta*1000),support=levels.tolist(),
                         street_gap_m=float(free),trail_gap_m=float(shoulder))
    out["sha256"]=sha256((model/"meshes.npz").read_bytes()).hexdigest()
    return out


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("model",type=Path)
    ap.add_argument("out",type=Path)
    a=ap.parse_args()
    result=check(a.model)
    with a.out.open("x") as f:json.dump(result,f,indent=2)
    print(result["rock"]["triangles"],result["rock"]["components"],
          [m["rms"] for m in result["rock"]["residuals"].values()])
    print(result["trail"])
    print(result["junction"])
