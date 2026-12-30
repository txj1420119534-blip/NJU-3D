"""Independent readings on the pavement in 3_f, 3_d and 3-03_f.

Intersection with a provisional flat court. In the down face the image top
touches the bottom of the front face. No second fitted pose.
"""
import argparse
import json
from math import radians,sin,cos
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from vault import AIR,EYE,campus,Z

# Pixel centres in the published low cube and the two working crops.
FRONT={
    "west_pier":(440,577),"east_pier":(538,581),
    "bottom_a":(364,593),"bottom_b":(615,603),
    "porch_ramp":(398,596),"east_end":(850,609),
    "park_w":(433,643),"park_e":(782,652),
    "lawn_w":(446,692),"lawn_e":(879,705),
    "palm":(905,712),"corner":(930,803),
    "road_e":(955,653)
}
DOWN={
    "NW":(296,287),"NE":(649,303),"SE":(635,595),"SW":(280,581),
    "top":(473,269),"bottom":(452,604),
    "sidewalk_w":(235,481),"sidewalk_e":(653,536),
    "turn":(744,607),"road":(844,186),"junction":(624,813),
    "east_track":(992,288),"avenue":(499,763)
}
GROUND={
    "rounding":(864,679),"road":(1108,510),"hedge":(543,638),
    "west_curb":(87,615),"far_palm":(899,388)
}


def axes(cam):
    x,s,z,yaw,pitch,roll=campus(cam,legacy=True)
    h,p,r=map(radians,(yaw,pitch,roll))
    f=np.array([sin(h)*cos(p),cos(h)*cos(p),sin(p)])
    right=np.array([cos(h),-sin(h),0])
    up=np.cross(right,f)
    return np.array([x,-s,z]),f,right*cos(r)+up*sin(r),up*cos(r)-right*sin(r)


def level(cam,readings,cx,cy,focal,down=False):
    eye,f,right,up=axes(cam)
    if down:f,up=-up,f
    out={}
    for name,(u,v) in readings.items():
        ray=f+right*((u-cx)/focal)+up*((cy-v)/focal)
        if ray[2]>=0:raise ValueError(name)
        x,y,_=eye+ray*((Z-eye[2])/ray[2])
        out[name]=[round(float(x),3),round(float(y),3)]
    return out


def estimates():
    return {"3_f":level(AIR,FRONT,416.,-96.,1056.),
            "3_d":level(AIR,DOWN,512.,512.,512.,True),
            "3-03_f":level(EYE,GROUND,384.,384.,960.)}


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    sites=estimates()
    with args.out.open("x") as f:json.dump(sites,f,indent=2)
    for name,values in sites.items():print(name,values)
