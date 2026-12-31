"""Check P58 in the serialized scene, using fixed external camera stations.

Both versions use actual vertices of the same architectural elements.
The read-back searches for known vertices in a small metric neighbourhood.
It never selects a vertex by proximity to a projected image observation.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from scipy.spatial import ConvexHull

sys.path.insert(0,str(Path(__file__).resolve().parent))
import bamboo_register as b
import court_register as c
import dining as d
import kongzi
import residence as r
from platform_fit import project
from poly_green_check import place


def read_vertex(data,lookup,i,tag,previous):
    wing=r.survey_wing if previous else r.wing
    if i==15:
        label="dining15_"+dict(L="pergola",B="membrane").get(tag[0],"walls")
        marker=b.marker(i,tag)
        # Preserve the original P58 rays and readings. Locate the revised
        # corners in their own physical components when present.
        if "dining15_gallery_header" in lookup:
            if tag in ("BN","BS"):
                import refectory_east as g
                label="dining15_gallery_header"
                marker=g.EAST,(g.SPAN if tag=="BN" else -g.SPAN),g.CROWN
            if tag in ("NE","SE"):label="dining15_east_wings"
        centre=(d.world if previous else d.meal_world)(*marker)
        limit=.05
    elif i>=22:
        label=f"home{i}_pitched_roof"
        centre=d.world(*c.marker(i,tag,wing))
        limit=.0002
    else:
        # The white strip at the top of the long window wall runs all
        # the way to the corner, independent of the stair roof above.
        label=f"home{i}_sleeping_wings"
        x,y,h,_,_,length,w=wing(i)
        centre=d.world(x+length*(tag[1]=="E"),y+w*(.5 if tag[0]=="N" else -.5),h)
        limit=.107
    v=data[lookup[label]+"v"]
    delta=np.linalg.norm(v-np.asarray(centre),axis=1)
    k=np.argmin(delta)
    if not delta[k]<limit:raise ValueError((label,tag,v[k],delta[k]))
    return v[k],delta[k]


def measure(data,lookup,trial,source,previous):
    vertices={}
    px={}
    per_station={}
    for key,i,ref,uv,m,factor,flags in trial.pieces:
        batch=[]
        for j,(n,tag,*_) in enumerate(source.READINGS[key][1]):
            if len(tag)==1:continue  # Only common landmarks in this comparison
            if (n,tag) not in vertices:
                vertices[n,tag]=read_vertex(data,lookup,n,tag,previous)
            batch.append((j,vertices[n,tag][0]))
        indices,pts=zip(*batch)
        sel=list(indices)
        diff=project(m,np.asarray(pts,dtype=float))-uv[sel]
        px[key]=round(float(np.mean(diff**2)**.5),3)
        per_station.setdefault(i,[]).extend(diff*factor[sel])
    meters=np.concatenate(list(per_station.values()))
    return dict(points=len(meters),unique_vertices=len(vertices),
                max_search_m=round(float(max(g for _,g in vertices.values())),6),
                pixel_rms=px,weighted_rms=round(float(np.mean(meters**2)**.5),5),
                stations={b.yun.VIEWS[k][0]:round(float(np.mean(np.square(values))**.5),5)
                          for k,values in per_station.items()})


def hull(v):
    xy=np.ascontiguousarray(v[:,:2],dtype=np.float64)
    return sh.Polygon(xy[ConvexHull(xy).vertices])


def clearance(data,lookup,scene):
    # Include protruding weather strips, windows and outdoor units. Use
    # a convex hull to be conservative at recesses. Compare to the mesh
    # strip of Kongzi Road, which is wider than the nominal lane.
    house=[]
    for p in scene["parts"]:
        if p["group"]!="home16":continue
        v=data[p["key"]+"v"]
        if p["instances"]:house.extend(place(v,*obj) for obj in p["instances"])
        else:house.append(v)
    p=np.concatenate(house)
    building=hull(p)
    lane=next(item for item in scene["lanes"] if item["name"]=="孔子路")
    axis=sh.LineString(lane["points"][:2])
    half=.5*lane["width"]
    key=lookup["land_tracks"]
    verts=data[key+"v"][:,:2]
    faces=data[key+"f"]
    pts=verts[faces]
    # Select the entire physical strip, including the last narrow sliver
    # at each DEM seam. Its centroid can lie outside the nominal lane.
    paving=kongzi.RETURN_WIDTH*.5
    selected=sh.distance(sh.points(verts),axis)[faces].max(1)<paving+.0005
    track=sh.polygons(pts[selected])
    gap=sh.distance(track,building)
    j=int(np.argmin(gap))
    nearest=sh.shortest_line(building,track[j])
    physical=building.distance(axis)-paving
    if gap[j]<=2.7 or abs(gap[j]-physical)>.0005:
        raise ValueError(("Kongzi Road",gap[j],physical,nearest))
    key=lookup["jinling_walk_verges"]
    border=sh.polygons(data[key+"v"][data[key+"f"],:2])
    reach={}
    for i in range(16,25):
        tower=hull(data[lookup[f"home{i}_tower"]+"v"])
        reach[i]=round(float(sh.distance(border,tower).min()),5)
        if reach[i]<.73:raise ValueError(("Lawn at stair tower",i,reach[i]))
    return dict(home16_vertices=len(p),track_triangles=len(track),mesh_gap_m=round(float(gap[j]),5),
                nominal_gap_m=round(building.distance(axis)-half,5),
                closest_points=np.array(nearest.coords).round(5).tolist(),stair_to_verge_m=reach)


def check(model,previous):
    path=model/"scene.json"
    scene=json.loads(path.read_bytes())
    lookup={p["name"]:p["key"] for p in scene["parts"]}
    report=dict(scene_sha256=sha256(path.read_bytes()).hexdigest(),previous=previous)
    with np.load(model/"meshes.npz",allow_pickle=False) as data:
        report["east"]=measure(data,lookup,b.Transfer(),b,previous)
        report["west"]=measure(data,lookup,c.West(),c,previous)
        if not previous:
            if (report["east"]["points"]!=54 or report["west"]["points"]!=32
                or report["east"]["weighted_rms"]>1.2 or report["west"]["weighted_rms"]>.7):
                raise ValueError(report)
            report["clearance"]=clearance(data,lookup,scene)
    return report


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("model",type=Path)
    ap.add_argument("report",type=Path)
    ap.add_argument("--previous",action="store_true")
    args=ap.parse_args()
    result=check(args.model,args.previous)
    with args.report.open("x",encoding="utf-8") as out:
        json.dump(result,out,indent=2,allow_nan=False)
    for name in ("east","west"):
        row=result[name]
        print(name,row["points"],row["unique_vertices"],row["weighted_rms"],row["stations"])
    if "clearance" in result:print(result["clearance"])
