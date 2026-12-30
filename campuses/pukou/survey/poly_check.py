"""Read actual window instances, tile corners and treads from the scene."""
import argparse
from hashlib import sha256
import json
from math import cos,sin
from pathlib import Path
import sys

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from platform_fit import project
from monument_check import profile
import poly_fit as fit
import poly_site as a


def facade(parts,mesh):
    # Nine upper windows distinguishable in Z. G sees the two in the
    # eastern wing and the outer window in the short return.
    readings={"Z":{2:(298.,443.),3:(352.,438.),4:(408.,453.5),5:(484.,447.),
                   6:(561.,442.),7:(621.,417.),8:(675.,413.),9:(756.,417.),10:(794.,414.)},
              "G":{8:(932.,245.),9:(1023.,245.),10:(1063.,243.)}}
    codes=[]
    low=0
    for key,p in parts.items():
        if not key.startswith("northCourt_sash"):continue
        vertices=mesh(p)
        # Select the centre of the vertical mullion plane. Include the
        # change in face depth at every step in the south elevation.
        base,top=vertices[:,2].min(),vertices[:,2].max()
        for x,y,z,angle,scale in p["instances"]:
            if abs(angle-a.ANGLE)>.00001:continue
            if z<7.:
                low+=1
                continue
            t=(x-a.X)*cos(angle)+(y-a.Y)*sin(angle)
            codes.append((t,[x-.166*sin(angle),y+.166*cos(angle),z+scale*(base+top)*.5]))
    if low!=10 or len(codes)!=11:raise ValueError(("Front windows",low,len(codes)))
    xy=np.array([p for u,p in sorted(codes)])
    result=dict(upper=xy.tolist(),lower=low)
    for cam,seen in readings.items():
        pix=project(fit.MAT[cam],xy[list(seen)])
        result[cam]=fit.errors(pix-np.array(list(seen.values())))
    return result


def test(model):
    scene=json.loads((model/"scene.json").read_text())
    parts={p["name"]:p for p in scene["parts"]}
    src=np.load(model/"meshes.npz")
    def mesh(p):
        return src[p["key"]+"v"].astype(float)
    def tri(name):
        p=parts[name]
        return mesh(p)[src[p["key"]+"f"]]
    result=facade(parts,mesh)
    result["model_sha256"]=sha256((model/"meshes.npz").read_bytes()).hexdigest()
    pts=fit.points(np.array(a.SURVEY))
    # The eaves have a dark cap and a bright soffit. Use the seam
    # between flashings, and the crown of the raised rear ridge.
    points=np.concatenate([mesh(parts[n]) for n in
        ("northCourt_tiles","northCourt_ridges","northWorks_roof")])
    offset,ids=cKDTree(points).query(pts)
    result["roof_corner_error_m"]=float(offset.max())
    result["corner_px"]={k:fit.errors(project(mat,points[ids])-project(mat,pts))["maximum"]
                         for k,mat in fit.MAT.items()}
    way=tri("northCourt_porch")
    # Sample at 1 cm from either edge of each tread to the shallow lobby.
    floor=way[way[:,:,2].max(1)<a.THRESHOLD+.02]
    shade=way[way[:,:,2].min(1)>5.1]
    ys=np.r_[np.arange(a.TOE+.01,a.LANDING-a.GO-.01,.013),
             np.arange(a.LANDING-a.GO+.01,a.LANDING-.01,.013),
             np.arange(a.LANDING+.01,.977,.031)]
    uv=[(u,v) for u in np.linspace(-2.69,2.69,65) for v in ys]
    xy=np.array([a.world(*w) for w in uv])
    z=profile(floor,xy,False)
    above=profile(shade,xy,True)
    want=np.array([a.THRESHOLD-a.RISE*(int(v<a.LANDING)+int(v<a.LANDING-a.GO))
                   for u,v in uv])
    result["tread"]=dict(count=len(xy),error_m=float(np.max(abs(want-z))),
                         under_canopy_m=float(np.min(above-z)))
    if (offset.max()>.051 or result["Z"]["rms"]>5.7 or result["G"]["rms"]>11.
            or not np.isfinite(z).all() or result["tread"]["error_m"]>.0001
            or not np.isfinite(above).any() or result["tread"]["under_canopy_m"]<3.45):
        raise ValueError(("Review entry",offset,result["Z"],result["G"],result["tread"]))
    return result


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("model",type=Path)
    ap.add_argument("out",type=Path)
    opt=ap.parse_args()
    doc=test(opt.model)
    dump(opt.out,doc)
    print(doc["roof_corner_error_m"],doc["Z"]["rms"],doc["G"]["rms"],doc["tread"])
