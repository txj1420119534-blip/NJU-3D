"""Measure the exported sloped forecourts, flight geometry and road ties.

The optional extra paths let film/stride.py visit all exterior entrances.
No part of that check certifies a real-world accessible route.
"""
import argparse
from pathlib import Path
from hashlib import sha256
import json
import sys

import numpy as np
from scipy.interpolate import CubicSpline
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from entry_check import flight
from monument_check import profile
from terrace_fit import edges
import gables as g
import student_entries as e
import bays as b


def paths(data,blocks):
    shots=[]
    frames=[]
    for i,entry in blocks.items():
        for j,k,_ in e.ports(i):
            key=f"Porch_{i}_{j+1}_{k+1}"
            way=np.array(entry(j,k))
            def toe(t):return e.height(data,*g.place(i,j,e.MIDS[k],e.FOOT+t))
            if abs(toe(-.0002)-toe(.0002))>=.001:raise ValueError(("Riser snap",key))
            d=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(way,axis=0),axis=1))]
            pts=CubicSpline(d,way,bc_type="natural")(np.linspace(0.,d[-1],int(d[-1]/.035)+2))
            z=[e.height(data,x,y) for x,y in pts]
            if None in z:raise ValueError(("Off pavement",key,pts[z.index(None)]))
            shots.append(dict(key=key,first=len(frames),count=len(pts)))
            frames.extend(np.c_[pts,np.array(z)+1.66].round(7).tolist())
    return dict(shots=shots,frames=frames)


def surface(mesh,shape,earth,known):
    n=np.cross(mesh[:,1]-mesh[:,0],mesh[:,2]-mesh[:,0])
    area=n[:,2].sum()*.5
    if np.any(n[:,2]<1.e-7) or abs(area-shape.area)>.004:
        raise ValueError(("Pavement area",shape.area,area))
    slope=np.linalg.norm(n[:,:2],axis=1)/n[:,2]
    pts=mesh.reshape(-1,3)
    raise_by=pts[:,2]-profile(earth,pts[:,:2],False)
    if slope.max()>.145 or raise_by.min()<.036 or not np.isfinite(raise_by).all():
        raise ValueError(("Pavement grade",slope.max(),raise_by.min(),pts[raise_by.argmin()]))
    if any(t.tobytes() not in known for t in mesh.astype("f4")):raise ValueError("Missing browser faces")
    return dict(triangles=len(mesh),area_m2=float(area),max_slope=float(slope.max()),
                height_m=[float(raise_by.min()),float(raise_by.max())])


def junction(mesh,shape,through,road,delta):
    sides=edges(mesh)[:,:,:2]
    tied=sh.distance(sh.points(sides),road.boundary)<.00006
    tie=sides[tied.all(axis=1)]
    length=np.linalg.norm(tie[:,0]-tie[:,1],axis=1).sum()
    plan=sh.get_coordinates(shape.exterior)
    connect=sh.distance(sh.points(plan),road.boundary)<1.e-7
    span=np.linalg.norm(np.diff(plan,axis=0),axis=1)[connect[:-1]&connect[1:]].sum()
    if span<3. or abs(length-span)>.0004:raise ValueError(("Junction width",length,span))
    xy=np.linspace(tie[:,0],tie[:,1],53)[1:-1].reshape(-1,2)
    diff=profile(mesh,xy-delta,False)-profile(through,xy+delta,False)
    if not np.isfinite(diff).all() or max(abs(diff))>.001:
        raise ValueError(("Junction levels",xy[abs(diff).argmax()],diff.min(),diff.max()))
    return dict(width_m=float(length),n=len(diff),maximum_mm=float(max(abs(diff))*1000.))


def flares(mesh,through,high,strokes,earth,known):
    """Edges must meet the through street or the 10 mm higher western lane."""
    import banks,sentry_site
    outline=b.infill()
    result=surface(mesh,outline,earth,known)
    pairs=edges(mesh)[:,:,:2]
    rays=np.linspace(.037,.963,41)[None,:,None]
    for tag,points,width,lip in [
          ("west",sentry_site.WAY,sentry_site.WIDTH,.010),
          ("main",banks.LINE,banks.WIDTH,0.)]:
        road=sh.LineString(points).buffer(width*.5)
        common=sh.distance(sh.points(pairs),road.boundary)<.00006
        sides=pairs[common.all(axis=1)]
        length=float(np.linalg.norm(sides[:,1]-sides[:,0],axis=1).sum())
        if length<7.:raise ValueError(("Fan connection",tag,length))
        a=sides[:,0,None,:]
        xy=(a+(sides[:,1,None,:]-a)*rays).reshape(-1,2)
        delta=np.array([-.0003,0.]) if tag=="west" else np.array([0.,.0003])
        change=profile(through,xy+delta,False)-profile(mesh,xy-delta,False)
        err=abs(change-lip)
        if not np.isfinite(err).all() or err.max()>.0004:
            raise ValueError(("Fan seam",tag,xy[err.argmax()],err.max()))
        result[tag]=dict(n=len(change),span_m=length,max_lip_mm=float(change.max()*1000.))
    bases=np.concatenate([mesh,through,high])
    pts=strokes.mean(axis=1)
    gap=pts[:,2]-profile(bases,pts[:,:2],False)
    if len(gap)<30 or np.max(np.abs(gap-.0036))>.00018:
        raise ValueError(("Flare markings",gap.min(),gap.max()))
    result["mark"]=dict(triangles=len(gap),min_mm=float(gap.min()*1000.),max_mm=float(gap.max()*1000.))
    return result


def terraces(read,keys,earth,roads,known,walk):
    import eight_lane as a
    from student_paths import KEY
    route=read(b.KEY+"_lane8")
    fill,west,east=a.pavement()
    result=surface(route,fill,earth,known)
    result["west"]=junction(route,fill,roads,west,[-.00027,0.])
    path=read(KEY+"_asphalt") if KEY+"_asphalt" in keys else read(b.KEY+"_east8")
    result["east"]=junction(route,fill,path,east,[.00027,0.])
    result["grass"]=grass_ring(read,earth,known,path)
    beds=[read(b.KEY+"_porch8_"+str(k)) for k in range(4)]
    result["landings"]=[surface(t,q,earth,known) for t,q in zip(beds,a.platforms())]
    result["connection"]=junction(beds[3],a.platforms()[3],route,a.outline(),[0.,.0002])
    run=read(b.KEY+"_flight8")
    normal=np.cross(run[:,1]-run[:,0],run[:,2]-run[:,0])
    upwards=run[normal[:,2]>1.e-7]
    # Exclude the top of the buried concrete beneath each stone tread.
    centres=upwards.mean(axis=1)
    floor=profile(upwards,centres[:,:2],False)
    upwards=upwards[abs(floor-centres[:,2])<.0001]
    if len(upwards)!=2*sum(len(row[-1]) for row in a.stairs()):
        raise ValueError(("Step triangles",len(upwards)))
    if any(q.tobytes() not in known for q in upwards.astype("f4")):
        raise ValueError("No browser geometry for steps")
    nominal=np.concatenate([upwards,*beds])
    result["stairs"]=[]
    for j,(x,y,dx,dy,top,toe,span) in enumerate(a.stairs()):
        points=np.r_[0.,np.cumsum(span)]
        heights=np.linspace(top,toe,len(points)+1)
        edges_=[-.147,*points,points[-1]+.155]
        rise=[]
        for lo,hi,z in zip(edges_,edges_[1:],heights):
            u,v=np.meshgrid(np.linspace(lo+.009,hi-.01,25),np.linspace(-.824,.824,21))
            xy=np.c_[(x+dx*u-dy*v).ravel(),(y+dy*u+dx*v).ravel()]
            h=profile(nominal,xy,False)
            if not np.isfinite(h).all() or np.max(abs(h-z))>.00015:
                raise ValueError(("Tread",j,lo,z,h.min(),h.max()))
            if min(h-profile(earth,xy,False))<.032:
                raise ValueError(("Ground meets stair",j,lo))
            rise.append(h[0])
        gaps=np.abs(np.diff(rise))
        if gaps.min()<.118 or gaps.max()>.184:raise ValueError(("Individual step",j,gaps))
        eyes=np.linspace(-.11,points[-1]+.11,int((points[-1]+.22)*150)+2)
        h=np.array([e.height(walk,x+dx*u,y+dy*u) for u in eyes])
        if np.max(np.diff(h))>.0001 or np.min(np.diff(h))<-.009:
            raise ValueError(("Eye continuity",j))
        result["stairs"].append(dict(count=len(points),min_m=float(gaps.min()),max_m=float(gaps.max()),
                                     horizontal_m=float(points[-1]),samples=len(heights)*525,eyes=len(h)))
    return result


def aperture(read,i):
    """Read the holes in the shell, independently of the repeated glazing."""
    x,y,angle,z=b.ROOMS[i]
    a=np.deg2rad(angle)
    dx=np.array([np.cos(a),np.sin(a),0.])
    dy=np.array([-np.sin(a),np.cos(a),0.])
    mat=np.stack([-dx,[0.,0.,1.],dy]).T
    shell=(read(f"bay{i}_shell")-[x,y,z])@mat
    xs=np.arange(b.NOTCH+.012,b.WIDTH-.006,.038)
    zs=np.arange(.29,b.HEIGHT-.627,.041)
    uv=np.array(np.meshgrid(xs,zs)).reshape(2,-1).T
    expected=np.zeros(len(uv),bool)
    for a in [b.FIRST,b.FIRST+b.PITCH]:
        expected|=(uv[:,0]>a)&(uv[:,0]<a+b.SPAN)
    expected&=(uv[:,1]>b.SILL)&(uv[:,1]<b.LINTEL)
    depth=profile(shell,uv,False)
    if not np.isfinite(depth).all() or not np.array_equal(depth<-.72,expected):
        raise ValueError(("Rear wall or casement blocked",i,uv[(depth<-.72)!=expected][:5]))
    if np.max(np.abs(depth[~expected]))>.0001 or np.min(-depth[expected])<b.DEPTH-.322:
        raise ValueError(("Rear wall location",i,depth.min(),depth.max()))
    coping=read(f"bay{i}_coping")
    heights=profile(coping,np.array([b.world(i,-j,-.084) for j in np.linspace(.3,b.WIDTH-.3,61)]),False)
    if np.max(abs(heights-z-b.HEIGHT))>.0001:
        raise ValueError(("Parapet",i,heights.min(),heights.max()))
    return dict(rays=len(uv),open=int(expected.sum()),depth_m=float(-depth[expected].min()),
                coping_m=float(heights.max()))


def grass_ring(read,earth,known,road):
    import eight_lane as a
    import eight_field as f
    import student_paths as e
    loop=read(b.KEY+"_ring8")
    side=read(b.KEY+"_lane8")
    paths,shape,_=f.plans()
    result=surface(loop,shape,earth,known)
    sides=edges(loop)[:,:,:2]
    for tag,through,adjoining,d in [("north",road,e.patches()[0],.00025),
                                    ("south",side,a.outline(),-.00025)]:
        tie=sh.distance(sh.points(sides),adjoining.boundary)<.00006
        t=sides[tie.all(axis=1)]
        span=np.linalg.norm(t[:,0]-t[:,1],axis=1).sum()
        if span<f.WIDTH-.001 or span>2.11:raise ValueError(("Gravel seam",tag,span))
        xy=np.linspace(t[:,0],t[:,1],97)[1:-1].reshape(-1,2)
        uv=[0.,d]
        delta=profile(loop,xy-uv,False)-profile(through,xy+uv,False)
        if not np.isfinite(delta).all() or max(abs(delta))>.001:
            raise ValueError(("Gravel tie",tag,delta.min(),delta.max(),xy[abs(delta).argmax()]))
        result[tag]=dict(span_m=float(span),n=len(xy),max_mm=float(max(abs(delta))*1000.))
    q=sh.union_all([sh.Polygon(t[:,:2]) for t in loop])
    probes=np.array([f.at(t) for t in np.linspace(0.,360.,1440,endpoint=False)])
    dist=sh.distance(sh.points(probes),q.boundary)
    if not sh.contains_xy(q,*probes.T).all() or dist.min()<.75:
        raise ValueError(("Broken ring",dist.min()))
    result["ring"]=dict(minimum_half_width=float(dist.min()),n=len(probes))
    from eight_fit import FIELD,HEAD
    from bays_fit import M
    from platform_fit import project
    feet=np.c_[f.GREEN,profile(earth,np.asarray(f.GREEN),False)]
    # The feet set the positions. The tops of six upright tubes are
    # a separate height check. They do not include the raked arms.
    vertices=read("bayStops_second").reshape(-1,3)
    for a0 in feet:
        t=vertices[np.linalg.norm(vertices[:,:2]-a0[:2],axis=1)<.046]
        if len(t)<16 or min(abs(t[:,2]-(a0[2]+1.342)))>.0005:
            raise ValueError(("Missing mesh post",a0))
    hits=project(M[8],np.r_[feet,feet+[0.,0.,1.342]])
    err=np.linalg.norm((hits-[451,443])*.86-np.array(FIELD+HEAD),axis=1)
    if max(err)>2.54:raise ValueError(("Mesh post projection",err))
    result["post_px"]=dict(foot_max=float(max(err[:6])),head_max=float(max(err[6:])))
    return result


def hillside(read,scene,earth):
    """Check root stations against the exported soil, not the nominal DEM.
    Test crown vertices against a conservative envelope around each roof.
    """
    rows={p["name"]:p["instances"] for p in scene["parts"] if p["group"]=="eightWood"
          and p["name"] not in {"eightWood_ramp","eightWood_returns","eightWood_earth"}}
    base=np.concatenate([earth,read("eightWood_earth","bay8_bank")])
    if not rows or any(not q for q in rows.values()):raise ValueError("Unplaced grove prototype")
    origins=np.array([t[:3] for instances in rows.values() for t in instances])
    bed=profile(base,origins[:,:2],False)
    root=origins[:,2]-bed
    if not np.isfinite(bed).all() or max(abs(root))>.06:
        raise ValueError(("Soil under grove",origins[np.argmax(abs(root))],max(abs(root))))
    total=0
    for name,places in rows.items():
        v=np.unique(read(name).reshape(-1,3),axis=0)
        for x,y,z,q,f in places:
            c,s=np.cos(q),np.sin(q)
            u=x+f*(c*v[:,0]-s*v[:,1])
            t=y+f*(s*v[:,0]+c*v[:,1])
            h=z+f*v[:,2]
            stop=(u>=-344.578)&(u<=-337.)&(t>=57.285)&(t<=60.762)&(h<4.725)
            aisle=(u>=-373.621)&(u<=-336.72)&(t>=54.764)&(t<=55.793)&(h<7.934)
            for a0,a1,b0,b1,H,L in [(-327.987,-318.238,55.626,59.985,3.304,2.914),
                                    (-337.106,-331.984,57.402,60.510,4.099,3.264)]:
                cap=H+(L-H)*(t-b0)/(b1-b0)
                stop|=(u>=a0)&(u<=a1)&(t>=b0)&(t<=b1)&(abs(h-cap)<.175)
            if (stop|aisle).any():
                raise ValueError(("Crown interference",name,x,y,int(stop.sum()),int(aisle.sum())))
            total+=len(v)
    return dict(roots=len(origins),stations_m=[root.min(),root.max()],
                envelopes=total,prototype_count=len(rows))


def street_detail(read,scene):
    """Check the actual lowest tyre vertices after applying all instances."""
    ids={r["name"]:r["instances"] for r in scene["parts"]}
    road=read(b.KEY+"_lane8")
    contacts=[]
    for i in range(3):
        name="bayStops_cycle"+str(i)
        mesh=np.unique(read(name).reshape(-1,3),axis=0)
        for x,y,z,q,f in ids[name]:
            u,v=np.cos(q),np.sin(q)
            for side in (-1,1):
                # Remove the centre stand and evaluate the tyre ring.
                wheel=mesh[(mesh[:,1]*side>.37)&(mesh[:,2]<.067)]
                pts=wheel@np.array([[u,v,0.],[-v,u,0.],[0.,0.,1.]])*f+[x,y,z]
                h=pts[:,2]-profile(road,pts[:,:2],False)
                if not np.isfinite(h).all() or abs(h.min())>.004:
                    raise ValueError(("Ground contact",name,side,h.min(),pts[h.argmin()]))
                contacts.append(float(h.min()))
    if len(contacts)!=6:raise ValueError("Missing wheel")
    paint=read("bayStops_lines")
    sample=paint.mean(axis=1)
    lift=sample[:,2]-profile(road,sample[:,:2],False)
    if not np.allclose(lift,.0036,rtol=0.,atol=2.e-6):
        raise ValueError(("Floating paint",lift.min(),lift.max()))
    return dict(wheel_m=contacts,paint_triangles=len(lift),paint_lift_m=[lift.min(),lift.max()])


def shed(read,scene):
    """Use the actual lowest roof strut and each descending tread."""
    import eight_lane as a
    sky=read("bay8_covered","bay8_piers","bay8_rails")
    step=read(b.KEY+"_flight8",b.KEY+"_porch8_3")
    x,y=np.meshgrid(a.GATE+np.linspace(-.842,.842,67),np.linspace(57.419,60.498,303))
    query=np.c_[x.ravel(),y.ravel()]
    h=profile(sky,query,True)-profile(step,query,False)
    if not np.isfinite(h).all() or h.min()<2.15:
        raise ValueError(("Eight eaves",h.min(),query[h.argmin()]))
    parts={r["name"]:r["instances"] for r in scene["parts"]}
    hinges=[]
    for tag in ("East","West"):
        rows=parts["bay8_leaf"+tag]
        if len(rows)!=1:raise ValueError(("Gate leaf must have own pivot",tag))
        hinges.append(rows[0][:3])
    if abs(hinges[1][0]-hinges[0][0])<3.4:
        raise ValueError(("Gate throat",hinges))
    return dict(probes=len(h),clear_m=float(h.min()),hinges=hinges)


def clearance(read,high):
    """Clear strip at the gate and beneath both sheet roofs, between posts."""
    tin=read("bay11_roof","bay11_iron")
    result={}
    for name,x0,x1,y0,y1 in [
          ("gate",-459.56,-457.021,116.049,121.413),
          ("east",-459.56,-438.681,116.037,117.227),
          ("west",-471.627,-468.029,117.633,121.262)]:
        grid=np.array(np.meshgrid(np.arange(x0,x1,.044),np.arange(y0,y1,.047))).reshape(2,-1).T
        z=profile(high,grid,False)
        head=profile(tin,grid,True)-z
        if not np.isfinite(head).all() or head.min()<2.15:
            raise ValueError(("Awning",name,head.min(),grid[head.argmin()],sum(~np.isfinite(head))))
        result[name]=dict(probes=len(head),lowest_m=float(head.min()))
    return result


def audit(root,out=None):
    raw=root/"scene.json"
    d=json.loads(raw.read_text())
    data=d["metadata"]["student_walk"]
    known=set(map(bytes,np.concatenate([a[-1] for a in data["aprons"]]).astype("f4")))
    keys={p["name"]:p["key"] for p in d["parts"]}
    import eight_lane as a
    blocks={11:b.enter11,8:a.entrance}
    surfaces={}
    flights=[]
    with np.load(root/"meshes.npz",allow_pickle=False) as z:
        def read(*labels):
            result=[]
            for name in labels:
                k=keys[name]
                v=z[k+"v"].astype(float)[z[k+"f"]]
                if name.startswith("land_"):
                    x,y,_=v.transpose(2,0,1)
                    v=v[(x.min(1)<-240.)&(x.max(1)>-510.)&(y.min(1)<150.)&(y.max(1)>27.)]
                result.append(v)
            return np.concatenate(result)
        earth=read("land_terrain")
        roads=read("land_tracks","land_walkways")
        shape,street=b.landing()
        high=read(b.KEY+"_apron11")
        surfaces["11"]=surface(high,shape,earth,known)
        surfaces["11"]["turn"]=flares(read(b.KEY+"_turn11"),roads,high,read(b.KEY+"_mark11"),earth,known)
        surfaces["11"]["hut"]=aperture(read,11)
        surfaces["11"]["cover"]=clearance(read,high)
        surfaces["11"]["junction"]=junction(high,shape,roads,street,[0.,.0002])
        surfaces["8"]=terraces(read,keys,earth,roads,known,data)
        surfaces["8"]["hut"]=aperture(read,8)
        surfaces["8"]["cover"]=shed(read,d)
        surfaces["8"]["parking"]=street_detail(read,d)
        surfaces["8"]["grove"]=hillside(read,d,earth)
        low=read(*[b.KEY+"_porch8_"+str(k) for k in range(4)])
        for i in blocks:
            apron=high if i==11 else low
            units=read(*[f"home{i:02}_"+k for k in ("stoops","north_core","thresholds")])
            rows=[q for q in data["ports"] if q[0]==i]
            if [(t[1],t[2]) for t in rows]!=[(j,k) for j,k,_ in e.ports(i)]:
                raise ValueError(("Missing entry",i))
            for row in rows:flights.append(flight(units,apron,row))
    extra=paths(data,blocks)
    if out is not None:dump(out,extra)
    report=dict(doors=len(flights),risers=sum(f["count"] for f in flights),
                samples=sum(f["foot"] for f in flights),
                min_m=min(f["clearance_m"] for f in flights),
                rise_m=[min(f["min_rise_m"] for f in flights),max(f["max_rise_m"] for f in flights)])
    print("Approaches",report)
    return dict(scene=sha256(raw.read_bytes()).hexdigest(),flights=flights,pavements=surfaces,summary=report)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("source",type=Path)
    parser.add_argument("record",type=Path)
    parser.add_argument("--paths",type=Path)
    a=parser.parse_args()
    dump(a.record,audit(a.source,a.paths))
