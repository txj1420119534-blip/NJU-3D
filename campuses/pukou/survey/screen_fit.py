"""Cross-check the opposite eave. Measurements in the gate back faces.

Only the near corner and the start of the low ribbon are clearly matched.
Perturb their abscissae to illustrate sensitivity, not a survey tolerance.
"""
from itertools import product
import json
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frontage_fit import stereo,s
from platform_fit import backproject


def fit():
    pairs=(("eave","back",(228.,492.),(262.,392.)),
           ("soffit","back",(230.,513.),(263.,405.)),
           ("ribbon","back",(310.,509.),(304.,402.)))
    base=np.array([0,s.GATE,s.ENTRY])
    out={}
    for name,face,(x,y),(u,v) in pairs:
        pts=stereo(pairs=[(str((i,j)),face,(x+i,y),(u+j,v))
                          for i,j in product((-1,0,1),repeat=2)])
        q=pts["(0, 0)"]
        obs=np.asarray(list(pts.values()))[:,:3]+base
        out[name]=dict(xyz_m=(q[:3]+base).round(3).tolist(),
                       gap_m=round(float(q[3]),3),
                       near_far_y_m=np.round([obs[:,1].max(),obs[:,1].min()],3).tolist())
    # These are silhouettes. The depths are provisional, not pairs.
    def plane(cam,n,uv,y):
        p=backproject(cam,"back",(n*.5,)*3,uv,1,y-s.GATE)+base
        return p.round(3).tolist()
    out["assumed_front"]=plane(s.B,909.,[[442,383],[447,363],[618,363],[700,394]],-484.)
    out["hedge_A"]=plane(s.A,1165.,[[360,512],[742,511],[913,498]],-472.)
    out["hedge_B"]=plane(s.B,909.,[[265,417],[385,417],[570,415],[740,413]],-472.)
    return out


if __name__=="__main__":
    print(json.dumps(fit(),indent=2))
