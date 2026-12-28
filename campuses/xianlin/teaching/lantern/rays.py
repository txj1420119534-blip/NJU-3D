"""Triangulated roof as a scale prior, perspective facade and front portal fit.

Pixel observations only. Work from the original ADI public-teaching project
plate 3 and xl-3-05 as described in README. Do not distribute either image.
"""

import argparse
import json
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from fit import camera, uv
from court_axis import ANCHOR, ANGLE, DESIGN, GRADE, X, Y

size = (1500, 1122)
front = np.array([50.0, 118.0, 1.57, 1090.0, 3.763, -0.01, 0, 0, 316.0])
side = np.array([25.4, 96.5, 2.90, 2.74, 0.016, 0.0])
tower = np.array(
    [12.55, 20.9, 18.83, 1.35, 0.92, 0.91, 10.32, 10.32, 5.65, 15.14, 2.5, 7.4, 5.15, 43.2, 109.45, 0.325]
)
w1 = np.array([10, 14, 0.18, 120, 0.11, 0.016, 0.002, 8, 99])
w2 = np.array([6, 8, 0.31, 0.40, 0.023, 0.023])
w3 = np.array(
    [0.32, 0.46, 0.52, 0.138, 0.22, 0.22, 0.65, 0.68, 0.45, 0.64, 0.45, 0.62, 0.38, 1.63, 2.61, 0.048]
)


def s1(t):
    w, d, h, z, a, b, p, q, u, v, r, s, lintel, fx, fy, step = t
    # Design-institute facade. The outside head and sill of the projecting windows.
    return np.array(
        [
            [X, Y, h, 407, 329, 2.35],
            [X - w, Y, h, 712, 420, 2.60],
            [X, Y - d, h, 265, 496, 3.0],
            [X, Y, z, 407, 864, 2.75],
            [X - w, Y, z, 711, 863, 2.75],
            [X, Y - d, z, 265, 860, 4.25],
            [X + a, Y + b, v, 381, 440, 2.1],
            [X + a - p, Y + b, v, 645, 501, 2.15],
            [X + a, Y + b - q, v, 302, 523, 2.4],
            [X + a, Y + b, u, 384, 738, 2.35],
            [X + a - p, Y + b, u, 645, 754, 2.15],
            [X + a, Y + b - q, u, 302, 757, 2.45],
            [X - r, Y, z, 486, 864, 2.55],
            [X - r, Y, lintel, 486, 768, 2.85],
            [X - s, Y, lintel, 599, 773, 2.85],
            [fx, fy, 0, 781, 1048, 3.0],
            [fx - 8 * step, fy - 8 * step, z, 819, 883, 4],
            [fx, 82.76, 0, 193, 916, 6],
        ]
    )


def s2(t):
    w, d, h, z, a, b, p, q, u, v, r, s, lintel, fx, fy, step = t
    return np.array(
        [
            [X, Y, h, 201, 130, 2.7],
            [X - w, Y, h, 644, 5, 3.0],
            [X, Y, z, 212, 696, 3],
            [X - w, Y, z, 628, 709, 3],
            [X + a, Y + b, v, 140, 258, 2.0],
            [X + a - p, Y + b, v, 474, 180, 2.5],
            [X + a, Y + b, u, 147, 565, 2.0],
            [X + a - p, Y + b, u, 475, 555, 2.3],
            [X - r, Y, z, 292, 696, 3],
            [X - r, Y, lintel, 292, 582, 3],
            [X - s, Y, lintel, 447, 582, 3],
            [X - s, Y, z, 447, 701, 3],
        ]
    )


def parse(x):
    f = x[:9]
    g = np.r_[x[9:12], 0.6 * 932.0, x[12:15], 408 - 450, 669 - 399]
    return f, g, x[15:]


def measures(x):
    f, g, t = parse(x)
    return [
        (uv(k, a[:, :3], im) - a[:, 3:5], a[:, 5, None])
        for k, a, im in [(f, s1(t), size), (g, s2(t), (900, 798))]
    ]


def aim(x):
    delta = np.concatenate([(d / w).reshape(-1) for d, w in measures(x)])
    return np.r_[delta, (x - np.r_[front, side, tower]) / np.r_[w1, w2, w3]]


def omitted(t):
    a, b, p, q, _, v = t[4:10]
    w, d = t[-3:-1]

    # Five internal bars and the far outside corner. The lower end of each
    # transom is independent of the selected frame corners and wall fit.
    def line(j):
        return X + a - j * p / 8

    return [
        [line(j), Y + b, v, *pt]
        for j, pt in [(1, (418, 451)), (2, (454, 458)), (4, (522, 473)), (6, (583, 488)), (7, (613, 495))]
    ] + [
        [w - j * t[-1], d - j * t[-1], (j + 1) * t[3] / 9, *point]
        for j, point in ((1, (791, 1005)), (3, (798, 961)), (5, (808, 925)), (7, (815, 895)))
    ]


def errors(proj, c, t, lim):
    points = np.array(proj(t))
    xy = uv(c, points[:, :3], lim)
    delta = xy - points[:, 3:5]
    return dict(
        count=len(xy),
        rms_px=float(np.sqrt(np.mean((delta**2).sum(axis=1)))),
        residual_px=delta.round(3).tolist(),
    )


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('out', type=Path)
    dest = cli.parse_args().out
    raw = np.r_[front, side, tower]
    fit = least_squares(aim, raw, x_scale='jac', loss='soft_l1')
    f, g, t = parse(fit.x)
    if not fit.success or np.amax(abs(t - DESIGN)) > 0.022:
        raise ValueError('Recheck roof, portal, cover stone and design rounding')
    doc = dict(solution_m=list(t), design_m=DESIGN, foundation_m=GRADE, observations={}, cameras={})
    for name, cam, sites, frame in [('Sishan', f, s1, size), ('SishanWalk', g, s2, (900, 798))]:
        row = errors(sites, cam, DESIGN, frame)
        if row['rms_px'] > 5:
            raise ValueError('Check calibrated screen ' + name)
        doc['observations'][name] = row
        view = cam.copy()
        view[2] += GRADE
        doc['cameras'][name] = camera(dict(anchor=ANCHOR, yaw=ANGLE), view, frame)
        print(name, row['count'], round(row['rms_px'], 3))
    check = errors(omitted, f, DESIGN, size)
    doc['check'] = check
    print('mullions and treads', check)
    with dest.open('x', encoding='utf8') as out:
        json.dump(doc, out, allow_nan=False, indent=2)


if __name__ == '__main__':
    main()
