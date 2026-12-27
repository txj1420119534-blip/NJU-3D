"""Estimate the folded eaves of Jingwen with a plan and two oblique views.

Observations are picked by hand from the architect's floor plan and photos 05
and 10 in the 2021-12-19 aerial series. All camera coordinates are approximate
local model coordinates. Never use this model as engineering survey data.
"""
from math import sin, cos
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares
import shapely as sh

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ground import Site, parser, write

JW = 'w99814435'
PLAN = {2:(154,326), 3:(360,531), 5:(405,457), 6:(475,537), 7:(625,530), 8:(600,447),
        11:(899,602), 13:(947,455), 14:(910,352), 20:(405,71)}
# Picks on a full-frame 1120x840 preview or 780x615 region of the second oblique.
DOOR = ({2:(284,584),3:(432,647),6:(500,628),7:(595,609),11:(776,604)},
        {3:(185,310),6:(260,330),7:(378,381),11:(567,505),13:(703,482)})
CAP = ({2:(283,565),3:(432,644),6:(495,523),7:(593,502),11:(786,539),
        13:(771,476),14:(718,450),20:(411,429)},
       {2:(175,190),3:(185,300),6:(308,150),7:(433,183),11:(621,369),13:(754,355),14:(769,324)})
EXTRA = [('w118862373', [0,1,2,3], [(502,235),(317,320),(426,402),(616,288)], 0.),
         ('w99814425', [0,3,6,9], [(386,87),(334,120),(440,138),(478,102)], 22.7)]
PRIOR = np.array([[-274.74,-201.92,181.9,.541,.279,0.,26.3],
                  [-23.54,-361.79,159.5,.576,-.995,0.,26.3]])
KEYS = list(CAP[0])
GUESS = np.array([9.1,2.4,39.,39.,25.,25.,23.,21.])
# The chosen eaves are rounded to sensible bands, not independently measured.
HEIGHT = {2:7.8,3:1.9,6:40.8,7:40.8,11:25.9,13:25.2,14:23.45,20:16.8}


def fit_plan(site):
    """Register the 10 marks in a 1050 px copy of the plan to the mapped outline."""
    ring = sh.get_coordinates(site.geo[JW].exterior)
    pix, xy = np.asarray(list(PLAN.values())), ring[list(PLAN)]

    def transform(v, uv):
        x, y, a, s = v
        return [x,y]+((np.array(uv)-[405.,457.]) @
                      np.array([[cos(a),sin(a)],[sin(a),-cos(a)]]))*s

    def f(v):
        return (transform(v,pix)-xy).ravel()

    v = least_squares(f,[-258.5,-26.1,0.,50/270],loss='soft_l1').x
    delta = f(v).reshape(-1,2)
    for i in (6,7,8,20):
        ring[i] = transform(v,PLAN[i]).round(1)
    return ring, dict(px_per_m=round(float(1/v[-1]),4), fit_rms_m=rms(delta),
                      residual_m=dict(zip(PLAN,delta.round(3).tolist())),
                      corners_replaced={k:ring[k].tolist() for k in (6,7,8,20)})


def frame(v):
    pos, pitch, yaw, roll, lens = v[:3], *v[3:]
    direction = np.array([sin(yaw)*cos(pitch), cos(yaw)*cos(pitch), -sin(pitch)])
    x = np.array([cos(yaw), -sin(yaw), 0.])
    y = np.cross(direction, x)
    basis = np.array([x*cos(roll)+y*sin(roll), y*cos(roll)-x*sin(roll), direction])
    return pos, basis, lens*1200/36


def project(v, xyz):
    centre, basis, f = frame(v)
    screen = (np.asarray(xyz)-centre) @ basis.T
    return screen[:, :2]/screen[:, 2:]*f + [600.,450.]


def camera(v, tag, crop=(0,0,4000,3000)):
    x,y,w,h = crop
    eye, basis, _ = frame(v)
    return dict(eye=eye.tolist(), aim=(eye+235*basis[-1]).tolist(), lens=float(v[-1]*4000/w),
                roll_rad=float(v[-2]), aspect=w/h, shift=[(x+w/2-2000)/w, (1500-y-h/2)/w],
                label='Jingwen | matched oblique '+tag, crop=list(crop))


def rms(residual):
    return round(float(np.sqrt(np.mean(np.square(residual).sum(axis=1)))), 3)


def measurements(site, ring, i):
    def pixel(p):
        return (np.float64(p)*1200./1120 if i==0 else (np.float64(p)/.6+[2700.,200.])*.3)

    z = site.level[JW]
    ground = [([*ring[k],z],pixel(uv)) for k,uv in DOOR[i].items()]
    if i:
        for key, corners, points, dz in EXTRA:
            geo = sh.get_coordinates(site.geo[key])
            ground += [([*geo[j],site.level[key]+dz],np.float64(pt)*1200/920)
                       for j,pt in zip(corners,points)]
    xyz = np.array([v for v,_ in ground]+[[*ring[k],z] for k in CAP[i]])
    uv = np.array([p for _,p in ground]+[pixel(p) for p in CAP[i].values()])
    return xyz,uv,len(ground)


def fit(site, leave_one_out=True):
    ring, plan = fit_plan(site)
    data = [measurements(site,ring,i) for i in range(2)]

    def residual(i,v,h):
        xyz,uv,n = data[i]
        pts = xyz.copy()
        pts[n:,2] += h[:len(CAP[i])]
        return project(v,pts)-uv

    def objective(t,omit):
        h = t[14:]
        loss = []
        for i,v in enumerate([t[:7],t[7:14]]):
            e = residual(i,v,h)
            if omit and omit[0]==i:
                e = np.delete(e,omit[1],axis=0)
            # Weak airborne position, lens and roll priors. The two cameras
            # share the same lens class; the tower's roof should be nearly flat.
            loss.extend([e.ravel(),(v-PRIOR[i])*[.54,.54,.92,15.,15.,342.,4.]])
        return np.hstack(loss+[[7.*(t[6]-t[13]),6.*(h[2]-h[3])],
                               (h-GUESS)*[1.8,3.1,.6,.6,.6,.6,.6,.7]])

    def solve(init,omit=None):
        return least_squares(objective,init,args=(omit,),loss='soft_l1',f_scale=3.7).x
    v = solve(np.r_[PRIOR.ravel(),GUESS])
    fixed = np.array(list(HEIGHT.values()))
    cameras = {}
    reports = []
    for i,(tag,box) in enumerate([('05',(460,1100,2900,1700)),('10',(2700,200,1300,1025))]):
        p = v[i*7:i*7+7]
        cameras['Jingwen'+tag] = camera(p,tag,box)
        cameras['Air'+tag] = camera(p,tag)
        xyz,uv,n = data[i]
        res = residual(i,p,v[14:])
        rec = dict(frame=tag, score_px_at_width=1200, non_eave_rms_px=rms(res[:n]),
                   roof_fit_rms_px=rms(res[n:]), roof_adopted_rms_px=rms(residual(i,p,fixed)[n:]),
                   image_xy_px=uv.round(3).tolist(), residual_px=res.round(3).tolist())
        if leave_one_out:
            errors = []
            for j in range(len(res)):
                w = solve(v,(i,j))
                errors.append(residual(i,w[7*i:7*i+7],w[14:])[j])
            rec.update(loo_rms_px=rms(errors),
                       loo_max_px=round(float(np.max(np.linalg.norm(errors,axis=1))),3))
        reports.append(rec)
    return cameras, dict(plan=plan, frames=reports, cameras=cameras, source_px=[4000,3000],
                         eave_fit_m=dict(zip(KEYS,v[14:].round(3).tolist())), adopted_m=HEIGHT)


if __name__ == '__main__':
    args = parser(__doc__).parse_args()
    _,report = fit(Site(args.vectors,args.library,args.landmarks,args.base))
    write(args.base/'jingwen.json',report)
    print('Jingwen',report['plan']['fit_rms_m'],report['eave_fit_m'])
    for row in report['frames']:
        print(row['frame'],row['non_eave_rms_px'],row['roof_adopted_rms_px'],row['loo_rms_px'])
