"""Sight check of the actual offset crops, including the tilted VR faces."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile

import numpy as np

root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/"survey"),str(root/"film"),str(root)]
from framing import probes,HEIGHT,WIDTH
from platform_fit import basis
import humanities

NX,NY=15,11


def rig():
    # The centre ray of each small probe points through a specified
    # location in the cropped sensor. Centre the grid in the cells, not
    # on the boundaries. In particular, do not point a second lens at
    # the building instead of measuring the original off-centre rays.
    directions=dict(l="left",f="front",r="right",b="back")
    for key,(_,face,cam,n,x,y,w,h) in humanities.windows().items():
        if x<0 or y<0 or x+w>n or y+h>n:raise ValueError(("Invalid crop",key))
        e,r,f,u=basis(cam,directions[face])
        for j in range(NY):
            for i in range(NX):
                a=(x+(i+.5)*w/NX)*2./n-1.
                b=(y+(j+.5)*h/NY)*2./n-1.
                yield key,face,e,e+(f+r*a-u*b)*25.,18.


def report(engine,model):
    raw=(model/"scene.json").read_bytes()
    materials=json.loads(raw)["materials"]
    source=model/"scene.pk4"
    rows=list(rig())
    with tempfile.TemporaryDirectory() as d:
        near,depth,ids=probes(engine,source,rows,Path(d))
    def canvas(a):
        return a[:,HEIGHT//2,WIDTH//2].reshape(-1,NY,NX)
    probes_per_view=NX*NY
    views={}
    alerts=[]
    for j,(key,_,eye,_,_) in enumerate(rows[::probes_per_view]):
        z=canvas(depth)[j]
        m=canvas(ids)[j]
        cm=m[NY//2,NX//2]
        nearest=near[j*probes_per_view,0]
        if abs(near[j*probes_per_view:(j+1)*probes_per_view,0]-nearest).max()>.002:
            raise ValueError(("Repeated position",key))
        close=int((z<.8).sum())
        centre=float(z[NY//2,NX//2])
        blocked=nearest<.18 or centre<.52 or close>.11*probes_per_view
        if blocked:alerts.append(key)
        views[key]=dict(eye_m=eye.tolist(),nearest_m=round(float(nearest),5),
                        close=close,centre_m=round(centre,5),
                        material=materials[cm]["name"] if cm>=0 else "sky")
    return dict(scene_sha256=sha256(raw).hexdigest(),grid=[NX,NY],rays=len(rows),
                review=alerts,views=views)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("engine","model","out"):p.add_argument(k,type=Path)
    a=p.parse_args()
    data=report(a.engine,a.model)
    with a.out.open("x") as f:json.dump(data,f,indent=2,allow_nan=False)
    for k in data["review"]:print(k,data["views"][k])
    print(len(data["views"]),"views",data["rays"],"rays",len(data["review"]),"review")
    if data["review"]:raise SystemExit("Inspect the flagged crops")
