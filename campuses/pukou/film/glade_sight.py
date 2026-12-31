"""First-hit checks through the Bamboo Hill plantings.

Targets are on the 3-D reconstruction. The independent image readings
and fit errors are documented separately in survey/glade_fit.py.
"""
import argparse
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/"survey")]
from align import write_cases
from dining_check import frame
from frame import dump
import dining as d
import rear
import trail


def targets(model):
    s=json.loads((model/"scene.json").read_text())
    parts={r["name"]:r["key"] for r in s["parts"]}
    with np.load(model/"meshes.npz",allow_pickle=False) as v:
        # The outward end of the lettering consists of triangles on
        # x=constant. Use area weights so one large stroke isn't swamped
        # by the small facets of a curved edge.
        k=parts["clinic_east_inscription"]
        q=v[k+"v"][v[k+"f"]].astype(float)
        front=np.max(q[:,:,0])
        q=q[np.min(q[:,:,0],axis=1)>front-.0002]
        A,B,C=q.transpose(1,0,2)
        area=np.abs(np.cross(B-A,C-A)[:,0])
        centres=q.mean(axis=1)
        for i in range(3):
            mask=np.abs(centres[:,2]-(13.742-i*1.408))<.622
            if not np.any(mask):raise ValueError("Missing lettering")
            yield "3-10","glyph"+str(i+1),centres[mask],area[mask],.009
        # Check both small boards on a rectangular grid across the face,
        # including the portions behind lateral stems and posts.
        q=frame(v[parts["hillEdge_notice"]+"v"])
        for tag,index,points in (("2-12","Bend",q[q[:,1]<100.]),
                                 ("3-10","North",q[q[:,1]>100.])):
            x=points[:,0].min()
            y=(points[:,1].max()+points[:,1].min())*.5
            z=points[:,2].max()-.1685
            pts=[d.world(x,y+u,z+w) for u in np.linspace(-.349,.349,31)
                 for w in np.linspace(-.139,.139,13)]
            yield tag,index+"Sign",pts,np.ones(len(pts)),.031
        # Aim at a narrow strip of riser face just below each tread.
        for station,side in (("2-11","South"),("3-10","North")):
            for i,(x,y,z,u,w) in enumerate(trail.stairs(side)[1:-1]):
                pts=[d.world(x+t*u,y+t*w,z-.027) for t in np.linspace(-.92,.92,31)]
                yield station,side+f"{i+1:02d}",pts,np.ones(len(pts)),.069


def test(engine,model):
    rig=[]
    cells=[]
    depths=[]
    for station,key,pts,area,tol in targets(model):
        x,y,z=rear.EYE[station][:3]
        eye=d.world(x,-y,z)
        start=len(rig)
        for point in pts:
            rig.append((None,None,eye,point,35))
            depths.append(np.linalg.norm(np.subtract(point,eye)))
        cells.append((key,slice(start,len(rig)),area,tol))
    mesh=model/"scene.pk4"
    with TemporaryDirectory(dir=model) as tmp:
        path=Path(tmp)/"targets.pk4"
        write_cases(mesh,path,rig)
        data=subprocess.check_output([str(engine),"--depth",str(path)],text=True)
    hits=np.loadtxt(StringIO(data))
    if hits.shape!=(len(rig),7) or not np.isfinite(hits).all():raise ValueError("Invalid depths")
    error=np.abs(hits[:,3]-np.array(depths))
    report={}
    for k,ix,area,tol in cells:
        seen=error[ix]<tol
        report[k]=dict(samples=len(area),seen=int(np.sum(seen)),tolerance_m=tol,
                       fraction=float(area[seen].sum()/area.sum()))
    return dict(sha256=sha256(mesh.read_bytes()).hexdigest(),points=len(rig),targets=report)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("engine",type=Path)
    ap.add_argument("model",type=Path)
    ap.add_argument("out",type=Path)
    opt=ap.parse_args()
    result=test(opt.engine,opt.model)
    dump(opt.out,result)
    print("First-hit rays",result["points"])
    for k,data in result["targets"].items():
        if not k[-2:].isdigit():print(k,round(data["fraction"],4))
    for k in ("South","North"):
        print(k,[v["seen"] for t,v in result["targets"].items() if t.startswith(k) and t[-2:].isdigit()])
