"""Ray tests across the 23 observed nosings in the assembled scene.

These are positions on the model (3-11 left). Counts never replace
comparison with the hand-read pixel positions in ridge_steps_fit.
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
import gables
import ridge_steps as r
from platform_fit import basis


def check(engine,model):
    eye=basis(gables.COURTS,"left")[0]
    rig=[]
    depth=[]
    for x,y,z,a in r.flight()[r.UPPER:r.UPPER+r.VISIBLE]:
        c,s=np.cos(a),np.sin(a)
        for d in np.linspace(-.716,.716,31):
            aim=np.array([x-.071*c-d*s,y-.071*s+d*c,z])
            rig.append((None,None,eye,aim,35))
            depth.append(np.linalg.norm(eye-aim))
    mesh=model/"scene.pk4"
    with tempfile.TemporaryDirectory(dir=model) as t:
        tmp=Path(t)/"rays.pk4"
        write_cases(mesh,tmp,rig)
        result=subprocess.check_output([str(engine),"--depth",str(tmp)],text=True)
    hits=np.loadtxt(StringIO(result))
    if hits.shape!=(len(depth),7) or not np.isfinite(hits).all():raise ValueError("Invalid raycast")
    deficit=(np.asarray(depth)-hits[:,3]).reshape(r.VISIBLE,31)
    clear=np.abs(deficit)<.023
    counts=clear.sum(axis=1)
    return dict(scene=sha256(mesh.read_bytes()).hexdigest(),origin=eye.tolist(),
                samples=int(clear.size),seen=int(clear.sum()),counts=counts.tolist(),
                half_visible=int((counts>=16).sum()),some_visible=int((counts>0).sum()))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("engine",type=Path)
    ap.add_argument("model",type=Path)
    ap.add_argument("report",type=Path)
    args=ap.parse_args()
    stats=check(args.engine,args.model)
    dump(args.report,stats)
    print(stats)
