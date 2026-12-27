"""Internal sensitivity checks for the adopted teaching heights, in GIS Python.

No image is read at runtime. The camera poses and metric system supplied to
the aerial section must be from the original unshifted registration/bundle.py.
"""

from math import cos, sin
from pathlib import Path
import json
import sys
import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fit import oblique, uv


def height(width=77.01, depth=61.61):
    """Estimate P27 heights without locking the model parapet or the underside."""
    size, seed, weights, ties, _ = oblique()
    data = np.array(ties)

    def residual(values):
        c = values[:9]
        top, soffit, recess = values[9:]
        pts = data[:, :3].copy()
        pts[:, 0] *= width / 77.01
        pts[:, 1] *= depth / 61.61
        pts[:3, 2] = top
        pts[3:6, 2] = soffit
        pts[-1, 0] += recess
        delta = (uv(c, pts, size) - data[:, 3:5]) / data[:, 5, None]
        return np.r_[delta.ravel(), (c - seed) / weights, recess / 0.65]

    fit = least_squares(residual, np.r_[seed, [19.4, 6.60, 0.0]], x_scale='jac')
    if not fit.success:
        raise ValueError(fit.message)
    return dict(
        width_m=width,
        depth_m=depth,
        top_m=round(float(fit.x[9]), 4),
        soffit_m=round(float(fit.x[10]), 4),
        inset_dx_m=round(float(fit.x[11]), 3),
        fpx=round(float(fit.x[3]), 2),
    )


def projection(camera):
    eye = np.array(camera['eye'])
    forward = np.array(camera['aim']) - eye
    forward /= np.linalg.norm(forward)
    u = np.cross(forward, [0.0, 0.0, 1.0])
    u /= np.linalg.norm(u)
    v = np.cross(forward, u)
    r = camera['roll_rad']
    axes = np.stack((u * cos(r) + v * sin(r), v * cos(r) - u * sin(r), forward), axis=1)
    f = 4000 * camera['lens'] / 36.0
    center = np.array([2000.0, 1500.0]) + np.array(camera['shift']) * [-4000.0, 4000.0]

    def project(point):
        d = (point - eye) @ axes
        if d[2] <= 0:
            raise ValueError('Behind camera')
        return d[:2] * f / d[2] + center

    return project


def lantern(row, cameras):
    # Pixel observations from calibrated 2021 aerial frames 01 and 08.
    # Read in two 700-pixel crops of the full 4000x3000 uncropped photographs.
    marks = [
        np.array([[301, 342], [402, 342], [383, 397], [277, 397]]) * (504 / 700) + [1390, 1211],
        np.array([[255, 399], [263, 349], [443, 349], [445, 399]]) * (662 / 700) + [1445, 902],
    ]
    maps = [projection(cameras[k]) for k in ('XL_01', 'XL_08')]
    a = row['yaw']
    turn = np.array([[cos(a), sin(a), 0.0], [-sin(a), cos(a), 0.0], [0.0, 0.0, 1.0]])
    offset = np.r_[row['anchor'], -1.41]
    items = []
    for i, name in enumerate(('NW', 'NE', 'SE', 'SW')):

        def residual(q):
            p = q @ turn + offset
            return np.concatenate([m(p) - uv[i] for m, uv in zip(maps, marks)])

        fit = least_squares(residual, np.array([32.0, 69.0, 18.0]), x_scale='jac')
        if not fit.success:
            raise ValueError(fit.message)
        items.append(
            dict(
                corner=name, xyz_1_local_m=fit.x.round(3).tolist(), closure_px=fit.fun.round(2).tolist()
            )
        )
    return items


if __name__ == '__main__':
    plates, cams, path = map(Path, sys.argv[1:4])
    data = json.loads(plates.read_text())
    cameras = json.loads(cams.read_text())
    report = dict(
        attribution=data['index']['attribution'],
        P27=[height(), height(75.0, 60.0), height(79.0, 63.0)],
        S3_2021=lantern(data['buildings']['r2531860'], cameras),
    )
    with path.open('x') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(report)
