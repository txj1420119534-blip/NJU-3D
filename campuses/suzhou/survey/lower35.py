"""Anchors on the three entrance shades at #35 in two fixed cameras.

The first two points mark ends of the continuous front fascia. The
following two are crest ends. The last three mark overlapping lower edges.
F10 and F12 clarify the order and the openings in the visible steelwork.
"""
import argparse
from pathlib import Path
import json
import sys
import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
from forumfit import project
from tech_frame import TELE,LEAN,CENTER
from conference_frame import STILLS,TILT,LOW_GATE
from photogates import assess

G=np.array([(70.93,286.9),(106.14,269.5),(139.8,271),(170.5,273),(154.5,290.07)])
V=np.array([(2273,1492),(2467,1498.1),(2489,1494),(2511.3,1492),
            (2500,1519.7),(2521.6,1518),(2538,1511)])
PRIOR=np.array([74.,96.,-202.,12.,4.21,6.3,1.77])
SPREAD=[1.71,1.71,1.59,.838,.368,.473,.374]
FIT=[[0,1,3,4],[0,1,3,4,6]]
DRAFT=[74.382,96.764,-209.732,14.285,4.217,2.177,1.672]


def folds(v):
    x,X,y,z,d,a,b=v
    return [(x,y,z),*[(X,y+j*d,z) for j in range(3)],*[(X,y+j*d+a,z-b) for j in range(3)]]


def residuals(v):
    p=folds(v)
    return (project(STILLS[0][3],p[:len(G)],roll=TILT[0])-G,
            project(TELE,p,roll=LEAN)-V)


def solve():
    def cost(v):
        a,b=residuals(v)
        return np.r_[(a[FIT[0]]/[2.4,1.8]).ravel(),(b[FIT[1]]/[2.7,2.1]).ravel(),
                     (v-PRIOR)/SPREAD]
    return least_squares(cost,PRIOR).x


def run(model):
    assert max(abs(solve()-LOW_GATE))<.00001
    views=[STILLS[0],('V195','TechV195',(3840,2160),TELE)]
    def marks(used):
        p=folds(LOW_GATE)
        return [[(f'shade.{j}','forum_zenith',p[j],tuple(point))
                 for j,point in enumerate(source) if (j in chosen)==used]
                for source,chosen in zip([G,V],FIT,strict=True)]
    result=assess(model,views,np.concatenate([t[3] for t in views]),
                  marks(True),marks(False),CENTER,pad=.086,rolls=[TILT[0],LEAN])
    for view,errors,fit in zip(views,residuals(DRAFT),FIT,strict=True):
        d=np.linalg.norm(errors,axis=1)
        result[view[0]]['draft_rms_px']=[round(float(np.sqrt((u**2).mean())),3)
                                        for u in (d[fit],np.delete(d,fit))]
    return result


def validate(r):
    for camera,n,k in [('G19',4,1),('V195',5,2)]:
        u=r[camera]
        assert u['fit']['count']==n and u['other']['count']==k
        assert max(row['snap_m'] for row in u['rows'])<.002
        assert u['fit']['rms_px']<6.8 and u['other']['rms_px']<4.1


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path)
    ap.add_argument('--output',type=Path)
    ap.add_argument('--strict',action='store_true')
    args=ap.parse_args()
    report=run(args.model)
    if args.output:
        with args.output.open('x') as f:json.dump(report,f,indent=2,ensure_ascii=False,allow_nan=False)
    if args.strict:validate(report)
