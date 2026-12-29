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
            windows=amount("pair_bay","end_bay","blue_panel")
            ac=amount("condenser")
            if (windows,ac)!=((216,72) if i==25 else (96,168)):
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
            if p["name"] in ("land_terrain","jinling_walk_verges"):
                v=frame(source[k+"v"])[source[k+"f"]]
                lo,hi=v.min(1),v.max(1)
                ground.append(v[(lo[:,0]<71)&(hi[:,0]>-149)&(lo[:,1]<181)&(hi[:,1]>-180)])
            if p["group"]!="jinling":continue
            inst=p["instances"]
            key=p["name"]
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
    if len(roots)!=85:raise ValueError("Incomplete avenue tree file")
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
