"""Check the calibrated sports terrace in the assembled world.

Exact clearance on intersections of upward-facing triangles. Measurements
of road joints and optical residuals are independent of the navigation grid.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from monument_check import profile
from platform_fit import project
import banks
import banks_fit as fit


def normal(tri):
    return np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])


def extrema(top,below):
    """Subtract two surfaces where they overlap. Both triangles are
    affine on a common patch, so its corners give the exact extremes."""
    outer=sh.polygons(top[:,:,:2])
    inner=sh.polygons(below[:,:,:2])
    i,j=sh.STRtree(inner).query(outer,predicate="intersects")
    faces=sh.intersection(outer[i],inner[j])
    k=sh.area(faces)>1.e-11
    xy,idx=sh.get_coordinates(faces[k],return_index=True)
    def z(tri,index):
        a=tri[index[k][idx]]
        n=normal(a)
        return a[:,0,2]-((xy-a[:,0,:2])*n[:,:2]).sum(axis=1)/n[:,2]
    dz=z(top,i)-z(below,j)
    if not np.isfinite(dz).all():raise ValueError("Non-finite surface")
    return dict(endpoints=len(xy),min_m=float(dz.min()),max_m=float(dz.max()),
                at_min=xy[dz.argmin()].tolist(),at_max=xy[dz.argmax()].tolist())


def stripes(tri):
    # Measure the exported centre of the road paint in each image.
    # Use only intact cuts. The diagonal junction, cropped extremities
    # and the three openings are not extrapolated through the grass.
    t=tri[(tri[:,:,0].min(1)<-429.)&(tri[:,:,0].max(1)>-462.)&
          (tri[:,:,1].min(1)>117.)&(tri[:,:,1].max(1)<134.)]
    pts=sh.union_all(sh.polygons(t[:,:,:2]))
    result={}
    for side,lines in ((1.,fit.NEAR),(-1.,{"Y":fit.FAR})):
        # Follow longitudinal samples rather than polygon vertices.
        rows=[]
        for x in np.arange(-461.5,-429.,.075):
            cy=np.interp(x,*zip(*banks.LINE))
            piece=sh.LineString([(x,cy+side*2.205),(x,cy+side*2.823)]).intersection(pts)
            if piece.length<.09 or piece.length>.19:continue
            rows.append([x,piece.centroid.y])
        xyz=np.c_[rows,profile(t,np.array(rows),False)]
        if len(xyz)<100 or not np.isfinite(xyz).all():raise ValueError(("Painted shoulder",len(xyz)))
        keep=np.where(np.diff(xyz[:,0])<.081)[0]
        for name,points in lines.items():
            a=project(fit.M[name],xyz)
            segments=sh.linestrings(a[np.c_[keep,keep+1]])
            union=sh.union_all(segments)
            d=sh.distance(sh.points(points),union)
            # Estimate whether each digitized station is inside the span
            # of a connected segment. Y and A use horizontal scanlines
            # in the world, S is the oblique reverse and uses image rows.
            u=1 if name=="S" else 0
            low,high=np.sort(a[np.c_[keep,keep+1],u],axis=1).T
            x=np.asarray(points)[:,u]
            covered=((x[:,None]>=low)&(x[:,None]<=high)).any(axis=1)
            val=d[covered]
            result[("north_" if side>0 else "south_")+name]=dict(
                distances_px=[float(q) if take else None for q,take in zip(d,covered)],
                stats_px=fit.stats(val) if len(val) else None)
    for name,count in (("north_Y",7),("north_S",4),("north_A",3),("south_Y",3)):
        row=result[name]["stats_px"]
        if (not row or row["n"]<count or not np.isfinite(row["rms"]) or
                row["rms"]>5. or row["maximum"]>10.):
            raise ValueError(("Bank stripe",name,row))
    return result


def audit(model):
    src=model/"scene.json"
    sc=json.loads(src.read_text())
    keys={p["name"]:p["key"] for p in sc["parts"]}
    mats=np.array([m["name"] for m in sc["materials"]])
    with np.load(model/"meshes.npz",allow_pickle=False) as mesh:
        def above(name,*use):
            k=keys[name]
            q=mesh[k+"v"].astype(float)[mesh[k+"f"]]
            x,y,_=q.transpose(2,0,1)
            m=(x.min(1)<-317.)&(x.max(1)>-608.)&(y.min(1)<392.)&(y.max(1)>76.)
            if use:m&=np.isin(mats[mesh[k+"m"]],use)
            q=q[m]
            return q[normal(q)[:,2]>1.e-8]
        dem=above("land_terrain")
        decks={"court":above("ball_surfaces","runoff","rubber","surf_rim"),
               "mat":above("sportAnnex_pad","tread"),
               "oval":above("track_arena","track","runoff"),
               "island":above("gym_verge","turf3")}
        # P36 separated the former clay pad into actual tennis and
        # volleyball areas. Check the slab including the edge at the
        # tree pockets. Keep coverage of earlier and mixed campuses.
        clay=above("ball_surfaces","clay")
        if "nets_bed" in keys:
            decks["nets"]=above("nets_bed","nets_mint1","nets_mint2","nets_hard0")
        if len(clay) or "nets_bed" not in keys:decks["clay"]=clay
        for name,t in decks.items():
            if not len(t):raise ValueError("Missing deck "+name)
        paint=above("land_marks","paint")
    checks={k:extrema(t,dem) for k,t in decks.items()}
    for name,row in checks.items():
        if row["min_m"]<.003:raise ValueError(("Covered deck",name,row))
    return dict(scene_sha256=sha256(src.read_bytes()).hexdigest(),
                mesh_sha256=sha256((model/"meshes.npz").read_bytes()).hexdigest(),checks=checks,
                paint=stripes(paint))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("model",type=Path)
    ap.add_argument("report",type=Path)
    args=ap.parse_args()
    r=audit(args.model)
    print(r["checks"])
    print("Stripes",{k:v["stats_px"] for k,v in r["paint"].items()})
    dump(args.report,r)
