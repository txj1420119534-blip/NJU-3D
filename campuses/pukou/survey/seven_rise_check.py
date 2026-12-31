"""Sample the serialized apron, three flights and link without the renderer."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from monument_check import profile
import seven_rise as r

KEY=r.STEP_GROUP+"_"


def read(root,scene):
    store={}
    points={}
    with np.load(root/"meshes.npz",allow_pickle=False) as src:
        for m in scene["parts"]:
            name=m["name"]
            if m["group"] not in (r.STEP_GROUP,"sevenTrees") and name not in (
                "land_terrain","land_walkways","land_tracks","land_marks"):
                continue
            k=m["key"]
            v=src[k+"v"].astype(float)
            if m["instances"]:
                points[name]=np.asarray(m["instances"],dtype=float)
                if name==KEY+"tyre":
                    low=v[:,2].min()
                    points[name][:,2]+=low*points[name][:,4]
                continue
            tri=v[src[k+"f"]]
            lo,hi=tri[:,:,:2].min(axis=1),tri[:,:,:2].max(axis=1)
            active=np.all(lo<(-365.,-104.),axis=1)&np.all(hi>(-485.,-211.),axis=1)
            if np.any(active):store[name]=tri[active]
    return store,points


def sample(t,w):
    a,d=np.meshgrid(t,w,indexing="xy")
    return np.stack(r.point(a,d),axis=-1).reshape(-1,2)


def steps(mesh,meta):
    # Only the structural treads. Surface tiles are checked separately
    # below along with the curbs, lower parking court and hillside.
    stone=mesh[KEY+"steps"]
    w=np.linspace(-1.69,1.69,33)
    floor=np.vstack([tri for k,tri in mesh.items() if k not in (KEY+"rings",KEY+"balusters")])
    n=0
    up=[]
    plan=[]
    expected=[]
    inside=[]
    last=profile(floor,sample([-.047],w),False)
    if np.max(abs(last-meta["origin"]))>.005:
        raise ValueError(("Entry to first riser",last.min(),last.max()))
    for i,t,z in meta["flight"]:
        end=meta["flight"][i+1][1] if i<32 else meta["link"][0]
        # Leave the bevel at the nosing and a few millimetres of seam.
        xy=sample(np.linspace(t+.021,end-.019,max(13,round((end-t)*26.))),w)
        inside.append(xy)
        expected.extend([z]*len(xy))
        up.extend(np.full(len(w),z)-last)
        last=np.full(len(w),z)
        plan.extend([(*r.point(t,d*meta["width"]*.5),z) for d in (-1.,1.)])
        n+=len(xy)
    lookup=cKDTree(stone.reshape(-1,3))
    gap,node=lookup.query(plan)
    if gap.max()>.00009:raise ValueError(("Nose vertices",gap.max()))
    field=np.vstack(inside)
    base=profile(stone,field,False)
    high=profile(floor,field,False)
    error=abs(base-expected)
    overlay=high-base
    if not np.isfinite(base).all() or error.max()>.00008:
        raise ValueError(("Slab",error.max()))
    if overlay.min()<-.00001 or overlay.max()>.0031:
        j=np.argmax(overlay)
        raise ValueError(("Walking strip obstruction",overlay[j],field[j]))
    if min(up)<.122 or max(up)>.166:
        raise ValueError(("Rise",min(up),max(up)))
    entry=np.arange(-3.028,-.01,.043)
    link=np.arange(meta["link"][0]-.058,meta["link"][2]+.032,.043)
    changes=[]
    for trace in (entry,link):
        xy=sample(trace,w)
        lane=profile(floor,xy,False).reshape(len(w),-1)
        dz=abs(np.diff(lane,axis=1))
        if not np.isfinite(lane).all() or dz.max()>.021:
            j,k=np.unravel_index(dz.argmax(),dz.shape)
            raise ValueError(("Plateau",dz.max(),trace[k],w[j]))
        changes.append(dict(samples=len(xy),peak_step_m=round(float(dz.max()),6)))
    return dict(steps=len(plan)//2,samples=n,width_tested_m=float(w[-1]-w[0]),
                max_corner_error_mm=round(1000.*float(gap.max()),5),
                max_level_error_mm=round(1000.*float(error.max()),6),
                highest_joint_m=round(float(overlay.max()),6),
                risers_m=np.round([min(up),max(up)],6).tolist(),
                entry=changes[0],crest=changes[1])


def branch(mesh,points):
    """Walk across the top landing on the two arms of the side path."""
    surface=np.vstack(list(mesh.values()))
    t=np.linspace(r.CROSS_MIN+.129,r.CROSS_MAX-.128,15)
    route=np.arange(-r.SIDE[0]+.032,r.SIDE[1]-.026,.038)
    xy=sample(t,route)
    z=profile(surface,xy,False).reshape(len(route),-1)
    change=abs(np.diff(z,axis=0))
    if not np.isfinite(z).all() or change.max()>.026:
        i,j=np.unravel_index(change.argmax(),change.shape)
        raise ValueError(("Cross path",change[i,j],route[i],t[j],z[i:i+2,j]))
    # Do not use a partial road mesh as proof that the trees clear
    # the street. Test every trunk against three mapped carriageways.
    import shapely as sh
    import verge,laneway
    roads=sh.union_all([verge.axis().buffer(3.069),
                        sh.LineString(verge.OLD_ROAD).buffer(3.034),
                        sh.LineString(r.TAIL).buffer(3.65),
                        laneway.bed(laneway.roadway())])
    cloud=np.vstack([p for name,p in points.items() if name in ("sevenTrees_plane","sevenTrees_laurel")])
    x,y=cloud[:,:2].T
    a,b=r.local(x,y)
    foot=sh.distance(roads,sh.points(x,y))-.243*cloud[:,4]
    if foot.min()<.121:raise ValueError(("Tree in street",foot.min(),cloud[foot.argmin()]))
    if np.any((a>r.CROSS_MIN-.435)&(a<r.CROSS_MAX+.435)&(b>-r.SIDE[0])&(b<r.SIDE[1])):
        raise ValueError("Tree in cross path")
    return dict(samples=len(xy),peak_step_m=round(float(change.max()),6),trees=len(foot),
                min_clearance_to_street_m=round(float(foot.min()),4))


def supports(mesh,points):
    floor=np.vstack([v for k,v in mesh.items() if k in (
        KEY+"court",KEY+"banks",KEY+"outcrop",KEY+"earth",KEY+"link",KEY+"flagstones",
        "land_terrain","land_walkways","land_tracks","land_marks")])
    def difference(name):
        v=points[name][:,:3]
        ground=profile(floor,v[:,:2],False)
        return v[:,2]-ground
    wheel=difference(KEY+"tyre")
    if len(wheel)!=12 or not np.isfinite(wheel).all() or np.max(abs(wheel))>.0012:
        raise ValueError(("Parking",wheel))
    tall=[]
    for name in ("sevenTrees_plane","sevenTrees_laurel",KEY+"fan_lamp"):
        d=difference(name)
        if not np.isfinite(d).all() or d.max()>.031 or d.min()<-1.17:
            raise ValueError(("Base",name,d))
        tall.extend(d)
    brush=difference("sevenTrees_brush")
    if not np.isfinite(brush).all() or brush.max()>.13:
        raise ValueError(("Underplanting",brush))
    return dict(wheels=len(wheel),contact_error_mm=round(float(np.max(abs(wheel)))*1000.,5),
                trees_and_lamps=len(tall),base_offsets_m=np.round([min(tall),max(tall)],4).tolist(),
                shrubs=len(brush),peak_shrub_offset_m=round(float(brush.max()),4))


def check(root):
    source=root/"scene.json"
    scene=json.loads(source.read_bytes())
    mesh,points=read(root,scene)
    h=sha256()
    for key,tri in sorted(mesh.items()):
        h.update(key.encode())
        h.update(tri.astype("<f4").tobytes())
    return dict(scene_sha256=sha256(source.read_bytes()).hexdigest(),
                triangles_sha256=h.hexdigest(),flight=steps(mesh,scene["metadata"]["seven_rise"]),
                supports=supports(mesh,points),cross_path=branch(mesh,points))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    result=check(args.root)
    dump(args.out,result)
    print(result)
