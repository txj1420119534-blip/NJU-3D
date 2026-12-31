"""Mesh checks for the approach south of the gate. See notes/frontage.md."""
import argparse
from hashlib import sha256
import json
from math import cos,sin
from pathlib import Path
import sys

import numpy as np
from shapely import LineString,box,polygons,union_all
from shapely.affinity import rotate

here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent/"models")]
from dining_check import grid
from monument_check import profile
from materials import MAT
from stations import ENTRY
import xuefu as x


def read(scene,src):
    parts={}
    for item in scene["parts"]:
        name=item["name"]
        if name not in ("land_tracks","land_walkways","land_marks","land_terrain",
                        "city_channels","city_streets","city_roadside"):continue
        k=item["key"]
        t=src[k+"v"].astype(float)[src[k+"f"]]
        keep=(t[:,:,0].min(1)<211)&(t[:,:,0].max(1)>-211)
        keep&=(t[:,:,1].min(1)<-430)&(t[:,:,1].max(1)>-481)
        parts[name]=(t[keep],src[k+"m"][keep])
    return parts


def section(scene,parts):
    streets=[l for l in scene["lanes"] if l["name"]=="学府路" and l.get("way") is None]
    if len(streets)!=1:raise ValueError("Missing gate frontage")
    street,=streets
    line=LineString(street["points"])
    # Compare the independent terrain and road meshes. All samples stay
    # inside the new offset including where it returns to the OSM geometry.
    stations=np.linspace(-196.,196.,1121)
    a,b=np.asarray(line.coords).T
    xy=grid(stations,np.linspace(-10.61,10.61,33))
    xy[:,1]+=np.interp(xy[:,0],a,b)
    tracks,col=parts["land_tracks"]
    asphalt=tracks[col==MAT["asphalt"]]
    h=profile(asphalt,xy,False)
    gap=h-profile(parts["land_terrain"][0],xy,False)
    if not np.isfinite(gap).all() or np.max(abs(gap-x.OFFSET))>.0001:
        bad=np.argmax(abs(gap-x.OFFSET))
        raise ValueError(("Road to soil",xy[bad],gap[bad]))
    # The tiled approach and asphalt must meet beneath the stripe.
    road=np.vstack((asphalt,parts["land_walkways"][0]))
    xy2=grid(np.linspace(-44.9,44.9,181),x.NORTH+np.linspace(-.3,.79,41))
    heights=profile(road,xy2,False)
    if not np.isfinite(heights).all() or np.max(abs(heights-ENTRY-.08))>.014:
        raise ValueError("Bare ground beneath the square")
    side=grid(np.arange(-79,80,4),[x.SOUTH+.05,x.NORTH-.05])
    slope=np.ptp(profile(asphalt,side,False).reshape(2,-1),axis=0)
    if not np.isfinite(slope).all() or np.max(abs(slope-x.RISE))>.004:
        raise ValueError(("Crossfall",slope))
    return dict(soil_samples=len(xy),clearance_min_m=round(float(gap.min()),6),
                apron_samples=len(xy2),height_range_m=np.round([heights.min(),heights.max()],5).tolist(),
                centreline_y=round(float(np.interp(0.,a,b)),4),
                rise_m=round(float(np.median(slope)),5)),asphalt,line


def roadpaint(parts,asphalt):
    tri,c=parts["land_marks"]
    t=tri[c==MAT["paint"]]
    count=0
    gaps=[]
    for centre in x.CROSSINGS:
        for i in range(18):
            y=x.SOUTH+1.14+1.152*i
            band=t[(abs(t[:,:,0].mean(1)-centre)<1.78)&(abs(t[:,:,1].mean(1)-y)<.26)]
            xy=grid(np.linspace(centre-1.728,centre+1.728,21),y+np.linspace(-.226,.226,4))
            if len(band)==0:raise ValueError(("Missing stripe",centre,i))
            delta=profile(band,xy,False)-profile(asphalt,xy,False)
            if not np.isfinite(delta).all() or np.max(abs(delta-.0036))>.00003:
                raise ValueError(("Unsupported paint",centre,i,delta.min(),delta.max()))
            count+=len(delta)
            gaps.extend(delta.tolist())
    return dict(bands=36,samples=count,clearance_m=np.round([min(gaps),max(gaps)],6).tolist())


def wheels(scene,src,road):
    item,=[p for p in scene["parts"] if p["name"]=="crossing_tyre"]
    # Axle-centre abscissa at the bottom of the tyre. Sample the actual
    # lower ring as well, to catch overhang on the higher side.
    v=src[item["key"]+"v"].astype(float)
    ring=v[v[:,2]<v[:,2].min()+.00005]
    residuals=[]
    tyre_edges=[]
    for u,y,z,a,k in item["instances"]:
        ca,sa=cos(a),sin(a)
        p=k*ring@np.array([[ca,sa,0.],[-sa,ca,0.],[0.,0.,1.]])+[u,y,z]
        residuals.append(z+k*v[:,2].min()-profile(road,np.array([[u,y]]),False)[0])
        tyre_edges.extend(p[:,2]-profile(road,p[:,:2],False))
    actual=max(abs(np.array(residuals)))
    maximum=max(abs(np.array(tyre_edges)))
    if len(residuals)!=12 or not (actual<.0001 and maximum<.004):
        raise ValueError(("Tyre stance",len(residuals),actual,maximum))
    return dict(tyres=len(residuals),centre_error_mm=round(float(actual)*1000,4),
                edge_error_mm=round(float(maximum)*1000,3))


def obstructions(scene,parts,line):
    # Driveable strip between the tree islands and far kerb. Cover the
    # full mouth of the plaza, where the previous lamp was inside it.
    zone=box(-84.,x.SOUTH+.26,84.,-443.41).union(box(-45.61,-443.7,45.71,x.NORTH+.57))
    hits=[]
    for group,u,v,w,d,z,h,a in scene["barriers"]:
        if group=="crossing" or not (-475.<v<-434. and abs(u)<113.):continue
        body=rotate(box(u-w*.5,v-d*.5,u+w*.5,v+d*.5),a,use_radians=True)
        if body.intersects(zone):hits.append([group,u,v])
    for p in scene["parts"]:
        if p["group"]!="lighting":continue
        for u,v,*_ in p["instances"]:
            if zone.intersects(box(u-.159,v-.159,u+.159,v+.159)):hits.append([p["name"],u,v])
    if hits:raise ValueError(("Traffic obstruction",hits[:8]))
    result=dict(blockers=len(hits))
    if "city_channels" in parts:
        ch=parts["city_channels"][0]
        outline=union_all(polygons(ch[:,:,:2]))
        gap=outline.distance(line.buffer(11.))
        edge=outline.distance(box(-45.76,x.NORTH-.14,45.81,-432.685))
        if not (gap>.19 and edge>.045):raise ValueError(("Canal overlap",gap,edge))
        result.update(water_to_lane_m=round(gap,4),water_to_apron_m=round(edge,4))
    elif scene["metadata"]["variant"]=="campus":raise ValueError("Missing regional water")
    return result


def signals(scene,src):
    # These boxes are in the three different boom frames. Distinguish
    # the lower head from the upper cantilever on the gate-facing pole.
    from apron_check import hits
    from traffic_signal import HEADS
    parts=scene["parts"]
    found={p["name"] for p in parts}
    tests=0
    stems=0
    for p in parts:
        if not p["name"].startswith("xuefuShade_plane"):continue
        k=p["key"]
        local=src[k+"v"].astype(float)
        faces=src[k+"f"]
        stems+=len(p["instances"])
        for u,v,z,w,scale in p["instances"]:
            for name,x0,y0,angle,optic,length,digits in HEADS:
                if "xuefuSignals_"+name not in found:raise ValueError("Missing "+name)
                if abs(u-x0)>length+7. or abs(v-y0)>length+7.:continue
                ca,sa=cos(angle),sin(angle)
                origin=[(u-x0)*ca+(v-y0)*sa,(v-y0)*ca-(u-x0)*sa,z-ENTRY]
                a,b=cos(w-angle),sin(w-angle)
                rotation=np.array([[a,b,0.],[-b,a,0.],[0.,0.,1.]])
                h=optic+(0. if digits else .991)
                tx=length*.529
                lx=length if digits else .005
                boxes=(("boom",(-.235,-.331,h-.257),(length+.307,.263,h+.243)),
                       ("box",(tx-.687,-.131,h-.569),(tx+.687,.684,h+.585)),
                       ("head",(lx-.409,-.033,optic-.845),(lx+.409,.745,optic+.839)),
                       ("gusset",(-.193,-.24,h-.713),(1.448,.247,h+.281)),
                       ("mast",(-.172,-.172,.231),(.172,.172,h+.654)))
                tri=(local@rotation*scale+origin)[faces]
                for part,low,high in boxes:
                    tests+=1
                    count=hits(tri,low,high)
                    if count:raise ValueError(("Branches in signal",name,part,u,v,count))
    if stems!=33 or tests<15:raise ValueError("Incomplete crown check")
    return dict(stems=stems,box_tests=tests,intersections=0)


def screen(scene,src,parts):
    from crosswalk import WALK_Y
    from frontscreen import KEY,MAPPED,replace
    from district import context
    from screen_fit import fit
    shape=next(g for w,_,g in context() if w==MAPPED)
    ring=np.asarray(shape.exterior.coords[:-1])
    east=fit()["eave"]["xyz_m"]
    space=[]
    roots=[]
    result={}
    items={p["name"]:p for p in scene["parts"]}
    for item in items.values():
        name=item["name"]
        if item["group"] in ("copse","garden","grove"):
            for x0,y0,*_ in item["instances"]:
                if replace(x0,y0):raise ValueError(("Old planting on street",name,x0,y0))
        if item["group"]!=KEY and name!="city_mapped":continue
        v=src[item["key"]+"v"].astype(float)
        if name=="city_mapped":
            # Surveyed corner of the footprint cannot be part of a second
            # mass in the regional layer.
            if np.min(np.linalg.norm(v[:,:2]-ring[6],axis=1))<.003:
                raise ValueError("Repeated background mass")
            continue
        for u,y,z,w,k in item["instances"] or [(0.,0.,0.,0.,1.)]:
            edge=y+k*np.max(sin(w)*v[:,0]+cos(w)*v[:,1])
            space.append(WALK_Y-2.148-edge)
            if item["instances"]:roots.append((u,y,z))
        if name==KEY+"_east":
            result["eave_delta_m"]=round(float(np.linalg.norm(v-east,axis=1).min()),4)
        if name==KEY+"_mapped":
            error=np.linalg.norm(v[:,None,:2]-ring[None,:,:],axis=2)
            result["outline_mm"]=round(float(error.min(0).max())*1000.,5)
    roots=np.array(roots)
    h=profile(parts["land_terrain"][0],roots[:,:2],False)
    result.update(instances=len(roots),footway_clearance_m=round(float(min(space)),4),
                  grade_error_mm=round(float(abs(roots[:,2]-h).max())*1000.,5))
    if not (len(roots)==168 and min(space)>1.12 and result["outline_mm"]<.07 and
            result["eave_delta_m"]<.25 and result["grade_error_mm"]<.13):
        raise ValueError(("South background",result))
    return result


def check(folder):
    scene=json.loads((folder/"scene.json").read_text())
    path=folder/"meshes.npz"
    with np.load(path,allow_pickle=False) as src:
        parts=read(scene,src)
        report,road,line=section(scene,parts)
        report.update(paint=roadpaint(parts,road),cars=wheels(scene,src,road),
                      signals=signals(scene,src),screen=screen(scene,src,parts),
                      clearances=obstructions(scene,parts,line),sha256=sha256(path.read_bytes()).hexdigest())
        return report


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("model",type=Path)
    print(json.dumps(check(cli.parse_args().model),indent=2))
