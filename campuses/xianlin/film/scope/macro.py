"""Subdivide the existing Nelumbo petal control nets for a close lens.

Operate on a copy of the evaluated stage. The 10 longitudinal cross sections,
the transverse samples and the colourways come from campus/lotus.py. Keep the
instance index, seed head, stem axes, water, library and actor data intact. The gate
border has three additional close prototypes with its original placements.
"""

import argparse
import json
from pathlib import Path
import shutil
import struct
import sys
import tempfile

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import borders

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


def patch(positions, factor, dew=False):
    n = positions.shape[1]
    arc = np.linspace(-1.0, 1.0, n)
    fine = refine(refine(positions, KNOT, factor).swapaxes(0, 1), arc, factor).swapaxes(0, 1)
    if not np.array_equal(fine[::factor, ::factor], positions):
        raise ValueError('Original control net was modified')
    a, b = len(fine), fine.shape[1]
    u, v = np.meshgrid(refine(KNOT, KNOT, factor), np.linspace(-1.0, 1.0, b), indexing='ij')
    if n == 7 and dew:
        import pearls

        fine, u, v = pearls.envelope(fine, u, v)
        a = len(fine)
    elif n == 7:
        # Mature flowers have a slightly recurved tip. Continue the last
        # transverse section before narrowing it. Keep a fine ribbon at
        # the terminal edge to avoid an entire row of triangles at a pole.
        border = fine[-1]
        tip = border[b // 2]
        tangent = border[-1] - border[0]
        tangent[2] = 0.0
        span = np.linalg.norm(tangent)
        tangent /= span
        growth = tip - fine[-2 * factor - 1, b // 2]
        growth -= tangent * np.dot(tangent, growth)
        growth /= np.linalg.norm(growth)
        reach = 0.50 * span + max(0.0, np.max((border - tip) @ growth))
        lateral = ((border - tip) @ tangent)[:, None] * tangent
        curved = border - tip - lateral
        samples = np.array([0.136, 0.28, 0.42, 0.58, 0.72, 0.84, 0.92, 0.975, 1.0])
        t = samples[:, None, None]
        fall = (1.0 - 0.985 * t * t) ** 0.48
        cap = tip + t * growth * reach + fall * lateral + (1 - t**3.5) * curved
        cap += (border - fine[-2]) * t * (1.0 - t)
        fine = np.concatenate((fine, cap))
        width = reach / np.linalg.norm(tip - fine[0, b // 2])
        u = np.vstack((u, np.repeat((1 + width * samples)[:, None], b, 1))) / (1 + width)
        v = np.vstack((v, np.repeat(v[-1:, :], len(cap), 0)))
        a = len(fine)
    tri = grid(a, b)
    uv = np.stack((u, v), -1).reshape(-1, 2)[tri]
    # Use unit face normals. Weighting by area would let the broad faces
    # drown out the end of the petal and turn the shading inside out.
    xyz = fine.reshape(-1, 3)
    x, y, z = xyz[tri].transpose(1, 0, 2)
    area = np.cross(y - x, z - x)
    length = np.linalg.norm(area, axis=1, keepdims=True)
    if not np.isfinite(length).all() or np.min(length) < 1.0e-13:
        raise ValueError('Degenerate petal')
    direction = area / length
    normal = np.zeros_like(xyz)
    for row in tri.T:
        np.add.at(normal, row, direction)
    normal /= np.linalg.norm(normal, axis=1, keepdims=True)
    agreement = (direction * normal[tri].mean(1)).sum(1)
    if not np.isfinite(agreement).all() or np.min(agreement) <= 0:
        raise ValueError('Inverted shading at a petal edge')
    return xyz, tri, np.rint(32766 * normal), uv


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


def join(a, b):
    """Outward triangles along two loops with a single angular seam."""
    n, m = len(a), len(b)
    i = j = 0
    tri = []
    while i < n or j < m:
        u, v = a[i % n], b[j % m]
        if (i + 1) * m <= (j + 1) * n:
            i += 1
            tri.append((u, a[i % n], v))
        else:
            j += 1
            tri.append((u, b[j % m], v))
    return np.array(tri, int)


def collar(points, surface, fan_count, mat):
    """Flare the 6-sided petiole to the underside of the first few millimetres of the blade.

    The last cylinder was tangent to the central vertex only. End its
    straight section 4.5 mm earlier, preserving the axis and the outline
    of the blade. Follow the actual arc, including the tilt of each leaf.
    """
    centre = surface[0].astype(float)
    radius = np.linalg.norm(points - centre, axis=1)
    tips = np.flatnonzero(np.abs(radius - 0.00511) < 4.0e-7)
    if len(tips) != 6 or np.any(np.diff(tips) != 1) or tips[0] < 6:
        raise ValueError('Changed stem at leaf socket')
    end = points[tips].astype(float)
    axis = centre - points[tips - 6].astype(float).mean(0)
    if axis[2] < 0.03 or np.linalg.norm(end.mean(0) - centre) > 1.0e-6:
        raise ValueError('Unexpected petiole axis')
    axis /= np.linalg.norm(axis)
    rim = end - centre
    cross = np.cross(rim, np.roll(rim, -1, 0))
    if min(cross @ axis) < 0.00001:
        raise ValueError('Stem winding')
    points[tips] = end - 0.0045 * axis
    rings = surface[1:].reshape(-1, fan_count, 3).astype(float)
    reach = np.mean(np.linalg.norm(rings[:, :, :2] - centre[:2], axis=2), axis=1)
    outer = rings[np.flatnonzero(reach > 0.0082)[0]]
    # The leaf seam and the first point of the cylinder can have
    # unrelated bearings. Pick the nearest blade sector to the latter.
    angle = np.arctan2(rim[0, 1], rim[0, 0])
    delta = np.arctan2(outer[:, 1] - centre[1], outer[:, 0] - centre[0]) - angle
    outer = np.roll(outer, -int(np.argmax(np.cos(delta))), axis=0)
    if np.max(np.linalg.norm(outer - centre, axis=1)) > 0.034:
        raise ValueError('Overlong socket')
    layers = [points[tips].astype(float)]
    for t, n in ((0.34, 24), (0.67, 36), (0.89, 48)):
        u = np.arange(n) * (2 * np.pi / n)
        # An exact circle in the tilted end plane. The outer rail is
        # piecewise linear along the deformed lamina.
        origin = centre - 0.0045 * axis
        root = origin + np.cos(u[:, None]) * rim[0] + np.sin(u[:, None]) * np.cross(axis, rim[0])
        location = np.arange(n) * (fan_count / n)
        j = np.floor(location).astype(int)
        q = (location - j)[:, None]
        lid = outer[j] * (1 - q) + outer[(j + 1) % fan_count] * q
        v = 0.33 * t + 0.67 * t * t
        surface_ring = root * (1 - v) + lid * v
        surface_ring[:, 2] = root[:, 2] * (1 - t) + lid[:, 2] * t - 0.0009 * np.sin(np.pi * t)
        layers.append(surface_ring)
    layers.append(outer)
    offsets = np.cumsum([0] + list(map(len, layers)))
    loops = [np.arange(i, j) for i, j in zip(offsets, offsets[1:])]
    xyz = np.concatenate(layers)
    faces = np.concatenate([join(u, v) for u, v in zip(loops, loops[1:])])
    a, b, c = xyz[faces].transpose(1, 0, 2)
    area = np.cross(b - a, c - a)
    length = np.linalg.norm(area, axis=1, keepdims=True)
    if np.min(length) < 1.0e-10:
        raise ValueError('Folded petiole')
    normal = np.zeros_like(xyz)
    for row in faces.T:
        np.add.at(normal, row, area / length)
    normal /= np.linalg.norm(normal, axis=1, keepdims=True)
    if not np.isfinite(normal).all():
        raise ValueError('Inconsistent socket normals')
    return (
        xyz,
        faces,
        np.full(len(faces), SMOOTH | mat, dtype='<u4'),
        np.rint(normal * 32766.0),
        np.full((len(faces), 3, 2), -2.0),
    )


def sheets(verts, triangles, normals, slots, per, tips, pinks, veins, factor, dew=False):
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
    sockets = []
    for v, f, s, no, uv in leaves:
        sockets.append(collar(out[0][0], v, int(np.count_nonzero(f[:, 0] == 0)), s[0] & ID))
    if dew:
        import pearls

        leaves = [pearls.drops(piece, len(verts) * 314761 + j, False) for j, piece in enumerate(leaves)]
    for v, f, s, no, uv in leaves + sockets:
        for a, b in zip(out, (v, f + offset, s, no, uv)):
            a.append(b)
        offset += len(v)
    for base, n, tint in groups:
        stop = base + len(KNOT) * n
        if np.any(mapping[base:stop] != -1):
            raise ValueError('Unexpected attachment to petal')
        v, f, no, uv = patch(verts[base:stop].reshape(len(KNOT), n, 3).astype(float), factor, dew)
        tag = np.full(len(f), SMOOTH | tint, dtype='<u4')
        if dew and n == 7:
            v, f, tag, no, uv = pearls.drops((v, f, tag, no, uv), base * 736139, True)
        for a, b in zip(out, (v, f + offset, tag, no, uv)):
            a.append(b)
        offset += len(v)
    return [np.concatenate(v).astype(t) for v, t in zip(out, ('<f4', '<u4', '<u4', '<i2', '<f4'))]


def glazing(f, out, materials):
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


def create(source, destination, factor, dew=False, garden=False, books=False, canopy=False, crane=False):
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
    if books and not BINDINGS.issubset(names):
        raise ValueError('Expected Du Xia bound volumes')
    if crane:
        import finial

        if names.count(finial.PAVILION) != 1:
            raise ValueError('Check east pavilion')
    if garden:
        import topiary

        if any(names.count(name) != 1 for name in (topiary.HALL, topiary.PLANTS)):
            raise ValueError('Check garden object names')
    if canopy:
        import laurel

        if names.count(laurel.TREE) != 1:
            raise ValueError('Check camphor prototype')
    with (source / 'stage.xl').open('rb') as f, destination.open('xb') as out:
        header = f.read(16)
        magic, n, k = struct.unpack('<8sII', header)
        if magic != b'XLstage2' or n != len(names) or k != doc['static']:
            raise ValueError('Stage and manifest differ')

        out.write(struct.pack('<8sII', magic, n + len(borders.PLANTS) + int(canopy), k))
        packets = {}
        for name in names:
            raw = f.read(12)
            nv, nt, flags = struct.unpack('<III', raw)
            size = 12 * nv + 16 * nt + (6 * nv if flags & NORMAL else 0) + (24 * nt if flags & UV else 0)
            if canopy and name == laurel.TREE:
                out.write(raw)
                packets[name] = laurel.read(f, out, nv, nt, flags)
                continue
            if crane and name == finial.PAVILION:
                finial.install(f, out, nv, nt, flags, doc['materials'])
                continue
            if garden and name == topiary.PLANTS:
                topiary.install(f, out, nv, nt, flags, doc['materials'])
                continue
            if garden and name == topiary.HALL:
                if flags != UV | NORMAL:
                    raise ValueError('Check lake room data')
                raw = struct.pack('<III', nv, nt, flags | topiary.LACQUER)
            if name in BINDINGS:
                # folios.binding builds one box per board / spine / tab.
                # Only mark this small batch. Preserve its original arrays.
                if nv % 8 or nt != nv // 8 * 12 or flags:
                    raise ValueError('Check special collection spine batch')
                if books and not name.endswith('_4'):
                    import bindery

                    bindery.install(f, out, nv, nt)
                    continue
                raw = struct.pack('<III', nv, nt, CLOTH)
            if name not in FLOWER and name not in borders.PLANTS[1:]:
                out.write(raw)
                while size:
                    chunk = f.read(min(size, 8 << 20))
                    if not chunk:
                        raise EOFError('Missing mesh')
                    out.write(chunk)
                    size -= len(chunk)
                continue
            if flags != NORMAL + (3 if name in borders.PLANTS[1:] else 2):
                raise ValueError('Check source vertex data')
            verts = np.fromfile(f, '<f4', nv * 3).reshape(-1, 3)
            faces = np.fromfile(f, '<u4', nt * 3).reshape(-1, 3)
            ids = np.fromfile(f, '<u4', nt)
            nor = np.fromfile(f, '<i2', nv * 3).reshape(-1, 3)
            if name in borders.PLANTS[1:]:
                packets[name] = (verts, faces, ids, nor)
                out.write(raw)
                for item in packets[name]:
                    item.tofile(out)
                continue
            arrays = sheets(verts, faces, nor, ids, FLOWER[name], tips, pinks, veins, factor, dew)
            print(name, nt, 'to', len(arrays[1]), 'triangles')
            out.write(
                struct.pack('<III', len(arrays[0]), len(arrays[1]), flags | SHEET | UV | ((nv % 17) << 11))
            )
            for values in arrays:
                values.tofile(out)
        borders.install(f, out, names, doc['materials'], packets, k)
        glazing(f, out, doc['materials'])
        shutil.copyfileobj(f, out, 8 << 20)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--factor', type=int, default=4)
    p.add_argument('--street', action='store_true', help='Detail the bicycles, limewash and footpath')
    p.add_argument(
        '--dew', action='store_true', help='Recurve the open petals and add dew to the lotus plants'
    )
    p.add_argument('--garden', action='store_true', help='Sprays of pine needles and the lake room finish')
    p.add_argument('--books', action='store_true', help='Close-focus bindings in the special collections')
    p.add_argument('--crane', action='store_true', help='Close-up casting on the east pavilion')
    p.add_argument('--canopy', action='store_true', help='Detail the camphor at the lake dolly')
    a = p.parse_args()
    if a.street:
        import commute

        with tempfile.TemporaryDirectory(dir=a.output.parent) as scratch:
            initial = Path(scratch) / 'macro.xl'
            create(a.cache, initial, a.factor, a.dew, a.garden, a.books, a.canopy, a.crane)
            commute.install(initial, a.cache / 'stage.json', a.output, a.canopy)
    else:
        create(a.cache, a.output, a.factor, a.dew, a.garden, a.books, a.canopy, a.crane)
