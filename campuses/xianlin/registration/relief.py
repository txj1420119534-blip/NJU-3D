"""Fit a single mounting offset for the four gold characters at the west gate.

Both camera poses come only from architecture. A transfer between oblique
photographs does not resolve where on the slab the stone was originally cut.
Images and the extracted geometry stay in private storage.
"""

import argparse
import hashlib
import json
from pathlib import Path
import sys

import cv2 as cv
import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0, str(Path(__file__).resolve().parent))
import precinct
import west

PINS = (
    '9c6f5356e40ce62ccc0e73e6cfbe5cbf9ed5d06f838495e007dfcf1a770ae40a',
    'c7a5ec4553923c845d8d714ce55ec9e31a32a79797bbbd82fb134ee13f9ab33c',
)
ORDER = '南京大學'


def observations(which, filename):
    if hashlib.sha256(filename.read_bytes()).hexdigest() != PINS[which]:
        raise ValueError('Expected 2013 original or xl-5-14 front 2560')
    im = cv.imread(str(filename))
    if which:
        marks = [(255, 466), (480, 525), (683, 578), (862, 632)]
        boxes = [(x - 80, y - 85, x + 81, y + 86) for x, y in marks]
    else:
        edges = [2266, 2370, 2450, 2532, 2620]
        boxes = [(left, 199, r, 531) for left, r in zip(edges, edges[1:])]
    out = []
    for left, t, r, d in boxes:
        b, g, red = cv.split(im[t:d, left:r].astype('i'))
        target = (
            ((red - b > 36) & (g > 90) & (red > 150)) if which else ((red - b > 42) & (g > 67) & (red > 95))
        )
        if not np.any(target):
            raise ValueError('Reference mask empty')
        out.append((target, np.array([left, t])))
    return out


def project_mask(xyz, camera, patch):
    target, origin = patch
    h, w = target.shape
    mask = np.zeros((4 * h, 4 * w), 'u1')
    uv = camera(xyz.reshape(-1, 3)) - origin
    for triangle in np.rint(uv * 4).astype('i').reshape(-1, 3, 2):
        cv.fillConvexPoly(mask, triangle, 255)
    model = cv.resize(mask, (w, h), interpolation=cv.INTER_AREA) >= 128
    if not model.any():
        raise ValueError('Outside the reference')
    error = (np.argwhere(model).mean(0) - np.argwhere(target).mean(0))[::-1]
    return dict(
        iou=float(np.count_nonzero(model & target) / np.count_nonzero(model | target)),
        offset_px=error.tolist(),
    )


def evaluate(meshes, cameras, windows):
    views = {}
    for key, cam, rows in zip(('west2013', 'xl-5-14'), cameras, windows):
        checks = [project_mask(m, cam, patch) for m, patch in zip(meshes, rows)]
        views[key] = dict(mean_iou=float(np.mean([row['iou'] for row in checks])), by_glyph=checks)
    return views


def solve(meshes, cameras, errors, skip=-1):
    # Estimate image Jacobians near the actual raised letters. Re-project
    # all side and front triangles to score any proposed mounting plane.
    centres = np.array([m.reshape(-1, 3).mean(0) for m in meshes])
    before = np.array([cam(centres) for cam in cameras])
    keep = np.arange(4) != skip

    def residual(delta):
        projected = np.array([cam(centres + delta) for cam in cameras])
        return errors + projected - before

    opt = least_squares(
        lambda d: (residual(d)[:, keep] / np.array([2.0, 3.2])[:, None, None]).ravel(), np.zeros(3)
    )
    if not opt.success or np.linalg.norm(opt.x) > 0.5:
        raise ValueError('Unphysical glyph registration')
    return opt.x


def study(args):
    q = west.solve()
    x, _ = precinct.report(args.map)
    f = precinct.relative(x)
    cameras = (lambda pts: west.project(q, 1, pts) * 2, lambda pts: precinct.project(f, 0, 'f', pts))
    windows = [observations(i, path) for i, path in enumerate((args.old, args.panorama))]
    with np.load(args.triangles, allow_pickle=False) as data:
        scale = float(data['west_scale'])
        offset = data['west_movement'] if 'west_movement' in data else np.zeros(3)
        measured = [
            np.concatenate([data[key + str(i)] for key in ('west_xyz', 'west_returns')]) / scale
            for i in range(4)
        ]
        for i in range(4):
            side = data['west_returns' + str(i)][:, :, 1]
            face = data['west_xyz' + str(i)][:, :, 1]
            if abs(float(side.min() - face.min())) > 0.00013 or np.ptp(side) < 0.001:
                raise ValueError('Stale stone clipping plane. Re-extract triangles with campus/review.py')
    meshes = [m - offset for m in measured]
    before = evaluate(meshes, cameras, windows)
    errors = np.array([[q['offset_px'] for q in row['by_glyph']] for row in before.values()])
    shift = solve(meshes, cameras, errors)
    held = []
    for i in range(4):
        d = solve(meshes, cameras, errors, i)
        rows = [project_mask(meshes[i] + d, cam, p[i]) for cam, p in zip(cameras, windows)]
        held.append(
            dict(
                omitted=ORDER[i],
                shift_mm=(d * scale * 1000).round(3).tolist(),
                iou=[row['iou'] for row in rows],
                centroid_error_px=[float(np.linalg.norm(row['offset_px'])) for row in rows],
            )
        )
    return dict(
        order=ORDER,
        shift_units=shift.tolist(),
        shift_mm=(shift * scale * 1000).round(3).tolist(),
        applied_shift_mm=(offset * scale * 1000).round(3).tolist(),
        original=before,
        predicted=evaluate([m + shift for m in meshes], cameras, windows),
        reloaded=evaluate(measured, cameras, windows),
        leave_one_letter_out=held,
        note='Both photographs constrain the plane. These tests do not measure physical placement.',
    )


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ('map', 'triangles', 'old', 'panorama'):
        parser.add_argument(k, type=Path)
    cv.setNumThreads(1)
    print(json.dumps(study(parser.parse_args()), ensure_ascii=False, indent=1, allow_nan=False))
