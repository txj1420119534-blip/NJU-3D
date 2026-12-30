"""Reproject the avenue planting and check low branches against the paving."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from scipy.spatial import cKDTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from monument_check import profile
from ridge_green_check import world
from banks_check import normal
from backcourt_fit import crop
from platform_fit import project,camera_matrix
from banks_fit import stats
import gables
import lantern_fit
import fieldgarden as fg


def sightings(roots,head):
    tree=cKDTree(roots[:,:2])
    flat=fg.EYE
    F=camera_matrix(*crop(flat,"front",640,0,0,1.))
    R=camera_matrix(*crop(flat,"right",640,0,0,1.))
    K=camera_matrix(*crop(gables.GYM,"floor",4224,2560,512,.74))
    def root(q):
        dist,i=tree.query(np.array(q)[:,:2])
        if max(dist)>.001:raise ValueError(("No root",dist))
        return roots[i]
    # Read y between rows 1024 and 1535 of a 2560 face. Positions
    # are converted to 640 before computing residuals on the cube.
    row=np.array([(26,210),(192,196),(294,186),(360,181),(410,176),
                  (448,173),(473,170),(493,169),(522,167),(534,165)])/2.72+[0.,256.]
    right=np.array([(617,259),(398,233),(992,330)])/2.48+[0.,256.]
    a=project(F,root(fg.FRONT))-row
    b=project(R,root([*fg.BARK,fg.LAMP]))-right
    tip=project(R,[head])[0]
    # An independent overhead view. Use the BASE for the lamp. The
    # visible palm fans, unlike the trunks, are several metres up.
    dk=project(K,np.vstack([root([fg.LAMP]),head]))-lantern_fit.AIR
    fan=project(K,root(fg.PALM[:3])+[0.,0.,3.512])
    result=dict(front=stats(a),right=stats(b),tip=tip.tolist(),
                lamp_delta_K=dk.tolist(),palms_K=stats(fan-[(209,814),(220,704),(197,581)]))
    if (result["front"]["rms"]>2. or result["right"]["maximum"]>4.
        or np.max(np.abs(dk))>6. or max(abs(tip-lantern_fit.RIGHT[1]))>2.
        or result["palms_K"]["maximum"]>30.):
        raise ValueError(("Reprojection",result))
    return result


def pair(roots,planter,tip,marks,road):
    from fan_fit import G,R,EYES
    from press import BIAS
    spec=np.array(fg.PAIR)
    poses=np.array(roots)
    if poses.shape!=(2,5) or np.max(abs(spec-poses[:,[0,1,4]]))>.0001:
        raise ValueError(("Palms",poses))
    h=profile(planter,poses[:,:2],False)
    if np.max(abs(poses[:,2]-h))>.0001 or not np.isfinite(h).all():
        raise ValueError(("Palm roots",h))
    cloud=[world(tip,p) for p in roots]
    # Check the actual leaf vertices above the road, including the
    # overhanging skirt, without treating the hidden paving under the
    # flower bed as walkable.
    lo,y0,hi,y1=fg.FLOWER
    xy=np.vstack(cloud)
    inside=(xy[:,0]>=lo)&(xy[:,0]<=hi)&(xy[:,1]>=y0)&(xy[:,1]<=y1)
    z=xy[~inside]
    gap=z[:,2]-profile(road,z[:,:2],False)
    if not np.isfinite(gap).any() or min(gap)<2.34:
        raise ValueError(("Low fan",len(gap),z[np.argmin(gap)] if len(gap) else []))
    traced=sh.union_all(sh.polygons(marks[:,:,:2]))
    dist=traced.distance(sh.box(*fg.FLOWER))
    if dist<.02:raise ValueError(("Lamp or parking line",dist))
    def screen(cam,delta=0):
        return [float(np.min(project(cam,a)[:,1])-delta) for a in cloud]
    return dict(gap_m=float(min(gap)),over=int(np.isfinite(gap).sum()),
                root_error_m=float(max(abs(poses[:,2]-h))),paint_gap_m=float(dist),
                high_y_px=dict(G=screen(G),R=screen(R),B=screen(EYES[1],BIAS[1])))


def survey(root):
    sc=json.loads((root/"scene.json").read_text())
    parts={p["name"]:p for p in sc["parts"]}
    colors=[m["name"] for m in sc["materials"]]
    with np.load(root/"meshes.npz",allow_pickle=False) as file:
        def top(name,*mats):
            k=parts[name]["key"]
            t=file[k+"v"].astype(float)[file[k+"f"]]
            if mats:t=t[np.isin(file[k+"m"],[colors.index(m) for m in mats])]
            x,y,_=t.transpose(2,0,1)
            t=t[(x.min(1)<-350.)&(x.max(1)>-425.)&(y.min(1)<289.)&(y.max(1)>116.)]
            return t[normal(t)[:,2]>1.e-8]
        soil=np.vstack([top("land_terrain"),top("gymgrove_soil"),
                        top("westwalk_lane","turf3","turf2","turf_straw"),top("gym_verge","turf3")])
        paving=np.vstack([top("land_walkways"),top("land_tracks"),top("land_marks"),
                          top("westwalk_rim"),top("westwalk_lane","asphalt","concrete","light_walk")])
        palm=parts["gym_palm"]
        fans=pair(palm["instances"],top("gym_planter","turf3"),
                  file[palm["key"]+"v"].astype(float),top("gym_parking"),paving)
        low=max(7.433,float(paving[:,:,2].max())+2.34)
        roots=[]
        heads=[]
        over=[]
        count=0
        for name,part in parts.items():
            if part["group"]!=fg.KEY or name.endswith("_soil"):continue
            v=file[part["key"]+"v"].astype(float)
            for pos in part["instances"]:
                xyz=world(v,pos)
                if xyz[:,2].min()>pos[2]-.02:raise ValueError(("Floating",name,pos))
                roots.append(pos[:3])
                if name.endswith("_lamp"):
                    heads.append([*pos[:2],xyz[:,2].max()])
                    if abs(xyz[:,2].max()-pos[2]-fg.HEIGHT)>.0001:
                        raise ValueError(("Height",heads[-1],pos))
                count+=len(xyz)
                over.append(xyz[xyz[:,2]<low])
    roots=np.array(roots)
    row=list(fg.row())
    dist,i=cKDTree(roots[:,:2]).query([r[:2] for r in row])
    if len(heads)!=1 or len(roots)!=len(row) or max(dist)>.0002 or len(set(i))!=len(row):
        raise ValueError(("Count",len(roots),len(heads),max(dist)))
    err=np.abs(roots[:,2]-profile(soil,roots[:,:2],False))
    if not np.isfinite(err).all() or max(err)>.0005:raise ValueError(("Soil",max(err)))
    found=np.isfinite(profile(paving,roots[:,:2],False))
    if found.any():raise ValueError(("On pavement",roots[found]))
    pts=np.vstack(over)
    gap=pts[:,2]-profile(paving,pts[:,:2],False)
    if not np.isfinite(gap).any() or min(gap)<2.34:
        raise ValueError(("Clearance",min(gap),pts[gap.argmin()]))
    return dict(scene=sha256((root/"scene.json").read_bytes()).hexdigest(),
                arrays=sha256((root/"meshes.npz").read_bytes()).hexdigest(),
                observations=sightings(roots,heads[0]),palms=fans,root_error_m=float(max(err)),
                by_type=Counter(r[2] for r in row),vertices=count,threshold_m=low,low=len(pts),
                over=int(np.isfinite(gap).sum()),below_m=float(gap.min()),at=pts[gap.argmin()].tolist())


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("model",type=Path)
    ap.add_argument("report",type=Path)
    args=ap.parse_args()
    result=survey(args.model)
    print(result)
    dump(args.report,result)
