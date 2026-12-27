"""Relative dimensions from the north pass, then two independent checks south."""
from __future__ import annotations

import csv
import numpy as np
from scipy.optimize import least_squares

from solve import HERE, NAMES, intersect, project, ray


# Bottom edge of each balcony: left X, right X, nearest Y. Top slab first.
BALCONY = np.array([
    [[305.8, 634.4, 529.2], [310., 635.4, 567.2], [313.8, 637.3, 603.2], [317.2, 638.7, 636.7]],
    [[269.7, 590., 527.6], [274., 591., 565.1], [278., 593.5, 600.9], [281., 595., 634.8]],
    [[235.9, 529., 514.3], [240.8, 530.1, 551.0], [243.7, 532.9, 586.7], [247.4, 534.7, 618.5]]])
CROWN = np.array([[398., 407.8, 385., 416.2], [395., 407., 383., 417.],
                  [380.7, 399.5, 375.8, 414.]])
COLLAR = np.array([[479., 488., 435., 494.], [476.5, 487.5, 433., 494.5],
                   [458., 475., 421., 491.5]])
# Distant summit near (690,-842) from raw GLO-30-F minus the 16.149 m reference.
# Not a bare-earth target. Readings are approximate, with a low-contrast crown.
RIDGE = np.array([690.16, -841.80, 134.96])
SKY = np.array([[525.5, 49.], [585., 49.], [768., 49.]])
PLOT = np.array([
    [[768., 646.], [723., 648.], [650., 644.]],
    [[782., 651.], [739., 653.], [666., 649.]],
    [[770., 677.], [721., 678.], [643., 672.]],
    [[754., 671.], [707., 671.], [630., 665.]],
    [[718., 723.], [664., 723.], [574., 715.]]])


def free_points(poses, readings, seed):
    points, residual = [], []
    for uv in readings:
        def fun(xyz):
            return (np.array([project(p, xyz) for p in poses])-uv).ravel()
        result = least_squares(fun, seed)
        points.append(result.x)
        residual.append(result.fun.reshape(-1, 2))
    return np.array(points), np.array(residual)


def profile(poses, points):
    """Project a common-radius deck around the three vertical drum centres."""
    t = np.linspace(0., 2*np.pi, 200, endpoint=False)
    unit = np.c_[np.cos(t), np.sin(t)]

    def calc(x):
        xyz = np.empty((4, 3, len(unit), 3))
        xyz[..., :2] = points[None, :3, None, :2]+unit*x[0]
        xyz[..., 2] = x[1:, None, None]
        obs = []
        for pose in poses:
            q = project(pose, xyz)
            obs.append(np.stack([q[..., 0].min((1, 2)), q[..., 0].max((1, 2)),
                                 q[..., 1].max((1, 2))], axis=1))
        return np.array(obs)-BALCONY

    x = least_squares(lambda x: calc(x).ravel(),
                      np.r_[6.36, points[0, 2]-np.arange(4., 17., 4.)]).x
    # Retain the model's 36 cm nosing and +0.92 m entrance floor as a convention.
    surface = x[1:]+.36
    pad = surface[2]-.92
    rad = []
    for j, pose in enumerate(poses):
        xy = project(pose, points[:4])
        top = ray(pose, np.c_[xy[:, 0], CROWN[j]])
        direction = top/np.linalg.norm(top, axis=1, keepdims=True)
        rad.append(np.linalg.norm(np.cross(points[:4]-pose[:3], direction), axis=1))
    rad = np.array(rad)
    domes = {}
    for k, name in enumerate(NAMES[:4]):
        xy = points[k, :2]+unit*rad[:, k].mean()

        def collar_z(h):
            xyz = np.c_[xy, h[0]+np.zeros(len(unit))]
            return np.array([project(v, xyz)[:, 1].max() for v in poses])-COLLAR[:, k]

        base = least_squares(collar_z, points[k, 2]).x[0]
        domes[name] = dict(xy=points[k, :2], center_local_z=points[k, 2]-pad,
                           radius=rad[:, k].mean(), radius_per_frame=rad[:, k],
                           visible_collar_local_z=base-pad)
    return dict(pad=pad, domes=domes, plate_radius=x[0], plate_local_z=(surface-pad)[::-1],
                slab_mean_error_px=np.mean(abs(calc(x))), slab_max_error_px=np.max(abs(calc(x))),
                north_axis_m=np.linalg.norm(points[0, :2]-points[1, :2]))


def checks(poses, pad):
    peak = np.array([project(v, RIDGE) for v in poses])
    ground, errors = free_points(poses, PLOT, [5., 909., pad-7.])
    return dict(ridge_xyz=RIDGE, observed_sky=SKY, projected_sky=peak,
                ridge_px=np.linalg.norm(peak-SKY, axis=1), plot_xyz=ground,
                plot_local_z=ground[:, 2]-pad, plot_readings=PLOT,
                plot_reprojection_errors=errors)


# Windmill roof, weather station. TL, TR, BR, BL in each block on frame 22.
BLOCKS = np.array([[[643, 326], [819, 300], [833, 373], [656, 400]],
                   [[845, 263], [917, 254], [940, 386], [868, 398]],
                   [[842, 434], [981, 411], [990, 484], [853, 506]],
                   [[734, 419], [807, 407], [830, 546], [757, 557]]])
BLOCKS_21 = np.array([[[677, 289], [858, 304], [851, 379], [672, 368]],
                      [[888, 275], [962, 280], [955, 419], [881, 414]],
                      [[848, 442], [989, 451], [982, 525], [841, 517]],
                      [[744, 402], [818, 406], [810, 548], [736, 543]]])
ROAD = np.array([[159, 361], [316, 424], [651, 367]])
# © OpenStreetMap contributors: w448907824 then w187494656, positions in metres.
ROAD_XY = np.array([[-262.81, 469.40], [-251.42, 475.10], [-235.22, 493.68]])
ROOF_XY = np.array([[-237.08, 495.43], [-229.51, 503.35], [-228.87, 506.77],
                    [-225.14, 510.68], [-217.54, 503.49], [-216.03, 505.07],
                    [-210.64, 499.95], [-221.33, 488.77]])


def weather(focal, roof=8.):
    h = 30.65
    ij = np.array([[0, 0], [0, 1], [1, 0], [1, 1], [1, 2], [2, 1], [2, 2], [3, 3]])
    marks = np.vstack([ROAD, BLOCKS[tuple(ij.T)]])
    xyz = np.vstack([np.c_[ROAD_XY, [h-.75, h, h]], np.c_[ROOF_XY, np.full(8, h+roof)]])
    sigma = np.array([1.8, .7, .5]+[1.5]*8)

    def nadir(a):
        # Almost straight down. Leave a small horizontal vector for Blender's up axis.
        return np.r_[a, 89.95, 0., focal]

    def residual(a):
        px = project(nadir(a), xyz)
        scale = focal/(a[2]-xyz[:, 2])
        return np.r_[((px-marks)/scale[:, None]/sigma[:, None]).ravel(), (a[3]+37.6)/.8]

    pose = nadir(least_squares(residual, [-224., 498., 129., -37.5], loss='soft_l1').x)
    delta = intersect(pose, marks, xyz[:, 2])-xyz
    real = intersect(pose, BLOCKS, h+roof)
    c, s = np.cos(np.deg2rad(46.51)), np.sin(np.deg2rad(46.51))
    local = (real[:, :, :2]-[-224.52, 498.34])@np.array([[c, -s], [s, c]])
    sides = np.linalg.norm(np.roll(real, -1, axis=1)-real, axis=2)
    boxes = np.c_[local.mean(1), (sides[:, :2]+sides[:, 2:])/2]
    # The adjacent nadir is almost pure rotation. Re-use roof XY and Z, solve
    # for yaw and camera position only. Do not infer height from this pair.
    def compare(a):
        return project(nadir(a), real)-BLOCKS_21

    adj = least_squares(lambda a: compare(a).ravel(), [*pose[:3], pose[3]-13.4]).x
    result = dict(base=[-224.52, 498.34, 46.51], pad=h, assumed_local_roof=roof,
                  center_x_y_size_x_y=boxes, observed_22=marks, ground_xyz=xyz,
                  reference_offset_xy=delta[:, :2], adj_21_px=np.linalg.norm(compare(adj), axis=2))
    return result, ((nadir(adj), real.reshape(-1, 3)), (pose, xyz))


def court(focal):
    with (HERE/'court.csv').open(encoding='utf8') as f:
        rows = list(csv.reader(f))[1:]
    names = [r[0] for r in rows]
    table = np.array([r[1:] for r in rows], float)
    xyz, uv, fit = table[:, :3], table[:, 3:5], table[:, 5].astype(bool)

    def residual(v):
        delta = project(v, xyz[fit])-uv[fit]
        return np.r_[delta.ravel()/8., v[5]/.8, (v[-1]-focal)/55.]

    v = least_squares(residual, [-12., 565., 78., 187., 26., 0., focal],
                      loss='soft_l1', f_scale=2.).x
    px = project(v, xyz)
    check = np.linalg.norm(px-uv, axis=1)
    err = intersect(v, uv, xyz[:, 2])-xyz
    return dict(marks=names, predicted=px, px=check, fit=fit,
                xy_offset_at_model_z=err[:, :2], fit_rms_px=np.mean(check[fit]**2)**.5,
                check_rms_px=np.mean(check[~fit]**2)**.5), (v, xyz)
