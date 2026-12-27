"""Perspective study of the occupied platform and the far SW corner, 2025.

NJU campus scenery, 2025-05-28, https://www.nju.edu.cn/info/4031/421711.htm.
No pixels embedded. Control points are hand readings, 1024×576 or 980×540.
Coordinates relative to w99814425, © OpenStreetMap contributors, ODbL 1.0.
"""

from pathlib import Path
import argparse
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gym import BASIS, ORIGIN, frame
from lake import rotation, rms, write


def corner(x, y, z):
    c, s = np.cos(0.01714), np.sin(0.01714)
    return [x * c - y * s - 2.185, y * c + x * s - 2.124, z]


def sessions():
    w, d, cap = 32.58, 32.50, 20.181
    tip, west, fork = (41.27, -35.34), (25.61, -43.11), (32.45, -16.81)
    return {
        "Gym2025": dict(
            size=[1024, 576],
            seed=[54.0, -30.0, 6.04, 506.0, -1.29, 0.26, 0.001],
            scale=[12, 12, 0.29, 130, 0.3, 0.23, 0.02],
            anchor=[
                [corner(w, -d, cap), [303, 195]],
                [[*tip, 9.63], [213, 311]],
                [[*tip, 4.59], [166, 527]],
                [[*west, 9.63], [88, 382]],
                [[*west, 4.59], [49, 490]],
                [[*fork, 9.63], [577, 392]],
                [[*fork, 4.59], [578, 475]],
                [corner(w, -6.73, 11.05), [642, 375]],
                [corner(w, -6.73, 4.59), [649, 469]],
            ],
            holdout=[
                [corner(w + 0.23, -d + 5.21, 18.548), [388, 233]],
                [corner(w, -d, 14.02), [288, 299]],
                # Intersection of the red edge with the lobby roof is a
                # sightline, not a fixed point on the wall. Instead use
                # the recessed doorway lintel by the return of the annex.
                [[36.383, -9.504, 8.96], [700, 391]],
            ],
        ),
        "GymSW2025": dict(
            size=[980, 540],
            seed=[-53.0, -55.0, 1.63, 536.0, 0.787, 0.23, 0.0],
            scale=[18.0, 18.0, 0.29, 143.0, 0.3, 0.24, 0.02],
            anchor=[
                [corner(-w, -d, cap), [490, 53]],
                [corner(-w, -d, 0.0), [490, 477]],
                [corner(-w, d, cap), [152, 304]],
                [corner(w, -d, cap), [817, 304]],
                [corner(-w, d, 0.0), [109, 440]],
                [corner(w, -d, 0.0), [866, 432]],
            ],
            holdout=[
                [corner(-w, -d, 14.02), [490, 147]],
                [corner(-w, -d, 10.38), [490, 224]],
                [[*west, 9.63], [918, 356]],
            ],
        ),
    }


def solve(row):
    pts, uv = map(np.array, zip(*(row["anchor"] + row["holdout"])))
    n = len(row["anchor"])

    def err(q):
        return np.r_[((frame(row, q, pts)[:n] - uv[:n]) / 4).ravel(), (q - row["seed"]) / row["scale"]]

    fit = least_squares(err, row["seed"], loss="soft_l1", f_scale=1.6, x_scale="jac")
    q = fit.x
    if not fit.success or np.min((pts - q[:3]) @ rotation(q)[2]) < 0.5:
        raise ValueError("Invalid pose")
    delta = frame(row, q, pts) - uv
    return dict(local_camera=q, control_rms_px=rms(delta[:n]), control_px=delta[:n], held_px=delta[n:])


def make(pad):
    cameras, report = {}, {}
    base = np.r_[ORIGIN[:2], pad]
    for name, row in sessions().items():
        summary = solve(row)
        report[name] = dict(size=row["size"], pad_z_m=pad, **summary)
        q = summary["local_camera"]
        width, height = row["size"]
        cameras[name] = dict(
            eye=q[:3] @ BASIS + base,
            aim=(q[:3] + 35 * rotation(q)[2]) @ BASIS + base,
            lens=36 * q[3] / width,
            aspect=width / height,
            roll_rad=q[6],
            mood="day",
        )
    return cameras, report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    p.add_argument(
        "--pad", type=float, default=-3.60, help="Gym ground Z, baked into both eye and aim exactly once"
    )
    args = p.parse_args()
    cam, report = make(args.pad)
    args.out.mkdir(exist_ok=False)
    write(args.out / "cameras.json", cam)
    write(args.out / "report.json", report)
    for key, sol in report.items():
        print(key, sol["local_camera"].round(4), sol["control_rms_px"])
        print("check offsets, px", sol["held_px"].round(1))
