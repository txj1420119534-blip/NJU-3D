"""Quick image review of every perspective station with the same 3D mesh."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from align import write_cases


def write(root, out, only, geometry=None, compact=False):
    scene=json.loads((root/"scene.json").read_text())
    stage=scene["metadata"].get("works") or {}
    rig=[(k,r["title"],r["eye"],r["target"],r["lens"])
         for k,r in scene["cameras"].items() if not r["ortho"] and k!=stage.get("view")
         and (not only or k in only)]
    if not rig or only and len(rig)!=len(only):
        raise ValueError("Use perspective station names")
    out.mkdir(exist_ok=False,parents=True)
    write_cases(geometry or root/"scene.pk4",out/("rig.pkv" if compact else "rig.pk4"),rig,
                compact=compact)
    (out/"rig.json").write_text(json.dumps(rig,ensure_ascii=False,indent=2))
    (out/"index.txt").write_text("".join(f"v{i:02d}  {key}  {title}\n" for i,(key,title,*_) in enumerate(rig)))
    print(len(rig))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    ap.add_argument("out",type=Path)
    ap.add_argument("--only",nargs="+")
    ap.add_argument("--compact",action="store_true")
    ap.add_argument("--geometry",type=Path,help="use the same cameras on an earlier scene.pk4")
    opt=ap.parse_args()
    write(opt.root,opt.out,opt.only,opt.geometry,opt.compact)
