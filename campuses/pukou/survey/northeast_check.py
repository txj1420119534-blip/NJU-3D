"""Check physical surfaces, context joins and lower foliage around the hall.

Unlike walks.py these probes are cross sections of triangle strips. The
script uses the final, instanced geometry, including the sloping grass.
"""
import argparse
from pathlib import Path
import json
import sys

import numpy as np
import shapely as sh

root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/"survey"),str(root/"models")]
from ground import Site
from hillside import ground_grid
from monument_check import profile,solid
import northeast as a
import crown


def drape(s,xy):
    return ground_grid(s,xy[:,0],xy[:,1])


def panel_check(s,tri,label,axis,width,offset):
    grid=[]
    grade=[]
    distances=[]
    for i,(u,v) in enumerate(zip(axis,axis[1:])):
        d=np.subtract(v,u)
        length=np.linalg.norm(d)
        q=max(5,int(np.ceil(length*10)))
        t=(.5+np.arange(q))/q
        dir_=d/length
        mid=u+d*t[:,None]
        r=np.linspace(-width*.5+.17,width*.5-.17,15)
        xy=mid[:,None,:]+np.outer(r,[-dir_[1],dir_[0]])
        grid.append(xy.reshape(-1,2))
        grade.append(q)
        distances.append(length/q)
    xy=np.concatenate(grid)
    z=profile(tri,xy,False)
    error=abs(z-drape(s,xy)-offset)
    if not np.isfinite(z).all() or error.max()>.002:
        i=np.argmax(np.where(np.isfinite(z),error,np.inf))
        raise ValueError(("Discontinuous paving",label,xy[i],z[i],error[i]))
    sections=z.reshape(-1,15)
    slopes=[]
    cursor=0
    for count,dist in zip(grade,distances):
        slopes.append(np.diff(sections[cursor:cursor+count],axis=0)/dist)
        cursor+=count
    long=np.abs(np.vstack(slopes))
    cross=abs(np.diff(sections,axis=1)*14/(width-.34))
    return dict(probes=len(xy),length_m=round(float(sh.LineString(axis).length),3),
                centre_grade=round(float(long[:,7].max()),6),
                max_grade=round(float(long.max()),6),max_cross=round(float(cross.max()),6),
                error_m=round(float(error.max()),7))


def planted(s,plants):
    lane=sh.LineString(a.BRANCH)
    xy=np.array(a.APICES)[:,:2]
    report=[]
    found=[]
    inside=0
    labels={}
    for name,(vertices,instances) in plants.items():
        closest=1.e6
        for x,y,z,r,k in instances:
            q=vertices*k
            q[:,:2]=q[:,:2]@np.array([[np.cos(r),np.sin(r)],[-np.sin(r),np.cos(r)]])
            q+=[x,y,z]
            if abs(a.grass(s,x,y)-z)>.006:
                raise ValueError("Check tree contact "+name)
            # All vertices at and below the level of the forehead count,
            # including both sides of the blade clusters.
            close=q[(q[:,2]<z+3.456)&(q[:,2]>z-.69)]
            if len(close):
                ht=close[:,2]-drape(s,close[:,:2])-a.ASPHALT
                low=close[(ht>-.34)&(ht<2.136)]
                if len(low):
                    d=sh.distance(sh.points(low[:,:2]),lane)-a.WIDTH/2.
                    inside+=int(np.count_nonzero(d<-.18))
                    closest=min(closest,float(d.min()))
            j=int(np.argmin(np.linalg.norm(xy-[x,y],axis=1)))
            if np.linalg.norm(xy[j]-[x,y])<.004:
                height=q[:,2].max()-z
                if abs(height-a.APICES[j][2])>.005:raise ValueError("Wrong apex")
                found.append(j)
                report.append([j,name,round(float(height),3),
                              round(float(lane.distance(sh.Point(x,y))-a.WIDTH/2),3)])
        labels[name]=[len(instances),round(closest,4)]
    if sorted(found)!=list(range(len(xy))):raise ValueError(found)
    return dict(pairs=sorted(report),trunks_min_edge_m=min(u[-1] for u in report),
                inside_by_18cm=inside,edge_by_family_m=labels)

def banks(s,tri):
    """Cross the full width from the raised path to the terrain seam."""
    result={}
    for side,wall,_ in crown.BAYS:
        key="hall_"+("east" if side==1 else "west")+"_banks"
        xys=[]
        for y in np.linspace(23.79,90.33,270):
            t,_=crown.at(side,y)
            for r in np.linspace(.007,crown.BANK-.007,35):
                xys.append([wall+side*(t+(crown.OUTER-crown.INNER)/2+r),y])
        xy=np.array(xys)
        z=profile(tri[key],xy,False)
        datum=drape(s,xy)
        support=np.array([crown.terrace(*p) for p in xy])
        if not np.isfinite(z).all():raise ValueError("Incomplete verge "+key)
        cut=datum-z
        error=np.maximum(z,datum)-support
        result[key]=dict(probes=len(z),buried_by_25mm=int((cut>.025).sum()),
                         max_cut_m=round(float(cut.max()),6),
                         floor_error_m=round(float(abs(error).max()),6))
    return result


def geometry(model):
    data=json.loads((model/"scene.json").read_text())
    meta=data["metadata"]
    if meta["hall_grove"]!=json.loads(json.dumps(a.metadata())):
        raise ValueError("Older grade definition")
    for name,width,path in a.PROFILES.values():
        lanes=[q for q in data["lanes"] if q["name"]==name]
        if (len(lanes)!=1 or abs(lanes[0]["width"]-width)>.0001
                or not np.allclose(lanes[0]["points"],path,rtol=0,atol=.0001)):
            raise ValueError("Check map line for "+name)
    tri={}
    stats={}
    trees={}
    s=Site.__new__(Site)
    with np.load(model/"meshes.npz",allow_pickle=False) as meshes:
        for row in data["parts"]:
            name,key=row["name"],row["key"]
            if name=="land_terrain":
                s.step=meta["terrain_step"]
                v=meshes[key+"v"][:meta["terrain_nodes"]].reshape(-1,1440//s.step+1,3)
                s.X,s.Y,s.zz=v[0,:,0],v[:,0,1],v[:,:,2].astype(float)
                continue
            if row["group"]==a.TREES:
                trees[name]=(meshes[key+"v"].astype(float),row["instances"])
                continue
            if row["group"]!=a.KEY and name not in ("city_streets","city_east_lines","city_east_rail",
                                                   "hall_east_banks","hall_west_banks"):continue
            part=name.removeprefix(a.KEY+"_")
            v=meshes[key+"v"].astype(float)
            f=meshes[key+"f"]
            tri[part]=v[f]
            if part in ("white_wall","mast","mast_fittings","leaves","threshold","coping"):
                stats[part]=solid(part,v-[*a.POLE[:2],0.],f)
    result=dict(solids=stats,plants=planted(s,trees),banks=banks(s,tri),roads={})
    for part,source,width,z in (("outer_walk",a.BRANCH,a.WIDTH,a.ASPHALT),
                                ("back_path",a.NORTH,a.NORTH_W,a.TRACK),
                                ("cross",a.HALL_BAND,a.REAR_W,a.TRACK)):
        name="back_path" if part=="cross" else part
        result["roads"][part]=panel_check(s,tri[name],part,source,width,z)
    # The former map cut ended inside the south carriageway of Lanshan Rd.
    if "city_streets" in tri:
        additions=[q for q in data["lanes"] if q.get("way")==884840076 and
                   29.<sh.LineString(q["points"]).length<34.]
        if len(additions)!=1:raise ValueError("Missing urban lane")
        lane=additions[0]
        r=panel_check(s,tri["city_streets"],"Lanshan",lane["points"],lane["width"],.116)
        result["roads"]["Lanshan"]=r
        street=sh.union_all([sh.LineString(b["points"]) for b in data["lanes"]
                            if b.get("way")==884840076])
        result["street_clear_m"]=round(float(sh.distance(sh.LineString(a.CUT),street))-.21-.5*lane["width"],4)
        import east_road
        centre=east_road.profile()[2]
        result["roads"]["median"]=panel_check(s,tri["city_streets"],"median",centre.coords,.821,.116)
        marks=tri["city_east_lines"]
        pts=np.vstack((marks.reshape(-1,3),marks.mean(axis=1)))
        delta=pts[:,2]-profile(tri["city_streets"],pts[:,:2],False)
        if not (np.isfinite(delta).all() and delta.min()>.0098 and delta.max()<.0112):
            raise ValueError(("Lanshan paint lacks support",pts[delta.argmax()],delta.min(),delta.max()))
        result["paint"]=dict(samples=len(delta),min_mm=(delta*1000).min().round(3).item(),
                             peak_mm=(delta*1000).max().round(3).item())
        rail=tri["city_east_rail"].reshape(-1,3)
        p=centre.interpolate(centre.project(sh.Point(east_road.CROSS)))
        gap=sh.distance(p,sh.points(rail[:,:2]))
        if gap.min()<3.218:raise ValueError("Closed median")
        result["rail_to_centre_m"]=round(float(gap.min()),4)
    # The covers in the lawn are horizontal on seated concrete collars.
    xy=np.array(a.CIRCLES)
    level=profile(tri["verge_caps"],xy,False)
    gain=level-np.array([a.grass(s,*p) for p in xy])
    result["circles_m"]=gain.round(4).tolist()
    if not np.isfinite(level).all() or not np.all((gain>.02)&(gain<.192)):
        raise ValueError(("Review small covers",gain))
    tip=tri["mast"].reshape(-1,3)
    control=tip[tip[:,2]>a.POLE[2]-.01]
    error=float(np.linalg.norm(control.mean(axis=0)-a.POLE))
    if not len(control) or error>.012:raise ValueError(("Antenna tip",error))
    result["tip_error_m"]=round(error,7)
    slot=sh.LineString(a.DRAIN)
    result["channel_to_wall_m"]=round(float(slot.distance(sh.LineString(a.CUT)))-.31-.207,4)
    result["channel_to_road_m"]=round(float(slot.distance(sh.LineString(a.BRANCH)))-.31-a.WIDTH*.5,4)
    return result


def compare(previous,model):
    """Compare P69 and P70 from the same layout, height grid and seed."""
    from collections import Counter
    def read(root):
        scene=json.loads((root/"scene.json").read_text())
        meta=scene["metadata"]
        count=meta["context"]["exterior_trees"]
        plant_groups=("grove","garden","lighting","copse","bamboo","bikes","cars","walkers")
        plants=Counter((p["name"],*pt[:2],*pt[3:]) for p in scene["parts"]
                       for pt in p["instances"] if p["group"] in plant_groups)
        keys={row["name"]:row["key"] for row in scene["parts"]}
        with np.load(root/"meshes.npz",allow_pickle=False) as src:
            grid=src[keys["land_terrain"]+"v"][:meta["terrain_nodes"]].astype(float)
            trees=keys["city_roadside"]
            return (grid,plants,src[trees+"v"].reshape(count,20,3),
                    src[trees+"m"].reshape(count,32))

    u,old,v,g=read(previous)
    x,now,y,h=read(model)
    if not np.array_equal(u[:,:2],x[:,:2]):raise ValueError("Different DEM layout")
    ids=np.where(u[:,2]!=x[:,2])[0]
    bounds=np.array([x[ids,:2].min(axis=0),x[ids,:2].max(axis=0)])
    if np.any(bounds[0]<[-143,-36]) or np.any(bounds[1]>[157,232]):
        raise ValueError(("Grade changed outside the hall and Lanshan",bounds))
    if now-old or not all(a.renew(p[1],p[2]) for p in old-now):
        raise ValueError("Unexpected changes to campus planting or furniture")
    if len(v)!=len(y)+1:raise ValueError("Unexpected number of roadside trees")
    index=np.argmax(np.any(v[:-1,:,:2]!=y[:,:,:2],axis=(1,2)))
    centre=v[index,:4,:2].mean(axis=0).astype(float)
    if np.linalg.norm(centre-[58.05,105.84])>.1:raise ValueError("Unexpected tree removal")
    v,g=np.delete(v,index,axis=0),np.delete(g,index,axis=0)
    if not np.array_equal(v[:,:,:2],y[:,:,:2]) or not np.array_equal(g,h):
        raise ValueError("Other street tree changes")
    shifted=y[np.any(v[:,:,2]!=y[:,:,2],axis=1),0,:2]
    if len(shifted) and (np.any(shifted<bounds[0]-8.) or np.any(shifted>bounds[1]+8.)):
        raise ValueError("Check roadside grade")
    return dict(nodes=len(x),changed=len(ids),xy=bounds.tolist(),
                delta_m=round(float(abs(x[:,2]-u[:,2]).max()),5),
                retained=now.total(),removed=(old-now).total(),tree_xy=centre.round(4).tolist(),
                roadside_kept=len(y),roadside_footings=len(shifted))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("model",type=Path)
    ap.add_argument("out",type=Path)
    ap.add_argument("--previous",type=Path,help="P69 campus with the same terrain sampling")
    args=ap.parse_args()
    r=geometry(args.model)
    if args.previous:r["comparison"]=compare(args.previous,args.model)
    with args.out.open("x") as target:json.dump(r,target,indent=2)
    print(r["roads"],r["plants"]["inside_by_18cm"])
    for name,v in r["banks"].items():
        if v["buried_by_25mm"] or v["floor_error_m"]>.032:
            raise ValueError(("Review bank",name,v))
    for name,v in r["roads"].items():
        if max(v["max_grade"],v["max_cross"])>.06:
            raise ValueError(("Review road",name,v))
    if (r["plants"]["inside_by_18cm"] or r["channel_to_wall_m"]<.08 or
            r["channel_to_road_m"]<.08 or r.get("street_clear_m",1)<.09):
        raise ValueError("Review local clearances")
