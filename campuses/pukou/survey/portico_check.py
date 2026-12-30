"""Fit-to-mesh checks at both gatehouses and the crossing inside the gate."""
from pathlib import Path
from hashlib import sha256
import argparse
import json
import sys

import numpy as np
from shapely import union_all
from shapely.affinity import rotate
from shapely.geometry import LineString,box

sys.path.insert(0,str(Path(__file__).resolve().parent))
from orchard_check import meshes
from yu_check import sameplane
from dining_check import grid,opened
from monument_check import profile,solid
from gate_house_fit import house
import gate_house as g
from stations import GATE,ENTRY


def junction(scene,road):
    sides={}
    for row in scene["lanes"]:
        if row["name"] not in ("东环路","翠坪路"):continue
        line=LineString(row["points"])
        sides[row["name"]]=line.buffer(row["width"]/2,cap_style="flat")
    if set(sides)!={"翠坪路","东环路"}:raise ValueError("Missing road segment")
    fill=union_all(list(sides.values()))
    if fill.geom_type!="Polygon":raise ValueError("Separated crossing")
    gaps=[]
    for sign in (-1,1):
        x=sign*g.X
        area=box(x-g.W/2,GATE+g.Y,x+g.W/2,GATE+g.BACK)
        gaps.append(round(fill.distance(area),5))
    if min(gaps)<2.3:raise ValueError(("Roof inside road",gaps))
    # Check across the carriageway on the actual campus road triangles,
    # including the join where both lanes meet the main avenue.
    xy=grid(np.linspace(-43,43,431),g.CROSS_Y+np.linspace(-2.26,2.26,39))
    z=profile(road,xy,False)
    if np.max(abs(z-ENTRY-.077))>.024:
        raise ValueError(("Paving discontinuity",z.min(),z.max()))
    bars=[]
    for key,x,y,w,d,base,h,yaw in scene["barriers"]:
        if key=="minghu":
            bars.append(rotate(box(x-w/2,y-d/2,x+w/2,y+d/2),yaw,use_radians=True))
    gap=None
    if bars:
        gap=round(union_all(bars).distance(fill),4)
        if gap<.75:raise ValueError(("Road and Minghu",gap))
    elif scene["metadata"]["variant"] in ("blocks","campus"):
        raise ValueError("Missing lake obstacles")
    return dict(road_profile=[round(float(z.min()),4),round(float(z.max()),4)],
                tested=len(xy),roof_gaps_m=gaps,minghu_barriers_m=gap)


def grade(tri,sign,key,road):
    x=sign*g.X
    y=GATE+g.Y
    floor=tri[tri[:,:,2].max(1)<ENTRY+g.DECK+.041]
    aisle=grid(x+np.linspace(-5.798,5.798,265),y+np.linspace(1.04,2.4,42))
    ground=profile(floor,aisle,False)
    if np.max(abs(ground-ENTRY-g.DECK))>.002:raise ValueError((key,"Aisle"))
    clear=opened(tri,aisle,ENTRY+g.DECK,"Clear walkway",3.89)
    top=g.DECK
    cx=x-sign*g.PITCH
    # Include both changes of surface, and two strips near the ramp edges.
    xy=grid(cx+np.linspace(-1.398,1.398,43),y+np.linspace(-2.205,.886,197))
    support=profile(np.concatenate([floor,road]),xy,False)
    expected=np.array([g.level(a,b,ENTRY+.073) for a,b in xy])
    error=float(np.max(abs(support-expected)))
    riser=float(np.max(abs(np.diff(support.reshape(-1,43),axis=0))))
    if error>.0022 or riser>.0033:raise ValueError((key,"Ramp",error,riser))
    # Outer bay, one drop from the stone deck to the concrete.
    slots=grid(x+sign*g.PITCH+np.linspace(-1.24,1.24,46),y+np.array([-.153,-.058]))
    heights=profile(np.concatenate([floor,road]),slots,False).reshape(2,-1)
    drop=heights[1]-heights[0]
    rise=top-.095
    if np.max(abs(drop-rise))>.003:
        raise ValueError((key,"Outer bay step",drop.min(),drop.max()))
    return dict(aisle=clear,ramp_samples=len(support),height_error_m=round(error,6),
                max_increment_m=round(riser,6),step_range_m=np.round([drop.min(),drop.max()],5).tolist())


def inspect(scene,data,road,side):
    key=g.key(side)
    parts,mats=meshes(scene["parts"],data,key)
    tri=np.concatenate(list(parts.values()))
    examined,alarms=sameplane(parts,mats)
    if alarms:raise ValueError((key,"Overlapping materials",alarms[:3]))
    b={}
    item={p["name"].removeprefix(key+"_"):p for p in scene["parts"] if p["group"]==key}
    for piece in ("deck","shaft","entablature","masonry"):
        k=item[piece]["key"]
        b[piece]=solid(piece,data[k+"v"].astype(float),data[k+"f"])
    instances=np.asarray(item["shaft"]["instances"])
    if instances.shape!=(8,5):raise ValueError("Pier count")
    # Compare serialized cap and post geometry to fitted sensor controls.
    roof,neck,base,tips=house(g.HOUSE)
    fascia=parts[key+"_entablature"].reshape(-1,3)-[0,GATE,ENTRY]
    wanted=np.concatenate([roof,tips])
    deviation=[]
    for p in wanted[wanted[:,0]*side>0]:
        deviation.append(np.linalg.norm(fascia-p,axis=1).min())
    for i,points in ((g.NECK,neck),(g.DECK,base)):
        for p in points[points[:,0]*side>0]:
            deviation.append(np.linalg.norm(instances[:,:3]-[0,GATE,ENTRY-i]-p,axis=1).min())
    shaft=parts[key+"_shaft"].reshape(-1,3)-[0,GATE,ENTRY]
    for p in neck[neck[:,0]*side>0]:
        close=np.linalg.norm(shaft[:,:2]-p[:2],axis=1)<.58
        deviation.append(abs(shaft[close,2]-g.NECK).min())
    err=float(max(deviation))
    if err>.0001:raise ValueError(("Pillar or cornice",err))
    return dict(name=key,faces=len(tri),solids=b,material_test=examined,
                max_control_error_m=round(err,7),**grade(tri,side,key,road))


def check(root):
    scene=json.loads((root/"scene.json").read_text())
    if scene["metadata"]["porters"]!=g.guide():raise ValueError("Physical and viewer parameters differ")
    with np.load(root/"meshes.npz",allow_pickle=False) as data:
        near=[]
        for p in scene["parts"]:
            if p["name"] not in ("land_tracks","land_walkways"):continue
            k=p["key"]
            tri=data[k+"v"].astype(float)[data[k+"f"]]
            close=(abs(tri[:,:,0].mean(1))<77)&(abs(tri[:,:,1].mean(1)-GATE)<32)
            near.append(tri[close])
        road=np.concatenate(near)
        return dict(junction=junction(scene,road),pair=[inspect(scene,data,road,t) for t in (-1,1)],
                    sha256=sha256((root/"meshes.npz").read_bytes()).hexdigest())


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("model",type=Path)
    args=parser.parse_args()
    print(json.dumps(check(args.model),indent=2))
