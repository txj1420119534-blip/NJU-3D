"""Turn six measured pen paths into four patterns in the teaching block's wall planes."""

import argparse
from pathlib import Path
import json
import sys
import hashlib

import numpy as np
from scipy.interpolate import PchipInterpolator
import shapely as sh

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
sys.path.insert(0, str(here.parents[1] / 'campus'))
from sign_planes import NAMES, CENTRES, PIXELS, PPM
from epigraphy import encode


def line(controls):
    # Each local mark is u, v, pen radius. The tangent can bend and
    # the nib can taper without oscillating past the measured extrema.
    arr = np.array(controls, float).reshape(-1, 3)
    if (
        not 2 <= len(arr) <= 50
        or not np.isfinite(arr).all()
        or arr.min() <= 0
        or arr.max() >= PIXELS
        or arr[:, 2].max() > 32
    ):
        raise ValueError('Check a stroke in the supplied register')
    distance = np.r_[0.0, np.linalg.norm(np.diff(arr[:, :2], axis=0), axis=1).cumsum()]
    samples = PchipInterpolator(distance, arr)(np.linspace(0, distance[-1], int(distance[-1] / 4) + 3))
    nib = sh.buffer(sh.points(samples[:, :2]), samples[:, 2], quad_segs=4)
    pieces = sh.convex_hull(sh.union(nib[:-1], nib[1:]))
    return sh.union_all(pieces)


def form(paths):
    if not 2 <= len(paths) <= 32:
        raise ValueError('Expected independent strokes')
    parts = sh.union_all([line(row) for row in paths])
    # Round brush overlaps while keeping disconnected dots and counters.
    parts = parts.buffer(1.05).buffer(-1.05).simplify(0.82)
    parts = sh.set_precision(parts, 0.16)
    if not parts.is_valid or parts.area < 500:
        raise ValueError('Empty or invalid plate')
    return parts


def project(record):
    plates = {}
    data = record['glyphs']
    if ''.join(row[0] for row in data) != NAMES or len(data) != 6:
        raise ValueError('Expected two independent three-character plates')
    for key, group in enumerate(([0, 1, 2], [3], [4], [5])):
        shapes = []
        for i in group:
            xy = CENTRES[i]
            raw = form(data[i][1])
            moved = sh.transform(raw, lambda p: (p - PIXELS / 2) / PPM * [1.0, -1.0] + xy)
            shapes.append(moved)
        joined = sh.union_all(shapes)
        x, y, x1, y1 = joined.bounds
        shape = encode([joined])[0]
        if abs(shape['width'] - (x1 - x) / (y1 - y)) > 0.00001:
            raise ValueError('Anisotropic text scaling')
        plates['north' if key == 0 else 'east' + str(key)] = dict(
            text=''.join(data[i][0] for i in group),
            vertices=sum(len(s) // 3 for i in group for s in data[i][1]),
            width=x1 - x,
            height=y1 - y,
            geometry=shape,
        )
    return plates


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('strokes', type=Path)
    ap.add_argument('output', type=Path)
    a = ap.parse_args()
    data = a.strokes.read_bytes()
    obj = project(json.loads(data))
    print({k: (v['text'], v['width'], v['height'], len(v['geometry']['faces'])) for k, v in obj.items()})
    out = dict(strokes=hashlib.sha256(data).hexdigest(), plates=obj)
    with a.output.open('x', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, allow_nan=False)


if __name__ == '__main__':
    main()
