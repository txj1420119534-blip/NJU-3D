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
from gym import BASIS, ORIGIN, frame, intersect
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


def court_lines(q):
    """Intersect the visible drains with the apron and compare edge directions."""
    view = sessions()["GymSW2025"]
    scale = np.array([2048, 1125]) / view["size"]
    origin = np.array(corner(0, 0, 0))
    across = corner(1, 0, 0) - origin
    result = []
    for x, clicks in [
        (-33.956, [[1610, 1048], [1830, 1063], [2041, 1084]]),
        (-19.26, [[1517, 970], [1786, 982], [2041, 995]]),
    ]:
        # Depth along a nearly horizontal line is poorly conditioned. Measure
        # the normal distance on the image as well as the spread on the plane.
        xyz = intersect(view, q, clicks / scale, np.array([0.0, 0.0, 0.027]), np.array([0, 0, 1]))
        a, b = frame(view, q, np.array([corner(x, y, 0.027) for y in (-36, -49)])) * scale
        normal = np.array([a[1] - b[1], b[0] - a[0]]) / np.linalg.norm(b - a)
        result.append(
            dict(
                mark_px=clicks,
                plane_x_m=(xyz - origin) @ across,
                model_x_m=x,
                normal_px=(clicks - a) @ normal,
            )
        )
    return result


def inspect_screen(q, path):
    """Estimate spacing along projected 19 m strips. Never rescale the building."""
    from PIL import Image
    from scipy.ndimage import gaussian_filter1d, map_coordinates

    view = sessions()["GymSW2025"]
    with Image.open(path) as im:
        width, height = im.size
        if width < 960 or abs(width / height - 980 / 540) > 0.009:
            raise ValueError("Use the uncropped west camera at 960 px or wider")
        gray = np.asarray(im.convert("RGB"), dtype=float).mean(axis=2)
    step = 0.004
    distance = np.arange(0, 19, step)
    weight = np.hanning(len(distance))
    nfft = 32768
    freq = np.fft.rfftfreq(nfft, step)
    band = np.flatnonzero((freq > 1.8) & (freq < 5.3))
    readings = []
    for side in ("west", "south"):
        x, y = (np.full_like(distance, -0.18), distance)
        if side == "south":
            x, y = y, x
        for z in (8.35, 9.4, 12.84, 16.41):
            xyz = np.column_stack(corner(x - 32.58, y - 32.5, np.full_like(x, z)))
            uv = frame(view, q, xyz) * width / 980
            uv[:, 1] += (height - width * 540 / 980) / 2
            if np.any(uv < 0) or np.any(uv >= [width, height]):
                raise ValueError("Projected strip outside the camera")
            trace = map_coordinates(gray, uv.T[::-1] - 0.5, order=1)
            wave = (trace - gaussian_filter1d(trace, 0.126 / step)) * weight
            spectrum = np.abs(np.fft.rfft(wave, nfft))
            peak = band[np.argmax(spectrum[band])]
            strength = 2 * spectrum[peak] / weight.sum()
            if strength < 2:
                raise ValueError(f"No usable signal on {side} at {z} m")
            readings.append(dict(side=side, z_m=z, pitch_m=1 / freq[peak], amplitude=strength))
    pitches = [i["pitch_m"] for i in readings]
    return dict(size=[width, height], pitch_median_m=np.median(pitches), strips=readings)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    p.add_argument(
        "--pad", type=float, default=-3.60, help="Gym ground Z, baked into both eye and aim exactly once"
    )
    p.add_argument(
        "--screens", nargs="+", type=Path, help="Uncropped photo 10 and west trial renders, in order"
    )
    args = p.parse_args()
    cam, report = make(args.pad)
    q = report["GymSW2025"]["local_camera"]
    court = dict(drains=court_lines(q), screens=[inspect_screen(q, f) for f in args.screens or []])
    args.out.mkdir(exist_ok=False)
    write(args.out / "cameras.json", cam)
    write(args.out / "report.json", report)
    write(args.out / "court.json", court)
    for key, sol in report.items():
        print(key, sol["local_camera"].round(4), sol["control_rms_px"])
        print("check offsets, px", sol["held_px"].round(1))
