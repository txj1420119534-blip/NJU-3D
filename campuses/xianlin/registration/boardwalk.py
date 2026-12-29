"""Revisit the Lizhao approach from the southern handrail, in campus grid metres.

NJU 486971 at 175 s, as in lake_obs.L23. Fixed model, no images required.
Tie the near posts to the actual vertices from crossings.walk. This solves a
composition for this edition of the model, not a measured camera station.
"""

from pathlib import Path
import argparse
import json
import sys

import numpy as np
from scipy.ndimage import map_coordinates
from scipy.optimize import least_squares

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lake

CAMPUS = Path(__file__).resolve().parents[1] / 'campus'
VIEW = lake.VIEWS['L23']
# 1600x900, measured from the top left. Centre of handrail at each support.
# Discard the clipped and extrapolated posts at either end of the frame.
POSTS = np.array(
    [
        [57, 753],
        [116, 758],
        [186, 764],
        [267, 770],
        [357, 777],
        [460, 786],
        [593, 796],
        [752, 810],
        [954, 827],
        [1209, 848],
    ],
    float,
)
USE = [0, 1, 2, 4, 5, 7, 9]
PRIMARY = [0, 1, 2, 3, 4, 6, 7, 9, 10, 11, 13]
ACROSS = [14, 16]  # two points outside the plane x=62.8
FACADE = PRIMARY + ACROSS
BRIDGE = 'Shore_w1518652372'


def sockets(folder):
    where = folder / 'crossings'
    name = json.loads((where / (BRIDGE + '.json')).read_text())
    with np.load(where / (BRIDGE + '.npz')) as mesh:
        vertices = mesh['v'].astype(float)
        ids = np.unique(mesh['f'][mesh['mids'] == name['materials'].index('alum')])
    pts = vertices[ids]
    # Crossings contains both plates and lengths of metal stock. Select
    # complete foundation plates by dimensions, not their on-disk order.
    x, y, z = pts.T
    take = (x > 86) & (x < 133) & (y > -56) & (y < -37) & (z < -0.76)
    # On this straight segment all plates have the same x/y dimensions.
    lo = np.sort(ids[take])
    lo = lo[np.r_[True, np.diff(lo) > 1]]
    idx = lo[:, None] + np.arange(8)
    dims = np.ptp(vertices[idx], axis=1)
    plates = idx[(abs(dims - [0.14, 0.145, 0.036]) < [0.001, 0.001, 0.004]).all(axis=1)]
    centres = vertices[plates].mean(axis=1)
    order = np.argsort(centres[:, 0])
    centres = centres[order]
    plates = plates[order]
    # Keep only joint pairs on the long straight run. The upturned end of
    # the walk follows a different heading near the south-east bend.
    mask = (centres[:, 0] > 89.0) & (centres[:, 0] < 130.0) & (centres[:, 1] < -42.0)
    centres = centres[mask]
    if not (len(centres) >= 25 and np.all(np.abs(np.diff(centres[:, :2], axis=0) - [1.459, 0.24]) < 0.003)):
        raise ValueError('Check handrail alignment after a change in the lake geometry')
    # Centre of base plate is 9 mm above deck. Cap centre is 1.018 m.
    return centres + [0.0, 0.0, 1.009], plates[mask], vertices


def read(camera):
    eye = np.array(camera['eye'])
    ray = np.array(camera['aim']) - eye
    return np.array(
        [
            *eye,
            camera['lens'] * 1600 / 36,
            np.arctan2(*ray[:2]),
            np.arctan2(ray[2], np.linalg.norm(ray[:2])),
            camera['roll_rad'],
        ]
    )


def project(q, p):
    return lake.project(q, 'L23', p)


def score(residual, used):
    def rms(values):
        return float(np.sqrt(np.mean(np.sum(values**2, axis=1))))

    held = np.delete(residual, used, axis=0)
    return dict(
        fit=rms(residual[used]),
        withheld=rms(held),
        all=rms(residual),
        peak=float(np.linalg.norm(residual, axis=1).max()),
    )


def register(folder):
    poses = json.loads((CAMPUS / 'views.json').read_text())
    old = read(poses['L23'])
    marks = np.asarray(VIEW['points'])
    # library displacement local (−2,+7), not the world translation twice
    pts = (marks[:, :3] + [-2.0, 7.0, 0.0]) @ lake.BASIS
    caps, indices, v = sockets(folder)
    modes = []

    def trial(k):
        taps = caps[k : k + len(POSTS)]

        def loss(q):
            err = project(q, pts) - marks[:, 3:]
            edge = project(q, taps) - POSTS
            return np.r_[
                (err[PRIMARY] / 2.4).ravel(),
                (err[ACROSS] / 6.0).ravel(),
                (edge[USE] / [7.0, 6.0]).ravel(),
                (q - old) / [6.0, 4.0, 0.81, 95.0, 0.06, 0.062, 0.025],
            ]

        initial = old.copy()
        initial[:3] = taps[7] + [5.0, -6.0, 0.877]
        fit = least_squares(loss, initial, x_scale='jac')
        if not fit.success:
            raise ValueError(f'No solution at post {k}')
        modes.append(dict(first_x=float(taps[0, 0]), cost=float(np.linalg.norm(fit.fun))))
        return fit.cost, k, fit.x

    # Try translated runs of identical post pitch. Never use the check
    # observations in the choice between the discrete pose hypotheses.
    starts = np.flatnonzero((caps[:, 0] > 101) & (caps[:, 0] < 112))
    _, start, q = min(trial(i) for i in starts)
    taps = caps[start : start + len(POSTS)]
    ids = indices[start : start + len(POSTS)]

    field = np.load(folder / 'grid/field.npy', mmap_mode='r')

    def measure(cam):
        terrain = map_coordinates(field, np.array([[cam[1] + 1000], [cam[0] + 1370]]), order=1)[0]
        return dict(
            clearance_above_grid_m=float(cam[2] - terrain),
            wall_px=score(project(cam, pts) - marks[:, 3:], FACADE),
            rail_px=score(project(cam, taps) - POSTS, USE),
        )

    camera = dict(
        eye=q[:3].tolist(),
        aim=(q[:3] + 100 * lake.rotation(q)[2]).tolist(),
        lens=float(q[3] * 36 / 1600),
        aspect=16 / 9,
        roll_rad=float(q[6]),
        mood='day',
    )
    projected = project(q, np.vstack([pts, taps]))
    if not np.allclose(projected, project(read(camera), np.vstack([pts, taps])), atol=1e-7, rtol=0):
        raise ArithmeticError('Inexact camera conversion')
    metric = measure(q)
    if metric['rail_px']['withheld'] > 23 or metric['wall_px']['withheld'] > 18:
        raise ValueError('Reinspect the handrail view before use')
    return dict(
        view='L23R',
        source='https://www.nju.edu.cn/info/3401/486971.htm · 175 s',
        grid='NJU Xianlin 01 · © OpenStreetMap contributors · ODbL 1.0',
        warning='Fixed model. The fit and holdouts share one image. Review alternative starts.',
        camera=camera,
        attempts=modes,
        first_x=float(taps[0, 0]),
        metrics={'L23R': metric, **{k: measure(read(poses[k])) for k in ['L23', 'L23H']}},
        sockets=dict(name='xl_' + BRIDGE, count=len(v), ids=ids.tolist()),
        points=np.vstack([pts, taps]).tolist(),
        pixels=projected.tolist(),
    )


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('landscape', type=Path)
    p.add_argument('output', type=Path)
    args = p.parse_args()
    record = register(args.landscape)
    with args.output.open('x', encoding='utf8') as f:
        json.dump(record, f, ensure_ascii=False, allow_nan=False, indent=1)
    print(record['first_x'], record['metrics'])
