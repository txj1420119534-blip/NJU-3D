"""Read the actual stone, soil, masts and stadium surfaces, including seams."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from banks_check import normal,extrema
from banks_fit import stats
from monument_check import profile
from oval_check import footprint
import crest as c
import crest_fit as fit
import fields as f
import lanshan


def read(model):
    doc=json.loads((model/"scene.json").read_text())
    record={p["name"]:p for p in doc["parts"]}
    materials=[m["name"] for m in doc["materials"]]
    mesh=np.load(model/"meshes.npz",allow_pickle=False)
    def get(name,mat=None):
        k=record["track_"+name]["key"]
        v=mesh[k+"v"].astype(float)
        t=v[mesh[k+"f"]]
        return (t if not mat else t[mesh[k+"m"]==materials.index(mat)]),v
    def up(t):return t[normal(t)[:,2]>1.e-8]
    turf=up(get("embankment","grass")[0])
    land=up(get("embankment")[0])
    paint,rail=get("garden")
    inset=get("crest")[0]
    stone=np.concatenate((paint,inset))
    # The etched bands have vertical sides, a lower bed buried in the
    # grass and a bright upper strip. Clip all triangle pairs in plan.
    above=extrema(up(stone),turf)
    below=extrema(stone[normal(stone)[:,2]<-1.e-8],turf)
    gap=footprint(up(stone)).difference(footprint(turf)).area
    if (gap>.0001 or above["min_m"]<.095 or above["max_m"]>.173 or
            below["max_m"]>-.039 or below["min_m"]<-.053):
        raise ValueError(("Stone contact",above,below,gap))
    lawn=footprint(land)
    arena=footprint(up(get("arena")[0]))
    road=sh.LineString(lanshan.LANE).buffer(lanshan.WIDTH/2)
    clear=[lawn.distance(k) for k in (arena,road,sh.LineString(lanshan.SIDE))]
    if min(clear)<4.:raise ValueError(("Encroachment",clear))
    # Ten closed, four-vertex bands, each sampled at 40 bearings. Take
    # their measured centres and sample Z from the soil mesh itself.
    rings=rail[:1600].reshape((10,40,4,3))
    xy=rings[:,:,:,:2].mean(axis=(1,2))
    heights=profile(turf,xy,False)
    xyz=np.c_[xy,heights]
    d=stats(np.linalg.norm(xyz-np.array(c.world())[:10],axis=1))
    res=[fit.view(cam,xyz)-mark[:10]-shift for cam,mark,shift in
         zip(fit.CAMS,fit.PICKS,fit.offset())]
    error=stats(np.linalg.norm(res,axis=-1))
    if not np.all(np.isfinite(xyz)) or d["maximum"]>.02 or error["maximum"]>8.45:
        raise ValueError(("Centres",d,error))
    # Measure the aluminium housings independently of the pole base.
    housings=get("lights","chrome")[0]
    lamps=np.asarray(record["track_lights"]["instances"])
    centres=housings.reshape(-1,12,3,3).mean(axis=(1,2))
    h=float(np.mean(centres[:,2])+.043)
    if len(lamps)!=4 or len(centres)!=6 or abs(h-c.HUB)>.001:
        raise ValueError(("Lamp geometry",lamps,centres,h))
    if np.max(abs(lamps[:,:3]-[(*f.oval(*uv),f.Z) for uv in f.MASTS]))>.001:
        raise ValueError("Mast bases")
    return dict(mesh_sha256=sha256((model/"meshes.npz").read_bytes()).hexdigest(),
               stone_clear_m=above,stone_base_m=below,off_lawn_m2=gap,
               separation_m=clear,bed_plan_m2=lawn.area,centres_xyz=xyz.tolist(),
               centres_m=d,reprojection_px=error,hub_m=h,
               count=[len(lamps),len(centres)],height_fit=fit.heads(h))


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("model",type=Path)
    cli.add_argument("report",type=Path)
    args=cli.parse_args()
    checks=read(args.model)
    print(checks)
    dump(args.report,checks)
