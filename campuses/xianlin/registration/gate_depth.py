"""Separate near/far calibration of the south approach. Keep campus geometry fixed.

Use GIS Python. Only numeric controls from apron.py and the assembled building
meshes are needed. The original calibrated views remain available. A camera
change counts as a new study even though it can be compared to the same photo.
"""

from pathlib import Path
import argparse
import json
import sys

import numpy as np
from scipy.optimize import least_squares

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'campus')]
import entry
import apron
import tablets as stone

# Points on parapet caps in the linked collection instances. Coordinates
# rounded to 0.1 mm for vertex identification only, not field accuracy.
# Several masses are inferred (notably residence 28-30). The archival aerial
# triangulations in apron.py MUST NOT silently replace these mesh points.
ROOF = {
    'Yifu_SW': ('xl_hero_south', 2.7117, -393.082, 16.07),
    'Yifu_SE': ('xl_hero_south', 16.2543, -390.7518, 16.07),
    'Yifu_NE': ('xl_hero_south', 4.275, -324.8287, 16.07),
    'International_NE': ('xl_hero_south', -37.5389, -386.9083, 16.07),
    'panNW': ('xl_hero_pan', 99.3095, -300.3199, 18.912),
    'panSW': ('xl_hero_pan', 112.124, -371.3972, 18.912),
    'teach1SE': ('xl_hero_teach1', -2.1944, -280.1742, 19.89),
    'eastSW': ('xl_hero_zhu', 93.9826, -261.2496, 20.822),
    'libSW': ('XL_Library', -68.2007, -23.9575, 23.966),
    'libSE': ('XL_Library', 61.9916, -1.5867, 23.966),
    'Room28NW': ('xl_science_dorm28', 140.2656, 279.0568, 63.864),
    'Room29NW': ('xl_science_dorm28', 214.2656, 283.5568, 63.864),
    'Room30NW': ('xl_science_dorm28', 288.2656, 288.0568, 63.864),
}


def rms(x):
    x = np.asarray(x)
    return float(np.mean(x * x) ** 0.5)


def check_points():
    # Register a small cross on each face. Preserve these projections as a
    # soft constraint; there is no fitting to the gold segmentation here.
    cross = ((0.0, 1.387), (-0.68, 1.387), (0.68, 1.387), (0.0, 0.477), (0.0, 2.247))
    return np.array(
        [
            [(i - 1.5) * stone.PITCH + x, stone.FRONT + stone.TILT * z - stone.RAISED, z]
            for i in range(4)
            for x, z in cross
        ]
    )


def solve(q, index):
    rows = apron.TARGETS[index]
    first = 9 + index * 7
    start = q[first : first + 7].copy()
    keys = [k for k, *_ in rows]
    near = check_points()
    ref = entry.project(start, near)
    across = apron.south([ROOF[k][1:] for k in keys])
    observed = np.array([obs for _, obs, *_ in rows])
    weight = np.array([int(use) / sigma for _, _, sigma, use in rows])
    train = weight > 0
    n = 2 * sum(len(pts) for pts in entry.survey[0].values())
    selection = slice(n) if index == 0 else slice(n, None)
    # Trial weights selected after comparing several camera/roof compromises.
    # Second view sees smaller characters, hence its tighter pixel allowance.
    scale, tolerance = ((1.5, 2.0), (1.0, 1.25))[index]

    def masonry(r, normal):
        state = q[:23].copy()
        state[first : first + 7] = r
        return entry.residual(state, norm=normal, prior=False)[selection]

    def distance(r):
        return entry.project(r, across) - observed

    def motion(r):
        return entry.project(r, near) - ref

    def residual(r):
        return np.r_[
            masonry(r, True), (distance(r) * weight[:, None] * scale).ravel(), motion(r).ravel() / tolerance
        ]

    def summary(r):
        samples = np.vstack((entry.model(q)['ft'], across))
        camera, checks = apron.camera(r, samples)
        diff = distance(r)
        return dict(
            camera=camera,
            projection=checks,
            parameters=r.tolist(),
            wall=rms(masonry(r, False)),
            cross=rms(motion(r)),
            fit=rms(diff[train]),
            withheld=rms(diff[~train]),
            errors=dict(zip(keys, diff.tolist(), strict=True)),
        )

    result = least_squares(residual, start, x_scale='jac')
    if not result.success:
        raise ArithmeticError(result.message)
    a = summary(start)
    b = summary(result.x)
    if not (
        b['fit'] < a['fit']
        and b['withheld'] < a['withheld']
        and b['wall'] < a['wall'] + 1.1
        and b['cross'] < tolerance
    ):
        raise ValueError('Unstable compromise between distant roofs and foreground inscriptions')
    return dict(
        before=a,
        after=b,
        control=[k for k, *_, use in rows if use],
        withheld=[k for k, *_, use in rows if not use],
    )


def make():
    q = entry.surface_fit()
    return dict(
        schema='XL-gate-depth-1',
        image=apron.SIZE,
        units='Corner residuals are component RMS pixels, not surveyed metres.',
        source='https://www.nju.edu.cn/info/3401/490641.htm',
        provenance='Model roof vertices. Ground plan © OpenStreetMap contributors, ODbL 1.0.',
        roof=ROOF,
        views={k: solve(q, i) for i, k in enumerate(['Inscription', 'GateDec'])},
    )


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('destination', type=Path)
    args = cli.parse_args()
    result = make()
    for k, v in result['views'].items():
        for row in ('before', 'after'):
            print(k, row, {s: round(v[row][s], 3) for s in ('wall', 'cross', 'fit', 'withheld')})
    with args.destination.open('x', encoding='utf8') as out:
        json.dump(result, out, ensure_ascii=False, indent=2, allow_nan=False)
        out.write('\n')
