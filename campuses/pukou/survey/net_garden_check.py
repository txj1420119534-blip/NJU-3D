"""Tree pit geometry, three-view camera residuals and playable clearances."""
from pathlib import Path
import argparse
import json
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from monument_check import profile
from poly_green_check import place
from poly_fit import errors
from platform_fit import camera_matrix,project
from backcourt_fit import crop
import gables
import upper
import net_site as n
import net_plant as g


CALIBRATION={
    "Z":(upper.WEST,8448,90,6040,.55,[0.,0.],g.Z),
    "S":(gables.COURTS,8704,1660,4780,.38,[-34.,31.],g.S),
    "G":(gables.GYM,8448,1820,5034,1.,[-34.,6.],g.G)}


def fit(stems):
    issues={}
    for key,(pose,side,i,j,scale,bias,measure) in CALIBRATION.items():
        cam=camera_matrix(*crop(pose,"front",side,i,j,scale))
        delta=project(cam,stems[list(measure)])-np.array(list(measure.values()))
        issues[key]=dict(original=errors(delta),crop_offset=bias,adjusted=errors(delta-bias))
        print(key,len(delta),*[round(issues[key][k]["rms"],3) for k in ("original","adjusted")])
    return issues


def check(model):
    scene=json.loads((model/"scene.json").read_text())
    parts={p["name"]:p for p in scene["parts"]}
    data=np.load(model/"meshes.npz")
    def solid(name):
        k=parts[name]["key"]
        return data[k+"v"].astype(float)[data[k+"f"]]
    def trees():
        for name,part in parts.items():
            if part["group"]!=g.KEY:continue
            k=part["key"]
            verts=data[k+"v"].astype(float)
            faces=data[k+"f"]
            for pose in part["instances"]:
                yield name.split("_",1)[-1],pose,place(verts,*pose)[faces]
    slab=solid("nets_bed")
    pits=solid("nets_treePits")
    stems=[]
    fence_gap=1.e6
    min_root=1.e6
    row=[]
    for label,pose,tri in trees():
        if not label.startswith("lane"):continue
        x,y,z,angle,scale=pose
        u,v=n.local(x,y)
        if abs(v-g.Y)>.0002:raise ValueError("Pit setback")
        i=np.argmin(abs(np.array(g.PITS)-u))
        if abs(g.PITS[i]-u)>.0002 or abs(tri[:,:,2].max()-z-g.H[i])>.001:
            raise ValueError("Crown placement")
        stems.append([u,x,y,z])
        # Conservative triangle tests. Include any face that reaches
        # into the elevation interval, even with only one corner.
        a,b=n.local(tri[:,:,0],tri[:,:,1])
        rim=tri[:,:,2].min(1)<n.LEVEL+g.RIM
        root=float(g.HALF-g.EDGE-max(abs(a[rim]-u).max(),abs(b[rim]-v).max()))
        if root<=0.:raise ValueError(("Root overlaps stone",i,root))
        min_root=min(min_root,root)
        top=tri[:,:,2].min(1)<=n.LEVEL+4.198
        gap=float(-.093-b[top].max())
        if gap<=.02:raise ValueError(("Wire",i,gap))
        fence_gap=min(fence_gap,gap)
        soil=profile(pits,np.array([[x,y]]),False)[0]
        buried=float(soil-tri[:,:,2].min())
        if not np.isfinite(soil) or abs(soil-z)>.001 or buried<.1:raise ValueError("Poor planting")
        row.append([int(i),root,gap,buried])
    stems=np.array(sorted(stems))
    if len(stems)!=len(g.PITS) or np.max(np.abs(stems[:,0]-g.PITS))>.0001:raise ValueError("Trunk count")
    u=np.asarray(g.PITS)
    xy=stems[:,1:3]
    if np.isfinite(profile(slab,xy,False)).any():raise ValueError("Filled tree pit")
    # Probe each side of each socket, both inside and outside the rim.
    for d,want,surface in ((g.HALF+.021,n.LEVEL,slab),(g.HALF-.018,n.LEVEL+g.RIM,pits),
                           (g.HALF-g.EDGE-.013,g.BARK,pits)):
        sample=np.array([n.world(x+d*dx,g.Y+d*dy) for x in u for dx,dy in [(1,0),(-1,0),(0,-1),(0,1)]])
        z=profile(surface,sample,False)
        if not np.isfinite(z).all() or max(abs(z-want))>.0001:raise ValueError("Rim")
    # All sockets stand outside the door openings. Test the unbroken
    # walking strip on the actual paving, including its edges.
    jamb=np.min(abs(u[:,None]-n.GATES))-g.HALF-n.OPEN*.5-.094
    if jamb<.09:raise ValueError("Gate overlap")
    test=np.arange(u[0]-1.,n.VEAST-.01,.05)
    y=np.linspace(n.APR+.09,g.Y-g.HALF-.01,9)
    xy=np.column_stack(n.world(np.tile(test,len(y)),np.repeat(y,len(test))))
    ground=profile(slab,xy,False)
    if not np.isfinite(ground).all() or max(abs(n.LEVEL-ground))>.0001:raise ValueError("Passage")
    report=dict(roots=sorted(row),root_to_rim_m=min_root,limb_to_fence_m=fence_gap,
                photos=fit(stems[:,1:]),gate_clearance_m=float(jamb),
                clear_strip_m=float(y[-1]-y[0]),paving_samples=len(xy))
    print("lane",len(row),min_root,fence_gap,jamb,y[-1]-y[0],len(xy))
    return report


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("model",type=Path)
    p.add_argument("out",type=Path)
    a=p.parse_args()
    dump(a.out,check(a.model))
