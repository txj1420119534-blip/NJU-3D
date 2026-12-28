"""Huaian Hall · use the overhang, rear slots and two entrance views as independent controls.

No input photographs are distributed. Image coordinates are for the working crops
listed below. The unit comes from the mapped shell, not camera metadata.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bays import PITCH, POST, HALF, REACH, SPAN, X0, SECTION, LEVELS, CLEAR

# A = 2000 x 2240 crop of the original archive photograph at +1500 +0.
# F = 1510 x 1267 crop of the front face of XL-1-03 at +0 +161.
CROP = {'A': (1000, 1120, 258, 567, 1344), 'F': (823, 691, 697.15, 609.5, 697.64)}
SHELL = np.array(
    [
        [0, 25.866],
        [0, 0],
        [59.763, 0],
        [59.727, 25.865],
        [50.372, 25.869],
        [50.390, 17.265],
        [42.658, 17.259],
        [42.650, 25.862],
    ]
)
# Reference dimensions for model generation and independent tests.
# Recess depth to the wall face, sill and head above the threshold,
# underside and thickness of the canopy, riser group, glazing setback.
START = np.array([4.6, 2.92, 4.48, 6.59, 0.30, 0.45, 0.13])


def view(p):
    x, y, z, yaw, pitch, roll = p[:6]
    c, s = np.cos(yaw), np.sin(yaw)
    a, b = np.cos(pitch), np.sin(pitch)
    X, Y, Z = np.array([[c, -s, 0], [-s * b, -c * b, a], [s * a, c * a, b]])
    co, si = np.cos(roll), np.sin(roll)
    return np.array([x, y, z]), np.array([co * X + si * Y, si * X - co * Y, Z])


def project(k, p, xyz):
    r, m = view(p)
    Q = (np.asarray(xyz) - r) @ m.T
    return (p[6] * Q[..., :2] / Q[..., 2:]) + np.array(CROP[k][2:4])


def rays(k, p, xy):
    r, m = view(p)
    f = np.broadcast_to(p[6], (len(xy), 1))
    return r, np.column_stack([np.array(xy) - CROP[k][2:4], f]) @ m


def back(k, p, points, axis, at):
    r, v = rays(k, p, points)
    return r + v * ((at - r[axis]) / v[:, axis : axis + 1])


# Measured across planes, not just four corners around a single sign.
def samples(k, shape):
    d, h1, h2, h3, t, r, gap = shape
    if k == 'A':
        vals = [
            (0, -r, (155, 991), (838, 1084)),
            (0, h3, (160, 427), (842, 403)),
            (0, h3 + t, (159, 402), (843, 374)),
            (d, h3, (296, 451), (841, 438)),
            (d, h2, (290, 590), (839, 599)),
            (d, h1, (290, 690), (839, 716)),
            (d + gap, 0, (292, 880), (837, 930)),
        ]
    else:
        vals = [
            (0, h3, None, (439, 332)),
            (0, h3 + t, None, (441, 316)),
            (d, h3, (63, 336), (409, 384)),
            (d, h2, (66, 417), (410, 449)),
            (d, h1, (66, 480), (410, 506)),
            (d + gap, 0, (69, 598), (407, 599)),
        ]
    for y, z, left, right in vals:
        if left:
            yield (-HALF, y, z), left
        yield (HALF, y, z), right
    if k == 'F':
        yield (REACH, 0, -r), (743, 617)
        yield (HALF, 0, -r), (441, 619)


def hint(k, camera):
    # Recover orientation from vertical edges in the upper and lower storeys,
    # plus the panel reveals. Glazing and lintels are not used as the same plane.
    if k == 'A':
        lines = [
            (-2, 1, 167, 42, 161, 424),
            (-1, -1, 280, 28, 279, 305),
            (-1, 1, 330, 20, 328, 305),
            (0, -1, 447, 110, 445, 295),
            (0, 1, 501, 0, 497, 292),
            (1, -1, 639, 0, 637, 282),
            (1, 1, 693, 0, 689, 277),
            (2, -1, 844, 0, 838, 1084),
            (2, 1, 906, 0, 901, 1063),
        ]
    else:
        lines = [
            (-1, 1, 145, 42, 146, 212),
            (0, 1, 263, 87, 264, 237),
            (1, 1, 369, 120, 370, 262),
            (2, 1, 463, 155, 464, 620),
            (3, 1, 544, 179, 544, 616),
            (4, 1, 616, 204, 617, 615),
            (5, 1, 682, 224, 682, 615),
            (6, 1, 742, 236, 743, 614),
        ]
    for n, side, u, v, s, t in lines:
        x = PITCH * n + side * POST * 0.5
        a, b = project(k, camera, [(x, 0, 0), (x, 0, 11)])
        for px, y in ((u, v), (s, t)):
            yield a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) - px


def fit():
    def unpack(x):
        return {'A': x[:7], 'F': np.r_[x[7:13], CROP['F'][4]]}, x[13:]

    def loss(x):
        poses, s = unpack(x)
        err = []
        for k, p in poses.items():
            xyz, xy = zip(*samples(k, s))
            err.extend((project(k, p, xyz) - xy).ravel())
            err.extend(v * 0.6 for v in hint(k, p))
        err.extend(((s - START) / [1, 0.4, 0.4, 0.5, 0.12, 0.06, 0.1] * 2).tolist())
        err.extend([(x[6] - CROP['A'][4]) / 35, x[11] * 400, x[12] * 400])
        return err

    first = np.r_[3.9, -15.7, 4.84, -0.39, 0, 0.007, 1400, 8, -11, -0.25, -0.09, 0, 0, START]
    return unpack(least_squares(loss, first, loss='soft_l1', f_scale=3).x)


def errors(projected, observed):
    n = np.linalg.norm(projected - observed, axis=1)
    return dict(n=len(n), rmse=float(np.sqrt(np.mean(n * n))), maximum=float(n.max()))


def reports(poses, s):
    views = {}
    for k, p in poses.items():
        xyz, xy = zip(*samples(k, s))
        ctrl = errors(project(k, p, xyz), xy)
        built, xy = zip(*samples(k, SECTION))
        check = errors(project(k, p, built), xy)
        # Independent sill and head readings outside the aperture. These
        # rays lie near the piers. Recesses introduce some parallax.
        rows = (
            [(898, 954), (893, 751), (892, 615), (893, 405), (640, 282), (637, 89)]
            if k == 'A'
            else [(464, 567), (464, 482), (464, 423), (468, 342), (516, 289), (519, 211)]
        )
        height = back(k, p, rows, 1, 0)[:, 2]
        gap = height - np.column_stack([LEVELS, np.array(LEVELS) + CLEAR]).flatten()
        views[k] = dict(
            eye=p[:3].tolist(),
            basis=view(p)[1].tolist(),
            f=float(p[6]),
            screen=CROP[k][:4],
            control_px=ctrl,
            rounded_px=check,
            test_height_m=height.tolist(),
            test_minus_model_m=gap.tolist(),
        )
        if check['rmse'] > 3.35 or check['maximum'] > 7 or np.max(np.abs(gap)) > 0.205:
            raise ValueError(('Review roof or reveal alignment', k, check, gap))
    return views


def aerial():
    # Each projected control comes from a different pair of optical centres
    # from the ground study. Fit exterior orientation to map coordinates only.
    import cv2

    rows = [
        (
            'xl-7',
            2112 * 851 / 1216,
            (2111.5 - 874) * 851 / 1216,
            (2111.5 - 2846) * 851 / 1216,
            [(750, 91), (503, 75), (107, 466), (510, 511), (566, 415), (433, 404), (488, 334), (607, 345)],
            [(467, 556), (468, 616), (401, 550), (401, 608)],
        ),
        (
            'xl-7-16',
            2176,
            2175.5 - 2411,
            2175.5 - 3781,
            [
                (890, 378),
                (694, 153),
                (157, 292),
                (300, 557),
                (394, 527),
                (336, 434),
                (418, 411),
                (476, 503),
            ],
            [(281, 563), (282, 606), (257, 516), (257, 558)],
        ),
    ]
    xyz = np.column_stack([SHELL, np.zeros(len(SHELL))])
    out = {}
    for k, f, cx, cy, pixels, vents in rows:
        observed = np.asarray(pixels, dtype=float)
        K = np.array([[f, 0, cx], [0, f, cy], [0, 0, 1]])
        ok, a, b = cv2.solvePnP(xyz, observed, K, None)
        if not ok:
            raise ValueError('Unresolved roof ' + k)

        def project_roof(p):
            y = xyz @ cv2.Rodrigues(p[:3])[0].T + p[3:6]
            v = y @ K.T
            return v[:, :2] / v[:, 2:]

        solution = least_squares(
            lambda p: (project_roof(p) - observed).ravel(),
            np.r_[a.ravel(), b.ravel()],
            loss='soft_l1',
            f_scale=3,
        ).x
        R = cv2.Rodrigues(solution[:3])[0]
        c = -solution[3:] @ R
        v = np.column_stack((vents, np.ones(len(vents)))) @ np.linalg.inv(K).T @ R
        q = c + v * ((SPAN - c[0]) / v[:, 0:1])
        heights = q[::2, 2] - q[1::2, 2]
        check = errors(project_roof(solution), observed)
        if check['rmse'] > 4.75 or np.max(np.abs(heights - 3.5)) > 0.235:
            raise ValueError(('Check aerial fit', k, check, heights))
        out[k] = dict(
            control_px=check, east_vent_spacing_m=heights.tolist(), east_vent_positions_m=q.tolist()
        )
    return out


def result():
    poses, shape = fit()
    return dict(
        camera=reports(poses, shape),
        aerial=aerial(),
        pitch=PITCH,
        width=HALF * 2,
        estimate=shape.tolist(),
        section=SECTION,
        centre=X0,
        hypothesis='28 full bays, 4 at portal and 4 east. Western count inferred. Stair level fixed.',
    )


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('out', type=Path)
    data = result()
    with cli.parse_args().out.open('x', encoding='utf-8') as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
    for k, v in data['camera'].items():
        print(k, v['rounded_px'], 'sills/heads', np.round(v['test_minus_model_m'], 3))
    for k, v in data['aerial'].items():
        print(k, v['control_px'], 'vents', np.round(v['east_vent_spacing_m'], 3))
