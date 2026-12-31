"""Numeric observations of the lower terrace and the two parking rows.

All ground-plane coordinates are in the teaching frame, u north and v
west. No external images or site access are needed to reproduce the
calculation. Keep the exposures independent, including the held-out
opposite station, even where the two floor estimates disagree.
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent)]
from platform_fit import backproject,camera_matrix,project
import plaza as p
import yu

# Full face 1_d halved, 1_l and 1_f/b halved from (0,512).
# Ground 1-04 is oriented as in P24, thus 1-04_b looks west.
N=p.AXIS,"under",(656.,656.,656.)
A=p.AXIS,"front",(656.,400.,656.)
C=p.AXIS,"right",(656.,400.,656.)
D=p.AXIS,"left",(656.,400.,656.)
# Halved from (0,1536) on 1-11_r. Nadir is a full face at 1/4.
R=p.AIR,"back",(1056.,288.,1056.)
F=p.AIR,"under",(528.,528.,528.)
x,y,z,g,t,r=yu.ROAD
J=(-y,x,z,g+90.,t,r),"front",(656.,400.,656.)

# Four corners of the yellow cross, the cut in the landing, the foot
# of the tree at the lower edge of the flag garden and the urns.
FRONT=np.array([(555,404.5),(889,408.9),(740,556),(514,588),(974,588),
                (439,481),(421,525),(78,376),(89,382),(988,383),
                (547,385),(888,389),(574,390),(883,395)])+[0,466]
LANDING=np.array([(215,302),(472,305),(482,285),(561,285),(565,319),
                  (865,327),(546,335),(884,337),(485,183)])+[0,466]
NOTCH=[(953,795),(857,786),(852,887),(899,894),(906,838),
       (921,771),(955,432),(960,780)]
FOOT=[(1035,446),(996,754),(1011,424),(982,783),(978,814),
      (970,895),(958,1011),(1020,417),(1028,342),(1008,337)]
NORTH=np.array([(500,365),(525,277),(545,211),(559,168),
                (445,366),(526,167),(912,250),(1052,483),
                (281,486),(392,439),(853,469),(876,150),(927,58)])+[0,568]
WEST=[(344,842),(343.8,912),(343.4,985),(343.1,1058),
      (343.1,1130),(343.1,1202),(343.3,1275)]
EAST=[(900,950),(899,1022),(899.5,1095.5),(899.3,1169),(900.3,1241)]
# From the same camera as EAST. Continue the row a cell at a time.
TAIL=np.array([(410,551),(434,486),(454,432),(472,387),(485,349),
               (498,316),(509,289),(519,264),(527,242),(534,222)])+[0,502]
END=np.array([(901,413),(923,461),(951,522),(1014,413),(1091,522)])+[0,502]
OTHER=np.array([(1048,206),(1090,208),(1133,210),(1175,211),(1217,212),
                (1261,214),(1305,215),(1351,217),(1397,218),(1443,219),
                (1491,221)])+[360,522]
# N and R, in order: two corners of the hatch, two parked car bays,
# three manhole centres, drain grate and curvature of the planted island.
PAIR_N=[(183.5,343),(179.9,796),WEST[0],EAST[0],(962,145),
        (1116,126),(1124,795),(1045,694),(1049,12),(1056,924)]
PAIR_R=np.array([(644,455),(1058,483),(1064,393),(1048,206),(603,176),
                 (608,146),(942,157),(895,170),(548,154),(1015,170)])+[360,522]
LIDS=[(361,149.5),(962,145),(1116,126),(1124,795),(1045,694)]
SWATH=[(1103,725),(1156,724),(1244,722),(1241,417),(505,462),(736,746)]
EAST_BED=np.array([(357,149),(548,154),(568,122),(451,115),
                   (954,89),(994,156),(1015,170)])+[360,522]


def world(data):
    return np.array([p.world(*v) for v in data])


def rectified(view,pixels,level=p.GROUND):
    return backproject(*view,pixels,2,level)


def on_grade(view,pixels,ground):
    pts=rectified(view,pixels)
    for _ in range(9):
        updated=np.array([ground(x,y) for x,y,_ in world(pts)])-p.Z
        pts=np.array([
            rectified(view,pix,h) for pix,h in zip(pixels,updated)])
    return pts


def statistics(points):
    targets=world(points)
    a,b=np.polyfit(np.arange(len(points)),-targets[:,1],1)
    x,y=targets[:,:2].T
    slope,offset=np.polyfit(y+280.,x,1)
    return dict(n=len(x),pitch_m=a,first_y=-b,x_at_280=offset,drift=slope,
                residual_y_m=np.max(abs(-y-a*np.arange(len(y))-b)))


def audit(model):
    from route import terrain_height
    from walks import terrain
    scene=json.loads((model/"scene.json").read_bytes())
    grid=terrain(model,scene)
    # Use the old road's design datum. The targets here are line
    # centres, not a claim about the thickness of a paint layer.
    def grade(x,y):return float(terrain_height(grid,x,y))+.085
    left=on_grade(N,PAIR_N,grade)
    right=on_grade(R,PAIR_R,grade)
    delta=world(right)-world(left)
    if np.linalg.norm(delta[:,:2],axis=1).max()>4.4:raise ValueError("Check station orientations")
    # The left end is partly hidden. Use the bounding pair of visible
    # stones and show both width possibilities without fitting to J.
    def check(first):
        pp=[(first,p.LOWER,p.GROUND),(p.EDGE,p.LOWER,p.GROUND),
            (first,p.EAST,p.MID),(p.EDGE,p.EAST,p.MID)]
        truth=np.array([(444,416),(802,410),(455,390),(794,383)])
        fit=project(camera_matrix(*J),pp)
        return dict(uv=fit,rms_px=np.sqrt(np.mean(np.sum((fit-truth)**2,axis=1))))
    return dict(
        level={"front":rectified(A,FRONT),"mid":rectified(A,LANDING,p.MID),
               "notch_F":rectified(F,NOTCH,p.MID),"foot_F":rectified(F,FOOT),
               "north":rectified(C,NORTH),"east_bed":rectified(R,EAST_BED),
               "lids":rectified(N,LIDS),"repair":rectified(N,SWATH)},
        test_original=check(-6.35),test_proposed=check(-9.797),
        bays=dict(flat_west=statistics(rectified(N,WEST)),flat_east=statistics(rectified(N,EAST)),
                  level_reverse=statistics(rectified(R,OTHER)),
                  west=statistics(on_grade(N,WEST,grade)),
                  east=statistics(np.vstack([on_grade(N,EAST,grade),on_grade(D,TAIL,grade)])),
                  west_end=world(on_grade(D,END,grade)),
                  reverse=statistics(on_grade(R,OTHER,grade))),
        pairs=dict(nadir=world(left),air=world(right),offset=delta,
                   distance_m=np.linalg.norm(delta[:,:2],axis=1),
                   error_px=project(camera_matrix(*R),left)-PAIR_R))


def readable(v):
    if isinstance(v,dict):return {k:readable(r) for k,r in v.items()}
    if isinstance(v,np.ndarray):return np.round(v,5).tolist()
    if isinstance(v,(np.floating,float)):return round(float(v),6)
    return v


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("model",type=Path)
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    data=readable(audit(args.model))
    with args.out.open("x") as stream:json.dump(data,stream,indent=2,allow_nan=False)
    print("Stair edges in holdout",data["test_original"]["rms_px"],data["test_proposed"]["rms_px"])
    print(data["bays"])
    print(data["pairs"]["distance_m"])
