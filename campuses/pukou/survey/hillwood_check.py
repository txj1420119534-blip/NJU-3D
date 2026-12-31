"""Check trunk contact, crown heights and walking space on the Pukou slope."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
import hillwood as a
import ridge_steps as r
from hillwood_fit import camera
from platform_fit import project
from monument_check import profile
from poly_green_check import place
from yun_edge_check import load,up
from wood_stands import specimens


def zones(guide):
    # Continuous paths split at the first and last step. Guard the
    # highest triangle overlapping each one-metre stretch. This counts
    # even a branch whose lowest point is just outside the strip.
    import banks
    path=[(-639.24,136.974),*r.TRAIL,r.start(),*[q[:2] for q in r.flight()],banks.LINE[0]]
    patch=[]
    for line in (sh.LineString(path),sh.LineString([*r.LINK[:-1],(-636.799,113.483)])):
        d=np.linspace(0.,line.length,int(np.ceil(line.length)) + 1)
        xy=sh.get_coordinates(sh.line_interpolate_point(line,d))
        v=sh.linestrings(np.stack([xy[:-1],xy[1:]],axis=1))
        patch.extend(v)
    pt=np.array(patch)
    strip=sh.buffer(pt,.642)
    i,j=sh.STRtree(sh.polygons(guide[:,:,:2])).query(strip,predicate="intersects")
    high=np.full(len(strip),-np.inf)
    np.maximum.at(high,i,guide[j,:,2].max(axis=1))
    if not np.isfinite(high).all():raise ValueError("Missing walking surface in contact test")
    return pt,strip,high


def skyline(tips):
    # Hand samples of the bright lower canopy in 2-17 back and 3-13 front.
    anchors={"woodRise":[[267,678],[382,641],[523,631],[620,573],[716,562],[830,548],[894,503],[1008,488],[1102,491],[1171,481],[1221,470],[1296,592]],
             "woodNotch":[[81,357],[116,390],[128,419],[156,457],[184,476],[235,467],[269,483],[296,498],[331,439],[380,443],[427,412],[458,398],[482,412]],
             "woodEast":[[12,489],[72,503],[122,493],[213,508],[259,526],[309,547],[341,582],[366,652],[454,699]]}
    table={}
    for view,marks in anchors.items():
        uv=project(camera(view),tips)
        rows=[]
        for x,y in marks:
            band=uv[np.abs(uv[:,0]-x)<=5.,1]
            if not len(band):raise ValueError(("missing band",view,x))
            # Ignore isolated highest vertices. Retain the real upper
            # envelope separately to show sensitivity to small branches.
            rows.append([x,y,round(float(np.percentile(band,1.)-y),1),round(float(band.min()-y),1)])
        gaps=np.array(rows)[:,2]
        table[view]=dict(x_y_dy_tip_px=rows,mae_px=round(float(abs(gaps).mean()),2),
                         mean_px=round(float(gaps.mean()),2))
    return table


def floor(root,scene,ground,strip):
    # Test the foliage sheets and pebbles on both sides of the stair.
    # Their anchors should enter the soil, never the stone caps.
    path=sh.union_all(strip)
    sh.prepare(path)
    sites=[]
    tufts=[]
    with np.load(root/"meshes.npz",allow_pickle=False) as src:
        for p in scene["parts"]:
            if p["group"]!=r.KEY:continue
            name=p["name"].removeprefix(r.KEY+"_")
            v=src[p["key"]+"v"].astype(float)
            f=src[p["key"]+"f"]
            if name=="verge":
                soil=np.concatenate((ground,up(v[f])))
            elif name=="fall":
                sites.extend(v[4::5])
                fall=v[f]
            elif name.startswith("bank"):
                for pose in p["instances"]:
                    sites.append(pose[:3])
                    tufts.append(place(v,*pose)[f])
    all_faces=np.concatenate([fall,*tufts])
    distance=sh.distance(path,sh.points(all_faces[:,:,:2].reshape(-1,2)))
    if distance.min()<.02:
        near=all_faces.reshape(-1,3)[distance.argmin()]
        raise ValueError(("foliage",near))
    # Test all projected faces too, for fragments straddling the strip.
    hit=sh.intersects(path,sh.polygons(all_faces[:,:,:2]))
    if hit.any():raise ValueError(("overhang",all_faces[hit][0]))
    v=np.array(sites)
    dz=profile(soil,v[:,:2],False)-v[:,2]
    if not np.isfinite(dz).all() or dz.min()<.002 or dz.max()>.009:
        raise ValueError(("soil",dz.min(),dz.max()))
    return dict(leaf_pins=len(v)-len(tufts),groups=len(tufts),triangles=len(all_faces),
                minimum_vertex_gap_m=round(float(distance.min()),4),
                cover_mm=(np.array([dz.min(),dz.max()])*1000).round(2).tolist())


def check(root):
    b=(root/"scene.json").read_bytes()
    scene=json.loads(b)
    guide=up(np.array(scene["metadata"]["wood_steps"]).reshape(-1,3,3))
    ground=up(load(root,scene,east=-465.)["land_terrain"])
    pt,strip,high=zones(guide)
    limits=sh.STRtree(strip)
    expected={(x,y):(k,h,t) for k,x,y,h,t in specimens()}
    roots=[]
    crown=[]
    head=[]
    counts=Counter()
    with np.load(root/"meshes.npz",allow_pickle=False) as src:
        for p in scene["parts"]:
            if p["group"]!=a.KEY:continue
            family=p["name"].removeprefix(a.KEY+"_")
            v=src[p["key"]+"v"].astype(float)
            f=src[p["key"]+"f"]
            foot=v[:,2]<-.647
            if not foot.any():raise ValueError(("trunk base",family))
            for pose in p["instances"]:
                x,y,z,t,s=pose
                k,h,d=expected.pop((x,y))
                vv=place(v,*pose)
                if k!=family or abs(t-d)>1.e-6 or abs(vv[:,2].max()-z-h)>.001:
                    raise ValueError(("tree pose",k,pose))
                counts[family]+=1
                roots.append(vv[foot])
                if family in ("jade","straw","brake"):crown.append(vv[v[:,2]>7.])
                box=sh.box(*vv[:,:2].min(axis=0),*vv[:,:2].max(axis=0))
                near=limits.query(box,predicate="intersects")
                if not len(near):continue
                tri=vv[f]
                tri=tri[tri[:,:,2].min(axis=1)<high[near].max()+6.]
                if not len(tri):continue
                faces=sh.convex_hull(sh.polygons(tri[:,:,:2]))
                i,j=limits.query(faces,predicate="intersects")
                if not len(i):continue
                gap=tri[i,:,2].min(axis=1)-high[j]
                m=int(np.argmin(gap))
                head.append((round(float(gap[m]),4),family,x,y,int(j[m])))
    if expected:raise ValueError(("missing trees",len(expected)))
    contacts=np.vstack(roots)
    soil=profile(ground,contacts[:,:2],False)-contacts[:,2]
    env=skyline(np.vstack(crown))
    if not np.isfinite(soil).all() or soil.min()<.015:
        raise ValueError(("tree contact",float(soil.min()),contacts[soil.argmin()]))
    if head and min(head)[0]<2.1:raise ValueError(("path blocked",sorted(head)[:6]))
    return dict(scene_sha256=sha256(b).hexdigest(),trees=sum(counts.values()),stock=dict(counts),
                buried_vertices=len(contacts),min_burial_m=round(float(soil.min()),4),
                path_zones=len(pt),path_m=round(float(sh.length(pt).sum()),2),
                buffer_m=.642,trials_below_6m=len(head),lowest_bounds_m=sorted(head)[:3],
                floor=floor(root,scene,ground,strip),edge=env)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("root",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    data=check(args.root)
    dump(args.output,data)
    print(data)
