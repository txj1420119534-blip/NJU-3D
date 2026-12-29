"""Fixed views corresponding to independent Pukou photographs and VR faces.

No photographic assets are required or embedded. A 'back' view preserves
the same cube's pitch and roll. Never silently fit it as a separate pose.
"""
from pathlib import Path
from math import sin,cos,radians
import argparse
import sys
import json

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/"survey")]
from align import write_cases
from forecourt import PHOTO,VANTAGE


def pose(key,camera,back=False,width=640):
    x,south,z,h,p,r,*f=camera
    u,v=radians(h),radians(p)
    eye=(x,-south,z)
    forward=(cos(v)*sin(u),cos(v)*cos(u),sin(v))
    signed=-1 if back else 1
    aim=[x+signed*35*d for x,d in zip(eye,forward)]
    lens=(f[0] if f else width*.5)*36/width
    return (key,key,eye,aim,lens),signed*radians(r)


SECTIONS={
    "hall":((640,640),[pose("1-18_f",VANTAGE),pose("1-18_b",VANTAGE,True)]),
    "terrace":((1280,720),[pose("NJU421611",PHOTO,width=1280)])
}


def write(source,out,key):
    size,views=SECTIONS[key]
    out.mkdir(parents=True,exist_ok=False)
    rig,roll=zip(*views)
    write_cases(source,out/"rig.pk4",rig,roll)
    (out/"rig.json").write_text(json.dumps(dict(size=size,cameras=rig,roll_radians=roll),
                                         indent=2,ensure_ascii=False))
    print(*size,len(rig))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("source",type=Path)
    ap.add_argument("out",type=Path)
    ap.add_argument("name",choices=SECTIONS)
    opt=ap.parse_args()
    write(opt.source,opt.out,opt.name)
