"""Read the banner and mast stations beside Xingyun Lou.

The frame called Xingyun2025 comes from a 2025 article. Its exhibition
belongs to winter 2022/23. Reuse the existing camera for comparison and
supply a second, explicitly labelled short-range fit for the earlier view.
"""

import argparse
import json
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from fit import measure

# Measurements on a 1216 x 811 working image (no margin).
WIDTH, HEIGHT = 1216, 811
RATIO = WIDTH / 1280
FEET = np.array([[243, 693], [363, 682], [444, 676], [1032, 756]], float)
TIPS = np.array([[227, 419], [357, 448], [440, 469], [980, 212]], float)
BOARD = np.array([[471, 677], [471, 467], [685, 520], [685, 659]], float)
JAMB = np.array(
    [
        [-99, -16.5, 0.028, 208, 696],
        [-99, -16.5, 0.84, 208, 641],
        [-76.5, -29.96, 5.42, 1123, 477],
        [-76.5, -29.96, 6.56, 1123, 450],
    ]
)
# Kept out: an apparent corner partly covered by the board and the
# left jamb behind the awning. Uncertain identification of the reveal.
CHECK = np.array(
    [[-76.5, -16.5, 5.42, 694, 537], [-71.15, -22.13, 0.04, 879, 656], [-71.15, -22.13, 4.32, 879, 583]]
)
GROUND = 0.044


def project(q, xyz):
    return measure.project(q, xyz) * RATIO


def delta(q, points):
    return project(q, points[:, :3]) - points[:, 3:]


def rms(z):
    return float(np.sqrt((z * z).sum() / len(z)))


def vertical(feet, h):
    return np.c_[feet, np.broadcast_to(np.asarray(h), len(feet))]


def points(t):
    return np.array([[t[0], t[1], GROUND], [t[0], t[1], t[4]], [t[2], t[3], t[4]], [t[2], t[3], GROUND]])


def solve():
    spec = measure.VIEWS['Xingyun2025']
    base = measure.photo('Xingyun2025', spec)[1]['local_camera']
    hard = np.array(spec['ties'], dtype=float)[:11]
    hard[:, 3:] *= RATIO
    flags = np.array([[-98.48, -17.31], [-96.85, -17.42], [-95.42, -17.56], [-97.35, -27.1]])
    approx = np.array([-94.6, -17.14, -87.2, -17.18, 4.28])

    def records(p):
        q = p[:9]
        stake = p[9:17].reshape(-1, 2)
        top = p[17:21]
        return {
            'wall': delta(q, hard),
            'step_and_screen': delta(q, JAMB),
            'feet': project(q, vertical(stake, GROUND)) - FEET,
            'tips': project(q, vertical(stake, top)) - TIPS,
            'board': project(q, points(p[21:])) - BOARD,
            'holdout': delta(q, CHECK),
        }

    def objective(p):
        err = records(p)
        # Let the camera move down toward the kerb. Keep the exhibition
        # masts parallel, with separately telescoping poles.
        return np.r_[
            err['wall'].ravel() / 4.0,
            err['step_and_screen'].ravel() / 5.0,
            err['feet'].ravel() / 4.0,
            err['tips'].ravel() / 4.0,
            err['board'].ravel() / 5.0,
            (p[:9] - base) / [5, 5, 0.38, 70, 0.16, 0.22, 0.1, 85, 134],
            (p[9:17] - flags.ravel()) / [0.51, 0.237, 0.61, 0.29, 0.74, 0.47, 0.76, 0.99],
            (p[17:21] - 4.19) / 0.37,
            (p[21:] - approx) / [0.65, 0.34, 1.97, 1.45, 0.43],
        ]

    start = np.r_[base, flags.ravel(), [4.2] * 4, approx]
    bounds = np.array([[-np.inf, np.inf]] * len(start))
    bounds[2] = [1.07, 1.78]
    bounds[10:15:2] = [-18.37, -17.31]
    bounds[22:26:2] = [-19.97, -16.96]
    sol = least_squares(objective, start, bounds=bounds.T, loss='soft_l1', f_scale=2.2, x_scale='jac')
    if not sol.success:
        raise ValueError(sol.message)
    p = sol.x
    q = p[:9]
    scores = records(p)
    stake = p[9:17].reshape(-1, 2)
    tip = p[17:21]
    if rms(scores['board']) > 10 or rms(scores['wall']) > 10 or rms(scores['step_and_screen']) > 13:
        raise ValueError({k: rms(v) for k, v in scores.items()})
    # The two far masts are inferred from the diminishing heights on
    # the right. Only the near plinth is seen to the floor.
    masts = vertical(stake, tip).tolist()
    for x, y, h in ((1.64, -0.48, 4.21), (3.15, -1.13, 4.11)):
        masts.append([stake[-1, 0] + x, stake[-1, 1] + y, h])
    camera = dict(
        eye=measure.world(q[:3]).tolist(),
        aim=measure.world(q[:3] + 100.0 * measure.rotation(q[:7])[2]).tolist(),
        aspect=2048 / 1366,
        roll_rad=float(q[6]),
        lens=float(q[3] * 36 / 1280),
        shift=[0.5 - q[7] / 1280, (q[8] - 427) / 1280],
        mood='day',
        label='XingyunWinter',
    )
    return dict(
        size=[WIDTH, HEIGHT],
        camera=camera,
        pose=q.tolist(),
        masts=masts,
        corners=points(p[21:]).tolist(),
        pixels={k: rms(v) for k, v in scores.items()},
        baseline=dict(
            wall=rms(delta(base, hard)),
            step_and_screen=rms(delta(base, JAMB)),
            holdout=rms(delta(base, CHECK)),
        ),
        date_note='Photograph published 2025. Banner corresponds to the 2022/12 to 2023/03 exhibition.',
    )


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('output', type=Path)
    a = p.parse_args()
    doc = solve()
    a.output.parent.mkdir(parents=True, exist_ok=True)
    with a.output.open('x', encoding='utf8') as f:
        json.dump(doc, f, indent=2)
    print(doc['pixels'])
    print(doc['baseline'])
