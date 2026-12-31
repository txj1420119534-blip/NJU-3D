"""Check the serialized 3-08 models, independent of the named walk splines."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from monument_check import profile
from platform_fit import camera_matrix,project
import clinic as h
import clinic_fit as fit


def faces(root,scene):
    result={}
    with np.load(root/"meshes.npz",allow_pickle=False) as src:
        for m in scene["parts"]:
            name=m["name"]
            if m["group"]!=h.KEY and name not in ("land_terrain","land_tracks","land_walkways"):continue
            k=m["key"]
            v=src[k+"v"].astype(float)
            f=src[k+"f"]
            tri=v[f]
            if name.startswith("land_"):
                lo=tri[:,:,:2].min(axis=1)
                hi=tri[:,:,:2].max(axis=1)
                tri=tri[np.all(lo<(-558.,117.),axis=1)&np.all(hi>(-660.,47.),axis=1)]
            elif m["instances"]:
                blocks=[]
                for x,y,z,a,r in m["instances"]:
                    c,s=np.cos(a),np.sin(a)
                    blocks.append((v@np.array([[c,s,0],[-s,c,0],[0,0,1]])*r+(x,y,z))[f])
                tri=np.vstack(blocks)
            result[name]=tri
    return result


def check_shape(mesh):
    body=np.vstack([a for k,a in mesh.items() if k.startswith(h.KEY+"_")])
    tree=cKDTree(body.reshape(-1,3))
    # Check the fitted roof corners at the actual parapets. Ignore the
    # 22 mm cap drip and the small offset at the edges of the steel grille.
    points=fit.layout(fit.frozen())
    errors={k:round(float(tree.query(p)[0]),5) for k,p in points.items() if not k.endswith("Foot")}
    if max(errors.values())>.091:raise ValueError(("Envelope corner",errors))
    # The crosswise sign and door edges were measured in the same 3-08
    # image, after fitting the main shells. This is an internal consistency
    # check, not an independent positional accuracy estimate.
    corners=[(h.ENTRY-.235,y,z) for y,z in
             ((96.506,11.623),(85.938,11.623),(96.506,7.812),(85.938,7.812))]
    corners+=[(h.ENTRY,y,z) for y,z in
              ((h.DOOR+2.076,h.SILL+3.023),(h.DOOR-2.076,h.SILL+3.023),
               (h.DOOR+2.076,h.SILL),(h.DOOR-2.076,h.SILL))]
    pixels=np.array([(439,271),(696,274),(439,364),(696,366),(588,401),(688,402),(588,475),(688,475)])
    wanted=camera_matrix(h.EYE,"front",fit.GF)
    distances,idx=tree.query(corners)
    delta=project(wanted,tree.data[idx])-pixels
    peak=float(np.max(np.linalg.norm(delta,axis=1)))
    if max(distances)>.006 or peak>8.4:raise ValueError(("Main entrance",distances,delta))
    return dict(evaluated_triangles=len(body),corner_gap_m=errors,
                sign_door_component_rms_px=round(float(np.mean(delta**2)**.5),3),
                sign_door_peak_px=round(peak,3))


def circulation(mesh):
    entrances=np.vstack([mesh["clinic_"+part] for part in ("apron","three_steps","porch")])
    paving=mesh["clinic_apron"]
    apron=paving.reshape(-1,3)
    top=apron[apron[:,2]>h.GRADE]
    heights=profile(mesh["land_terrain"],top[:,:2],False)
    distance=top[:,2]-heights
    if not np.isfinite(distance).all() or min(distance)<.031:raise ValueError(("Grade",min(distance)))
    def region(a,b,c,d,horizontal):
        x,y=np.meshgrid(np.linspace(a,b,59),np.linspace(c,d,37))
        xy=np.c_[x.ravel(),y.ravel()]
        support=profile(entrances,xy,False)
        ref=np.array([h.level(p,q,h.GRADE+.073) for p,q in xy])
        result=np.max(np.abs(support-ref))
        if not np.isfinite(result) or result>.00021:
            raise ValueError((horizontal,xy[np.argmax(abs(support-ref))],result))
        return dict(points=len(xy),max_mm=round(float(result)*1000,4))
    tests=dict(landing=region(h.STOOP+.021,h.ENTRY-.023,86.207,91.664,"landing"),
               ramp=region(h.STOOP+.01,h.STOOP+1.46,h.RAMP_Y+.002,h.RAMP_END-.002,"ramp"),
               approach=region(-649.667,-631.011,81.41,107.55,"approach"),
               northern_return=region(-630.94,-627.76,108.671,111.864,"link"))
    for j in range(h.RISERS):
        x=h.TOE+h.RUN*j
        tests["step"+str(j+1)]=region(x+.015,x+h.RUN-.014,h.DOOR-.912,h.DOOR+.912,"step")
    # A rectangular corridor from the first step to the hall. Test against
    # all assembled clinic triangles including the portable signs.
    tri=np.vstack([a for k,a in mesh.items() if k.startswith(h.KEY+"_")])
    lo,hi=tri.min(axis=1),tri.max(axis=1)
    hit=np.all(hi>(h.TOE-.03,h.DOOR-.624,h.SILL+.109),axis=1)
    hit&=np.all(lo<(-613.31,h.DOOR+.624,h.SILL+2.18),axis=1)
    if hit.any():raise ValueError(("Door clearance",int(hit.sum()),tri[hit][0]))
    return dict(levels=tests,min_ground_margin_m=round(float(min(distance)),4),
                clear_width_test_m=1.248,clear_height_test_m=2.18,riser_m=round(h.RISE,5),
                run_m=h.RUN,ramp_ratio=round((h.SILL-h.APR)/(h.RAMP_END-h.RAMP_Y),5))


def check(root):
    scene=json.loads((root/"scene.json").read_text())
    if not scene["metadata"].get("clinic"):raise ValueError("Missing guide dimensions")
    mesh=faces(root,scene)
    return dict(source_sha256=sha256((root/"scene.json").read_bytes()).hexdigest(),
                shape=check_shape(mesh),access=circulation(mesh))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    if args.out.exists():raise FileExistsError(args.out)
    record=check(args.root)
    dump(args.out,record)
    print(json.dumps(record,indent=2))
