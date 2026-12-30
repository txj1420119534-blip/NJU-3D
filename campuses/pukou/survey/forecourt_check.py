"""Check painted T ends against both views and the ground beneath each foot.

P34. No raster or renderer is needed. Read the actual serialised triangles.
Vertical clearances and full-body checks are handled separately by stride.
"""
from hashlib import sha256
from pathlib import Path
import argparse
import json
import sys
import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from monument_check import profile
from platform_fit import project
import vault
import gym_register as g


def lot(ink,road):
    # Extract disconnected marks, before looking at their design positions.
    union=sh.union_all(sh.polygons(ink[:,:,:2]))
    row=[]
    for piece in sh.get_parts(union):
        a,b,c,d=piece.bounds
        if d-b<2.:continue  # along-wing sidelines
        if abs(d-b-4.68)>.002 or not .50<c-a<.95:
            raise ValueError(("Short or joined divider",piece.bounds))
        line=sh.LineString([(a,b+.51),(c,b+.51)]).intersection(piece)
        if abs(line.length-.08)>.001:raise ValueError(("Paint width",line))
        row.append((line.centroid.x,d-.04))
    if len(row)!=13:raise ValueError(("Count",len(row)))
    xy=np.array(sorted(row))
    z=profile(ink,xy,False)
    probes=np.stack([xy+[i,j] for i in (-.035,0.,.035)
                     for j in np.linspace(-4.634,-.017,67)]).reshape(-1,2)
    lift=profile(ink,probes,False)-profile(road,probes,False)
    spacing=np.diff(xy[:,0])
    if (not np.isfinite(lift).all() or not np.isfinite(z).all() or
            abs(lift-.0036).max()>.0002 or abs(spacing-vault.PAINT[2]).max()>.0001):
        raise ValueError(("Support or spacing",lift.min(),lift.max(),spacing))
    delta={}
    xyz=np.c_[xy,z]
    for k,read in (("F",g.ROW_F),("D",g.ROW_D)):
        a=project(g.M[k],xyz)
        d=(a[-len(read):]-read)*512./g.VIEWS[k][2][2]
        delta[k]=g.stats(d if k=="F" else d[3:])
        if k=="D":delta["west"]=g.stats(d[:3])
    if max(s["rms_px"] for s in delta.values())>2.:
        raise ValueError(("Paint reprojection",delta))
    return dict(endpoints=xyz.tolist(),samples=len(lift),gap_m=[float(lift.min()),float(lift.max())],
                spacing_m=[float(spacing.min()),float(spacing.max())],errors_1024=delta)


def approach(route,road,terrain,edges):
    # Stop short of the ramp or the first tread. Their own mesh test
    # covers the following climb. Traverse both sides of each approach.
    y=vault.ANCHOR[1]+vault.SCALE*vault.FIRST-.03
    i=np.flatnonzero(route[:,1]>=y)[0]
    a,b=route[i-1],route[i]
    way=sh.LineString(np.vstack([route[:i],a+(b-a)*(y-a[1])/(b[1]-a[1])]))
    t=np.linspace(0.,way.length,int(np.ceil(way.length/.05))+1)
    xy=sh.get_coordinates(sh.line_interpolate_point(way,t))
    axis=np.gradient(xy,axis=0)
    right=np.c_[axis[:,1],-axis[:,0]]/np.linalg.norm(axis,axis=1)[:,None]
    q=(xy[:,None,:]+right[:,None,:]*np.linspace(-.24,.24,5)[None,:,None]).reshape(-1,2)
    h=profile(road,q,False)
    rim=profile(edges,q,False)
    cover=h-profile(terrain,q,False)
    if not np.isfinite(cover).all():raise ValueError(("Gap",q[~np.isfinite(cover)][0]))
    if cover.min()<.05 or cover.max()>.107 or np.max(rim-h)>.009:
        raise ValueError(("Road or rim",cover.min(),cover.max(),np.max(rim-h),q[np.argmax(rim-h)]))
    climb=np.abs(np.diff(h.reshape(-1,5),axis=0))
    if climb.max()>.012:raise ValueError(("Seam",climb.max(),q[climb.argmax()]))
    return dict(samples=len(q),distance_m=way.length,min_cover_m=float(cover.min()),
                max_cover_m=float(cover.max()),seam_m=float(climb.max()))


def check(model,walks):
    sc=json.loads((model/"scene.json").read_text())
    key={p["name"]:p["key"] for p in sc["parts"]}
    with np.load(model/"meshes.npz",allow_pickle=False) as meshes:
        def triangles(name):
            k=key[name]
            t=meshes[k+"v"].astype(float)[meshes[k+"f"]]
            x,y,_=t.transpose(2,0,1)
            return t[(x.min(1)<-355.)&(x.max(1)>-429.)&(y.min(1)<223.)&(y.max(1)>156.)]
        road=np.vstack([triangles("land_tracks"),triangles("land_walkways")])
        terrain=triangles("land_terrain")
        edges=triangles("land_marks")
        ink=triangles("gym_parking")
    seq=json.loads(walks.read_text())
    shots={s["key"]:s for s in seq["shots"]}
    result={}
    for k in ("GymWalk","GymWing"):
        f=shots[k]["first"]
        route=np.array(seq["frames"][f:f+shots[k]["count"]])[:,:2]
        result[k]=approach(route,road,terrain,edges)
    return dict(mesh=sha256((model/"meshes.npz").read_bytes()).hexdigest(),
                sequence=sha256(walks.read_bytes()).hexdigest(),lot=lot(ink,road),paving=result)


if __name__=="__main__":
    cmd=argparse.ArgumentParser()
    cmd.add_argument("model",type=Path)
    cmd.add_argument("walks",type=Path)
    cmd.add_argument("out",type=Path)
    args=cmd.parse_args()
    doc=check(args.model,args.walks)
    print(doc["paving"],doc["lot"]["errors_1024"])
    dump(args.out,doc)
