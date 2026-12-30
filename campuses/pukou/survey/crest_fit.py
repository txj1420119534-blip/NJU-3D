"""Stereo reconstruction of the planted shield. No photographic textures.

Use the same northeast foot in each camera to estimate a *local* shift.
The two panoramas are not assumed to have the same absolute registration.
Compare against free point fits and held-out mast heights.
"""
import argparse
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from backcourt_fit import crop
from banks_fit import stats
from frame import dump
from platform_fit import camera_matrix,project
import fields as f
import crest as c
import gables
import upper

# 3-12 front and 3-11 right. Enlarged crops, not source pixels.
ih=crop(gables.WINTER,"front",8704,4608+741/.61,4608+336/.61,.61*1.84)
ic=crop(gables.COURTS,"right",8704,1024+435/.63,4608+146/.63,.63*1.61)
WINTER=np.array([(385,86),(418,90),(456,95),(395,98),(432,103),(624,121),(661,127),(697,134),(630,132),(665,142),(519,87),(591,97),(489,112),(557,127),(513,134)])
COURT=np.array([(254,132),(305,123),(361,117),(303,135),(348,130),(589,92),(636,88),(686,84),(624,103),(668,99),(406,92),(512,77),(442,125),(539,118),(498,141)])
se=crop(upper.WEST,"front",4224,1536+1568,3072+297,.88)
s35=crop(upper.WEST,"floor",8448,2048+113/.66,3072+67/.66,.66*1.47)
e35=crop(gables.GYM,"right",8448,512+162/.93,4608+514/.93,.93*1.19)
w35=crop(upper.WEST,"front",8448,3072+419/.81,6656+258/.81,.81*1.25)

CAMS=(ih,ic)
PICKS=np.array([WINTER,COURT],float)
FOOT=np.array([(776.,296.),(1099.,183.)])
# Foot to hub. Down-looking SW also constrains the horizontal component.
# 3-05 NE and 3-12 NE withheld from the height fit.
TOWERS=[("3-05_d",s35,0,(299.,222.),(127.,144.)),
        ("3_r",e35,3,(128.,426.),(129.,110.)),
        ("3-05_f NW",w35,1,(129.,403.),(128.,97.)),
        ("3-05_f NE",se,3,(329.,504.),(330.,351.)),
        ("3-12_f",ih,3,(776.,296.),(780.,111.))]


def view(cam,pts):
    return project(camera_matrix(*cam),pts)


def offset():
    foot=(*f.oval(*f.MASTS[-1]),f.Z)
    return np.array([view(cam,[foot])[0] for cam in CAMS])-FOOT


def tie(target):
    def one(points):
        def cost(q):
            return np.ravel([view(cam,[q])[0]-p for cam,p in zip(CAMS,points)])
        fit=least_squares(cost,[-235.,311.,4.8])
        return [*fit.x,float(np.linalg.norm(fit.fun))]
    a=np.array([one(pts) for pts in target.transpose(1,0,2)])
    return dict(xyz_and_norm=a.tolist(),z_m=float(np.median(a[:10,2])),
                median_norm_px=float(np.median(a[:,3])),norm_px=stats(a[:,3]))


def heads(h=c.HUB):
    m=[]
    for name,cam,k,foot,top in TOWERS:
        x,y=f.oval(*f.MASTS[k])
        def cost(v):
            a,b=view(cam,[(x,y,f.Z),(x,y,f.Z+v[0])])
            return (b-a)-(np.array(top)-foot)
        height=least_squares(cost,[11.]).x[0]
        m.append(dict(view=name,rise_m=float(height),err_px=cost([h]).tolist()))
    measured=np.array([row["rise_m"] for row in m])
    return dict(views=m,fit_m=float(np.median(measured[:3])),
                held_m=stats(measured[3:]-h),prior_m=stats(measured-19.41))


def report():
    delta=offset()
    target=PICKS+delta[:,None,:]
    def cost(p):
        return (np.array([view(camera,c.world(p)) for camera in CAMS])-target).ravel()
    seed=[.965,.108,.032,76.47,1.557,.033,78.25,74.,72.92,3.41,.375]
    sol=least_squares(cost,seed)
    gaps=np.linalg.norm(cost(c.CONTROLS).reshape((2,15,2)),axis=2)
    lamps=heads()
    if (np.max(abs(sol.x-c.CONTROLS))>.00002 or gaps.max()>8.3 or
            lamps["held_m"]["maximum"]>.42 or abs(c.HUB-lamps["fit_m"])>.18):
        raise ValueError((sol.x.tolist(),gaps.tolist(),lamps))
    return dict(fit=sol.x.tolist(),local_correction_px=delta.tolist(),raw=tie(PICKS),
                adjusted=tie(target),symmetry_px=stats(gaps),per_view_px=gaps.tolist(),
                xyz=c.world(),lamps=lamps)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("report",type=Path)
    args=parser.parse_args()
    answer=report()
    dump(args.report,answer)
    print(answer["symmetry_px"],answer["lamps"])
