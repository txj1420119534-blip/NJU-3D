"""Actual verge mesh, width of support, cross slopes and four optical checks."""
from hashlib import sha256
from pathlib import Path
import argparse
import sys
import json

import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from monument_check import profile
from platform_fit import project,camera_matrix
from backcourt_fit import crop
from banks_fit import stats
from banks_check import normal
import gables
import upper


def covered(shots,key,earth,road,trim,grass):
    shot=next(row for row in shots["shots"] if row["key"]==key)
    first=shot["first"]
    pos=np.array(shots["frames"][first:first+shot["count"]])[:,:2]
    curve=sh.LineString(pos)
    xy=sh.get_coordinates(sh.line_interpolate_point(curve,
                           np.linspace(0,curve.length,int(curve.length*20)+2)))
    grad=np.gradient(xy,axis=0)
    right=np.c_[-grad[:,1],grad[:,0]]/np.linalg.norm(grad,axis=1)[:,None]
    p=(xy[:,None,:]+right[:,None,:]*np.linspace(-.243,.243,5)[None,:,None]).reshape(-1,2)
    z=profile(road,p,False)
    h=profile(trim,p,False)
    soil=profile(grass,p,False)
    bad=~np.isfinite(z)|(h>z+.015)|(soil>z)
    if bad.any():raise ValueError((key,"Unpaved",int(bad.sum()),p[bad][0]))
    dz=z-profile(earth,p,False)
    climb=abs(np.diff(z.reshape(-1,5),axis=0))
    if not np.isfinite(dz).all() or dz.min()<.05 or dz.max()>.108 or climb.max()>.015:
        raise ValueError((key,dz.min(),dz.max(),climb.max()))
    return dict(length_m=float(curve.length),samples=len(z),
                above_m=[float(dz.min()),float(dz.max())],joint_m=float(climb.max()))


def raster(camera,n,x,y,k):
    return camera_matrix(*crop(camera,"floor",n,x,y,k))


def edges(paint,tar):
    # Three distinct runs. Compare the ends at the path, where the
    # clipping is visible. The inner end is partly hidden by foliage.
    shapes=sh.get_parts(sh.union_all(sh.polygons(tar[:,:,:2])))
    if len(shapes)!=3:raise ValueError(("Crossings",len(shapes)))
    shapes=sorted(shapes,key=lambda t:t.centroid.y)
    rows=[p.bounds for p in shapes]
    widths=[d-b for a,b,c,d in rows]
    if min(widths)<2.78 or max(widths)>3.11:raise ValueError(("Width",widths))
    ends=np.array([[c-.001,y] for a,b,c,d in rows for y in (b+.001,d-.001)])
    xyz=np.c_[ends,profile(tar,ends,False)]
    # D is from a second aerial station. Its remaining north pair
    # is obscured. Repeat the reading after enlarging the 3-05 crop.
    r=project(raster(gables.GYM,4224,2560,512,.74),xyz[:4])
    n=project(raster(gables.GYM,4224,2560,0,.63),xyz[4:])
    d=project(raster(upper.WEST,8448,2048,0,.47),xyz[:4])
    delta=stats(np.r_[r-[(1014,1053),(1017,955),(1045,480),(1050,390)],
                       n-[(904,239),(903,172)]])
    held=stats(d-(np.array([(80,1032),(99,969),(169,609),(186,542)])/1.43+[11.,777.]))
    # Trace the outside of the actual white ribbon in the d face,
    # even on triangles which straddle the edge of the ground grid.
    shape=sh.union_all(sh.polygons(paint[:,:,:2])).intersection(sh.box(-397.,119.22,-376.842,134.31))
    if shape.geom_type!="Polygon":raise ValueError(("Elbow",shape.geom_type))
    # Query slightly towards the inside on the clipped edges. Use
    # the read-back triangles and not the parameters of the arc.
    xy=np.asarray(shape.buffer(-.001).exterior.coords)
    hh=profile(paint,xy,False)
    if not np.isfinite(hh).all():raise ValueError(("Paint gaps",xy[~np.isfinite(hh)][0]))
    uv=project(raster(gables.GYM,4224,1536,2560,.55),np.c_[xy,hh])
    seen=[(315,230),(398,247),(471,242),(539,218),(594,187),(628,155),(677,87),(739,0)]
    arc=stats(sh.distance(sh.points(seen),sh.LineString(uv)))
    if delta["maximum"]>16. or held["maximum"]>23. or arc["maximum"]>8.:
        raise ValueError(("Image mismatch",delta,held,arc))
    return dict(ends=xyz.tolist(),widths_m=widths,entry_KN=delta,other_D=held,arc=arc)


def upper_path(t,datum):
    # Independent sweep of the support beneath the metadata-driven
    # web viewer. Keep 3 mm off the edge to avoid rounding the boundary.
    x,u,a,b,w,low,high,z,v,t0,t1,t2,t3,step,margins,taper=datum
    y=np.linspace(a+.003,b-.003,1601)
    xx=x+(u-x)*(y-a)/(b-a)-np.interp(y,[t0,t1,t2,t3],[0.,step,step,0.])
    extra=np.interp(y,*zip(*margins))
    start=np.interp(y,taper[:2],[0.,taper[2]])
    pts=np.array([np.c_[xx+start+f*(w-start)+extra*(2*f-1),y] for f in np.linspace(.001,.999,19)])
    h=profile(t,pts.reshape(-1,2),False).reshape(19,-1)
    delta=np.abs(h-np.interp(y,[low,high],[z,v]))
    across=np.ptp(h,axis=0)
    if not np.isfinite(h).all() or delta.max()>.0002 or across.max()>.0002:
        raise ValueError(("Promenade",delta.max(),across.max()))
    return dict(samples=h.size,width_m=w,north_width_m=float(w-start.max()),across_m=float(across.max()),web_m=float(delta.max()))


def corner(guide,verge,road,trim,trees,earth,turn):
    """Across the whole opening, then from the last flight onto Xishan."""
    a,b=np.asarray(turn)
    x=np.linspace(.0002,.9998,183)
    rows=np.linspace(.001,.999,51)
    y,u,h,v,z=(a+rows[:,None]*(b-a)).T
    grid=np.stack([u[:,None]+(v-u)[:,None]*x,np.broadcast_to(y[:,None],(len(y),len(x)))],axis=2)
    ref=h[:,None]+(z-h)[:,None]*x
    xy=grid.reshape(-1,2)
    deck=profile(verge,xy,False).reshape(ref.shape)
    if not np.isfinite(deck).all():raise ValueError(("Link surface",xy[~np.isfinite(deck.ravel())][0]))
    delta=np.max(abs(ref-deck))
    rim=profile(trim,xy,False)
    base=profile(earth,xy,False)
    margin=(deck.ravel()-base).min()
    if not np.isfinite(margin) or margin<.05 or delta>.004 or np.max(rim-deck.ravel())>.006:
        raise ValueError(("Link elevation",delta,margin,np.max(rim-deck.ravel())))
    # Measure 3 mm either side of both joints, away from skirts.
    q=np.vstack([np.c_[u,y],np.c_[v,y]])
    joint=abs(profile(road,q+[.003,0.],False)-profile(road,q-[.003,0.],False))
    if not np.isfinite(joint).all() or max(joint)>.0008:raise ValueError(("Link seam",joint))
    # Height on the local line alone would miss any curb spanning its ends.
    shot=next(q for q in guide["shots"] if q["key"]=="BankReconnect")
    i=shot["first"]
    line=sh.LineString(np.array(guide["frames"][i:i+shot["count"]])[:,:2])
    pts=sh.get_coordinates(sh.line_interpolate_point(line,np.linspace(0,line.length,3613)))
    g=np.gradient(pts,axis=0)
    normal=np.c_[-g[:,1],g[:,0]]/np.linalg.norm(g,axis=1)[:,None]
    p=(pts[:,None,:]+normal[:,None,:]*np.linspace(-.266,.266,7)[None,:,None]).reshape(-1,2)
    floor=profile(road,p,False)
    hi=np.maximum(profile(trim,p,False),profile(trees,p,False))
    bad=~np.isfinite(floor)|(hi-floor>.008)
    if bad.any():raise ValueError(("Return",int(bad.sum()),p[bad][0]))
    change=abs(np.diff(floor.reshape(-1,7),axis=0)).max()
    if change>.009:raise ValueError(("Step",change))
    return dict(width_m=float(b[0]-a[0]),samples=len(xy),ground_margin_m=float(margin),
                vs_web_m=float(delta),seams=len(joint),joint_m=float(max(joint)),
                approach_m=line.length,swept_samples=len(p),rise_m=float(change))


def check(root,walks):
    scene=json.loads((root/"scene.json").read_text())
    key={p["name"]:p["key"] for p in scene["parts"]}
    colors=[m["name"] for m in scene["materials"]]
    guide=json.loads(walks.read_text())
    with np.load(root/"meshes.npz",allow_pickle=False) as meshes:
        def top(name,*mats):
            k=key[name]
            t=meshes[k+"v"].astype(float)[meshes[k+"f"]]
            if mats:t=t[np.isin(meshes[k+"m"],[colors.index(m) for m in mats])]
            x,y,_=t.transpose(2,0,1)
            t=t[(x.min(1)<-279.)&(x.max(1)>-422.)&(y.min(1)<305.)&(y.max(1)>88.)]
            return t[normal(t)[:,2]>1.e-8]
        earth=top("land_terrain")
        tar=top("westwalk_lane","asphalt")
        verge=top("westwalk_lane","concrete")
        road=np.vstack([top("land_tracks"),top("land_walkways"),verge,tar])
        trim=np.vstack([top("westwalk_rim"),top("land_marks")])
        soil=top("westwalk_lane","turf_straw","turf3","turf2")
        tests={name:covered(guide,name,earth,road,trim,soil) for name in ("BankVerge","BankSlope")}
        return dict(arrays=sha256((root/"meshes.npz").read_bytes()).hexdigest(),
                    route=sha256(walks.read_bytes()).hexdigest(),cuts=edges(top("land_marks","paint"),tar),
                    north=corner(guide,verge,road,trim,soil,earth,scene["metadata"]["banks"]["turn"]),
                    routes=tests,promenade=upper_path(verge,scene["metadata"]["banks"]["promenade"]))


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("model",type=Path)
    cli.add_argument("walks",type=Path)
    cli.add_argument("report",type=Path)
    opt=cli.parse_args()
    record=check(opt.model,opt.walks)
    print(record)
    dump(opt.report,record)
