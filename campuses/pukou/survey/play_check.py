"""Inspect actual ground meshes of the Pukou outdoor playing fields.

Do not rely on walls or on the presence of source-level obstacles. Each
area is reconstructed from upward triangles in the serialized NPZ.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import numpy as np
from shapely import polygons,union_all,contains_xy,coverage_is_valid
from shapely.geometry import LineString
sys.path.insert(0,str(Path(__file__).resolve().parent))
from monument_check import profile
import fields


def surface(q):
    # Keep serialized vertex coordinates. A second quantization in
    # successive unions can create slivers at shared arc endpoints.
    return union_all(polygons(q[:,:,:2]))


def upper(q):
    a,b,c=q.transpose(1,0,2)
    return np.cross(b-a,c-a)[:,2]>1.e-7


def check(root):
    data=json.loads((root/"scene.json").read_text())
    parts={p["name"]:p for p in data["parts"]}
    names=np.array([m["name"] for m in data["materials"]])
    lanes=[(t["name"],LineString(t["points"]).buffer(.5*t["width"],cap_style="flat"))
           for t in data["lanes"]]
    collisions=[]
    issues=[]
    areas={}
    facts={}
    with np.load(root/"meshes.npz",allow_pickle=False) as src:
        def faces(name,allowed=None):
            k=parts[name]["key"]
            q=src[k+"v"][src[k+"f"]].astype(float)
            mask=upper(q)
            if allowed:mask&=np.isin(names[src[k+"m"]],allowed)
            return q[mask]
        items={"training":faces("sportAnnex_pad",["tread"]),
               "courts":faces("ball_surfaces",["rubber","turf","dirt","clay","runoff","surf_rim"])}
        # Also read old campuses. The grey rectangular apron on the old
        # track is not sampled in lieu of the marked running surface.
        current="track_arena" in parts
        if current:
            items["athletics"]=np.vstack([faces("track_arena",["runoff","track"]),
                                          faces("track_stands")])
            if "press_levels" in parts:
                items["westStand"]=faces("press_levels")
        else:
            items["athletics"]=faces("track_track",["track","clay","turf"])
        if "nets_bed" in parts:items["northCourts"]=faces("nets_bed")
        earth=faces("land_terrain")
        across=("grove","garden","bikes","lighting","cars","copse","bamboo")
        for name,tri in items.items():
            if not len(tri):raise ValueError("missing "+name)
            area=surface(tri)
            for label,road in lanes:
                if not area.intersects(road):continue
                overlap=area.intersection(road)
                if overlap.area>1.e-4:
                    collisions.append([name,label,round(overlap.area,5),
                                       [round(v,3)for v in overlap.centroid.coords[0]]])
            x,y,u,v=area.bounds
            grid=np.mgrid[x+.073:u:.64,y+.083:v:.64].reshape((2,-1)).T
            grid=grid[contains_xy(area,grid[:,0],grid[:,1])]
            # Use the sloped triangles of the actual DEM underneath each
            # pitch. Test the solid paving independently of painted lines.
            keep=(earth[:,:,0].max(axis=1)>x)&(earth[:,:,0].min(axis=1)<u)
            keep&=(earth[:,:,1].max(axis=1)>y)&(earth[:,:,1].min(axis=1)<v)
            dem=profile(earth[keep],grid,False)
            game=profile(tri,grid,False)
            if not np.all(np.isfinite([game,dem])):
                raise ValueError("missing support "+name)
            diff=game-dem
            i=int(np.argmin(diff))
            if diff[i]<0.:
                issues.append([name,"terrain",grid[i].round(3).tolist(),round(float(diff[i]),4),
                               int(sum(diff<0.))])
            obstacles=0
            for p in data["parts"]:
                if p["group"] not in across or not p["instances"]:continue
                points=np.array(p["instances"])
                q=contains_xy(area,points[:,0],points[:,1])
                if np.any(q):
                    obstacles+=int(q.sum())
                    issues.append([name,p["name"],int(q.sum()),points[q,:2][:3].tolist()])
            areas[name]=dict(sq_m=round(area.area,3),samples=len(grid),actors=obstacles,
                             min_above_terrain_m=round(float(diff[i]),4),
                             max_above_terrain_m=round(float(max(diff)),4))
        if current:
            # Check the full eight-lane annulus. Recover its inner
            # edge from that mesh and then offset outward by 30 cm.
            running=faces("track_arena",["track_a","track_b"])
            if not coverage_is_valid(polygons(running[:,:,:2])):
                issues.append("unmatched running lane edges")
            lanes1=surface(running)
            if lanes1.geom_type!="Polygon" or len(lanes1.interiors)!=1:
                raise ValueError("running lanes do not form an annulus")
            hole=lanes1.interiors[0]
            measure=hole.length+2*np.pi*.30
            mid=hole.length+2*np.pi*.61
            if abs(measure-400.)>.031:issues.append(["lane_length",measure])
            facts.update(measure_m=round(measure,5),lane_one_mid_m=round(mid,5))
            if tuple(data["metadata"]["track"])!=fields.TRACK_META:raise ValueError("wrong tracking metadata")
            rigs=[("ball_hoop",28)]
            if "ball_west" in parts:
                rigs=[("ball_west",18),("ball_hoop",10)]
                if parts["ball_west"]["instances"]!=parts["ball_west_glazing"]["instances"]:
                    issues.append("detached backboard")
            for part,n in (("track_goal",2),("track_portable_goal",4),("track_lights",4),
                           *rigs,("ball_chain",28)):
                count=len(parts[part]["instances"])
                if count!=n:issues.append([part,count,n])
                facts[part]=count
            all_hoops=[item for name,_ in rigs for item in parts[name]["instances"]]
            if all_hoops!=parts["ball_chain"]["instances"]:
                issues.append("detached net")
    return dict(source_sha256=sha256((root/"meshes.npz").read_bytes()).hexdigest(),
                areas=areas,facts=facts,overlap=collisions,issues=issues)


if __name__=="__main__":
    cmd=argparse.ArgumentParser()
    cmd.add_argument("model",type=Path)
    cmd.add_argument("out",type=Path)
    a=cmd.parse_args()
    doc=check(a.model)
    with a.out.open("x") as f:json.dump(doc,f,ensure_ascii=False,indent=2)
    print(doc)
    if doc["overlap"] or doc["issues"]:raise SystemExit("Review outdoor surfaces")
