"""Render two South Gate stations, with exactly opposite views at B."""
from pathlib import Path
import sys
import argparse
from math import radians, sin, cos
import json

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'survey'),str(HERE)]
from stations import A, B, GATE, ENTRY
from align import write_cases


def pose(name, label, camera, sign=1):
    x,south,z,heading,pitch,roll=camera
    a,p=radians(heading),radians(pitch)
    eye=[x, GATE-south, ENTRY+z]
    direction=[cos(p)*sin(a), cos(p)*cos(a), sin(p)]
    target=[e+sign*32*d for e,d in zip(eye,direction)]
    return (name,label,eye,target,18),sign*radians(roll)


def write(source,out):
    out.mkdir(parents=True,exist_ok=False)
    views=[pose("1-01_f","学府路 · 转角",A),
           pose("1-12_f","南一门 · 门塔",B),
           pose("1-12_b","校名石 · 北侧",B,-1)]
    rig,roll=zip(*views)
    write_cases(source,out/'rig.pk4',rig,roll)
    (out/'rig.json').write_text(json.dumps(dict(cameras=rig,roll_radians=roll),indent=2,ensure_ascii=False))
    print(len(rig))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('source',type=Path)
    parser.add_argument('out',type=Path)
    args=parser.parse_args()
    write(args.source,args.out)
