"""Conditional estimate of the low north return at building 21.

The pale rim in G18 is interrupted by a tree and the court fence. Test
the hypothesis that it is the closest horizontal lip over the pond.
These seven samples were used together and are not independent checks.
"""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
from tech_frame import VIEWS,ROLLS
from forumfit import project
from geometry import read_model

EDGE=np.array([(761.5,432.5),(765.5,433.),(769.5,433.),(773.5,432.5),
               (777.5,432.),(785.5,432.),(789.5,432.)])


def errors(ab):
    u=project(VIEWS[0][-1],ab,roll=ROLLS[0])
    assert u[0,0]<EDGE[0,0]<EDGE[-1,0]<u[1,0]
    return np.interp(EDGE[:,0],*u.T)-EDGE[:,1]


def fit(y=31.92):
    def residual(t):
        return errors([(-82.334,y,t[0]),(-94.115,y,t[0])])
    return least_squares(residual,[7.8]).x[0]


def run(model):
    from tech_west import EAVE
    meta,read=read_model(model)
    v,_,_,_=read(next(p for p in meta['parts'] if p['key']=='tech_west'))
    edge=v[(abs(v[:,1]-31.92)<.001)&(abs(abs(v[:,2]-EAVE)-.129)<.001)]
    corners=np.unique(edge.astype(float),axis=0)
    assert len(corners)==4
    points=corners.reshape(2,2,3).mean(1)[::-1]
    err=errors(points)
    old=errors([[x,y,11.684529] for x,y,_ in points])
    return dict(measured=int(len(EDGE)),picks=EDGE.tolist(),edge=points.round(3).tolist(),
                fit_m=round(float(fit()),6),height_if_y30_or33_m=[round(float(fit(y)),3) for y in (30.,33.)],
                dy_px=err.round(2).tolist(),rms_px=round(float(np.mean(err**2)**.5),3),
                high_roof_rms_px=round(float(np.mean(old**2)**.5),3))


def validate(r):
    assert r['measured']==7 and r['rms_px']<.58
    assert max(abs(row[2]-r['fit_m']) for row in r['edge'])<.002


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('model',type=Path)
    parser.add_argument('--strict',action='store_true')
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    report=run(args.model)
    print(report)
    if args.output:
        with args.output.open('x') as f:json.dump(report,f,indent=2,allow_nan=False)
    if args.strict:validate(report)
