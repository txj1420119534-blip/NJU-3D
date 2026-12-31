"""Photographic checks on the T junction and Yuhui service road.

Only image measurements are recorded. Pixel coordinates on faces of
side 640 or 1024 are read from the top left. See notes/aisle.md for orientation
and the one larger crop. The estimated eye is not an absolute control.
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent)]
from platform_fit import project,backproject,camera_matrix
import aster
import stations as st
import yu
import yu_drive as d
from avenue_cross import windows

V=(320.,320.,320.)
# Western edge of the block, east and west gate tower caps, two ends
# of the south roof, and the foot of the star seen from the south.
OBS=(
    ("front",[yu.world(yu.WEST,yu.INNER,yu.TOP)],[(512.5,184.)],2.6),
    ("back",[(s*12.,st.GATE,st.TOP+st.ENTRY) for s in (1,-1)],
     [(279.5,277.),(367.5,276.)],1.78),
    ("right",[yu.world(u,yu.OUTER,yu.LOW) for u in (yu.SOUTH,yu.END)],
     [(241.,207.5),(279.5,253.5)],4.),
    ("front",[(aster.X,aster.Y,aster.Z)],[(324.2,326.2)],2.65),
)
# 1-05 front. Nine independent picks on the edges of the paved strip.
W=(512.,512.,512.)
PAD=np.array([(296,142),(274,181),(411,141),(525,149),(545,204),
              (705,159),(652,210),(807,166),(807,222)])+[0,680]
NEAR=(0,2,3,5,7)
FAR=(1,4,6,8)
# On 4224 x 4224 from (1024,1536), scale by 3/8 before reading.
DETAIL=(1088*.375,576*.375,2112*.375)
CORNERS=[(80,697),(110,695),(252,516),(263,694),(385,703),(512,712),
         (684,703),(308,675),(219,653),(235,644),(114,574)]


def projected(t):
    return [project(camera_matrix(t,side,V),np.array(xyz))-uv
            for side,xyz,uv,_ in OBS]


def residual(t):
    out=np.concatenate([delta.ravel()/row[3] for delta,row in zip(projected(t),OBS)])
    # Weak priors on the central seam, roll and eye level. Use the old
    # estimate for the crossfall, independent of the rebuilt mesh.
    z=-3.55-.017978*(t[1]-279)+.085+1.66
    return np.r_[out,(t[0]-.709)/2.,(t[5]-.12),(t[2]-z)/.16]


def survey():
    opt=least_squares(residual,[.6,308.94,-2.216,-.4,.83,.12])
    t=opt.x
    if not opt.success or max(abs(t-windows()["AisleTF"][2]))>1.e-5:
        raise ValueError(("Station drift",t))
    errors=np.vstack(projected(t))
    # The opposite hedge is held out of the fit. The ground is an
    # assumed plane tilted towards the south gate.
    def bench(face,picks):
        xyz=backproject(t,face,V,picks,2,-3.965)
        for _ in range(9):
            xyz=np.array([backproject(t,face,V,uv,2,-3.465+min(0.,.017978*(y+279.)))
                          for uv,(_,y,_) in zip(picks,xyz)])
        return np.c_[picks,xyz].round(4).tolist()
    def points(dims,points,z):
        return backproject(yu.PARK,"front",dims,points,2,z-yu.Z)
    pad=points(W,PAD,d.ROAD)
    near=pad[list(NEAR),1]
    far=pad[list(FAR),1]
    error=np.r_[near-d.NORTH,far-d.SOUTH]
    old=np.r_[near+41.326,far+47.33]
    delta=points(W,PAD,d.ROAD+.5)-pad
    south=points(DETAIL,CORNERS,d.ROAD)
    return dict(station=t.round(7).tolist(),rms_px=round(float(np.sqrt((errors**2).sum()/len(errors))),4),
                offsets_px=errors.round(3).tolist(),
                held_right=bench("right",[(280,361),(213,362),(307,361),(86,360)]),
                unfit_left=bench("left",[(173,340),(512,349)]),
                front_pad_local=pad.round(3).tolist(),apron_local=south.round(3).tolist(),
                front_pad_world=np.array([yu.world(*x) for x in pad]).round(3).tolist(),
                width_m=round(float(near.mean()-far.mean()),4),
                model_edge_before_rms_m=round(float(np.sqrt(np.mean(old**2))),4),
                model_edge_rms_m=round(float(np.sqrt(np.mean(error**2))),4),
                max_shift_for_half_m=round(float(np.linalg.norm(delta[:,:2],axis=1).max()),4))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("out",type=Path)
    result=survey()
    with ap.parse_args().out.open("x") as f:json.dump(result,f,indent=2,allow_nan=False)
    for k,v in result.items():
        if k not in ("front_pad_local","apron_local","front_pad_world"):print(k,v)
