"""Audit the two small buildings and exterior access in the assembled campus."""
import argparse
import json
from hashlib import sha256
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from scipy.spatial import cKDTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from kiosk_check import decode
from monument_check import profile,solid
from dining_check import grid
from yun_check import turn
from yun_edge_check import extent
import service_green as g


def local(v):
    pts=np.array(v,dtype=float,copy=True)
    delta=np.array([-70.,-14.])
    pts[...,:2]=(pts[...,:2]-delta)@turn(-g.ROT)+delta
    return pts


def roofing(t):
    a,b,w,d,h=g.FLAT
    x,y,span,run,high,low,u,edge,_,dy,n,top=g.ROOF
    roof=local(t["shed_roof"])
    cap=local(t["parapet"])
    expected=np.array([[x,y,high],[x+span,y,high],[x,y-run,low],[x+span,y-run,low],
                       [x+.1,y-run-u,edge],[x+span+1.,y-run-u,edge],
                       [x+span-n,y+dy,top],[x+span+.051,y+dy,top]])
    err=cKDTree(roof.reshape(-1,3)).query(expected)[0]
    if max(err)>.00015:raise ValueError(("Shed corners",err))
    points=cap.reshape(-1,3)
    tips=points[points[:,2]>h-.005].reshape(-1,3)
    corners=np.array([(u,v,h) for u in [a,a+w] for v in [b-.0185,b+d+.0185]])
    diff=cKDTree(tips).query(corners)[0]
    if max(diff)>.00015:raise ValueError(("Coping corners",diff))
    # Sample both slopes, independently of the top corners. Ignore the
    # stack, folded sides and return that covers a fraction of this area.
    xy=grid(np.linspace(x+.474,x+span-.459,83),np.linspace(y-run+.55,y-.947,47))
    levels=profile(roof,xy,False)
    delta=abs(levels-(high+(xy[:,1]-y)*(high-low)/run))
    if not np.isfinite(delta).all() or max(delta)>.00015:
        raise ValueError(("Roof gradient",np.max(delta)))
    shade=grid(np.linspace(x+.303,x+span+.721,93),
               np.linspace(y-run-u+.318,y-run-.898,25))
    cover=profile(roof,shade,True)
    if not np.isfinite(cover).all() or cover.min()<2.09:raise ValueError("Awning")
    return dict(red_edges_m=[high,low],max_corner_error_mm=round(1000.*max(err),4),
                flat_corner_error_mm=round(1000.*max(diff),4),samples=len(delta),
                maximum_slope_error_mm=round(1000.*max(delta),4),
                underside_min_height_m=round(float(cover.min()),4))


def paving(t):
    return np.vstack([t[name] for name in ("aprons","walkways","beds","avenue","apron_joints")])


def curve():
    theta,r=np.meshgrid(np.linspace(0,np.pi*.5,193),np.linspace(4.66-1.281,4.66+1.281,49))
    return np.stack([g.TURN+4.66-r*np.sin(theta),g.LANE+4.66-r*np.cos(theta)],axis=-1)


def streets(t):
    tiles=paving(t)
    surface=extent(tiles)
    report={}
    def check(name,xy):
        p=xy.reshape(-1,2)
        z=profile(tiles,p,False)
        band=(sh.Polygon(np.vstack((xy[0],xy[-1,::-1]))) if name=="bend"
              else sh.box(*p.min(0),*p.max(0)))
        # Independent float32 boundaries can differ by a few micrometres.
        missing=band.difference(surface)
        if missing.area>.0001:raise ValueError(("Paving gap",name,missing.area,missing.bounds))
        if not np.isfinite(z).all() or abs(z).max()>.078:
            i=abs(z).argmax()
            raise ValueError(("Missing or raised deck",name,p[i],z[i]))
        report[name]=dict(samples=len(p),min_m=round(float(z.min()),5),max_m=round(float(z.max()),5),
                          area_m2=round(band.area,6),uncovered_m2=round(missing.area,9))
    # Two transverse branches, two footpaths and the curved tie. Widths
    # are perpendicular to the respective line or arc.
    check("lane",grid(np.linspace(g.TURN+4.66,-37.,621),
                      np.linspace(g.LANE-1.74,g.LANE+1.74,45)))
    check("east",grid(np.linspace(-49.372,-37.,331),np.linspace(-16.841,-13.774,31)))
    check("rail",grid(np.linspace(-48.735,-47.644,25),np.linspace(-38.68,-16.08,437)))
    check("west",grid(np.linspace(g.TURN-1.266,g.TURN+1.266,47),
                      np.linspace(g.LANE+4.661,-18.41,379)))
    check("bend",curve())
    return report


def canopy(src,scene,tiles):
    """Check the travelling strip against the actual leaf triangles.

    Leaf sprays can be single-sided. Read both windings. These are samples,
    not continuous clearance certification for a real lane.
    """
    strips=[grid(np.linspace(-75.76,-37.,644),np.linspace(g.LANE-1.74,g.LANE+1.74,47)),
            grid(np.linspace(-49.37,-37.,302),np.linspace(-16.841,-13.774,31)),
            grid(np.linspace(-48.735,-47.644,25),np.linspace(-38.68,-16.08,437)),
            grid(np.linspace(g.TURN-1.266,g.TURN+1.266,47),np.linspace(g.LANE+4.661,-18.41,379))]
    pts=np.vstack([*strips,curve().reshape(-1,2)])
    floor=profile(tiles,pts,False)
    if not np.isfinite(floor).all():raise ValueError("Crown check off pavement")
    low=pts.min(0)
    high=pts.max(0)
    clear=np.full(len(pts),np.inf)
    refs=np.zeros(len(pts),int)
    used=[]
    for item in scene["parts"]:
        name=item["name"]
        if not name.startswith(("services_fir","services_shade","services_rounded",
                                "jinling_fir","jinling_canopy")):continue
        for n,(v,f,_) in enumerate(decode(src,scene,name)):
            a,b=v[:,:2].min(0),v[:,:2].max(0)
            if (a>high).any() or (b<low).any():continue
            mask=np.flatnonzero(((pts>=a)&(pts<=b)).all(1))
            if not len(mask):continue
            t=v[f]
            # Only triangles reaching the sample rectangle are relevant.
            t=t[((t[:,:,:2].min(1)<=pts[mask].max(0))&
                 (t[:,:,:2].max(1)>=pts[mask].min(0))).all(1)]
            if not len(t):continue
            z=profile(np.concatenate([t,t[:,::-1]]),pts[mask],True)
            refs[mask[z<clear[mask]]]=len(used)
            clear[mask]=np.minimum(z,clear[mask])
            used.append([name,n])
    gap=clear-floor
    where=gap.argmin()
    if not np.isfinite(gap[where]) or gap[where]<2.28:
        raise ValueError(("Crown height",gap[where],pts[where],used))
    return dict(points=len(pts),instances=len(used),clearance_m=round(float(gap[where]),5),
                deck_z_m=round(float(floor[where]),5),crown_z_m=round(float(clear[where]),5),
                location=pts[where].round(4).tolist(),limiting=used[refs[where]])


def post_sight(src,scene):
    """Cast through the west tree row at points on the post and cross-arm.

    Use the western edge of the street at 2-03, projecting along local
    minus X. Intersections behind the pole are harmless.
    """
    x,y,level,arm=g.MAST
    eye=g.stations(g.SHIFT)["2-03"]
    start=np.array([eye[0],-eye[1],eye[2]])
    top=[[x+u,y,level-.167] for u in np.linspace(.04,arm,101)]
    bell=[[x+arm+u,y,level+v] for u in np.linspace(-.138,.138,11)
          for v in np.linspace(-.72,-.341,15)]
    stem=[[x,y,h] for h in np.linspace(.13,level,101)]
    rays=np.vstack([top,bell,stem])
    seen=np.zeros(len(rays),bool)
    cloud=sh.STRtree(sh.points((rays[:,1:]-start[1:])/(start[0]-rays[:,:1])))
    for part in scene["parts"]:
        name=part["name"]
        if not name.startswith(("jinling_canopy","jinling_fir")):continue
        for v,f,_ in decode(src,scene,name):
            if (v[:,0].max()<x or v[:,0].min()>=start[0]
                    or v[:,1].min()>start[1] or v[:,1].max()<y):continue
            if v[:,0].max()>=start[0]:raise ValueError(("Eye plane",name))
            t=v[f]
            screen=(t[:,:,1:]-start[1:])/(start[0]-t[:,:,:1])
            i,j=cloud.query(sh.polygons(screen),predicate="intersects")
            a,b,c=t[i].transpose(1,0,2)
            n=np.cross(b-a,c-a)
            den=(n*(rays[j]-start)).sum(axis=1)
            good=abs(den)>1.e-13
            k=j[good]
            u=(n[good]*(a[good]-start)).sum(axis=1)/den[good]
            seen[k[(u>0.)&(u<1.)]]=True
    groups=np.split(seen,[len(top),len(top)+len(bell)])
    return {k:dict(samples=len(s),obstructed=int(s.sum())) for k,s in zip(("arm","bell","stem"),groups)}


def check(root):
    manifest=root/"scene.json"
    scene=json.loads(manifest.read_text())
    report=dict(scene=sha256(manifest.read_bytes()).hexdigest())
    parts={}
    counts={}
    closed={}
    roots=[]
    wheels=[]
    with np.load(root/"meshes.npz",allow_pickle=False) as src:
        for it in scene["parts"]:
            name=it["name"]
            k=it["key"]
            if name in ("land_walkways","land_terrain","jinling_avenue","jinling_beds"):
                v,f,_=next(decode(src,scene,name))
                tri=v[f]
                lo,hi=tri.min(1),tri.max(1)
                keep=(lo[:,0]<-34.)&(hi[:,0]>-134.)&(lo[:,1]<46.)&(hi[:,1]>-45.)
                parts[name.split("_",1)[-1]]=tri[keep]
                continue
            if not name.startswith("services_"):continue
            label=name.removeprefix("services_")
            counts[label]=len(it["instances"]) or 1
            if not label.startswith(("fir","shade","rounded")):
                verts=src[k+"v"].astype(float)
                closed[label]=solid(name,verts-verts.mean(0),src[k+"f"])
            for verts,f,_ in decode(src,scene,name):
                if label.startswith(("fir","shade")):
                    roots.append(verts[:14].mean(0))
                if label.startswith("runabout"):
                    deck=parts.get("aprons")
                    if deck is None:raise ValueError("Missing shelter slab")
                    # Separate the two tyres, not the stand in the middle.
                    low=verts[verts[:,2]<.04]
                    for sign in (-1,1):
                        row=low[(low[:,1]+42.274)*sign>.374]
                        floor=profile(deck,row[:,:2],False)
                        wheels.append(float(np.min(row[:,2]-floor)))
                if not it["instances"]:parts[label]=verts[f]
        mast=post_sight(src,scene)
        if any(r["obstructed"]>r["samples"]*.11 for r in mast.values()):
            raise ValueError(("Mast screened by trees",mast))
        report["post"]=mast
        report["paths"]=streets(parts)
        report["canopy"]=canopy(src,scene,paving(parts))
    if len(wheels)!=8 or max(map(abs,wheels))>.002:
        raise ValueError(("Tyre clearance",wheels))
    roots=np.asarray(roots)
    if len(roots)!=34:raise ValueError("Check tree placements")
    soil=profile(parts["terrain"],roots[:,:2],False)
    depth=soil-roots[:,2]
    if not np.isfinite(soil).all() or min(depth)<.018:raise ValueError(("Plant support",depth))
    report.update(closed=closed,
                  trees=len(roots),min_burial_m=round(float(min(depth)),4),
                  tyre_delta_mm=np.round(np.array(wheels)*1000.,4).tolist(),
                  roof=roofing(parts))
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("model",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    result=check(args.model)
    dump(args.output,result)
    result["closed"]=len(result["closed"])
    print(json.dumps(result))
