"""Two roof corners shared by the 2-17 and 2 aerials.

Measure each south-west corner with two rays. Remaining corners are
back-projected to that roof plane. See orchard.md for qualifications.
"""
import argparse
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from platform_fit import project,camera_matrix,backproject
from century_fit import point
import orchard_fit as f
import orchard as o


def garden(x,y,scale):
    # 2_l 4224, crop starts at row 2560 before 50% reduction.
    return (o.GARDEN,"left",((1056.-x)*scale,(-224.-y)*scale,1056.*scale))


def observations():
    result={}
    for i,first,uv,other,xy,more in [
        (13,(f.HILL,"left",f.L),(811,610),garden(20,0,.76),(438,333),[(512,345)]),
        (14,(f.HILL,"floor",f.D),(112,895),garden(910,473,1.3),(120,22),
            [(296,48),(265,216),(121,182),(282,122),(326,122)])]:
        p=point(first,uv,other,xy)
        diff=[float(np.linalg.norm(project(camera_matrix(*cam),p)-mark))
              for cam,mark in ((first,uv),(other,xy))]
        result[str(i)]=dict(point_m=p.round(4).tolist(),errors_px=diff,
            outline_hints=backproject(*other,more,2,p[2]).round(3).tolist())
    return result


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("output",type=Path)
    args=ap.parse_args()
    report=observations()
    dump(args.output,report)
    print(report)
