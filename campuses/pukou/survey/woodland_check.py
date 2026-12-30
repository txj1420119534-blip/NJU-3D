"""Survey the court trees against stems and dark crowns in VR 3-12.

The stem selection and shrub count were informed by this same image.
These residuals describe a local fit, not independent verification.
"""
import argparse
from pathlib import Path
import json
import sys
from hashlib import sha256
from math import cos,sin
import numpy as np
import shapely as sh
sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from monument_check import profile
from row_check import walls
from platform_fit import camera_matrix,project
from backcourt_fit import crop
import gables as g
import court_planting as a
import student_paths as paths
import court_roofs as huts


def statistics(d):
    return dict(n=len(d),rms_px=float(np.sqrt(np.mean(d*d))),max_px=float(d.max()))


def photo(points):
    # Six visible feet in the strip beginning at (643, 714) and
    # approximate crown centres on two other pieces of the same face.
    report={}
    for key,grid,ref in [
        ("feet",(643,714,1.),
         [(282,66),(1430,185),(1526,192),(1912,104),(2006,96),(1924,341)]),
        ("rounds",(572,408,.46),[(1014,134),(1063,137)]),
        ("band",(1648,1984,.55),
         [(242,272),(278,275),(311,285),(344,295),(371,302),(404,311),(435,321)])]:
        loc=crop(g.WINTER,"floor",4352,*grid)
        xyz=points[key]
        uv=project(camera_matrix(*loc),xyz)
        err=np.linalg.norm(np.array(ref)[:,None,:]-uv[None,:,:],axis=2)
        use=err.argmin(1)
        if len(set(use))!=len(ref):raise ValueError(("Duplicate station",key,use))
        report[key]=statistics(err.min(1)/grid[-1])
    return report


def obstacles(scene,data):
    """Bound the paving and all roofs, trusses, rails and cables from above."""
    tops=[]
    surfaces=[]
    for p in scene["parts"]:
        group=p["group"]
        name=p["name"]
        if group not in (paths.KEY,huts.KEY) and name!="land_terrain":continue
        k=p["key"]
        tri=data[k+"v"].astype(float)[data[k+"f"]]
        if name=="land_terrain":
            lo,hi=tri.min(1),tri.max(1)
            land=tri[(lo[:,0]<-185.)&(hi[:,0]>-412.)&(lo[:,1]<44.)&(hi[:,1]>-134.)]
        elif group==huts.KEY:
            # Split the overhead wires and the separate drying racks.
            # One bounding rectangle would obscure the gaps between them.
            if name.endswith(("_yard_frame","_wire")):
                for v in tri:
                    tops.append((sh.MultiPoint(v[:,:2]).convex_hull,v[:,2].max()))
            else:
                v=tri.reshape(-1,3)
                tops.append((sh.MultiPoint(v[:,:2]).convex_hull,v[:,2].max()))
        elif name.split("_",1)[1] in ("deck_brick","walk","aggregate","asphalt") or "_approach" in name:
            surfaces.append(tri)
    walk=np.concatenate(surfaces)
    walk=walk[np.cross(walk[:,1]-walk[:,0],walk[:,2]-walk[:,0])[:,2]>1.e-8]
    return land,walk,tops


def check(model):
    path=model/"scene.json"
    scene=json.loads(path.read_text())
    sets={"tree":a.TALL+a.BROAD+a.NARROW,"band":a.BAND,"clipped":a.CLIPPED}
    seen={k:[] for k in sets}
    shots={"feet":[],"rounds":[],"band":[]}
    buried={k:[] for k in sets}
    near=total=count=covered=0
    gaps=[]
    wall=1.2
    roof_gap=100.
    with np.load(model/"meshes.npz",allow_pickle=False) as data:
        land,walk,tops=obstacles(scene,data)
        roofs=sh.STRtree([q[0] for q in tops])
        heights=np.asarray([q[1] for q in tops])
        pavement=sh.STRtree(sh.polygons(walk[:,:,:2]))
        zhigh=walk[:,:,2].max(1)
        # If a base is clear, check every triangle, including oblique
        # limbs. The lower bound uses the lowest point of a branch and
        # highest point of any surface whose projection it touches.
        for p in scene["parts"]:
            if p["group"]!=a.KEY:continue
            key=p["name"]
            label=next(k for k in sets if key.startswith(a.KEY+"_"+k))
            n={"tree":19,"band":9,"clipped":6}[label]
            v=data[p["key"]+"v"].astype(float)
            f=data[p["key"]+"f"]
            for x,y,z,angle,scale in p["instances"]:
                count+=1
                seen[label].append((x,y,scale))
                t=cos(angle)
                b=sin(angle)
                world=v@np.array([[t,b,0.],[-b,t,0.],[0.,0.,1.]])*scale+[x,y,z]
                root=world[:n]
                # Round stems perpendicular to a slanted shaft have a
                # small height range within the lower ring.
                if np.ptp(root[:,2])>.019 or np.max(root[:,2])>=z:
                    raise ValueError(("Stem base",key,x,y))
                grade=profile(land,root[:,:2],False)
                buried[label].extend(grade-root[:,2])
                if label=="tree":shots["feet"].append([x,y,grade.mean()])
                else:
                    # Use the envelope of the crown only. Exclude wood
                    # nearer the ground when locating the taller clumps.
                    q=world[world[:,2]>z+2.65*scale] if label=="band" else world
                    shots["band" if label=="band" else "rounds"].append((q.min(0)+q.max(0))*.5)
                tri=world[f]
                report=walls(scene,{key:tri})
                total+=report["triangles"]
                near+=report["near_wall"]
                wall=min(wall,report["min_plan_m"])
                rect=sh.box(*world[:,:2].min(0),*world[:,:2].max(0))
                low=tri[:,:,2].min(1)
                for index,upper,category in ((roofs,heights,"shed"),(pavement,zhigh,"paving")):
                    select=index.query(rect)
                    if not len(select):continue
                    # Include the entire crown at a roof. At paths we
                    # can prune triangles already clear by four metres.
                    ids=(np.arange(len(tri)) if category=="shed" else
                         np.flatnonzero(low<upper[select].max()+4.))
                    flat=tri[ids,:,:2]
                    i,j=index.query(sh.polygons(flat),predicate="intersects")
                    if not len(i):continue
                    clear=low[ids[i]]-upper[j]
                    gap=float(clear.min())
                    if category=="shed":roof_gap=min(roof_gap,gap)
                    else:
                        gaps.append(gap)
                        covered+=len(np.unique(i))
                    if gap<(.052 if category=="shed" else 2.24):
                        raise ValueError((key,x,y,category,gap,tri[ids[i[clear.argmin()]]]))
    for label,items in sets.items():
        if sorted(seen[label])!=sorted(items):raise ValueError(("Placement count",label))
        if not np.isfinite(buried[label]).all() or min(buried[label])<.048:
            raise ValueError(("Exposed root",label,min(buried[label])))
    if not gaps or roof_gap==100.:raise ValueError("No overhead samples")
    observations=photo(shots)
    for key,maximum in (("feet",7.),("rounds",6.),("band",15.)):
        if observations[key]["max_px"]>maximum:
            raise ValueError(("Check registration",key,observations[key]))
    return dict(sha256=sha256(path.read_bytes()).hexdigest(),plants=count,geometry=total,
                near_wall=near,plan_clearance_m=wall,roof_lower_bound_m=roof_gap,
                road_nearby=len(gaps),road_triangles=covered,road_lower_bound_m=min(gaps),
                buried={k:dict(corners=len(z),min_m=float(min(z))) for k,z in buried.items()},
                photo4352=observations)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    for arg in ("model","out"):p.add_argument(arg,type=Path)
    args=p.parse_args()
    result=check(args.model)
    dump(args.out,result)
    print(result)
