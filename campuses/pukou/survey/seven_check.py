"""Check the serialized canteen in the building and camera frames.

Do not reuse the wall generator for measurements. In particular an
exchanged pair of extents on the roof must fail the vertex checks.
"""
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
from platform_fit import camera_matrix,project
import seven as b
import seven_west as w
import seven_fit as f
import seven_join as j

KEY="diningOld"


def read(root,scene,key=KEY):
    data={}
    names={k:m["name"] for k,m in enumerate(scene["materials"])}
    with np.load(root/"meshes.npz",allow_pickle=False) as src:
        for p in scene["parts"]:
            if p["group"]!=key:continue
            name=p["name"].removeprefix(key+"_")
            k=p["key"]
            tri=src[k+"v"].astype(float)[src[k+"f"]]
            cross=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
            n=np.linalg.norm(cross,axis=1)
            if n.min()<1.e-9:raise ValueError(("Zero area",name,n.min()))
            if name.endswith("_glazing"):
                glass={names[t] for t in np.unique(src[k+"m"])}
                if glass!={"curtain"}:raise ValueError(("Glazing",name,glass))
            if not p["instances"]:
                data[name]=tri
    return data


def measure(mesh):
    control=b.points(b.MODEL)
    low=mesh["portico"].reshape(-1,3)
    feet=np.unique(low[abs(low[:,2]-b.STEP)<1.e-4],axis=0)
    centers={}
    for k,v in control.items():
        if len(k)!=2 or k[0] not in "cf":continue
        corners=feet[np.linalg.norm(feet-v,axis=1)<.364]
        if len(corners)!=4:raise ValueError(("Support corners",k,len(corners)))
        centres=corners.mean(axis=0)
        centers[k]=centres
    points=np.vstack([q.reshape(-1,3) for q in mesh.values()])
    tree=cKDTree(points)
    gap,idx=tree.query(list(control.values()))
    found=dict(zip(control,points[idx]))
    found.update(centers)
    missing={k:float(np.linalg.norm(v-found[k])) for k,v in control.items()}
    biggest=max(missing.values())
    if biggest>.00008:raise ValueError(("Corners",{k:v for k,v in missing.items() if v>.00008}))
    def residual(data):
        parts=[]
        poses=b.air()
        for i,row in enumerate(data):
            if not row:continue
            cam,face,d=f.rig(b.MODEL,i)
            if i<6:cam=poses[(0,1,2,2,3,3)[i]]
            xy=project(camera_matrix(cam,face,d),[found[k] for k in row])
            parts.append(xy-list(row.values()))
        diff=np.vstack(parts)
        return dict(count=len(diff),rms_px=round(float(np.mean(diff*diff)**.5),5),
                    max_px=round(float(np.linalg.norm(diff,axis=1).max()),4))
    return dict(controls=len(control),max_gap_mm=round(biggest*1000.,5),
                fit=residual(f.DATA),held=residual(f.HELD),
                outside_rms_px=j.rms(j.outside(found)),corrected_rms_px=j.rms(j.outside(found,b.ANCHORS[5:11])))


def roof(mesh):
    lanterns=np.vstack([v for k,v in mesh.items() if k.startswith("lanterns_")])
    if len(lanterns)!=60:raise ValueError(("Lantern faces",len(lanterns)))
    u,v,dx,dy,peak,base=b.GLASS
    points=[b.world(u+dx*i+a,v+dy*j+d) for i in range(3) for j in range(5)
            for a,d in ((-.772,.143),(.513,-.231),(.087,.417),(.122,-.865))]
    xy=np.asarray(points)
    glass=profile(lanterns,xy,False)
    if not np.all(np.isfinite(glass)) or glass.min()<base:raise ValueError("Incomplete glazing")
    others=np.vstack([v for k,v in mesh.items() if not k.startswith("lanterns_")])
    top=profile(others,xy,False)
    if top.max()>10.:raise ValueError(("Obstructed skylight",xy[np.argmax(top)],max(top)))
    posts=np.unique(mesh["open_posts"].reshape(-1,3),axis=0)
    posts=posts[posts[:,2]<12.818]
    deck=profile(mesh["terrace"],posts[:,:2],False)
    if len(posts)<40 or not np.isfinite(deck).all() or np.max(posts[:,2]-deck)>0.:
        raise ValueError(("Open crown support",len(posts),posts[~np.isfinite(deck)]))
    return dict(skylights=15,light_samples=len(xy),min_glass_m=round(float(glass.min()),5),
                max_solid_below_m=round(float(top.max()),5),post_contacts=len(posts),
                min_embedment_m=round(float(np.min(deck-posts[:,2])),6))


def polar(a,r):
    alpha=np.radians(np.asarray(a))
    x=w.X+np.sin(alpha)*r
    y=w.Y-np.cos(alpha)*r
    return np.stack(b.world(x,y),axis=-1)


def fan(mesh):
    # Ignore the facade and ceiling only for measuring the heights of
    # the structural treads. Check soffits, beams and upper window returns separately.
    steps=mesh["fan_stairs"]
    floor=np.vstack([mesh[k] for k in ("fan_stairs","terracotta","grout","fan_floor")])
    radii=np.linspace(w.IN+.317,w.OUT-.317,25)
    raw=[]
    expected=[]
    nosings=[]
    rise=[]
    last=b.STEP
    for i,a,z in w.TRACE:
        end=w.END if i==len(w.TRACE)-1 else w.TRACE[i+1][1]
        span=np.r_[a+.061,a+.116,np.linspace(a+.146,end-.073,max(8,round((end-a)*10.)))]
        t,r=np.meshgrid(span,radii,indexing="ij")
        xy=polar(t,r).reshape(-1,2)
        raw.append(xy)
        expected.extend([z]*len(xy))
        nosings.extend([(*polar(a,rad),z) for rad in (w.IN,w.OUT)])
        rise.append(z-last)
        last=z
    points=np.vstack(raw)
    targets=np.asarray(expected)
    tree=cKDTree(steps.reshape(-1,3))
    gaps,_=tree.query(nosings)
    if gaps.max()>.0001:raise ValueError(("Missing west step edges",gaps.max()))
    panels=profile(steps,points,False)
    dz=profile(floor,points,False)-panels
    if not np.isfinite(panels).all() or np.max(abs(panels-targets))>.00009:
        raise ValueError(("Broken flight",np.max(abs(panels-targets))))
    if dz.min()<-.0001 or dz.max()>.0033:raise ValueError(("Uneven surfacing",dz.min(),dz.max()))
    # At the top turn two canopies are overhead. The west corner of the
    # portico projects over the first flight, while the landing has no roof.
    hood=np.vstack([q for k,q in mesh.items() if k not in ("fan_stairs","grout","terracotta",
                    "fan_floor","sweep","terrace_tile","round_rail","serving_hatch","hatch_trim")])
    clear=profile(hood[hood[:,:,2].min(axis=1)>6.642],points,True)-panels-dz
    if clear.min()<1.98:
        k=clear.argmin()
        raise ValueError(("West stair soffit",k,points[k],clear[k]))
    return dict(risers=len(rise),corners=len(gaps),samples=len(points),
                rise_m=np.round([min(rise),max(rise)],6).tolist(),
                span_m=round(float(radii[-1]-radii[0]),4),max_error_mm=round(float(1000*gaps.max()),6),
                surface_offset_mm=round(float(1000*dz.max()),6),
                min_headroom_m=round(float(clear.min()),6))


def lobby(mesh):
    # Compare the actual convex footprints cut out by a low horizontal
    # band with the glazing, rather than the nominal collision boxes.
    import shapely as sh
    import seven_west_fit as sw
    def union(keys,z):
        tris=np.vstack([mesh[k] for k in keys])
        pts=tris[tris[:,:,2].max(axis=1)<z,:,:2]
        polys=sh.polygons(pts)
        return sh.union_all(polys[sh.area(polys)>1.e-9])
    fixed=union(("portico",),b.STEP+.117)
    screen=union(("front_frames",),b.STEP+.364)
    cabinets=union(("lobby_plant","lobby_grilles"),b.STEP+1.38)
    posters=union(("displays",),b.STEP+1.08)
    def gap(a,d):
        if a.is_empty or d.is_empty:raise ValueError("Missing item in lobby")
        return round(float(a.distance(d)),5)
    clear=dict(plant_to_column=gap(cabinets,fixed),plant_to_glass=gap(cabinets,screen),
               stands_to_plant=gap(posters,cabinets),stands_to_column=gap(posters,fixed),
               stands_to_glass=gap(posters,screen))
    if min(clear.values())<.034:raise ValueError(("Frontage clash",clear))
    vertices=np.unique(mesh["frames"].reshape(-1,3),axis=0)
    uv=np.array([b.uv(*v[:2]) for v in vertices])
    south=vertices[uv[:,1]<-.14]
    u=np.array([b.uv(*v[:2])[0] for v in south])
    west=south[u>5.]
    east=south[(u>1.)&(u<2.)]
    if not len(west) or not len(east):raise ValueError("Missing entrance frames")
    def corner(pts,sign):
        idx=np.argmax(np.array([b.uv(*v[:2])[0]+sign*v[2] for v in pts]))
        return pts[idx]
    last=west[np.argmin([b.uv(*v[:2])[0]+v[2] for v in west])]
    xy=project(sw.CAM[11],[corner(west,1.),last,corner(east,-1.)])
    err=np.linalg.norm(xy-[[377,61],[1035,200],[1540,62]],axis=1)
    if err.max()>7.:raise ValueError(("Billboard projection",xy,err))
    return dict(gaps_m=clear,frame_error_px=err.round(4).tolist())


def interiors(root,scene,mesh):
    """Check serialized instances too. Unit origins are not contact points."""
    import shapely as sh
    result={}
    with np.load(root/"meshes.npz",allow_pickle=False) as src:
        for tag,floor,ceiling in (("lower","ground_floor","first_floor"),
                                  ("upper","first_floor","terrace")):
            seats=[]
            legs=[]
            bulbs=[]
            hatches=0
            for p in scene["parts"]:
                if p["group"]!=KEY or not p["instances"]:continue
                k=p["name"].removeprefix(KEY+"_"+tag+"_")
                if k.endswith("glazing") or not k.startswith(("table","lights","hatch")):continue
                v=src[p["key"]+"v"].astype(float)
                for x,y,z,t,s in p["instances"]:
                    c,r=s*np.cos(t),s*np.sin(t)
                    pts=v@np.array([[c,r,0.],[-r,c,0.],[0.,0.,s]])+[x,y,z]
                    if k.startswith("table"):
                        feet=pts[abs(pts[:,2]-pts[:,2].min())<.00001]
                        legs.extend(feet)
                        seats.append(sh.convex_hull(sh.multipoints(pts[:,:2])))
                    elif k.startswith("hatch"):
                        hatches+=1
                    else:
                        bulbs.extend(pts[abs(pts[:,2]-pts[:,2].max())<.00001])
            def contact(a,part,above):
                q=np.unique(np.array(a),axis=0)
                dz=q[:,2]-profile(mesh[part],q[:,:2],above)
                if not np.isfinite(dz).all() or max(abs(dz))>.00009:
                    raise ValueError(("Furniture support",part,dz.min(),dz.max()))
                return dict(corners=len(q),max_mm=round(float(max(abs(dz))*1000.),6))
            pairs=sh.STRtree(seats).query_nearest(seats,exclusive=True,return_distance=True)
            gap=pairs[1].min()
            # Also catch exact duplicates which 'exclusive' disregards.
            ab=sh.STRtree(seats).query(seats,predicate="intersects")
            if len(ab[0])!=len(seats) or gap<.495:raise ValueError(("Seat overlap",tag,gap))
            result[tag]=dict(tables=len(seats),hatches=hatches,min_separation_m=round(float(gap),4),
                             feet=contact(legs,floor,False),lights=contact(bulbs,ceiling,True))
    return result


def controls(key,q,tri):
    import seven_back_fit as fit
    raw=tri.reshape(-1,3)
    target=b.transform(b.MODEL,fit.points(key,q))
    gap,idx=cKDTree(raw).query(target)
    if gap.max()>.00006:raise ValueError(("Roof corner drift",key,gap.max()))
    xyz=raw[idx]
    xy=b.uv(*xyz[:,:2].T)
    local=np.column_stack((*xy,xyz[:,2]))
    out=dict(fit=fit.stats(key,local),max_gap_mm=round(float(gap.max()*1000.),5))
    if key in fit.REVIEW:out["review"]=fit.stats(key,local,fit.REVIEW)
    return out


def plant(root,scene,mesh):
    """Verify actual seat vertices and the overhang against roof and coping."""
    import seven_back as r
    result={}
    seats=[]
    for key,q in r.BOXES.items():
        result[key]=controls(key,q,mesh["box_"+key])
        seats.append(mesh["battens_"+key])
    seats.extend([mesh["thermal"],mesh["blue_shed_rails"]])
    points=np.unique(np.vstack(seats).reshape(-1,3),axis=0)
    low=points[abs(points[:,2]-12.692)<.002]
    if len(low)!=88:raise ValueError(("Roof support count",len(low)))
    def contact(name,pts,surface,embed=.0):
        dz=pts[:,2]-profile(mesh[surface],pts[:,:2],False)
        if not np.isfinite(dz).all() or max(abs(dz+embed))>.0001:
            raise ValueError(("Roof support",name,pts[np.argmax(abs(dz))],dz.min(),dz.max()))
        return dict(n=len(pts),embed_mm=round(embed*1000.,3),
                    max_error_mm=round(float(max(abs(dz+embed))*1000.),6))
    result["supports"]=contact("supports",low,"terrace")
    with np.load(root/"meshes.npz",allow_pickle=False) as src:
        for name,count in (("stack",31),("rim_units",4)):
            obj=next(p for p in scene["parts"] if p["name"]==KEY+"_"+name)
            if len(obj["instances"])!=count:raise ValueError(("Equipment count",name))
            proto=src[obj["key"]+"v"].astype(float)
            low=proto[abs(proto[:,2]-proto[:,2].min())<.00001]
            seats=[]
            for x,y,z,t,s in obj["instances"]:
                cs,sn=np.cos(t)*s,np.sin(t)*s
                # Flashing and both feet are wide. Test at the centres
                # of the contact strips shared with the coping.
                if name=="stack":
                    test=[[.0,.0,low[:,2].min()]]
                else:
                    test=[[low[low[:,0]*side>0,0].mean(),-.113,low[:,2].min()] for side in (-1,1)]
                seats.extend(np.asarray(test)@[[cs,sn,0.],[-sn,cs,0.],[0.,0.,s]]+[x,y,z])
            result[name]=contact(name,np.asarray(seats),"terrace" if name=="stack" else "edge",
                                 .013 if name=="stack" else 0.)
            result[name]["instances"]=count
    # The eastern stack cluster and both ribs along the projecting box
    # are separate parts in the saved model. Check the box underside.
    u,v,x,y,z=r.BOXES["lean"]
    a=np.linspace(.049,x-.049,17)
    t,d=np.meshgrid(a,[y-.217,y-.304,y-.361])
    cs,sn=np.cos(r.SKEW),np.sin(r.SKEW)
    xy=np.stack(b.world(u+cs*t-sn*d,v+sn*t+cs*d),axis=-1).reshape(-1,2)
    top=profile(mesh["rear_edge"],xy,False)
    bottom=profile(mesh["box_lean"],xy,True)
    if not np.isfinite(top+bottom).all() or min(bottom-top)<.022:
        raise ValueError(("Hood/coping clash",min(bottom-top)))
    result["overhang"]=dict(n=len(xy),min_gap_m=round(float(min(bottom-top)),6))
    return result


def north_return(root,scene):
    """Compare the two roof boundaries, solar supports and planted patches."""
    import seven_back as r
    import seven_yard_fit as study
    mesh=read(root,scene,"diningNorth")
    high=controls("north",r.NORTH,mesh["roof_rim"])
    points=np.array([[*r.xy(*p),r.RIM] for p in r.LOW[1:4]])
    raw=mesh["porch"].reshape(-1,3)
    gaps,idx=cKDTree(raw).query(points)
    d=study.corner_errors(raw[idx])
    rms=float(np.mean(d**2)**.5)
    if max(gaps)>.00006 or rms>3.23:raise ValueError(("Low parapet",max(gaps),rms))
    low=dict(n=len(d),max_gap_mm=round(float(max(gaps))*1000.,5),rms_px=round(rms,5),
             max_px=round(float(np.linalg.norm(d,axis=1).max()),5))
    # At the centre of the low concrete ring the inner disc is just
    # above its face. Recover its centre from actual cylindrical rings.
    x,y,z=r.WELL
    xy=r.xy(x,y)
    top=profile(mesh["vents"],np.asarray([xy]),False)
    radii=np.linalg.norm(raw[:,:2]-xy,axis=1)
    edge=np.unique(raw[(abs(radii-.478)<.0001)&(abs(raw[:,2]-z-.006)<.0001)],axis=0)
    if len(edge)!=19 or abs(top[0]-z-.017)>.0001:raise ValueError("Lost circular rim")
    point=edge.mean(axis=0)
    point[2]-=.006
    cams=study.cameras()
    dz=np.array([project(cams[k],[point])[0]-px for k,px in study.VENT.items()])
    if np.linalg.norm(dz,axis=1).max()>1.:raise ValueError("Opening projection")
    def feet(name,part):
        vertices=np.unique(mesh[name].reshape(-1,3),axis=0)
        q=vertices[vertices[:,2]<vertices[:,2].min()+.00001]
        delta=q[:,2]-profile(mesh[part],q[:,:2],False)
        if not np.isfinite(delta).all() or max(abs(delta))>.0001:
            raise ValueError(("Annex support",name,delta.min(),delta.max()))
        return len(q)
    collector=feet("thermal","slabs")
    pots=feet("pots","low_deck")
    shrubs=np.vstack([p["instances"] for p in scene["parts"]
                      if p["name"].startswith("diningNorth_rosette")])
    bed=profile(np.vstack([mesh["soil"],mesh["pots"]]),shrubs[:,:2],False)
    delta=bed-shrubs[:,2]
    if not np.isfinite(delta).all() or delta.min()<-.00001 or delta.max()>.0041:
        raise ValueError(("Unsupported planting",delta.min(),delta.max()))
    return dict(roof=high,parapet=low,opening_rms_px=round(float(np.mean(dz**2)**.5),6),
                collector_feet=collector,pot_contacts=pots,plants=len(shrubs),
                root_depth_m=np.round([min(delta),max(delta)],6).tolist())


def rear_service(root,scene,mesh):
    """Read the two light openings back from the mesh, including the
    sorter split between panes. Compare curtain corners in both windows.
    """
    import seven_east_fit as ef
    import seven_east as e
    panels=np.vstack([v for k,v in mesh.items()
                      if k.startswith("service_lights_") and k.endswith("_glazing")])
    vertices=np.unique(panels.reshape(-1,3),axis=0)
    t,d=e.local(*b.uv(*vertices[:,:2].T))
    near=t<7.
    order=np.lexsort((t[near],vertices[near,2]))
    glass=vertices[near][order]
    if len(glass)!=8:raise ValueError("Paired rear lights")
    # The glass is offset .0245 inward from each opening edge.
    a,pitch,w,lo,hi=e.PAIR
    model=np.vstack([ef.world(k,z,e.BAY-.11) for z in (lo+.0245,hi-.0245)
                     for j in (a,a+pitch) for k in (j+.0245,j+w-.0245)])
    delta=np.linalg.norm(model-glass,axis=1)
    if delta.max()>.00012:raise ValueError(("Rear glazing",delta.max()))
    offsets=[]
    shift=np.array([.0245,-.0245,.0245,-.0245])
    for i in (45,46):
        p,face,n,x,y,s=ef.CROPS[i]
        cam=camera_matrix(p,face,((n*.5-x)*s,(n*.5-y)*s,n*.5*s))
        for k,row in enumerate([ef.SILL[i],ef.TOP[i]]):
            uv=glass[4*k:4*k+4].copy()
            uv[:,2]+=.0245*(1 if k else -1)
            uv[:,:2]+=np.array([b.world(.0,.0)])-np.stack(b.world(e.C*shift,e.S*shift),axis=1)
            image=project(cam,uv)
            offsets.extend([image[j]-px for j,px in enumerate(row[:4]) if px is not None])
    # Test the complete backs of all nine first-floor counter modules,
    # transformed from their individual meshes, against the nominal plane.
    back={}
    with np.load(root/"meshes.npz",allow_pickle=False) as src:
        for p in scene["parts"]:
            if p["group"]!=KEY or not p["name"].startswith(KEY+"_upper_hatch"):continue
            vertices=src[p["key"]+"v"].astype(float)
            for x,y,z,angle,scale in p["instances"]:
                a=scale*np.cos(angle)
                j=scale*np.sin(angle)
                xy=vertices[:,:2]@[[a,j],[-j,a]]+[x,y]
                _,d=e.local(*b.uv(*xy.T))
                back[x,y]=min(back.get((x,y),np.inf),-float(d.max()))
    depth=list(back.values())
    if len(depth)!=9 or min(depth)<.263:raise ValueError(("Counter clearance",depth))
    return dict(lights=len(glass)//4,projection_m=round(float(np.mean(e.local(
        *b.uv(*glass[:,:2].T))[1])),6),corner_error_mm=round(float(delta.max()*1.e3),5),
        image_points=len(offsets),image_rms_px=round(float(np.mean(np.square(offsets))**.5),5),
        image_peak_px=round(float(np.max(np.linalg.norm(offsets,axis=1))),5),
        hatches=len(depth),inside_wall_plane_m=round(min(depth),6))


def main(root):
    source=root/"scene.json"
    scene=json.loads(source.read_bytes())
    mesh=read(root,scene)
    digest=sha256()
    for k,v in sorted(mesh.items()):
        digest.update(k.encode())
        digest.update(v.astype("<f4").tobytes())
    return dict(scene_sha256=sha256(source.read_bytes()).hexdigest(),
                triangles_sha256=digest.hexdigest(),control=measure(mesh),roof=roof(mesh),fan=fan(mesh),lobby=lobby(mesh),
                interiors=interiors(root,scene,mesh),plant=plant(root,scene,mesh),
                north=north_return(root,scene),east=rear_service(root,scene,mesh))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    report=main(args.root)
    dump(args.out,report)
    print(report)
