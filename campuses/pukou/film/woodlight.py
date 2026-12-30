"""Visibility of a reconstructed strip across the thirty stone treads.

Keeps the entire expanded scene present, including instanced branches.
The target grid is in the model. Observed positions have separate checks
in survey/ridge_fit.py. There is no guarantee of unobstructed edges.
"""
from pathlib import Path
from io import StringIO
from hashlib import sha256
import tempfile
import subprocess
import argparse
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/"survey")]
from align import write_cases
from frame import dump
import orchard
import ridge


def check(engine,model,work):
    x,y,z=orchard.GARDEN[:3]
    eye=np.array([x,-y,z])
    rig=[]
    depth=[]
    for x,y,z,az,dz,treads,w in ridge.FLIGHTS:
        u=0.
        for i,go in enumerate(treads):
            d=u+.772*go
            for v in np.linspace(-1.346,1.346,17):
                q=np.array([x+d*ridge.S+v*ridge.C,y+d*ridge.C-v*ridge.S,z+dz*(i+1)])
                rig.append((None,None,eye,q,35))
                depth.append(np.linalg.norm(eye-q))
            u+=go
    mesh=model/"scene.pk4"
    with tempfile.TemporaryDirectory(dir=work) as t:
        tmp=Path(t)/"rays.pk4"
        write_cases(mesh,tmp,rig)
        result=subprocess.check_output([str(engine),"--depth",str(tmp)],text=True)
    hits=np.loadtxt(StringIO(result))
    if hits.shape!=(len(depth),7) or not np.isfinite(hits).all():raise ValueError("Invalid raycast")
    deficit=(np.asarray(depth)-hits[:,3]).reshape(30,17)
    clear=np.abs(deficit)<.023
    return dict(scene=sha256(mesh.read_bytes()).hexdigest(),origin=eye.tolist(),
                samples=int(clear.size),seen=int(clear.sum()),counts=clear.sum(axis=1).tolist(),
                missing_depths_m=np.where(clear,0,deficit).round(3).tolist())


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("engine",type=Path)
    ap.add_argument("model",type=Path)
    ap.add_argument("report",type=Path)
    args=ap.parse_args()
    stats=check(args.engine,args.model,args.report.parent)
    dump(args.report,stats)
    print(stats["seen"],"/",stats["samples"],stats["counts"])
