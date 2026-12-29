"""Spot cameras hidden in geometry. No automatic changes to survey stations."""
import argparse
import json
from math import dist, hypot
from pathlib import Path
import subprocess
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from align import write_cases


def assess(root, engine, out, only):
    out.mkdir(parents=True,exist_ok=False)
    model=json.loads((root/"scene.json").read_text())
    rig=[]; meta=[]
    for key,camera in model["cameras"].items():
        if camera["ortho"] or only and key not in only:continue
        x,y,z=camera["eye"]
        a,b,c=camera["target"]
        length=hypot(b-y,a-x)
        for offset in (0,-2,2,-4,4,-6,6,-9,9,-12,12):
            u=x+offset*(b-y)/length;v=y-offset*(a-x)/length
            eye=[round(u,3),round(v,3),z]
            rig.append((key,camera["title"],eye,camera["target"],camera["lens"]))
            meta.append((key,eye,offset,dist(eye,camera["target"])))
    if not rig:raise ValueError("Use perspective cameras")
    path=out/"sight.pk4"
    source=root/"scene.pk4"
    if not source.exists():source=root.parent/"scene.pk4"
    write_cases(source,path,rig)
    payload=subprocess.check_output([str(engine),"--depth",str(path)],text=True)
    lines=payload.splitlines()
    if len(lines)!=len(meta):raise ValueError("Pose count")
    groups={}
    for (key,eye,offset,goal),line in zip(meta,lines):
        _,near,material,center,cover,_,_=map(float,line.split())
        # Low ratios also occur at the intended podium, curtain wall and trees.
        quality=min(1.,center/goal)*min(1.,near/.82)*(1.-cover)
        score=quality-.024*abs(offset)
        groups.setdefault(key,[]).append(dict(eye=eye,offset=offset,goal_m=round(goal,4),
                                             nearest_m=near,material_id=int(material),center_m=center,
                                             near_cover=cover,score=round(score,4)))
    for key,rows in groups.items():
        if rows[0]["score"]>=.51:continue
        best=max(rows,key=lambda v:v["score"])
        print(key,round(rows[0]["center_m"],3),"/",round(rows[0]["goal_m"],3),
              "nearest",rows[0]["nearest_m"],"alt",best["eye"],best["score"])
    (out/"sight.json").write_text(json.dumps(groups,ensure_ascii=False,indent=1))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path)
    p.add_argument("engine",type=Path)
    p.add_argument("out",type=Path)
    p.add_argument("--only",nargs="+")
    a=p.parse_args()
    assess(a.root,a.engine,a.out,a.only)
