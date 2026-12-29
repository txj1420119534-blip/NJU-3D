"""Estimate December floodlight extents without refitting either plaque camera.

The two 3840x2160 frames are from NJU, /info/3401/490641.htm.  The dark
connected components around the four housings, luma < 87, are measurements,
not the contours of the letters. Their bases disappear into the grass.
"""

from pathlib import Path
import json
import argparse
import sys
import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0, str(Path(__file__).resolve().parent))
import entry

BOX = np.array(
    [
        [[22, 1537, 64, 1572], [614, 1544, 675, 1587], [1468, 1565, 1573, 1614], [2887, 1586, 3061, 1655]],
        [
            [1302, 2050, 1332, 2063],
            [1751, 2048, 1782, 2062],
            [2182, 2048, 2213, 2061],
            [2612, 2045, 2645, 2058],
        ],
    ],
    float,
)
GROUND = 0.089
OLD = np.arange(4) * 6.524 - 9.786


def shape(w, h, depth, tilt, base):
    # Bound the cooling fins, glass and brackets by one inclined enclosure.
    return np.array(
        [
            [i * w, j * depth - z * tilt, base + z]
            for i in (-0.5, 0.5)
            for j in (-0.5, 0.5)
            for z in (0.0, h)
        ]
    )


def project(cams, verts):
    q = np.array([entry.project(cam, verts.reshape(-1, 3)) for cam in cams]).reshape(2, 4, -1, 2)
    return np.concatenate([q.min(2), q.max(2)], axis=-1)


def estimate():
    cameras = entry.surface_fit()[9:23].reshape(2, 7)
    original = np.array(
        [
            [i * 0.549, -0.004 + j * 0.163 - (z - 0.217) * 0.169, z]
            for i in (-0.5, 0.5)
            for j in (-0.5, 0.5)
            for z in (0.217, 0.465)
        ]
    )
    original = np.vstack(
        [original, [[i * 0.395, -0.055 + j * 0.341, 0.105] for i in (-0.5, 0.5) for j in (-0.5, 0.5)]]
    )
    old = original[None] + np.column_stack([OLD, np.full(4, -4.471), np.zeros(4)])[:, None]
    start = np.r_[0.448, 0.2, 0.103, 0.401, 0.105, np.column_stack([OLD, np.full(4, -4.496)]).ravel()]
    prior = np.r_[0.042, 0.029, 0.026, 0.14, 0.016, np.tile([0.155, 0.15], 4)]

    def model(p):
        mounts = np.column_stack([p[5:].reshape(4, 2), np.zeros(4)])
        return project(cameras, shape(*p[:5])[None, :, :] + mounts[:, None, :])

    def err(p):
        r = model(p) - BOX
        # Adjacent tree trunk and the edge of frame clip part of the far lamp.
        r[0, 0, 0] *= 0.41
        return np.r_[
            (r[0] / np.array([4.0, 4.0, 5.0, 7.0])[:, None]).ravel(),
            r[1].ravel() / 2.3,
            (p - start) / prior,
        ]

    low = start - 3 * prior
    low[:5] = [0.345, 0.114, 0.065, 0.165, GROUND]
    fit = least_squares(err, start, loss='soft_l1', x_scale=prior, bounds=(low, start + 3 * prior))
    p = fit.x.round(4)
    d0 = project(cameras, old) - BOX
    d1 = model(p) - BOX

    def rms(d):
        return np.sqrt(np.mean(d**2, axis=(1, 2))).round(3)

    if not fit.success or not np.all(rms(d1) < rms(d0)) or max(abs(p[5::2] - OLD)) > 0.29:
        raise ValueError('Changed gate or check the four light boxes')
    return dict(
        frame_px=[3840, 2160],
        local_m=p[5:].reshape(-1, 2).tolist(),
        width_m=p[0],
        height_m=p[1],
        depth_m=p[2],
        incline=p[3],
        foot_m=p[4],
        prior_rms_px=rms(d0).tolist(),
        rms_px=rms(d1).tolist(),
        residual_px=d1.round(3).tolist(),
    )


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('target', type=Path)
    args = cli.parse_args()
    data = estimate()
    with args.target.open('x') as f:
        json.dump(data, f, indent=2, allow_nan=False)
    print(data)
