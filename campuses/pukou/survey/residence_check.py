"""Read back the built apartment courts. Heights in metres in the dining grid.

The nosing tests use the horizontal solids on both sides of every riser.
The lintel checks include the actual glass, furniture and sign meshes.
This tests the model, not the accessibility of a real building.
"""
import argparse
import json
import sys
from hashlib import sha256
from pathlib import Path

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from dining_check import frame,grid,opened
from monument_check import solid,profile
from plaza_check import sample
import residence as r


def entry(i,parts,mats,material):
    _,x,y,s,n,rise,grade,edge,toe,top=r.layout(i)
    # Exclude the 3 mm graphic on the lobby tile joints.
    floor=parts["lobby"][mats["lobby"]==material["granite"]]
    approach=np.concatenate((parts["nosing"],parts["step_bed"],parts["street_apron"],floor))
    theta=np.linspace(-r.THETA+.021,r.THETA-.021,61)
    ray=np.stack((np.cos(theta),np.sin(theta)),1)
    for j in range(n):
        radius=r.HEAD+j*r.GO
        for side in (0,1):
            xy=ray*(radius+(-.016 if side==0 else .016))
            sample(approach,xy,top-rise*(j+side),f"{i} step {j} side {side}",.001)
    xy=grid(np.linspace(toe+.04,edge-.026,91),np.linspace(-3.34,3.34,23))
    level=grade*np.minimum(1.,(edge-xy[:,0])/(edge-r.APRON))
    sample(approach,xy,level,f"{i} ramp",.001)
    result=dict(risers=n,edges=2*len(ray)*n,ramp=len(xy))
    # Anchor the blue parking sign to the actual top of its striped post.
    face=parts["parking"][mats["parking"]==material["blue"]].reshape(-1,3)
    centre=(face.min(0)+face.max(0))*.5
    pole=parts["street_apron"][mats["street_apron"]==material["metal"]].reshape(-1,3)
    tip=pole[pole[:,2]>grade+2.975]
    if (not len(tip) or np.max(abs(centre-[6.174,-s*8.177,grade+2.531]))>.001
            or np.max(np.linalg.norm(tip[:,:2]-centre[:2],axis=1))>.052):
        raise ValueError(f"{i} detached sign {centre} at post {tip[:1]}")
    if i!=16:
        pane="pane1" if i==17 else "pane2"
        windows=parts["annex"][mats["annex"]==material[pane]]
        if not len(windows) or windows[:,:,0].max()>-20.:
            raise ValueError(f"{i} misplaced rear glazing")
    # The front room has a lower ceiling than the circular porch.
    body=np.concatenate(list(parts.values()))
    xy=grid(np.linspace(-4.14,6.81,175),np.linspace(-.482,.482,29))
    sample(approach,xy,top,f"{i} entrance",.001)
    result["door"]=opened(body,xy,top,f"{i} head",2.14)
    if i==19:
        xy=grid(np.linspace(-4.116,-3.236,23),np.linspace(-9.43,9.43,302))
        sample(approach,xy,top,"common room floor",.001)
        result["aisle"]=opened(body,xy,top,"common room",2.1)
    return result


def rows(centres):
    """Check each expected root once, including the deliberate P27 gap."""
    xy=centres[:,:2]
    occupied=np.zeros(len(xy),dtype=int)
    def take(x,y,tolerance):
        match=np.linalg.norm(xy-(x,y),axis=1)<tolerance
        if np.count_nonzero(match)!=1:raise ValueError(("Tree station",x,y,xy[match]))
        occupied[match]+=1
    # Nine lawn panels, two strips and three transverse pairs per panel.
    for j in range(6):
        for sign,q in ((1,r.VERGE_E),(-1,r.VERGE_W)):
            if sign<0 and j<3:continue
            a,b=r.verge_plot(j,sign)
            for i in ((16,17,19,20) if sign>0 else (22,23)):
                y=r.portal(i)[1]
                if a<y+r.HALF+.12 and b>y-r.HALF-.12:
                    raise ValueError(("Verge over entry slope",j,i))
            for y in np.linspace(a+(b-a)/6,b-(b-a)/6,3):
                for d in (3.15,9.25):take(q+sign*d,y,.89)
    for i in (20,23):
        for v in (-9.835,9.835):take(*r.centre(i,17.419 if i==23 else 17.115,v),.001)
    import rear_lane
    if len(rear_lane.TREES)!=7:raise ValueError("Back lane stations")
    for j,(x,y) in enumerate(rear_lane.TREES):
        take(-139.71,48.611+18.93*j,.001)
        take(x,y,.001)
    # P27 removed station 10 to leave the Xiping entrance clear.
    for j in (0,1,2,4,5,6,7,8,9,11,12,13):
        take(r.VERGE_W-3.321+.563*np.cos(j),-158.02+j*7.915,.001)
    from jinling_green import ROW
    for u,v,_,_ in ROW:take(u,v,.001)
    if np.any(occupied!=1) or len(xy)!=84+len(ROW):raise ValueError("Unmatched avenue roots")
    # No root in the full throat. Test the returning walking path as
    # well, since it cuts diagonally across the eastern part of the gap.
    import shapely as sh
    from west_routes import WALKS
    roots=sh.MultiPoint(xy)
    mouth=sh.box(-51.,-86.4,r.VERGE_W,-77.62)
    path=next(points for key,_,_,points in WALKS if key=="WestGateWalk")
    gap=roots.distance(sh.LineString(path[23:29]))
    if not np.isfinite(gap) or gap<4.5 or roots.distance(mouth)<.33:
        raise ValueError("Obstructed western access")
    return round(float(gap),4)


def tree_pits(barriers,stone,centres):
    # Four low rings in front of 20 and 23. Mesh positions and the walk
    # barriers must agree after applying the rotation of Jinling Avenue.
    boxes=np.array([b[1:] for b in barriers if b[0]=="jinling" and
                    abs(b[3]-1.983)<.001 and abs(b[4]-1.983)<.001])
    if boxes.shape!=(4,7):raise ValueError(("Tree-pit barriers",boxes.shape))
    xy=frame(boxes[:,[0,1,4]])
    reached=set()
    gaps=[]
    for i,u in ((20,17.115),(23,17.419)):
        for v in (-9.835,9.835):
            target=r.centre(i,u,v)
            ring=stone[np.linalg.norm(stone[:,:2]-target,axis=1)<1.2]
            if len(ring)!=36:raise ValueError(("Missing stone ring",i,v,len(ring)))
            center=ring[:,:2].mean(axis=0)
            if np.max(abs(np.linalg.norm(ring[:,:2]-center,axis=1)-1.158))>.0001:
                raise ValueError(("Ring radius",i,v))
            j=int(np.argmin(np.linalg.norm(xy[:,:2]-center,axis=1)))
            dz=xy[j,2]-ring[:,2].min()
            tree=np.min(np.linalg.norm(centres[:,:2]-center,axis=1))
            gap=np.linalg.norm(xy[j,:2]-center)
            if max(gap,tree,abs(dz-.004),abs(boxes[j,5]-.311))>.0001 or j in reached:
                raise ValueError(("Tree-pit alignment",i,v,gap,tree,dz))
            reached.add(j)
            gaps.append(gap)
    return dict(rings=len(reached),maximum_offset_mm=round(1000*float(max(gaps)),4))


def check(model):
    path=model/"scene.json"
    scene=json.loads(path.read_text())
    if scene["metadata"]["residence"]!=json.loads(json.dumps(r.META)):
        raise ValueError("Navigation metadata differs from the construction grid")
    material={m["name"]:j for j,m in enumerate(scene["materials"])}
    counts={}
    report=dict(scene_sha256=sha256(path.read_bytes()).hexdigest(),groups=counts)
    homes={f"home{i}":i for i in range(16,26)}
    ground=[]
    roots=[]
    stone=None
    with np.load(model/"meshes.npz",allow_pickle=False) as source:
        for asset,i in homes.items():
            stats=counts[asset]=dict(triangles=0)
            parts,mats,qty={},{},{}
            if i in r.PAIRS:
                _,x,y,s,*_=r.layout(i)
                def local(v):
                    return (frame(v)-[x,y,0.])*[s,s,1.]
            for p in scene["parts"]:
                if p["group"]!=asset:continue
                k=p["key"]
                label=p["name"].removeprefix(asset+"_")
                inst=p["instances"]
                qty[label]=len(inst)
                f=source[k+"f"]
                stats["triangles"]+=len(f)*max(len(inst),1)
                if i not in r.PAIRS:continue
                if inst:
                    if not label.startswith(("washer","study_","rest","student_bike_")):continue
                    v=source[k+"v"]
                    for j,(a,b,c,rot,scale) in enumerate(inst):
                        co,si=np.cos(rot)*scale,np.sin(rot)*scale
                        parts[f"{label}.{j}"]=local(v@np.array([[co,si,0.],[-si,co,0.],[0.,0.,scale]])+[a,b,c])[f]
                    continue
                v=local(source[k+"v"])
                parts[label]=v[f]
                mats[label]=source[k+"m"]
                if label=="nosing":stats["stone"]=solid(label,v,f)
                if label=="step_bed":stats["bed"]=solid(label,v,f)
            def amount(*labels):
                return sum(n for name,n in qty.items() if name.startswith(labels))
            if i==25:
                vent=[qty[f"plant_{j}"] for j in range(3)]
                windows=amount("south_","north_","strip")
                ac=2*vent[1]
                stock=(windows,vent,qty["stair_light"],amount("strip"))
                if stock!=(192,[24,7,5],12,24):
                    raise ValueError(("House 25 window or equipment count",stock))
                stats.update(plant_modules=vent,stair_lights=qty["stair_light"])
            else:
                windows=amount("pair_bay","end_bay")
                ac=amount("condenser")
                if (windows,ac)!=(96,180 if i<22 else 168):
                    raise ValueError(f"{asset} modules {windows}, condensers {ac}")
            stats.update(bays=windows,condensers=ac)
            if i in r.PAIRS:
                stats.update(entry(i,parts,mats,material))
                stats["bicycles"]=amount("student_bike")
                if i==19:
                    stats.update(washers=amount("washer"),desks=amount("study_"))
                    if (stats["washers"],stats["desks"])!=(8,10):raise ValueError("Amenities")
        for p in scene["parts"]:
            k=p["key"]
            if p["name"] in ("land_terrain","jinling_walk_verges","jinling_beds"):
                v=frame(source[k+"v"])[source[k+"f"]]
                lo,hi=v.min(1),v.max(1)
                ground.append(v[(lo[:,0]<71)&(hi[:,0]>-149)&(lo[:,1]<181)&(hi[:,1]>-180)])
            if p["group"]!="jinling":continue
            inst=p["instances"]
            key=p["name"]
            if key=="jinling_walk_verges":
                f=source[k+"f"][source[k+"m"]==material["stone"]]
                stone=frame(source[k+"v"][np.unique(f)])
            stats=counts.setdefault("jinling",dict(triangles=0))
            stats["triangles"]+=len(source[k+"f"])*max(1,len(inst))
            if key.startswith(("jinling_fir","jinling_canopy")):
                root=float(source[k+"v"][:,2].min())
                roots.extend((a,b,c,c+scale*root) for a,b,c,rot,scale in inst)
    centres=frame(np.array(roots)[:,:3])
    bottom=np.array(roots)[:,3]-r.dining.Z
    support=profile(np.concatenate(ground),centres[:,:2],False)
    if not np.isfinite(support).all() or np.max(bottom-support)>.003:
        j=np.argmax(bottom-support)
        raise ValueError(f"Unsupported tree {centres[j]}, bottom {bottom[j]} above {support[j]}")
    counts["jinling"]["xiping_axis_to_tree_m"]=rows(centres)
    if stone is None:raise ValueError("Missing Jinling verge")
    counts["jinling"]["tree_pits"]=tree_pits(scene["barriers"],stone,centres)
    counts["jinling"].update(trees=len(roots),min_root_depth_m=round(float(min(support-bottom)),5))
    report["triangles"]=sum(p["triangles"] for p in counts.values())
    return report


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("model",type=Path)
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    result=check(args.model)
    with args.out.open("x") as stream:json.dump(result,stream,indent=2)
    print(json.dumps(result))
