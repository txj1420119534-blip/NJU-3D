"""Build the walking envelope from the checked, textured Du Xia file.

All 3D tests run on the actual triangles. The five slots at a plan position
store independent supports, including one above another at switchbacks. They
are storage bins, not links between floors. Only horizontal neighbours with
a small change of height are connected.
"""

import argparse
from base64 import b64encode
import hashlib
import json
import struct
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / 'film' / 'miniature')]
from plates import triangles, digest, LEFT, TOP, HEIGHT, WIDTH
from plan import STAIRS, LEVEL, ROUTE
from alignment import OFFSET
from sheets import NOTES
import trails

STEP = 0.10
W, H = round(WIDTH / STEP), round(HEIGHT / STEP)
X0, Y0 = LEFT + STEP / 2, TOP - HEIGHT + STEP / 2
VOID = -32768
RISE = 198  # mm, compared after rounding
LAYERS = len(LEVEL) - 1


def support(labels):
    obj, finish = labels
    obj = obj.removeprefix('xianlin_bld_duxia_01_')
    finish = finish.removeprefix('xianlin_mat_duxia_').removesuffix('_01')
    return (
        (obj.startswith('deck_') and finish in ('tile', 'carpet'))
        or (obj.startswith('switchback_f') and finish == 'paving')
        or (obj == 'plaza_steps' and finish in ('cap', 'paving', 'limestone'))
        or (obj == 'threshold_fittings' and finish == 'slab')
        or (obj == 'court' and finish in ('court', 'paving'))
    )


def layers(glb, review):
    geometry, _ = triangles(glb, review, names=True)
    floor = np.full((LAYERS, H, W), -500.0, dtype='f')
    flags = np.zeros_like(floor, dtype='u1')
    with TemporaryDirectory() as folder:
        fn = trails.library(Path(folder))
        trails.exercise(fn)
        for guard in (False, True):
            count = 0
            for t, labels in geometry():
                if not guard and not support(labels):
                    continue
                count += len(t)
                if not guard:
                    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
                    t = t[(n[:, 2] > 0) & (np.square(n[:, :2]).sum(axis=1) < (0.185 * n[:, 2]) ** 2)]
                if not len(t):
                    continue
                lo = t[:, :, 2].min()
                hi = t[:, :, 2].max()
                for k, z in enumerate(LEVEL[:-1]):
                    # A shallow bevel starts below 2F. Keep it and the
                    # upper south landing in the same bin as the entrance.
                    start, stop = z - 0.092, LEVEL[k + 1] - 0.092
                    if guard:
                        start += 0.28
                        stop += 2.04
                    if hi < start or lo > stop:
                        continue
                    fn(W, H, X0, Y0, STEP, floor[k], flags[k], t, len(t), 3 if guard else 0, start, stop)
            if guard and count != review['expanded']:
                raise ValueError('Did not test all instances for headroom')
    return np.where(floor < -100, VOID, np.rint(floor * 1000)).astype('<i2'), flags


def inset(floor, flags):
    """Avoid standing on unsupported edges even where the body clears."""
    x = floor.astype('i4')
    valid = (x != VOID) & (flags == 0)
    if np.any(valid[:, [0, -1]]) or np.any(valid[:, :, [0, -1]]):
        raise ValueError('Extend the plan window')
    for offset in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        adjacent = np.roll(x, offset, axis=(1, 2))
        ok = np.abs(x - adjacent) <= RISE
        for a, b in ((slice(1, None), slice(-1)), (slice(-1), slice(1, None))):
            ok[a] |= np.abs(x[a] - adjacent[b]) <= RISE
        valid &= ok
    return np.where(valid, floor, VOID).astype('<i2')


def runs(g):
    """One run stays on its row and never changes elevation."""
    starts = (g != VOID) & (np.roll(g, 1, axis=2) != g)
    ends = (g != VOID) & (np.roll(g, -1, axis=2) != g)
    a, b = np.flatnonzero(starts), np.flatnonzero(ends)
    if np.any(a // W != b // W):
        raise ValueError('Check row terminators')
    return a, b, starts


def main_component(g):
    # Collapse constant-height runs. For two overlapping runs on different
    # rows the first overlapping cell is the beginning of at least one run.
    # Also test sideways transfers between layers at stepped landings.
    first, last, starts = runs(g)
    labels = starts.cumsum(dtype='i4').reshape(g.shape)
    pairs = []
    for dx, dy, dk in ((1, 0, 0), (0, 1, 0), (1, 0, 1), (-1, 0, 1), (0, -1, 1), (0, 1, 1)):
        delta = dx + W * (dy + H * dk)
        candidates = np.union1d(first, first - delta)
        a = candidates[(candidates >= 0) & (candidates + delta < g.size)]
        b = a + delta
        x, y = g.ravel()[a], g.ravel()[b]
        u, v = labels.ravel()[a], labels.ravel()[b]
        mask = (x != VOID) & (y != VOID) & (np.abs(x.astype(int) - y) <= RISE) & (u != v)
        pairs.append(np.stack([u[mask], v[mask]]))
    i, j = np.hstack(pairs)
    graph = coo_matrix((np.ones(len(i), dtype='u1'), (i, j)), shape=(len(first) + 1,) * 2)
    n, indices = connected_components(graph, directed=False)
    # The front staircase, not an arbitrary disconnected patch, is the seed.
    x, y, z = entry()
    k, r, c = cell(g, x, y, z)
    target = indices[labels[k, r, c]]
    mask = (g != VOID) & (indices[labels] == target)
    if mask.sum() < 0.9 * np.count_nonzero(g != VOID):
        raise ValueError('Check doors, stairs and the approach')
    return np.where(mask, g, VOID).astype('<i2'), n - 1


def cell(g, x, y, z):
    col, row = round((x - X0) / STEP), round((y - Y0) / STEP)
    if not (0 <= row < H and 0 <= col < W):
        raise ValueError('Off sheet')
    diff = np.abs(g[:, row, col].astype(float) - 1000 * z)
    ids = np.flatnonzero(diff <= RISE)
    if len(ids) != 1:
        raise ValueError(('Missing or overlapping support', x, y, z, ids))
    return int(ids[0]), row, col


def entry():
    # First complete tread of the outdoor stair. No invented ground beyond.
    return -4.75, -37.25 + 0.555 / 2, 4.75 / 30


def audit(g):
    def track(points):
        length = 0
        prev = None
        for a, b in zip(points, points[1:]):
            samples = 1 + round(np.linalg.norm(np.subtract(a, b)) * 30)
            for q in np.linspace(a, b, samples + 1):
                loc = cell(g, *q)
                if prev is not None:
                    if (
                        abs(int(g[loc]) - int(g[prev])) > RISE
                        or sum(abs(a - b) for a, b in zip(loc[1:], prev[1:])) > 1
                    ):
                        raise ValueError(('Broken test path', q))
                prev = loc
                length += 1
        return length

    # Trace the centre of the south stair, across the vestibule to the hall.
    count = track([entry(), *ROUTE['south'][2:9]])
    errors = []
    for i, y in enumerate((-37.25, -30.15, -23.05)):
        for j in range(10):
            z = (10 * i + j + 1) * 4.75 / 30
            pos = cell(g, -4.75, y + 0.555 * (j + 0.5), z)
            errors.append(abs(float(g[pos]) - z * 1000))
    if max(errors) > 0.51:
        raise ValueError('Check the 30 exterior treads')
    circuits = []
    for k, (z, t) in enumerate(zip(LEVEL, LEVEL[1:-1])):
        mid = (t + z) / 2
        for j, (x, y) in enumerate(STAIRS):
            a, b = x + 1.18, x + 3.32
            path = [
                [a, y - 0.86, z],
                [a, y, z],
                [a, y + 4.48, mid],
                [a, y + 5.41, mid],
                [b, y + 5.41, mid],
                [b, y + 4.48, mid],
                [b, y, t],
                [b, y - 0.86, t],
                [a, y - 0.86, t],
            ]
            circuits.append(dict(floor=k + 1, stair=j + 1, samples=track(path)))
    return dict(south=count, treads=len(errors), max_mm=max(errors), flights=circuits)


def encode(g):
    first, last, _ = runs(g)
    words = np.empty((len(first), 2), dtype='<u4')
    words[:, 0] = first
    words[:, 1] = (last - first + 1) * 65536 + (g.ravel()[first].astype('i4') & 65535)
    # Confirm the RLE can be expanded without holes or changes of level.
    raw = words.tobytes()
    clone = np.full(g.size, VOID, dtype='<i2')
    for start, z, length in struct.iter_unpack('<IhH', raw):
        clone[start : start + length] = z
    if not np.array_equal(clone, g.ravel()):
        raise ValueError('Bad row encoding')
    return raw


def destinations(g, plates):
    points = []

    def add(label, x, y, z, bearing):
        k, r, c = cell(g, x, y, z)
        points.append(dict(label=label, at=(k * H + r) * W + c, bearing=round(bearing, 3)))

    add('南阶', *entry(), 0)
    for page in plates['floors']:
        k = page['floor']
        for j, p in enumerate(page['controls']):
            if 'camera' not in p or p['camera'] in ('du_foyer', 'du_under', 'du_fins', 'du_mezzanine'):
                continue
            shot, label = NOTES[k][1][j]
            if p['camera'] != 'du_' + shot:
                raise ValueError('Unexpected stop')
            add(label, *p['local_eye_m'][:2], page['z'], p['drawing_angle'])
    for j, (x, y) in enumerate(STAIRS):
        add('五层 · 楼梯 ' + str(j + 1), x + 1.18, y - 0.86, LEVEL[4], 180)
    return points


def package(g, plates, n):
    stats = audit(g)
    raw = encode(g)
    return dict(
        width=W,
        height=H,
        step=STEP,
        slots=LAYERS,
        x0=X0,
        y0=Y0,
        offset=OFFSET,
        rise=RISE,
        components=n,
        reach=int(np.count_nonzero(g != VOID)),
        sha256=hashlib.sha256(raw).hexdigest(),
        checks=stats,
        stops=destinations(g, plates),
        rows=b64encode(raw).decode('ascii'),
    )


def generate(glb, report, plates):
    if report['sha256'] != digest(glb) or report['sha256'] != plates['glb_sha256']:
        raise ValueError('Stale floor registration')
    g, n = main_component(inset(*layers(glb, report)))
    return package(g, plates, n)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('glb', 'verified', 'measurements', 'destination'):
        p.add_argument(key, type=Path)
    a = p.parse_args()
    result = generate(a.glb, json.loads(a.verified.read_bytes()), json.loads(a.measurements.read_bytes()))
    with a.destination.open('x') as dest:
        json.dump(result, dest, ensure_ascii=False, separators=(',', ':'))
    print('Walking field', result['reach'], result['sha256'])
