"""Recover solar profile angle from upper limit of direct light at the Du Xia scroll.

Measurements at native 1920x1080 inside the official film. The horizontal
soffit edge constrains elevation relative to the facade. One such edge
cannot determine an absolute date, true azimuth or time of photography.
"""

from pathlib import Path
import sys
import json
import argparse
from math import sin, cos, radians, degrees, atan, asin, pi, atan2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent / 'library'
sys.path.insert(0, str(ROOT.resolve()))
from visitor_control import board, SPAN, SILL
from plan import AZ

SAMPLES = [(1092, 470), (1174, 533), (1261, 597), (1351, 664), (1443, 746)]


def basis(camera):
    e = np.array(camera['eye'])
    fw = np.array(camera['aim']) - e
    fw /= np.linalg.norm(fw)
    rt = np.cross(fw, (0, 0, 1))
    rt /= np.linalg.norm(rt)
    up = np.cross(rt, fw)
    roll = camera['roll_rad']
    right = cos(roll) * rt - sin(roll) * up
    vert = sin(roll) * rt + cos(roll) * up
    return e, fw, right, vert


def unproject(camera):
    e, fw, right, vert = basis(camera)
    R = np.array([[cos(AZ), sin(AZ), 0], [-sin(AZ), cos(AZ), 0], [0, 0, 1.0]])
    a, b = np.array(board(0, 0, 0)), np.array(board(SPAN, 0, 0))
    normal = np.cross(b - a, [0.0, 0.0, 1.0])

    def project(x, y):
        u = (x - 960) * camera['sensor'] / camera['lens'] / 1920
        v = (540 - y) * camera['sensor'] / camera['lens'] / 1920
        p = R @ e
        d = R @ (fw + right * u + vert * v)
        t = (a - p) @ normal / (d @ normal)
        uv = (p + t * d - a) @ (b - a) / SPAN
        offset = 0.074 if 1.223 < uv < 3.523 else 0.0005
        return p + d * ((a - p) @ normal + offset * SPAN) / (d @ normal)

    return np.array([project(*q) for q in SAMPLES])


def calibration(camera):
    observed = unproject(camera)
    dy = observed[:, 1] + 9.7125
    dz = SILL + 8.3345 - observed[:, 2]
    q = dy @ dz / (dy @ dy)
    return dict(
        observed_m=observed.tolist(),
        slope=q,
        profile_deg=degrees(atan(q)),
        leave_one_out=[(dy @ dz - dy[i] * dz[i]) / (dy @ dy - dy[i] ** 2) for i in range(len(dy))],
        errors_m=(dy * q - dz).tolist(),
    )


def sun(k, az):
    alt = atan(k * cos(radians(az + degrees(AZ) - 180)))
    decl = asin(
        sin(radians(32.1160364)) * sin(alt)
        + cos(radians(32.1160364)) * cos(alt) * cos(radians(az + 1.03968))
    )
    ha = atan2(
        -cos(alt) * sin(radians(az + 1.03968)),
        sin(alt) * cos(radians(32.1160364))
        - cos(alt) * sin(radians(32.1160364)) * cos(radians(az + 1.03968)),
    )
    return dict(
        grid_azimuth_deg=az,
        elevation_deg=degrees(alt),
        declination_deg=degrees(decl),
        solar_hour=12 + 12 / pi * ha,
    )


def compare_mask(camera, data, photo_path):
    """Compare window screen projections in material space, using only local evidence."""
    import cv2

    cv2.setNumThreads(1)
    frame = cv2.imread(str(photo_path))
    if frame is None or frame.shape != (1080, 1920, 3):
        raise ValueError('Expected the original, uncropped 1920x1080 frame')

    def project(points):
        e, fw, right, vert = basis(camera)
        f = 1920 * camera['lens'] / camera['sensor']
        d = points - e
        return np.array([960 + f * (d @ right) / (d @ fw), 540 - f * (d @ vert) / (d @ fw)]).T.astype('f')

    pts = data['points']
    a = data['az']
    zs = data['zs']
    us = data['us']
    j, h, w = data['shade'].shape
    uv = project(pts).reshape(h, w, 2)
    photo = cv2.remap(frame, uv, None, cv2.INTER_CUBIC)
    grey = cv2.cvtColor(photo, cv2.COLOR_BGR2GRAY).astype('f')
    x, z = np.meshgrid(us, zs)
    allMasks = data['shade'].astype('f')
    # Empirical rasterized penumbra: 9.3 mrad solar disk, 6-11 m distance.
    pred = np.array([cv2.GaussianBlur(m, (7, 7), 1.07) for m in allMasks])
    eligible = (np.max(pred, 0) > 0.94) & (np.mean(pred, 0) > 0.417)
    samples = {}
    wood = (x < 1.145) & (x > 0.22) & (z > 1.63) & (z < 4.666)
    paper = (x > 1.35) & (x < 3.386) & (z > 1.59) & (z < 3.8) & (grey > 110)

    def test(name, mask, obs, project):
        if not mask.any():
            return
        observed, values = obs[mask], project[:, mask]

        def norm(x):
            t = x - x.mean(-1, keepdims=True)
            return t / (np.linalg.norm(t, axis=-1, keepdims=True) + 1e-11)

        scores = norm(values) @ norm(observed)
        best = np.argmax(scores)
        samples[name] = dict(
            samples=int(mask.sum()),
            peak_deg=float(a[best]),
            correlation=float(scores[best]),
            at_135_5=float(scores[a == 135.5][0]),
        )

    test('direct+edge', wood, grey, pred)
    test('paper', paper & eligible, grey, pred)
    test('wood', wood & eligible, grey, pred)
    test('top', wood & eligible & (z > 2.966), grey, pred)
    test('bottom', wood & eligible & (z <= 2.966), grey, pred)
    if not samples:
        raise ValueError('Empty region')

    return samples


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('library', type=Path)
    ap.add_argument('--screen', nargs=2, metavar=('MASKS.npz', 'FRAME.png'), type=Path)
    args = ap.parse_args()
    camera = json.loads(args.library.read_text())['cameras']['scroll']
    fit = calibration(camera)
    fit['candidates'] = [sun(fit['slope'], i) for i in sorted([*range(120, 181, 5), 135.5])]
    if args.screen:
        mask, photo = args.screen
        with np.load(mask, allow_pickle=False) as data:
            if abs(float(data['slope']) - fit['slope']) > 1e-7:
                raise ValueError('Projection changed. Regenerate the screen.')
            fit['grid_score'] = compare_mask(camera, data, photo)
    print(json.dumps(fit, indent=2, allow_nan=False))
