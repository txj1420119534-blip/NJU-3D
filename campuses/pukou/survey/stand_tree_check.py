"""West stand. Optical control of three rows, edge of walk and notice board."""
import argparse
from pathlib import Path
from hashlib import sha256
import sys
import json

import numpy as np
import shapely as sh
from scipy.spatial import cKDTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from monument_check import profile
from banks_fit import stats
from fieldgarden_check import world
from press_fit import EYES,S
from platform_fit import backproject,project
import fields as f
import inlet as q
import press
import stand_trees as st

# Window S in press_fit. Start at (154,34) and enlarge the crop 2.24x.
PICKS=[
    (397,505),(468,428),(494,397),(523,363),(616,267),(649,232),(660,225),(694,189),(710,169),
    (287,480),(312,487),(414,410),(427,390),(469,347),(533,280),(578,232),(609,208),(642,185),
    (156,468),(190,435),(256,369),(291,336),(322,306),(353,265)]
EDGE=[(424,497),(477,430),(543,367),(638,264),(704,189),(746,169)]
NOTICE=[(227.,224.),(562.,238.),(229.,265.),(562.,277.)]


def projected(roots):
    posts=np.array([(*f.oval(*f.MASTS[1]),z) for z in (f.Z,f.Z+11.468)])
    offset=project(EYES[2],posts)-[(592.,166.),(592.,11.)]
    bias=offset.mean(axis=0)
    def window(uv):return np.array(uv)/2.24+[154.,34.]
    # Tie the north end independently to the nearest floodlight and
    # hold the final edge point out. No additional affine correction.
    xy=backproject(*S,window(EDGE)+bias,2,st.Z)
    inset=xy[:,0]-[q.west(y) for y in xy[:,1]]
    if abs(np.mean(inset[:-1])-q.TAPER[2])>.0001:
        raise ValueError(("Edge",inset))
    tree=cKDTree(roots[:,:2])
    sites=list(st.trees())
    ds,i=tree.query(np.array([p[:2] for p in sites]))
    if len(set(i))!=len(i) or ds.max()>.0001:
        raise ValueError(("Location",ds.max()))
    planted=roots[i]
    if abs(planted[:,2]-st.Z).max()>.0001:raise ValueError("Bed height")
    actual=project(EYES[2],planted[:len(PICKS)])-bias
    d=stats(np.linalg.norm(actual-window(PICKS),axis=1))
    if d["maximum"]>4.:raise ValueError(("Winter stems",d))
    return dict(local_offset_px=bias.tolist(),visible=d,extra=len(sites)-len(PICKS),
                edge_first5_m=stats(inset[:-1]-q.TAPER[2]),held_edge_m=float(inset[-1]-q.TAPER[2]))


def bulletin(board):
    # Match the four corners of the outer rails to the oblique rear
    # view. Recover their locations from the mesh in world axes.
    p=np.unique(board.reshape(-1,3),axis=0)
    r=np.array([(*st.board(y),h) for h in (st.CAP,st.SILL)
                for y in (st.BOARD_END,st.BOARD_START)])
    d,i=cKDTree(p).query(r)
    if max(d)>.121:raise ValueError(("Frame",d))
    pixels=project(EYES[1],p[i])-press.BIAS[:2]
    delta=stats(np.linalg.norm(pixels-NOTICE,axis=1))
    if delta["maximum"]>6.5:raise ValueError(("Bulletin",pixels,delta))
    return delta


def wheels(tyres,props,bikes,slab,wall):
    contact=[]
    for i,bike in enumerate(tyres):
        for t in (*bike.reshape(2,-1,3),props[i]):
            p=t[t[:,2]<t[:,2].min()+.00015].mean(axis=0)
            contact.append(p)
    pts=np.array(contact)
    dz=pts[:,2]-profile(slab,pts[:,:2],False)
    if len(contact)!=12 or not np.isfinite(dz).all() or abs(dz).max()>.002:
        raise ValueError(("Wheel or stand height",dz))
    shapes=np.array([sh.convex_hull(sh.multipoints(a[:,:2])) for a in [*bikes,wall]])
    clearance=sh.distance(shapes[:,None],shapes[None,:])+np.eye(len(shapes))
    if clearance.min()<.04:raise ValueError(("Frame clearance",clearance))
    return dict(tyres=2*len(tyres),stands=len(props),contact_m=stats(dz),
                min_gap_m=float(clearance.min()))


def audit(root):
    scene=json.loads((root/"scene.json").read_text())
    parts={p["name"]:p for p in scene["parts"]}
    colors=[m["name"] for m in scene["materials"]]
    roots=np.array([p[:3] for name,part in parts.items() if name.startswith("gymgrove_")
                    for p in part["instances"]])
    with np.load(root/"meshes.npz",allow_pickle=False) as data:
        def mesh(name,tone=""):
            k=parts[name]["key"]
            f=data[k+"f"]
            if tone:f=f[data[k+"m"]==colors.index(tone)]
            return data[k+"v"].astype(float)[f]
        slab=mesh("westwalk_lane")
        board=mesh("westwalk_bulletin")
        def copies(tone=""):
            vertices=mesh("westwalk_bikes",tone).reshape(-1,3)
            return [world(vertices,x) for x in parts["westwalk_bikes"]["instances"]]
        return dict(arrays=sha256((root/"meshes.npz").read_bytes()).hexdigest(),
                    road=projected(roots),notice_px=bulletin(board),
                    bay=wheels(copies("tread"),copies("iron"),copies(),slab,board.reshape(-1,3)))


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("root",type=Path)
    cli.add_argument("report",type=Path)
    args=cli.parse_args()
    results=audit(args.root)
    print(results)
    dump(args.report,results)
