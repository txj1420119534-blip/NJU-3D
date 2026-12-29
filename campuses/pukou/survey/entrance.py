"""Fit South Gate from two stations on the same line, including a reverse face.

Image-space readings only, no photographic assets. Units are conditional on
the assumed 24 m distance between the axes of the two towers. The cubemap
has ideal focal length 320 pixels at 640 px. Euler angles describe the
orientation of the *whole* head, including the view on the back of the island.
"""
import argparse
import sys
import json
from math import pi, radians, sin, cos
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
import stations as survey


# Positive distances measure south from the tower centreline. The camera
# principal point is fixed. Keep the three views coupled, not three homographies.
NAMES = ("ax ay az ah ap ar bx by bz bh bp br "
         "island_south radius tower_top crown_width stone_length "
         "stone_stand stone_top half_base half_cap gap").split()
OLD = [0, 46, 1.78, 0, 0, 0, 0, 22, 1.61, 0, 0, 0,
       34.5, 6.8, 12.455, 4.96, 7.94, .384, 1.808, .24, .24, (2.44-.24)*np.sqrt(3)-3.97]
SEED = [-.55, 47.6, 1.7, 0, -2, 1.5, .4, 24, 1.66, 1.4, -.4, 1,
        36, 6.3, 12.5, 4.4, 8.65, .37, 1.84, .38, .18, .08]


def project(camera, xyz, reverse=False):
    x, south, z, yaw, pitch, roll = camera
    h, p, r = map(radians, (yaw, pitch, roll))
    axis = np.array([sin(h)*cos(p), cos(h)*cos(p), sin(p)])
    right = np.array([cos(h), -sin(h), 0])
    up = np.cross(right, axis)
    du, dv = right*cos(r) + up*sin(r), up*cos(r) - right*sin(r)
    xyz = np.asarray(xyz) - (x, -south, z)
    screen = np.stack([xyz@du, (-1 if not reverse else 1)*(xyz@dv)], axis=-1)
    return 320 + 320*screen/(xyz@axis)[..., None]


def corners(params, face):
    """Projected trapezoid on the outward face and two starting corners."""
    length, z0, z1, rb, rt, gap = params
    a = pi/3 + face*2*pi/3
    # Shift the wall outwards so that neighbouring INSIDE ends nearly meet.
    d = (length * .5 + gap) / np.sqrt(3) + rb
    return [(u*cos(a) - v*sin(a), u*sin(a) + v*cos(a), z)
            for z, t in ((z0, rb), (z1, rt))
            for u, v in ((-length*.5, -d-t), (length*.5, -d-t),
                         (-length*.5, -d+rb), (length*.5, -d+rb))]


def points(params, old=False):
    a, b = params[:6], params[6:12]
    south, radius, top, w = params[12:16]
    out = []
    def read(name, predicted, observed, sigma=2., test=False):
        for i, (x, y) in enumerate(zip(np.ravel(predicted), np.ravel(observed))):
            if y is not None:
                out.append((name+'.'+str(i), float(x), float(y), sigma, test))

    for label, cam, top_uv, plaques in (
        ('1-01', a, [(226,226), (255,227), (395,232), (424,232)], [(240,242),(409,247)]),
        ('1-12', b, [(94,151), (157,152), (454,160), (511,161)], [(125,184),(479,192)])):
        roof = [(s*12+t*w/2, -w/2, top) for s in (-1, 1) for t in (-1, 1)]
        read(label+'.cornice', project(cam,roof), top_uv, 2.4)
        read(label+'.shields', project(cam,[(s*12,-2.14 if old else -1.80,10.375 if old else 10.28) for s in (-1,1)]),
             plaques, 3., test=True)
    front=-2.3 if old else -1.93
    read('1-12.base', project(b,[(-12,front,.1),(12,front,.1)]), [(127,332),(479,339)], 3.)
    for name, cam, back, limits in [('1-01',a,False,(108,570,415)),('1-12',b,True,(139,471,377))]:
        t = np.linspace(0,2*pi,1001)
        curb = np.column_stack((radius*np.cos(t),radius*np.sin(t)-south,0*t+(.242 if old else .217)))
        x,y = project(cam,curb,back).T
        read(name+'.curb',(x.min(),x.max(),y.max()),limits,2.)
    for face, name, target, indices in (
        (0,'east', [(372,377),(446,344),(366,307),(443,308),(347,376)], [0,1,4,5,2]),
        (2,'west', [(216,336),(319,378),(218,301),(325,305),(342,376)], [0,1,4,5,3]),
        (1,'rear', [(178,351),(435,350),(181,313),(433,311)], [0,1,4,5])):
        xyz = np.array(corners(params[16:], face)) - (0,south,0)
        uv = project(b if face==1 else a,xyz,face==1)
        read('stone.'+name,uv[indices],target,2.7)
    return out


def estimate(old=False):
    def loss(v):
        if old:
            v=np.r_[v,OLD[12:]]
        errors = [(x-y)/sigma for _,x,y,sigma,test in points(v,old) if not test]
        # Weak metric priors. Do not treat tower separation or eye level as a survey.
        return np.r_[errors,(v[2]-1.72)/.14,(v[8]-1.72)/.14,
                     (v[14]-12.66)/.81,(v[15]-4.6)/.51,(v[-1]-.065)/.048]
    lim = ([-3,40,1.35,-9,-7,-6,-3,18,1.35,-9,-7,-6,28,4,9,3.5,6,.17,1.36,.16,.10,.012],
           [3,56,2.20,9,7,6,3,30,2.20,9,7,6,42,9,15,5.4,11,.81,2.56,.61,.35,.36])
    start=SEED[:12] if old else SEED
    if old:
        lim=(lim[0][:12],lim[1][:12])
    result=least_squares(loss,start,bounds=lim,loss='soft_l1',f_scale=1.7)
    if not result.success:raise ValueError(result.message)
    return np.r_[result.x,OLD[12:]] if old else result.x


def report(v,old=False):
    samples=points(v,old)
    out={}
    for test in (False,True):
        residuals={k:round(x-y,3) for k,x,y,_,excluded in samples if excluded==test}
        rms=np.sqrt(np.mean(np.square(list(residuals.values()))))
        out['shields' if test else 'observed']=dict(rms_component_px=round(float(rms),4),
                                                    residual_px=residuals)
    return dict(parameters=dict(zip(NAMES,np.round(v,6).tolist())),**out)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('report',type=Path)
    opt=ap.parse_args()
    v=estimate()
    print(dict(zip(NAMES,np.round(v,4).tolist())))
    model=[*survey.A,*survey.B,survey.SOUTH,survey.RADIUS,survey.TOP,survey.EAVE,*survey.SLAB]
    results={'station':'1-01_f, 1-12_f, 1-12_b / 640 px / 90 deg',
             'assumed_tower_spacing_m':24, 'P16_initial':report(OLD,True),
             'P16_refitted_pose': report(estimate(old=True),True),
             'P16_at_new_pose': report([*model[:12],*OLD[12:]],True),
             'fit':report(v), 'rounded_model':report(model)}
    with opt.report.open('x') as f:json.dump(results,f,indent=2)
    for tag,r in list(results.items())[2:]:
        print(tag,*(r[k]['rms_component_px'] for k in ('observed','shields')))
