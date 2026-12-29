"""Fit the main glazing rails of Songfeng Shuiyue Xie in two winter views.

The resection at the old register is frozen. Local dimensions depend on that
choice of lens and grid. A check point shares its lens with its neighbours.
"""

import argparse
import json
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1] / 'campus')]
import garden_fit
import joinery

# NJU 490641, raw014 and raw013. Pixel coordinates from top left, rescaled to
# the widths below. Lower / upper rail at the five internal pairs of stiles.
WIDTHS = (1600, 1276)
PICKS = (
    ([427, 599, 769, 934, 1102], [699, 699, 698, 698, 698], [285, 285, 285, 285, 285]),
    ([549, 600, 652, 704, 756], [595, 595, 594, 594, 593], [397, 392, 387, 383, 379]),
)
# Centres of the pale scallops in the front view. Only the pitch is used.
TROUGHS = [
    81,
    158,
    232,
    306,
    380,
    455,
    528,
    602,
    674,
    748,
    824,
    897,
    968,
    1039,
    1113,
    1189,
    1261,
    1337,
    1411,
    1482,
    1557,
]
LEVELS = [71, 79, 84, 87, 88, 88, 89, 89, 89, 89, 90, 91, 90, 91, 90, 89, 88, 87, 88, 87, 84]
PREVIOUS = np.array([0.521, -2.028, 0.99, 2.687])


def points(q):
    pitch, depth, lower, upper = q
    x = np.arange(-2, 3) * pitch
    return np.stack([np.column_stack([x, 0 * x + depth, 0 * x + height]) for height in (lower, upper)])


def drop_error(cam, n):
    """Centre of each drip in the front row, including its outstand.

    The upper and lower endpoints match tiles.hipped(..., close_up=True).
    Test the whole run, matching only continuous sequences of 21 troughs.
    """
    x = (2 * (np.arange(n) + 0.5) / n - 1) * 4.034
    curve = (np.abs(x) / 4.034) ** 3.8
    q = np.c_[x, -3.264 * (1 + 0.042 * curve), 3.058 + 1.055 * curve - 0.189]
    a = 1.841 + (4.034 - 1.841) * (1 - 0.034 / 0.455)
    near = x * (a / 4.034)
    slope = (np.abs(near) / 4.034) ** 3.8 * (1 - 0.034) ** 1.28
    outer = np.c_[near, -3.264 * (1 - 0.034) * (1 + 0.042 * slope)]
    normal = outer - q[:, :2]
    q[:, :2] -= 0.08 * normal / np.linalg.norm(normal, axis=1, keepdims=True)
    px = garden_fit.project(q, cam, 'A') * WIDTHS[0] / 3840
    target = np.column_stack([TROUGHS, LEVELS])
    return min(
        float(np.mean(np.sum((px[i : i + len(target)] - target) ** 2, axis=1)) ** 0.5)
        for i in range(n - len(target) + 1)
    )


def check(poses):
    obs = [np.stack([np.column_stack([x, y]) for y in (lo, hi)]) for x, lo, hi in PICKS]

    def compare(q):
        return [
            garden_fit.project(points(q), p, 'A') * width / 3840 - ref
            for p, width, ref in zip(poses, WIDTHS, obs)
        ]

    def loss(q):
        a, b = compare(q)
        return np.r_[
            (a[:, [0, 2, 4]] / 5).ravel(),
            (b[:, [0, 2, 4]] / 9).ravel(),
            (q - [0.528, -2.033, 0.968, 2.47]) / [0.03, 0.041, 0.022, 0.17],
        ]

    def rms(err):
        return float(np.mean(np.sum(err**2, -1)) ** 0.5)

    def report(q):
        return [
            dict(width=w, all_px=rms(e), withheld_px=rms(e[:, [1, 3]])) for w, e in zip(WIDTHS, compare(q))
        ]

    fit = least_squares(
        loss,
        PREVIOUS,
        bounds=([0.505, -2.115, 0.932, 2.19], [0.565, -1.951, 1.052, 2.733]),
        x_scale='jac',
        loss='soft_l1',
    )
    q = np.array([joinery.PITCH, joinery.FRONT, joinery.BASE, joinery.TOP])
    if not fit.success or not np.allclose(q, fit.x, rtol=0, atol=5e-5):
        raise ValueError('Revisit the camera register and the current door assembly')
    cam = poses[0]
    rays = np.c_[TROUGHS, LEVELS, np.ones(len(LEVELS))]
    rays[:, :2] = (rays[:, :2] * 3840 / WIDTHS[0] - [1920.0, 1080.0]) / cam[6]
    rays = rays @ garden_fit.axes(cam, 'F')
    # Intersect a short, nearly straight part of the eave, ignoring the ends.
    centre = cam[:3] + rays * ((-3.32 - cam[1]) / rays[:, 1:2])
    alternatives = {n: drop_error(cam, n) for n in range(35, 42)}
    if min(alternatives, key=alternatives.get) != 38:
        raise ValueError('Check the centre cover on the main roof')
    return dict(
        pitch_depth_lower_upper_m=q.tolist(),
        previous=report(PREVIOUS),
        current=report(q),
        drip_error_px=alternatives,
        drip_pitch_m=float(np.median(np.diff(centre[:, 0]))),
        drip_low_m=float(np.median(centre[:, 2])),
    )


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('register', type=Path, help='garden/resection.json')
    d = json.loads(p.parse_args().register.read_bytes())
    print(json.dumps(check([np.array(d[k]['local_camera']) for k in ('raw014', 'raw013')]), indent=2))
