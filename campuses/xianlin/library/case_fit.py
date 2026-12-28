"""Recover two vitrine rows from the gallery photo, in library coordinates.

Image measurements come from the thin metal rim. The angle, lens, room
and floor come from the independent column calibration. Do not reinstall
the displays by measuring pixels in the camera-aligned screen plane.
"""

import numpy as np
import sys
import json
from pathlib import Path
from math import sin, cos

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cases
from plan import AZ
from scipy.optimize import least_squares

# Taps in a 1232x434 crop of DSCF0795 resized to half resolution, and
# in a 1072x368 native-resolution crop. Return to 1000x750 photo space.
NEAR = np.array(
    [
        [(66, 89), (204, 6), (326, 59), (193, 151)],
        [(401, 235), (529, 127), (684, 196), (566, 315)],
        [(0, 0), (978, 300), (1188, 385), (0, 0)],
    ]
) / 2 + [132, 533]
FAR = np.array(
    [
        [(145, 45), (181, 23), (305, 40), (271, 63)],
        [(468, 89), (495, 65), (631, 85), (609, 109)],
        [(822, 138), (836, 111), (985, 132), (976, 158)],
    ]
) / 4 + [622, 254]
CHECK = np.array(
    [
        [(96, 264), (0, 0), (336, 233), (221, 331)],
        [(0, 0), (0, 0), (675, 392), (0, 0)],
        [(133, 201), (0, 0), (290, 196), (255, 225)],
        [(450, 255), (0, 0), (607, 248), (583, 278)],
        [(796, 304), (0, 0), (960, 294), (940, 331)],
    ],
    float,
)
CHECK[:2] = CHECK[:2] / 2 + [132, 533]
CHECK[2:] = CHECK[2:] / 4 + [622, 254]
PRIOR = np.array([33.32, 25.64, 2.50, 33.32, 9.96, 2.50, 1.036, 1.036, 1.295])


def projector(camera):
    e = np.array(camera['eye'])
    f = np.array(camera['aim']) - e
    f /= np.linalg.norm(f)
    x = np.cross(f, (0, 0, 1.0))
    x /= np.linalg.norm(x)
    y = np.cross(x, f)
    r = camera['roll_rad']
    C = np.stack((cos(r) * x - sin(r) * y, sin(r) * x + cos(r) * y, f)).T
    a = AZ
    R = np.array([[cos(a), sin(a), 0], [-sin(a), cos(a), 0], [0, 0, 1]])
    factor = 1000 * camera['lens'] / camera['sensor']

    def project(p):
        view = (p @ R - e) @ C
        return [500.0, 375.0] + view[..., :2] / view[..., 2:] * [factor, -factor]

    return project


def positions(estim):
    xn, yn, pn, xf, yf, pf, w, d, h = estim
    return np.array(
        [
            (start - i * pitch, y, cases.FLOOR + h)
            for start, y, pitch in [(xn, yn, pn), (xf, yf, pf)]
            for i in range(3)
        ]
    )


def points(estim, floor=False, old_base=False):
    centres = positions(estim)
    w, d, h = estim[-3:]
    if floor:
        centres = centres[[0, 1, 3, 4, 5]]
        centres[:, 2] = cases.FLOOR
        if old_base:
            # Original box plinth, before the posts and recessed panels.
            w = d = 1.05
        else:
            w, d = w * cases.BASE_FRACTION, d * cases.BASE_FRACTION
    return centres[:, None, :] + np.array([(1, 1, 0), (1, -1, 0), (-1, -1, 0), (-1, 1, 0)]) * [
        w / 2,
        d / 2,
        0,
    ]


def solve(src):
    camera = json.loads(src.read_text())['cameras']['mezzanine']
    if camera['size'] != [1000, 750]:
        raise ValueError('The reference camera size has changed')
    uv = projector(camera)
    target = np.concatenate([NEAR, FAR])
    mask = target[..., 0] > 135
    mask[4] = False  # Retain all four corners of the far middle case.
    keep = np.zeros((5, 4), bool)
    keep[[0, 1], 2] = True
    keep[0, 0] = True
    keep[[2, 4], 0] = True
    # The two crops have different offsets. A pair of zeros before
    # adding that offset denotes a hidden, unmeasured corner.
    floor_test = (CHECK[..., 0] > np.array([132, 132, 622, 622, 622])[:, None]) & ~keep

    def residual(v):
        ref = uv(points(v)) - target
        floor = uv(points(v, True)) - CHECK
        dist = [1.5, 0.95, 0.365, 0.9, 0.6, 0.285, 0.147, 0.147, 0.21]
        return np.r_[
            (ref[mask] / 2.25).ravel(),
            (floor[keep] / 3.0).ravel(),
            (v - PRIOR) / dist,
            (v[6] - v[7]) / 0.026,
        ]

    fit = least_squares(residual, PRIOR, loss='soft_l1')
    installed = np.array([*cases.ROWS[0], *cases.ROWS[1], cases.WIDTH, cases.DEPTH, cases.HEIGHT])
    if not fit.success or abs(installed - fit.x).max() > 0.001:
        raise ValueError('Check the case dimensions against the gallery camera')

    def metrics(p, old_base=False):
        def score(d):
            d = np.linalg.norm(d, axis=-1)
            return dict(n=len(d), median=float(np.median(d)), maximum=float(d.max()))

        rim = uv(points(p)) - target
        floor = uv(points(p, True, old_base)) - CHECK
        return dict(
            controls=score(np.vstack((rim[mask], floor[keep]))),
            middle=score(rim[4]),
            floor=score(floor[floor_test]),
            middle_centre=uv(positions(p)[[4]])[0].tolist(),
        )

    return dict(
        fit_m=fit.x.tolist(),
        installed_m=installed.tolist(),
        base_fraction=cases.BASE_FRACTION,
        prior_px=metrics(PRIOR, old_base=True),
        current_px=metrics(installed),
        limits='Single 2009 image. Estimates depend on the frozen column and camera solution.',
    )


if __name__ == '__main__':
    print(json.dumps(solve(Path(sys.argv[1])), indent=2, allow_nan=False))
