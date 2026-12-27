"""Recheck the south-east wraparound lobby of Fang Zhaozhou Gym.

    .venv/bin/python -I campuses/xianlin/registration/gym.py build/gym-poses

The campus datum, 2021 aerial calibration and image credits follow README.md.
No imagery is read. Additional readings of the 2010 image by KrUDSO4
https://commons.wikimedia.org/wiki/File:南大仙林体育馆.jpg (CC BY-SA 3.0)
and the university panorama https://vr.nju.edu.cn/ (xl-3-03, left cube face).
Only image coordinates and measurements are used. The 2010 and 2021 photo
observations retain their respective CC BY-SA 3.0 and 4.0 attributions.
Plan coordinates © OpenStreetMap contributors, ODbL 1.0, see ../survey.
"""
from pathlib import Path
import argparse
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bundle import solve, read_marks
from lake import rotation, write, rms

# Local facade coordinates relative to w99814425 in landmarks/prepare.py.
ORIGIN = np.array([-384.3778107973, -156.1914141759, -3.60])
ANGLE = 0.6138284754962262
C, S = np.cos(ANGLE), np.sin(ANGLE)
BASIS = np.array([[C,S,0.],[-S,C,0.],[0.,0.,1.]])

# Full resolution 4000 x 3000 readings. Three new checkpoints at the roof
# of the lobby are the return, the junction with the red hall and the outer
# corner. The last measurement is on the podium immediately below the return.
AERIAL = {
    'lowSE': {3:[3117.5,1361.35], 7:[3041,2684.2], 10:[2158,638.5]},
    'return': {3:[2962,1529.8], 10:[1841.3,694.1]},
    'junction': {3:[2974.3,1482], 10:[1908.5,675.5]},
    'outer': {3:[3066,1480.2], 10:[1978.9,691]},
    'podium': {3:[2957,1572.5], 10:[1844,731.6]},
    'wall': {3:[2892.4,1491.1], 10:[1841,665]},
    'annex_foot_on_podium': {3:[3104,1416.5], 7:[3020,2750], 10:[2154,690]},
}

VIEWS = {
    'Gym2010': dict(
        size=[3648,2736],
        seed=[165.,-20.,36.,4400.,-1.45,-.23,0.],
        scale=[100.,100.,50.,2000.,.55,.33,.12],
        anchors=[[1092,547],[2524,526],[2638,742],[626,767],[3641,1368],[1008,1216]],
        checks=[[473,1037],[655,1071],[520,1144]],
        lobby_tip=[1162,1076],
        sign=[[681,794],[906,820],[737,792],[737,829]],
        upper=[[210,1492],[618,1441]], lower=[[230,1801],[691,1744]]),
    'GymVR': dict(
        size=[4224,4224],
        seed=[140.,-39.,36.,2112.,-1.34,0.,0.],
        scale=[90.,100.,40.,1.,.55,.012,.01],
        anchors=[[1095,2274],[1916,2255],[2261,2337],[1022,2388],[3079,2611],[1522,2675]],
        checks=[[833,2597],[1023,2607],[972,2663]],
        lobby_tip=[1418,2584],
        sign=[[1060,2403],[1220,2416],[1129,2400],[1129,2421]],
        upper=[[839,2976],[1171,2881]], lower=[[947,3262],[1331,3116]]),
}
ANCHORS = ['gymSW','gymNW','gymNE','gymSE','lowNE','lowSE']
CHECKS = ['return','junction','outer']


def aerial():
    block = solve()
    marks, _ = read_marks()
    result = {}
    for name in ANCHORS[:5] + list(AERIAL):
        obs = (marks[name] if name in marks else
               {i-1:.3*np.array(p) for i,p in AERIAL[name].items()})
        pt, err = block.free_point(obs)
        result[name] = dict(local=(pt-ORIGIN) @ BASIS.T, rms_px=rms(err/.3))
    return result


def rectangle(p):
    x,y,w,h,a = p
    c,s = np.cos(a), np.sin(a)
    return [x,y]+(np.array([[-1,-1],[-1,1],[1,1],[1,-1]])*[w,h]) @ [[c,s],[-s,c]]


def frame(v, q, xyz):
    local = (xyz-q[:3]) @ rotation(q).T
    # Iterates outside the front-facing domain receive a large penalty.
    return local[..., :2]*q[3]/np.maximum(local[..., 2:], 1.) + np.array(v['size'])/2.


def intersect(v, q, pixels, center, normal):
    uv = (np.atleast_2d(pixels)-np.array(v['size'])/2.)/q[3]
    ray = np.column_stack([uv, np.ones(len(uv))]) @ rotation(q)
    t = ((center-q[:3]) @ normal)/(ray @ normal)
    if np.min(t) <= 0:
        raise ValueError('Wrong plane')
    return q[:3]+ray*t[:,None]


def resection(v, anchors, omit=None):
    def err(q):
        delta = (frame(v, q, anchors)-v['anchors'])/5.
        if omit is not None:
            delta = np.delete(delta, omit, axis=0)
        return np.r_[delta.ravel(), (q-v['seed'])/v['scale']]

    fit = least_squares(err, v['seed'], x_scale='jac', loss='soft_l1', f_scale=1.6)
    if not fit.success or np.min((anchors-fit.x[:3]) @ rotation(fit.x)[2]) < 1.:
        raise RuntimeError('Resection failed')
    return fit.x


def run(dst, pad):
    points = aerial()
    controls = np.array([points[k]['local'] for k in ANCHORS])
    check = np.array([points[k]['local'] for k in CHECKS])
    fit = least_squares(lambda p:(rectangle(p)-controls[:4,:2]).ravel(), [-2,-2,32,32,0])
    if not fit.success:
        raise RuntimeError('Roof orientation failed')
    angle = fit.x[4]
    along = np.array([-np.sin(angle),np.cos(angle),0.])
    normal = np.array([np.cos(angle),np.sin(angle),0.])
    se = np.r_[rectangle(fit.x)[3],0.]
    origin = np.r_[ORIGIN[:2],pad]
    report = dict(plate_anchor=ORIGIN[:2], plate_yaw_rad=ANGLE,
                  points=points, roof_center_halfwidth_halfdepth_yaw=fit.x,
                  roof_xy_m=rectangle(fit.x), corner_rms_m=rms(fit.fun.reshape(-1,2)),
                  pad_z_m=pad, photo_fit={},
                  caveats=['只用主馆和附馆六个檐角定姿，玻璃盒三点保留，旧景与全景有年际差别。',
                           '全景为左立方体面，镜头先验为 90°。单应与拼接误差可能在边缘累积。',
                           '台阶踏步按照片估读，垂直基准依赖外场高程，不能替代现场放样。'])
    cameras, projections = {}, {}
    for name,v in VIEWS.items():
        q = resection(v, controls)
        width,height = v['size']

        def plane(uv, level):
            return intersect(v, q, uv, np.array([0.,0.,level]), [0.,0.,1.])

        sign = intersect(v, q, v['sign'], se+.17*normal, normal)
        upper = plane(v['upper'],4.59)
        lower = plane(v['lower'],0.)
        misses = frame(v,q,check)-v['checks']
        held = []
        for i in range(len(controls)):
            trial = resection(v, controls, omit=i)
            held.append(frame(v, trial, controls[i])-v['anchors'][i])
        report['photo_fit'][name] = dict(
            size=v['size'], camera=q, control_rms_px=rms(frame(v,q,controls)-v['anchors']),
            check_rms_px=rms(misses), check_residual_px=misses, leave_corner_out_px=held,
            visible_lobby_top_xyz=plane([*v['checks'],v['lobby_tip']],9.63),
            sign_station_m=(sign-se) @ along, sign_z_m=sign[:,2],
            stair_upper_m=upper, stair_lower_m=lower, stair_edge_width_m=[
                np.linalg.norm(a[0]-a[1]) for a in (upper,lower)])
        xyz = np.vstack([controls,check])
        cameras[name] = dict(eye=q[:3] @ BASIS + origin,
                             aim=(q[:3]+100.*rotation(q)[2]) @ BASIS+origin,
                             lens=q[3]*36./width, aspect=width/height,
                             roll_rad=q[6], shift=[0.,0.], mood='day')
        projections[name] = list(zip(xyz @ BASIS + origin, frame(v,q,xyz)))
        print(name, '3-point lobby check %.2f px' % rms(misses))
    dst.mkdir(parents=True, exist_ok=False)
    for k,val in [('report',report), ('cameras',cameras), ('projection',projections)]:
        write(dst/(k+'.json'), val)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dst', type=Path)
    parser.add_argument('--pad', type=float, default=-3.6,
                        help='Adopted gym ground Z for Blender cameras only')
    args = parser.parse_args()
    run(args.dst, args.pad)
