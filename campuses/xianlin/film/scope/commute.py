"""Optional close pass for the parked cycles and limewash on Jinda Road.

Keep transit/build.py's frame hardpoints, livery indices and parking transforms.
Read only the derived close stage. New prototypes are appended after its Viola beds.
"""

import argparse
import json
from math import cos, sin, pi, tau
from pathlib import Path
import shutil
import struct
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
import borders
import verge
from transit import build as transit

WASH = 1 << 17
BIKE = 1 << 18
PAVING = 1 << 19
SLABS = ('xl_RedWalks', 'xl_BicycleAprons', 'xl_GateRoadworks')
SMOOTH = 1 << 31
CYCLES = ('xl_bike_1', 'xl_bike_2', 'xl_bike_3', 'xl_ebike_1', 'xl_ebike_2', 'xl_park_jade')


def wheel(m, x, r, paint, electric):
    """Tread, bead, guard, spoke nipples and turned axle. Keep z=0 at tyre contact."""
    axial = 0.048 if electric else 0.021
    rim = r - (0.062 if electric else 0.035)
    # Match exactly the four contact positions used by avenue/walk.py
    # to solve wheel pitch against the irregular, tilted apron.
    contact = (0.034 if electric else 0.009) / axial
    profile = [
        (r, contact),
        (r - 0.0006, 0.753 if electric else 0.515),
        (r - 0.0018, 0.806 if electric else 0.62),
        (r - 0.0042, 0.875 if electric else 0.77),
        (r - 0.0078, 0.932 if electric else 0.90),
        (r - 0.012, 0.975),
        (r - 0.016, 1.0),
        (rim + 0.009, 0.95),
        (rim + 0.002, 0.86),
        (rim - 0.001, 0.76),
    ]
    profile += [(d, -u) for d, u in profile[::-1]]
    transit.revolve(m, 'rubber', x, 0.0, r, [(d, u * axial) for d, u in profile], 96)
    transit.band(m, paint, x, 0, r, rim + 0.003, rim - 0.017, axial * 1.66, 96)
    for side in (-1, 1):
        # A narrow edge stripe and the flattened steel nut, visible on the silhouette.
        transit.band(m, 'alum', x, side * axial * 0.859, r, rim - 0.001, rim - 0.003, axial * 0.11, 96)
        m.tube('steel', (x, 0.066 * side, r), (x, 0.088 * side, r), 0.012, n=6)
        m.tube('alum', (x, 0.063 * side, r), (x, 0.067 * side, r), 0.017, n=22)
    m.tube('steel', (x, -0.071, r), (x, 0.071, r), 0.039 if electric else 0.022, n=24)
    m.tube('alum', (x, -0.027, r), (x, 0.027, r), 0.087 if electric else 0.035, n=28)
    count = 8 if electric else 32
    for i in range(count):
        a = tau * i / count
        d = 0.033 if electric else 0.027
        turn = a + (0.46 if electric else (-1) ** (i // 2) * 0.93)
        base = (x + cos(turn) * d, 0.024 * (-1) ** i, r + sin(turn) * d)
        end = (x + cos(a) * (rim - 0.011), 0.002 * (-1) ** i, r + sin(a) * (rim - 0.011))
        if electric:
            m.bar('alum', base, end, 0.021, 0.031)
        else:
            m.tube('steel', base, end, 0.00125, n=6)
            m.tube('alum', np.subtract(end, (np.subtract(end, base) * 0.059)), end, 0.00241, n=8)
    if electric:
        m.tube('dark', (x, -0.043, r), (x, 0.043, r), 0.066, n=32)
    else:
        m.sphere('ochre', (x, 0.001, r + rim - 0.081), (0.042, 0.007, 0.017), 18, 8)
    start, stop = (0.45, pi + 0.29) if x < 0 else (0.81, pi - 0.318)
    w = 0.064 if electric else 0.034
    arc = [(r + 0.032 - 0.011 * u * u, w * u) for u in np.linspace(-1.0, 1.0, 11)]
    arc.extend((d - 0.003, y) for d, y in arc[::-1])
    # The rolled hem is concave. Close each terminal section as strips,
    # not with a fan that cuts across the open side of the fender.
    k = len(arc)
    rings = [[(x + d * cos(a), y, r + d * sin(a)) for d, y in arc] for a in np.linspace(start, stop, 59)]
    tris = [
        (i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j)
        for i in range(58)
        for j in range(k)
    ]
    m.poly(paint, np.vstack(rings), tris, smooth=True)
    for i in range(k // 2 - 1):
        quad = [i, i + 1, k - 2 - i, k - 1 - i]
        m.poly(paint, [rings[0][j] for j in reversed(quad)])
        m.poly(paint, [rings[-1][j] for j in quad])
    for side in (-1, 1):
        a = stop - 0.27
        m.tube(
            'steel',
            (x, 0.059 * side, r),
            (x + cos(a) * (r + 0.022), side * (w - 0.002), r + sin(a) * (r + 0.022)),
            0.00229,
            n=6,
        )


def hoops(m, mat, rings):
    """Join equal-count sections. Give end caps their own face normal."""
    n = len(rings[0])
    faces = [
        (j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)
        for j in range(len(rings) - 1)
        for i in range(n)
    ]
    m.poly(mat, np.vstack(rings), faces, smooth=True)
    m.poly(mat, rings[0][::-1])
    m.poly(mat, rings[-1])


def cushion(m):
    # Saddle nose along +X. Vestigial end faces keep the pole normals finite.
    profile = [
        (-0.337, 0.008, 0.006, 0.878),
        (-0.328, 0.055, 0.019, 0.876),
        (-0.31, 0.074, 0.027, 0.874),
        (-0.28, 0.08, 0.034, 0.869),
        (-0.239, 0.078, 0.033, 0.864),
        (-0.211, 0.062, 0.031, 0.862),
        (-0.18, 0.043, 0.026, 0.861),
        (-0.146, 0.032, 0.024, 0.862),
        (-0.094, 0.023, 0.023, 0.863),
        (-0.076, 0.02, 0.019, 0.864),
        (-0.065, 0.005, 0.006, 0.866),
    ]
    rings = []
    for x, w, h, z in profile:
        ring = []
        for a in np.linspace(0.0, tau, 32, endpoint=False):
            y = np.sign(cos(a)) * abs(cos(a)) ** 0.84
            rise = np.sign(sin(a)) * abs(sin(a)) ** 0.71
            ring.append((x, w * y, z + h * rise - 0.007 * max(rise, 0.0) * (1 - y * y) ** 8))
        rings.append(ring)
    hoops(m, 'black', rings)
    for side in (-1, 1):
        # Welt along the stitched sides, and the two rails under the saddle.
        m.wire('rubber', [(x, side * w * 0.966, z + h * 0.315) for x, w, h, z in profile], 0.0015)
        m.wire(
            'steel',
            [
                (-0.301, side * 0.042, 0.853),
                (-0.252, side * 0.023, 0.823),
                (-0.184, side * 0.022, 0.824),
                (-0.134, side * 0.015, 0.845),
            ],
            0.004,
        )
        for j in (1, 2):
            x, w, h, z = profile[j]
            m.tube('alum', (x, w * side * 0.97, z), (x, w * side * 1.019, z), 0.0037, n=10)


class Frame(transit.Mesh):
    def wire(self, mat, pts, r):
        for a, b in zip(pts, pts[1:]):
            self.tube(mat, a, b, r, n=7)

    def tube(self, mat, a, b, r, r2=None, n=8, caps=True):
        # Smooth the barrel, leaving flat caps out of the weighted normal.
        if r >= 0.015:
            n = 24 if n != 6 or r != 0.012 else n
        elif r > 0.005:
            n = max(n, 12)
        start = len(self.verts)
        super().tube(mat, a, b, r, r2, n, False)
        if caps and len(self.verts) > start:
            self.poly(mat, self.verts[start : start + n][::-1])
            self.poly(mat, self.verts[start + n : start + 2 * n])

    def sphere(self, mat, centre, radii, n=10, m=7):
        if mat == 'black' and centre == (-0.202, 0, 0.867):
            cushion(self)
        else:
            super().sphere(mat, centre, radii, max(n, 28), max(m, 14))

    def bar(self, mat, a, b, width, depth=None):
        if width < 0.021:
            self.tube(mat, a, b, width * 0.514, n=9)
        else:
            super().bar(mat, a, b, width, depth)

    def box(self, mat, x, y, z, dx, dy, dz, angle=0.0, *, lean=(0.0, 0.0), taper=(1.0, 1.0)):
        if angle:
            raise ValueError('New angled part, verify corners')
        radius = min(dx, dy) * 0.218
        lip = min(radius * 0.67, dz * 0.34)
        rings = []
        for h, cut in (
            (0.0, lip),
            (0.266 * lip, 0.342 * lip),
            (lip, 0.0),
            (dz - lip, 0.0),
            (dz - 0.266 * lip, 0.342 * lip),
            (dz, lip),
        ):
            pts = []
            for a, b, k in ((1, 1, 0), (-1, 1, 1), (-1, -1, 2), (1, -1, 3)):
                for v in np.linspace(k * pi / 2, (k + 1) * pi / 2, 6):
                    sx = a * (dx * 0.5 - radius) + (radius - cut) * cos(v)
                    sy = b * (dy * 0.5 - radius) + (radius - cut) * sin(v)
                    pts.append(
                        (
                            x + sx + (lean[0] + (taper[0] - 1) * sx) * h / dz,
                            y + sy + (lean[1] + (taper[1] - 1) * sy) * h / dz,
                            z + h,
                        )
                    )
            rings.append(pts)
        hoops(self, mat, rings)
        if mat == 'ruby':
            # Prismatic rear reflector and gasket, in the original lamp footprint.
            self.box('dark', x + 0.003, y, z - 0.002, dx, dy + 0.003, dz + 0.005)
            for j in range(-3, 4):
                off = j * dy * 0.104
                self.tube(
                    'ruby',
                    (x - dx / 2, y + off, z + dz * 0.19),
                    (x - dx / 2, y + off, z + dz * 0.81),
                    0.0016,
                    n=9,
                )
        if mat == 'black' and x == -0.462:
            self.box('rubber', x, y, z + dz * 0.79, dx + 0.002, dy + 0.002, 0.004)
            self.box('steel', x - 0.002, y, z + dz, 0.083, 0.062, 0.0023)
            for i in (-1, 1):
                self.tube(
                    'alum',
                    (x - dx * 0.5, i * 0.031, z + dz * 0.61),
                    (x - dx * 0.5 - 0.002, i * 0.031, z + dz * 0.61),
                    0.004,
                    n=8,
                )


def hardware(m, style, electric):
    x, z = (0.305, 0.94) if electric else (0.307, 0.959)
    for side in (-1, 1):
        a = np.array([x - 0.062, 0.192 * side, z + 0.082])
        axis = np.array([-0.03, 0.119 * side, 0.0])
        for t in np.linspace(0.08, 0.96, 9):
            m.tube('rubber', a + axis * t, a + axis * (t + 0.029), 0.022)
        m.tube('alum', a - axis * 0.022, a + axis * 0.023, 0.022)
        m.tube('steel', a + axis, a + axis * 1.041, 0.018)
        m.tube('frame', a + axis * 1.041, a + axis * 1.059, 0.014)
        cable = np.array(
            [
                (x - 0.056, side * 0.17, z + 0.05),
                (x + 0.105, 0.21 * side, z - 0.09),
                (x - 0.093, 0.078 * side, z - 0.139),
                (x + 0.022, 0.019 * side, z - 0.236),
            ]
        )
        points = []
        for t in np.linspace(0.0, 1.0, 23):
            points.append([(1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * (1 - t) * t**2, t**3] @ cable)
        m.wire('rubber', points, 0.0021)
    if electric:
        return
    m.tube('frame', (-0.19, 0.0, 0.739), (-0.196, 0.0, 0.762), 0.025)
    m.tube('steel', (-0.214, -0.029, 0.751), (-0.214, 0.029, 0.751), 0.006)
    m.tube('rubber', (-0.215, 0.028, 0.751), (-0.171, 0.033, 0.751), 0.0053)
    if style == 1:
        for side in (-1, 1):
            m.wire(
                'steel',
                [
                    (-0.67, side * 0.053, 0.777),
                    (-0.68, side * 0.053, 0.791),
                    (-0.418, side * 0.053, 0.797),
                    (-0.371, side * 0.05, 0.775),
                ],
                0.0041,
            )
        m.tube('alum', (-0.418, -0.06, 0.797), (-0.418, 0.06, 0.797), 0.004)
    else:
        # Hand lever and U loop on the rear wheel lock.
        transit.revolve(
            m,
            'steel',
            -0.462,
            0.0,
            0.626,
            [(0.057, -0.005), (0.061, -0.005), (0.061, 0.005), (0.057, 0.005)],
            29,
            0.033,
            pi - 0.033,
        )
        for side in (-1, 1):
            m.wire(
                'frame',
                [
                    (-0.463, side * 0.049, 0.666),
                    (-0.486, side * 0.046, 0.558),
                    (-0.54, side * 0.054, 0.355),
                ],
                0.008,
            )


def weighted(vertices, tri, soft, *, merge=False):
    """Corner angle weighting prevents one long, skinny face from steering the highlight."""
    p = vertices.astype(float)
    if merge:
        # Each clipped chalk triangle owns its vertices. Recover the shared
        # edge normals without touching positions, faces or transforms.
        _, index = np.unique(np.round(p, 6), axis=0, return_inverse=True)
        index = index.ravel()
    else:
        index = np.arange(len(p))
    f = tri[soft]
    a, b, c = p[f].transpose(1, 0, 2)
    g = np.cross(b - a, c - a)
    area = np.linalg.norm(g, axis=1, keepdims=True)
    if not np.isfinite(area).all() or area.min() <= 1e-13:
        raise ValueError('Invalid normal')
    q = np.zeros_like(p)
    for j in range(3):
        u, v, w = p[np.roll(f, -j, axis=1)].transpose(1, 0, 2)
        angles = np.arctan2(area, np.sum((v - u) * (w - u), axis=1, keepdims=True))
        np.add.at(q, index[f[:, j]], g * (angles / area))
    n = q[index]
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-14)
    if not np.isfinite(n).all() or np.min(np.sum(g / area * n[f].mean(1), axis=1)) <= 0:
        raise ValueError('Inverted vertex normals')
    return np.rint(n * 32766).astype('<i2')


def packet(name, materials):
    m = Frame()
    jade = name == 'xl_park_jade'
    style = 3 if jade else int(name[-1])
    electric = name.startswith('xl_ebike')
    builder = transit.scooter if electric else transit.cycle
    builder(m, style, wheel=wheel)
    if jade:
        # The front row mostly uses the jade livery, with a separate headlight.
        m.mats = {('paint_239b86' if k == 'paint_4fa5c5' else k): i for k, i in m.mats.items()}
        for y in (-0.043, 0.043):
            m.tube('steel', (0.390, y, 0.748), (0.402, y, 0.672), 0.008)
        m.tube('dark', (0.409, 0, 0.686), (0.473, 0, 0.686), 0.032)
        m.tube('white', (0.469, 0, 0.686), (0.480, 0, 0.686), 0.026)
    hardware(m, style, electric)
    v, f, mids, soft = m.arrays()
    source = transit.Mesh()
    builder(source, style)
    before = source.arrays()[0]
    if len(before[before[:, 2] == 0]) != 4 or not np.array_equal(
        np.unique(v[v[:, 2] == 0], axis=0), np.unique(before[before[:, 2] == 0], axis=0)
    ):
        raise ValueError('Changed tyre contact patch')
    if m.collapsed_at_storage or not np.isclose(v[:, 2].min(), 0.0) or v[:, 2].max() > 1.25:
        raise ValueError('Check wheel contacts and frame')
    slots = []
    for mat in m.mats:
        ids = [i for i, item in enumerate(materials) if item['name'] == 'xl_mat_' + mat]
        if len(ids) != 1:
            raise ValueError('Verify palette ' + mat)
        slots.append(ids[0])
    t = np.array(slots, '<u4')[mids]
    t[soft] |= SMOOTH
    n = weighted(v, f, soft)
    return v, f.astype('<u4'), t, n


def install(stage, manifest, destination, canopy=False):
    spec = json.loads(manifest.read_bytes())
    names = spec['prototype_names']
    count = len(names) + len(borders.PLANTS) + int(canopy)
    tagged = [i for i, name in enumerate(names) if name.startswith('xl_wash_tree_')]
    if not tagged or not all(names.count(name) == 1 for name in CYCLES + SLABS):
        raise ValueError('Need complete Jinda Road prototypes')
    packs = [packet(name, spec['materials']) for name in CYCLES]
    with stage.open('rb') as f, destination.open('xb') as out:
        mark, n, k = struct.unpack('<8sII', f.read(16))
        if mark != b'XLstage2' or n != count or k != spec['static']:
            raise ValueError('Use matching macro.py output and stage.json')
        palette = [item['name'] for item in spec['materials']]
        lawn, parking, used = verge.blocks(f, names, palette, n)
        grass = verge.fringe(lawn, parking, spec['materials'])
        apron_id = names.index('xl_BicycleAprons')
        out.write(struct.pack('<8sII', mark, n + len(packs), k))
        for i in range(n):
            raw = f.read(12)
            nv, nt, flags = struct.unpack('<III', raw)
            if i == apron_id:
                verge.place(f, out, nv, nt, flags, grass, PAVING)
                continue
            if i < len(names) and names[i] in SLABS:
                raw = struct.pack('<III', nv, nt, flags | PAVING)
            if i in tagged:
                if flags != 512:
                    raise ValueError('Check source wash')
                v = np.fromfile(f, '<f4', nv * 3).reshape(-1, 3)
                tri = np.fromfile(f, '<u4', nt * 3).reshape(-1, 3)
                t = np.fromfile(f, '<u4', nt)
                f.seek(nv * 6, 1)
                if abs(v[:, 2].max() - 1.041) > 1.0e-5 or not np.all(t & SMOOTH):
                    raise ValueError('Limewash height or faces changed')
                out.write(struct.pack('<III', nv, nt, flags | WASH))
                for item in (v, tri, t, weighted(v, tri, t >= SMOOTH, merge=True)):
                    item.tofile(out)
                continue
            out.write(raw)
            size = 12 * nv + 16 * nt + (6 * nv if flags & 512 else 0) + (24 * nt if flags & 256 else 0)
            while size:
                chunk = f.read(min(size, 8 << 20))
                if not chunk:
                    raise EOFError('Missing mesh')
                out.write(chunk)
                size -= len(chunk)
        ids = np.fromfile(f, '<u4', k)
        poses = np.fromfile(f, '<f4', 12 * k).reshape(-1, 3, 4)
        if len(poses) != k or ids.max() >= n or not np.isfinite(poses).all():
            raise ValueError('Static placements changed')
        for i in used:
            if not np.array_equal(poses[ids == i], np.eye(3, 4)[None]):
                raise ValueError('Grass fit requires a single world-space surface per ground tile')
        area = np.linalg.norm(poses[:, :2, 3] - [31.0, -408.0], axis=1) < 26.0
        for i, (name, parts) in enumerate(zip(CYCLES, packs, strict=True)):
            selected = area & (ids == names.index(name))
            if not selected.any():
                raise ValueError('Jinda Road parking changed')
            out.write(struct.pack('<III', len(parts[0]), len(parts[1]), 512 | BIKE))
            for item in parts:
                item.tofile(out)
            ids[selected] = n + i
            print(name, int(selected.sum()), 'parked at', len(parts[1]), 'triangles per cycle')
        ids.tofile(out)
        poses.tofile(out)
        shutil.copyfileobj(f, out, 8 << 20)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('stage', type=Path)
    p.add_argument('manifest', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--canopy', action='store_true')
    opts = p.parse_args()
    install(opts.stage, opts.manifest, opts.output, opts.canopy)
