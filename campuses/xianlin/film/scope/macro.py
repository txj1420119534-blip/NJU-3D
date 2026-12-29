"""Subdivide the existing Nelumbo petal control nets for a close lens.

Operate on a copy of the evaluated stage. The 10 longitudinal cross sections,
the transverse samples and the colourways come from campus/lotus.py. Keep the
instance index, seed head, stems, water, library and actor data intact. No
retessellation is needed outside the four shared prototypes.
"""

import argparse
import json
from pathlib import Path
import shutil
import struct

import numpy as np

TIPS = {
    'e76089',
    'df557e',
    'd84373',
    'f2a9b8',
}
PINK = TIPS.union(
    'fff1ec fcd8de f6a5b7 fbd3d9 f6bdce f294b3 fdd5d0 fcb6bd f390a7 f8eee4 fff0ee ffe4e5'.split()
)
FLOWER = {
    'xl_lotus_green': (0, 0),
    'xl_lotus_bloom': (33, 0),
    'xl_lotus_bloom2': (33, 7),
    'xl_lotus_bud': (0, 7),
}
KNOT = np.array([0.0, 0.116, 0.268, 0.429, 0.61, 0.771, 0.865, 0.943, 0.987, 1.0])
BINDINGS = {'xianlin_bld_duxia_01_bound_' + str(i) for i in range(5)}
CLOTH = 1 << 16
SHEET = 1024
UV = 256
NORMAL = 512
SMOOTH = 1 << 31
ID = SMOOTH - 1


def refine(samples, knots, factor):
    """Cubic Hermite, interpolating every knot on the original sheet."""
    slopes = np.gradient(samples, knots, axis=0)
    d = np.diff(knots).reshape((-1,) + (1,) * (samples.ndim - 1))
    points = []
    for i in range(factor):
        x = i / factor
        f = x * x * (3.0 - 2.0 * x)
        points.append(
            samples[:-1] * (1.0 - f)
            + samples[1:] * f
            + d * (slopes[:-1] * (x * (1.0 - x) ** 2) + slopes[1:] * (x * x * (x - 1.0)))
        )
    return np.concatenate([np.stack(points, axis=1).reshape((-1,) + samples.shape[1:]), samples[-1:]])


def grid(n, m):
    p = np.arange(n * m, dtype=np.uint32).reshape(n, m)[:-1, :-1].reshape(-1, 1, 1)
    return (p + np.array([[0, m, m + 1], [0, m + 1, 1]], dtype='<u4')).reshape(-1, 3)


def patch(positions, factor):
    n = positions.shape[1]
    arc = np.linspace(-1.0, 1.0, n)
    fine = refine(refine(positions, KNOT, factor).swapaxes(0, 1), arc, factor).swapaxes(0, 1)
    if not np.array_equal(fine[::factor, ::factor], positions):
        raise ValueError('Original control net was modified')
    a, b = len(fine), fine.shape[1]
    u, v = np.meshgrid(refine(KNOT, KNOT, factor), np.linspace(-1.0, 1.0, b), indexing='ij')
    tri = grid(a, b)
    uv = np.stack((u, v), -1).reshape(-1, 2)[tri]
    normal = np.cross(np.gradient(fine, axis=0), np.gradient(fine, axis=1))
    norm = np.linalg.norm(normal, axis=2, keepdims=True)
    if np.min(norm) < 1.0e-14 or not np.isfinite(norm).all():
        raise ValueError('Singular petal')
    return fine.reshape(-1, 3), tri, np.rint(32766 * normal / norm).reshape(-1, 3), uv


def fan(n, rows):
    # The centre is shared by every sector. Close the seam without a
    # coincident ring of vertices.
    a = np.arange(n) + 1
    b = np.roll(a, -1)
    faces = [np.stack((np.zeros(n, int), a, b), 1)]
    for k in range(rows - 1):
        left = a + n * k
        right = b + n * k
        faces.append(
            np.stack(((left, left + n, right + n), (right + n, right, left)), 2)
            .transpose(1, 2, 0)
            .reshape(-1, 3)
        )
    return np.concatenate(faces).astype('<u4')


def pad(vertices, n, rings, step, tone):
    # Periodic in angle, Hermite in radius, with the exact original
    # radii and a common central dimple. UV.y now counts rib intervals.
    coarse = vertices[1:].reshape(len(rings) - 1, n, 3)
    seam = np.concatenate((coarse[:, -1:], coarse, coarse[:, :2]), axis=1)
    u = refine(seam.swapaxes(0, 1), np.arange(n + 3), step)[step : -step - 1].swapaxes(0, 1)
    arc = n * step
    start = np.broadcast_to(vertices[0], (1, arc, 3))
    v = refine(np.concatenate((start, u)), rings, step)
    if not np.array_equal(v[step::step, ::step], coarse):
        raise ValueError('Control ring mismatch')
    rows = len(v) - 1
    xyz = np.concatenate((vertices[:1], v[1:].reshape(-1, 3)))
    normal = np.cross(np.gradient(v, axis=0)[1:], (np.roll(v, -1, axis=1) - np.roll(v, 1, axis=1))[1:])
    normal = np.concatenate((normal[0].mean(axis=0)[None, :], normal.reshape(-1, 3)))
    length = np.linalg.norm(normal, axis=1, keepdims=True)
    if length.min() < 1.0e-14:
        raise ValueError('Invalid pad normal')
    no = np.rint(normal / length * 32766.0)
    f = fan(arc, rows)
    vparam = (np.arange(arc) % arc) / (step * (2 if len(rings) == 5 else 4))
    radius = refine(rings, rings, step)[1:]
    yy, xx = np.meshgrid(vparam, radius)
    uv = np.vstack(([-3.0, 0.0], np.stack((-3.0 - xx, yy), axis=-1).reshape(-1, 2)))[f]
    # Avoid interpolating across the last rib at the closing seam.
    border = np.ptp(uv[:, :, 1], axis=1) > 0.99
    last = uv[border, :, 1]
    last[last == 0] = arc / (step * (2 if len(rings) == 5 else 4))
    uv[border, :, 1] = last
    uv[:arc, 0, 1] = np.mean(uv[:arc, 1:, 1], axis=1)
    return xyz, f, np.full(len(f), tone, dtype='<u4'), no, uv


def pads(verts, triangles, slots, take, far, factor):
    indices, n = np.unique(triangles[:, 0], return_counts=True)
    centres = indices[n >= 26]
    if len(centres) != 8:
        raise ValueError('Expected eight leaves per patch')
    rings = np.array(
        [0.0, 0.134, 0.63, 0.938, 1.0] if far else [0.0, 0.061, 0.203, 0.443, 0.708, 0.913, 1.0]
    )
    for base in centres:
        spokes = np.flatnonzero(triangles[:, 0] == base)
        start = int(spokes[0])
        count = len(spokes)
        faces = fan(count, len(rings) - 1) + base
        end = start + len(faces)
        if not np.array_equal(triangles[start:end], faces) or not take[start:end].all():
            raise ValueError('Unexpected leaf topology')
        take[start:end] = False
        yield pad(
            verts[base : base + 1 + count * (len(rings) - 1)].astype(float),
            count,
            rings,
            min(factor, 2 if far else 3),
            slots[start + count],
        )


def sheets(verts, triangles, normals, slots, per, tips, pinks, veins, factor):
    # Tip pigment identifies the palette of a whole continuous sheet. Verify
    # every single source triangle before interpreting a parametric grid.
    groups = []
    take = np.ones(len(triangles), bool)
    remaining = np.flatnonzero(np.isin(slots & ID, list(pinks)))
    while len(remaining):
        j = int(remaining[0])
        base = int(triangles[j, 0])
        n = int(triangles[j, 1]) - base
        if n not in (5, 7):
            raise ValueError('Unexpected blossom width')
        old = grid(len(KNOT), n) + base
        end = j + len(old)
        if (
            not np.array_equal(old, triangles[j:end])
            or not take[j:end].all()
            or not np.all(slots[j:end] & SMOOTH)
        ):
            raise ValueError('Malformed blossom surface')
        palette = set((slots[j:end] & ID).tolist()) & tips
        if len(palette) != 1 or not np.array_equal(remaining[: len(old)], np.arange(j, end)):
            raise ValueError('No single tip colour')
        take[j:end] = False
        groups.append((base, n, palette.pop()))
        remaining = remaining[remaining >= end]
    if tuple(sum(n == dim for _, n, _ in groups) for dim in (7, 5)) != per:
        raise ValueError('Unexpected number of flowers')
    # Remap untouched vertices, then append the refined nets. A negative
    # longitudinal parameter marks a surface other than a petal.
    leaves = list(pads(verts, triangles, slots, take, per == (0, 0), factor))
    # Replace detached vein ribbons with continuous pigment on the
    # curved surface. No change to the original control mesh.
    take[np.isin(slots, list(veins))] = False
    keep = np.unique(triangles[take])
    mapping = np.full(len(verts), -1, np.int64)
    mapping[keep] = np.arange(len(keep))
    out = [
        [verts[keep]],
        [mapping[triangles[take]]],
        [slots[take]],
        [normals[keep]],
        [np.full((take.sum(), 3, 2), -2.0)],
    ]
    offset = len(keep)
    for v, f, s, no, uv in leaves:
        for a, b in zip(out, (v, f + offset, s, no, uv)):
            a.append(b)
        offset += len(v)
    for base, n, tint in groups:
        stop = base + len(KNOT) * n
        if np.any(mapping[base:stop] != -1):
            raise ValueError('Unexpected attachment to petal')
        v, f, no, uv = patch(verts[base:stop].reshape(len(KNOT), n, 3).astype(float), factor)
        for a, b in zip(out, (v, f + offset, np.full(len(f), SMOOTH | tint, dtype='<u4'), no, uv)):
            a.append(b)
        offset += len(v)
    return [np.concatenate(v).astype(t) for v, t in zip(out, ('<f4', '<u4', '<u4', '<i2', '<f4'))]


def glazing(f, out, materials, count):
    # Only migrate legacy entries. New exports use the actual material
    # alpha. Weights follow library/{approach,build,commons,detailing,
    # studyline,visitors}.py. Four panes used fixed defaults in older
    # tours, and the other five were interpreted as timber or matte.
    glazes = {
        'portico_glass': 0.747,
        'pinesmoke': 0.942,
        'acid': 0.565,
        'sling': 0.39,
        'slit': 0.638,
        'clear': 0.979,
        'window': 0.741,
        'frost': 0.285,
        'mist': 0.16,
    }
    fixed = {
        'clear': (0.96, 0.069, 0.44),
        'window': (0.66, 0.094, 0.93),
        'frost': (0.46, 0.49, 0.0),
        'mist': (0.43, 0.391, 0.122),
    }
    legacy = {'xianlin_mat_duxia_' + key + '_01': key for key in glazes}
    tables = f.read(52 * count)
    if len(tables) != 52 * count:
        raise EOFError('Truncated instance references')
    out.write(tables)
    (n,) = struct.unpack('<I', f.read(4))
    if n != len(materials):
        raise ValueError('Material index mismatch')
    out.write(struct.pack('<I', n))
    for item in materials:
        tag = item['name']
        raw = f.read(40)
        if tag in legacy:
            values = list(struct.unpack('<8fii', raw))
            if not np.allclose(values, item['values'], rtol=1.0e-5, atol=1.0e-6):
                raise ValueError('Different material data for ' + tag)
            key = legacy[tag]
            old_fixed = (
                key in fixed
                and values[8] == 3
                and np.allclose(values[3:6], (0.052, 0.02, fixed[key][0]), rtol=1.0e-6, atol=1.0e-7)
            )
            old_opaque = key not in fixed and values[8] in (0, 8) and not values[5]
            if old_fixed or old_opaque:
                if old_fixed:
                    values[3:5] = fixed[key][1:]
                # Matches the original Blender float material property.
                values[5] = 1.0 - float(np.float32(1.0 - glazes[key]))
                values[8] = 3
                print('Recovered optical transmission', tag, values[5])
                raw = struct.pack('<8fii', *values)
            if values[8] != 3 or not 0.0 < values[5] < 1.0:
                raise ValueError('Check transmission for ' + tag)
        out.write(raw)


def create(source, destination, factor):
    doc = json.loads((source / 'stage.json').read_bytes())
    names = doc['prototype_names']
    tips = {i for i, m in enumerate(doc['materials']) if m['name'] in {'xl_mat_petal_' + s for s in TIPS}}
    pinks = {i for i, m in enumerate(doc['materials']) if m['name'] in {'xl_mat_petal_' + s for s in PINK}}
    veins = {
        i
        for i, m in enumerate(doc['materials'])
        if m['name'] in {'xl_mat_leaf_' + s for s in ('72924a', '83a85a', '859b54', '86a859')}
    }
    if len(veins) != 4 or len(pinks) != 16 or len(tips) != 4 or any(names.count(k) != 1 for k in FLOWER):
        raise ValueError('Use a full Xianlin film stage')
    if not 2 <= factor <= 6:
        raise ValueError('Choose a subdivision factor from 2 to 6')
    with (source / 'stage.xl').open('rb') as f, destination.open('xb') as out:
        header = f.read(16)
        magic, n, k = struct.unpack('<8sII', header)
        if magic != b'XLstage2' or n != len(names) or k != doc['static']:
            raise ValueError('Stage and manifest differ')
        out.write(header)
        for name in names:
            raw = f.read(12)
            nv, nt, flags = struct.unpack('<III', raw)
            size = 12 * nv + 16 * nt + (6 * nv if flags & NORMAL else 0) + (24 * nt if flags & UV else 0)
            if name in BINDINGS:
                # folios.binding builds one box per board / spine / tab.
                # Only mark this small batch. Preserve its original arrays.
                if nv % 8 or nt != nv // 8 * 12 or flags:
                    raise ValueError('Check special collection spine batch')
                raw = struct.pack('<III', nv, nt, CLOTH)
            if name not in FLOWER:
                out.write(raw)
                while size:
                    chunk = f.read(min(size, 8 << 20))
                    if not chunk:
                        raise EOFError('Missing mesh')
                    out.write(chunk)
                    size -= len(chunk)
                continue
            if flags != NORMAL + 2:
                raise ValueError('Check source vertex data')
            verts = np.fromfile(f, '<f4', nv * 3).reshape(-1, 3)
            faces = np.fromfile(f, '<u4', nt * 3).reshape(-1, 3)
            ids = np.fromfile(f, '<u4', nt)
            nor = np.fromfile(f, '<i2', nv * 3).reshape(-1, 3)
            arrays = sheets(verts, faces, nor, ids, FLOWER[name], tips, pinks, veins, factor)
            print(name, nt, 'to', len(arrays[1]), 'triangles')
            out.write(
                struct.pack('<III', len(arrays[0]), len(arrays[1]), flags | SHEET | UV | ((nv % 17) << 11))
            )
            for values in arrays:
                values.tofile(out)
        glazing(f, out, doc['materials'], k)
        shutil.copyfileobj(f, out, 8 << 20)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--factor', type=int, default=4)
    a = p.parse_args()
    create(a.cache, a.output, a.factor)
