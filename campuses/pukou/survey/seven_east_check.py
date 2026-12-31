"""The hidden rise behind #7. Check the actual yard, kitchen and bend meshes.

Reproject the visible paving joints, evaluate the full underside of both
floor plates against terrain and measure two wide strips over the joins.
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
from platform_fit import backproject
from seven_yard_fit import CROPS
import seven as b
import seven_east as e
import seven_yard as y
import verge
import bath

PLATES=("diningOld_ground_floor","diningOld_service_floor")
DECK=y.KEY+"_rear_apron"
PAVING=(DECK,y.KEY+"_upper_slab","land_tracks")
FINISH=(y.KEY+"_rear_joints",y.KEY+"_rear_stones")
FLOOR=(*PAVING,"land_marks",y.KEY+"_staff_step","diningOld_staff_entry")


def read(root,scene):
    mesh={}
    with np.load(root/"meshes.npz",allow_pickle=False) as src:
        for m in scene["parts"]:
            name=m["name"]
            if name not in (*FLOOR,*FINISH,*PLATES,"land_terrain"):continue
            k=m["key"]
            if m["instances"]:raise ValueError(("Not in world coordinates",name))
            tri=src[k+"v"].astype(float)[src[k+"f"]]
            lo,hi=tri[:,:,:2].min(axis=1),tri[:,:,:2].max(axis=1)
            mask=np.all(lo<(-394.,-61.),axis=1)&np.all(hi>(-484.,-201.),axis=1)
            mesh[name]=tri[mask]
    return mesh


def plane(mesh):
    # Each triangle and each level floor are affine. All extrema of
    # their separation occur at vertices of the clipped polygons.
    terrain=mesh["land_terrain"]
    a,t,u=terrain.transpose(1,0,2)
    n=np.cross(t-a,u-a)
    parts=sh.polygons(terrain[:,:,:2])
    def floor(plate,minus=None):
        m=mesh[plate]
        level=m[:,:,2].max()
        top=m[(m[:,:,2]>level-.0001).all(axis=1)]
        shape=sh.union_all(sh.polygons(top[:,:,:2]))
        if minus is not None:shape=shape.difference(minus)
        cells=sh.intersects(parts,shape)&(n[:,2]>1.e-8)
        indices=np.flatnonzero(cells)
        xy,j=sh.get_coordinates(sh.intersection(parts[cells],shape),return_index=True)
        i=indices[j]
        z=a[i,2]-np.sum((xy-a[i,:2])*n[i,:2],axis=1)/n[i,2]
        gap=level-z
        if len(z)<8 or np.min(gap)<.018:
            raise ValueError(("Terrain in hall",plate,gap.min(),xy[gap.argmin()]))
        return shape,dict(vertices=len(z),area_m2=round(float(shape.area),3),
                          clearance_m=round(float(gap.min()),6))
    rear,service=floor(PLATES[1])
    front,room=floor(PLATES[0],rear)
    return dict(room=room,service=service)


def yard(mesh,scene,nav):
    tri=mesh[DECK]
    xy=tri.reshape(-1,3)
    margin=xy[:,2]-profile(mesh["land_terrain"],xy[:,:2],False)
    area=sh.area(sh.polygons(tri[:,:,:2])).sum()
    n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    if not (n[:,2]>1.e-8).all():raise ValueError("Inverted triangle")
    grade=np.linalg.norm(n[:,:2],axis=1)/n[:,2]
    if not np.isfinite(margin).all() or margin.min()<.019 or abs(area-e.edge().area)>.004:
        raise ValueError(("Apron support",area,e.edge().area,margin.min()))
    web={}
    if nav:
        report=json.loads(nav.read_bytes())
        data=np.array(report["sevenTerrace"])
        dz=data[:,2]-profile(tri,data[:,:2],False)
        if len(dz)!=len(tri) or not np.isfinite(dz).all() or abs(dz).max()>.0005:
            raise ValueError(("Web apron",len(dz),len(tri),abs(dz).max()))
        web=dict(probes=len(dz),max_mm=round(float(abs(dz).max()*1000.),6),
                 html_sha256=report["sha256"])
    cams={}
    for name in ("BackDoor","BackLight","BackSide","NEnd","Rail","Bend",
                 "Pavers","Doorstep","NJoin","TPlane"):
        x,v,z=scene["cameras"]["D7"+name]["eye"]
        h=profile(tri,np.array([[x,v]]),False)[0]
        if not np.isfinite(h) or abs(h+1.66-z)>.008:
            raise ValueError(("Not at walking height",name,z,h))
        cams[name]=round(float(h+1.66-z),6)
    return dict(area_m2=round(float(area),3),triangles=len(tri),
                clearance_m=round(float(margin.min()),6),
                grade95=round(float(np.quantile(grade,.95)),5),
                peak_grade=round(float(grade.max()),5),eyes_m=cams,web=web)


def approach(mesh,scene):
    paved=np.vstack([mesh[k] for k in PAVING])
    def strip(centre,across,width):
        t=np.linspace(-width*.5,width*.5,29)
        xy=(centre[None,:,:]+t[:,None,None]*across).reshape(-1,2)
        support=profile(paved,xy,False)
        if not np.isfinite(support).all():
            raise ValueError(("Unpaved area",np.count_nonzero(~np.isfinite(support)),xy[support.argmin()]))
        z=np.maximum(support,profile(mesh["land_marks"],xy,False))
        delta=abs(np.diff(z.reshape(len(t),-1),axis=1))
        if delta.max()>.012 or (z-support).max()>.004:
            raise ValueError(("Surface break",delta.max(),(z-support).max()))
        return dict(width_m=width,samples=len(xy),rise_m=round(float(delta.max()),6))
    d=np.arange(9.91,24.182,.026)
    t=np.interp(d,[9.,13.716,15.96,18.353,20.617,22.5,24.5],
                 [.675,.574,.694,1.69,3.321,4.692,6.415])
    bend=strip(np.stack(e.world(t,d),axis=1),np.subtract(e.world(1.),e.world(0.)),2.972)
    u=np.arange(24.892,28.1,.021)
    lane=strip(np.stack(b.world(u,87.513+(u-26.6)*.517),axis=1),
               np.subtract(b.world(0.,1.),b.world(0.,0.)),2.948)
    # Two levels at the door. The flight is for service, not part of
    # the pedestrian graph through the dining rooms.
    x,d=np.meshgrid(np.linspace(9.601,11.249,69),[.971,.604,.286])
    # Measure the treads under an open leaf. A vertical ray from the
    # sky here would hit the top rail 2.54 m above the threshold.
    layers=np.vstack([mesh[k] for k in FLOOR])
    door=profile(layers[layers[:,:,2].max(axis=1)<8.1],
                 np.stack(e.world(x,d),axis=-1).reshape(-1,2),False).reshape(3,-1)
    rise=np.diff(door,axis=0)
    if not np.isfinite(rise).all() or rise.min()<.088 or rise.max()>.114:
        raise ValueError(("Staff steps",np.round(door[:,0],4),rise.min(),rise.max()))
    # The north edge has a sparse 23 m segment opposite a tessellated
    # surface. Test the entire cut, including between route samples.
    def surface(name):
        f=mesh[name]
        return sh.union_all(sh.polygons(f[f[:,:,2].min(axis=1)>6.][:,:,:2]))
    join=surface(DECK).union(surface(y.KEY+"_upper_slab"))
    test=y.shape([(u,v) for u,v in ((26.594,69.11),(26.65,69.11),(26.65,91.93),(26.594,91.93))])
    if not join.covers(test):raise ValueError(("Slit at north slab",test.difference(join).area))
    lane["seam_m"]=22.82
    road=next(item for item in scene["lanes"] if item["name"]=="百年亭西弯道")
    axis=sh.LineString(road["points"])
    delta=axis.distance(sh.Point(bath.BACK,bath.S+.216))-road["width"]*.5
    if delta<.835:raise ValueError(("Bath corner clearance",delta))
    return dict(bend=bend,lane=lane,staff=dict(probes=door.size,
                risers_m=rise.mean(axis=1).round(6).tolist()),bath_m=round(float(delta),5))


def joints(mesh):
    # Direct intersections with triangles. An iterative projection
    # starting at a single height can miss the outside edge on a slope.
    pts=np.asarray(e.JOINTS)
    p,f,n,x,v,k=CROPS[30]
    def plane(z):
        return backproject(p,f,((n*.5-x)*k,(n*.5-v)*k,n*.5*k),pts,2,z)
    high=plane(8.5)
    low=plane(6.)
    a,b0,b1=mesh[DECK].transpose(1,0,2)
    e1=b0-a
    e2=b1-a
    out=[]
    for i,(start,ray) in enumerate(zip(high,low-high)):
        h=np.cross(ray,e2)
        det=(h*e1).sum(axis=1)
        offset=start-a
        q=np.cross(offset,e1)
        with np.errstate(divide="ignore",invalid="ignore"):
            s=(h*offset).sum(axis=1)/det
            u=(q@ray)/det
            t=(q*e2).sum(axis=1)/det
        hits=t[(det>1.e-9)&(s>=-.000001)&(u>=-.000001)&(s+u<1.000001)&(t>=0.)&(t<=1.)]
        if not len(hits):raise ValueError(("Missed a joint",i,pts[i]))
        out.append(start+ray*hits.min())
    xyz=np.array(out)
    z=xyz[:,2]
    t,d=e.local(*b.uv(*xyz[:,:2].T))
    a=sh.points(xyz[:,:2])
    old=sh.distance(verge.axis(court=False),a)
    now=sh.distance(verge.axis(),a)
    if now.min()<e.CUT-.01:
        raise ValueError(("Paving beyond edge",now.min(),xyz[now.argmin()]))
    return dict(pixel_count=len(z),depth_td_z=np.stack([t,d,z],axis=1).round(4).tolist(),
                old_axis_min_m=round(float(old.min()),4),current_axis_min_m=round(float(now.min()),4))


def tiles(mesh):
    # Test all top-face centroids against the sloping base. A tile
    # draped on the terrain instead of the TIN here would be buried.
    layers=[]
    for k,relief in zip(FINISH,(.0023,.0071)):
        m=mesh[k]
        n=np.cross(m[:,1]-m[:,0],m[:,2]-m[:,0])
        if np.min(np.linalg.norm(n,axis=1))<1.e-9:raise ValueError(("Thin face",k))
        top=m[n[:,2]>1.e-8]
        mids=top.mean(axis=1)
        dz=mids[:,2]-profile(mesh[DECK],mids[:,:2],False)
        error=np.abs(dz-relief)
        if not np.isfinite(error).all() or error.max()>.00012:
            raise ValueError(("Relief",k,error.max(),mids[error.argmax()]))
        layers.append(dict(triangles=len(top),relief_m=relief,
                           error_mm=round(float(error.max()*1000.),6)))
    # Some of the last few boards disappear at the road edge.
    counts=[]
    for group in e.TILES:
        cells=[q.intersection(e.edge()) for q in e.courses(group)]
        xy=np.array([q.representative_point().coords[0] for q in cells if q.area>.063])
        v=profile(mesh[FINISH[1]],xy,False)
        if not np.isfinite(v).all():raise ValueError(("Missing stone",xy[v.argmin()]))
        counts.append(len(xy))
    return dict(bands=counts,planes=layers)


def grove(mesh,scene):
    from scipy.spatial.distance import cdist
    matrices=[]
    for m in scene["parts"]:
        if m["name"] in (y.KEY+"_rear_evergreen",y.KEY+"_street_tree",y.KEY+"_laurel"):
            matrices.extend(m["instances"])
    data=np.asarray(matrices)
    xy=np.array([e.world(a,d) for a,d,_ in e.SHADE])
    hit=cdist(xy,data[:,:2])
    if hit.min(axis=1).max()>.001:raise ValueError("Tree positions")
    x,n,z,angle,scale=data[hit.argmin(axis=1)].T
    floor=profile(mesh["land_terrain"],np.c_[x,n],False)
    cover=floor-z
    if not np.isfinite(cover).all() or np.max(abs(cover-.081))>.001:raise ValueError(("Root",cover))
    p=sh.points(x,n)
    road=sh.distance(p,verge.axis())-3.069-.236*scale
    edge=sh.distance(p,e.edge())-.236*scale
    distance=cdist(xy,xy)
    np.fill_diagonal(distance,np.inf)
    if min(road.min(),edge.min())<.67 or distance.min()<2.73:
        raise ValueError(("Trees",road.min(),edge.min(),distance.min()))
    return dict(trees=len(xy),road_m=round(float(road.min()),4),
                apron_m=round(float(edge.min()),4),centres_m=round(float(distance.min()),4),
                planting_m=np.round([cover.min(),cover.max()],5).tolist())


def check(root,nav):
    source=root/"scene.json"
    scene=json.loads(source.read_bytes())
    mesh=read(root,scene)
    return dict(source_sha256=sha256(source.read_bytes()).hexdigest(),
                plates=plane(mesh),yard=yard(mesh,scene,nav),approach=approach(mesh,scene),
                joints=joints(mesh),tiles=tiles(mesh),trees=grove(mesh,scene))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    ap.add_argument("out",type=Path)
    ap.add_argument("--nav",type=Path)
    args=ap.parse_args()
    result=check(args.root,args.nav)
    dump(args.out,result)
    print(result)
