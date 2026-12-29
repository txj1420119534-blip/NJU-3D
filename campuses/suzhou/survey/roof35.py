"""Two parallel saw edges and a transverse folded roof of building 35.

Estimate in the existing V195 gate. Signs of neighbouring roof corners
come from M1/M2. Mixed shadow and eave positions are uncertain by several
pixels. Each second visible summit is withheld from the adjustment.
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
from tech_frame import CENTER,TELE,LEAN
from photogates import assess

SOUTH=[(2597,1462),(2644,1463),(2690,1464),(2737,1465),(2784,1466),
       (2832,1467),(2879,1468),(2927,1471),(2975,1471),(3023,1472),
       (3071,1474),(3119,1476),(3167,1476),(3215,1478)]
NORTH=[(2779,1426),(2827,1429),(2874,1430),(2921,1431),(2969,1432),(3016,1433),
       (3063,1434),(3111,1435),(3159,1437),(3206,1438),(3254,1439),(3302,1440)]
BEAM=[(2541,1441),(2563,1437),(2584,1435),(2606,1432),(2628,1430),(2649,1427),
      (2671,1424),(2692,1421),(2713,1419),(2734,1416),(2754,1414),(2775,1411),
      (2796,1408),(2817,1406)]
TARGETS=(SOUTH,NORTH,BEAM)
from conference_frame import LOW_GATE

# The last low eave abuts the face of the high lantern in F10–12.
# The south corner of the glazed ground floor is well ahead of it.
PRIOR=np.array([99.53,-192.81,4.137,16.83,-174.92,18.88,LOW_GATE[1],
                LOW_GATE[2]+2*LOW_GATE[4]+LOW_GATE[5],4.24,17.65])
DEV=[1.911,2.17,.084,.71,2.285,.73,.43,.23,.21,.573]


def folds(q):
    x,y,p,z,v,h,b,c,k,t=q
    return [[(x+p*j,y,z) for j in range(14)],[(x+p*j,v,h) for j in range(2,14)],
            [(b,c+k*j,t) for j in range(14)]]


def solve():
    def cost(q):
        terms=[(q-PRIOR)/DEV]
        for pts,target,r in zip(folds(q),TARGETS,(1.572,1.731,1.64),strict=True):
            terms.append(((project(TELE,pts,roll=LEAN)-target)[::2]/r).ravel())
        return np.concatenate(terms)
    return least_squares(cost,PRIOR).x


def run(model):
    from conference_frame import FOLDS
    assert max(abs(solve()-FOLDS))<.00003
    def marks(parity):
        return [(f'{i}.{j}',key,p,TARGETS[i][j])
                for i,(key,pts) in enumerate(zip(('forum_south','forum_hall','forum_zenith'),
                                                folds(FOLDS),strict=True))
                for j,p in enumerate(pts) if j%2==parity]
    return assess(model,[('V195','TechV195',(3840,2160),TELE)],np.asarray(TELE),
                  [marks(0)],[marks(1)],CENTER,pad=.164,rolls=[LEAN])['V195']


def validate(r):
    assert r['fit']['count']==r['other']['count']==20
    assert max(row['snap_m'] for row in r['rows'])<.002
    assert r['fit']['rms_px']<1.72 and r['other']['rms_px']<1.79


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
