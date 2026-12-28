"""Grade the continuous apron from the west road to the art museum.

Only a local modelling surface, kept separate from the registered terrain.
The west side of the road is retained. A short asymmetric lay-by returns
to the original road before either intersection. See README for assumptions.
"""

import argparse
import json
from math import degrees
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / 'campus')]
import fit
from fit import measure
import mass
from drape import Skin
from mesh import Mesh

LOW, HIGH = -54.0, 45.0
SOUTH, NORTH = -30.42, 37.02
TOE = -99.03
PORTAL = -16.5
CAP = 0.038
WEST = -71.248


def local(xyz):
    return (np.asarray(xyz) - measure.ORIGIN) @ measure.BASIS.T


def ease(x):
    u = np.clip(x, 0, 1)
    return u * u * (3.0 - 2.0 * u)


def rise(v):
    return ease((v - LOW) / 27.5) * ease((HIGH - v) / 22.0)


def new():
    return Mesh((*mass.ANCHOR, degrees(mass.YAW)), mass.PAD)


def pavement(site):
    report = fit.fit()
    v = np.linspace(LOW, HIGH, 1 + int((HIGH - LOW) * 4))
    x = np.linspace(-132.0, -101.0, 441)
    grid = np.stack(np.broadcast_arrays(x, v[:, None], 0.0), axis=-1)
    pos = measure.world(grid)
    raw = Skin(site / 'surface', {'avenue', 'asphalt'})
    z = raw.height(pos[:, :, 0], pos[:, :, 1]) - mass.PAD
    ok = np.isfinite(z)
    if np.min(ok.sum(axis=1)) < 60:
        raise ValueError('The west road does not continue through the station')
    i, j = np.argmax(ok, axis=1), len(x) - 1 - np.argmax(ok[:, ::-1], axis=1)
    lo, hi = x[i], x[j]
    # Keep the overlaid asphalt just within the registered western margin.
    # The east edge is widened at the museum. Return to the old alignment
    # before reaching the two cross streets.
    w = z[np.arange(len(v)), i]
    e = z[np.arange(len(v)), j]
    a, b, c = report['fold']
    double = v - fit.BREAK
    estimate = a + b * np.maximum(0.0, double) + c * np.minimum(0.0, double)
    fade = ease((v - LOW) / 22.0) * ease((HIGH - v) / 33.0)
    top = rise(v)
    rim = (1.0 - fade) * hi + fade * estimate
    surface = fit.LEVEL
    ze = (1.0 - top) * (e - 0.017) + top * surface
    zw = (1.0 - top) * (w - 0.017) + top * (surface - 0.054)
    # A crossfall is needed along the west row. Put the retaining
    # return in the verge and stop just short of the opposite trunks.
    bed = Skin(
        site / 'surface',
        {'avenue', 'asphalt', 'grass', 'paving', 'plaza', 'border', 'paving_dark', 'path', 'woods'},
    )
    back = lo - 1.30
    edge = measure.world(np.stack([back, v, np.zeros_like(v)], 1))
    foot = bed.height(*edge[:, :2].T, default=-1.15) - mass.PAD - 0.087

    def at(row, u):
        return np.interp(u, v, row)

    report['grade'] = np.stack([v, lo, rim, ze, zw], axis=1).round(6).tolist()
    report['section'] = [
        dict(
            v=y,
            original_edge=float(at(hi, y)),
            edge=float(at(rim, y)),
            original_z=float(at(e, y)),
            z=float(at(ze, y)),
            west=float(at(lo, y)),
            west_z=float(at(zw, y)),
        )
        for y in (-54, -39, -30, -22.5, -16.5, 0, 15, 24, 36, 45)
    ]
    mask = (v >= SOUTH) & (v <= NORTH)
    report['rise_slope_max'] = float(np.max(abs((CAP - ze[mask]) / (TOE - rim[mask]))))
    report['road_grade_max'] = float(max(abs(np.diff(zw)).max(), abs(np.diff(ze)).max()) * 4)
    report['road_crossfall_max'] = float(np.max(abs((zw - ze) / (rim - lo))))
    report['shift_xy_max'] = float(np.max(rim - hi))
    report['shift_z_max'] = float(np.max(ze - e))
    if report['road_grade_max'] > 0.104 or report['rise_slope_max'] > 0.058:
        raise ValueError(report['road_grade_max'])
    g = new()

    def ribbon(mat, a, b, za, zb):
        for k in range(len(v) - 1):
            g.patch(
                mat,
                [
                    (a[k], v[k], za[k]),
                    (b[k], v[k], zb[k]),
                    (b[k + 1], v[k + 1], zb[k + 1]),
                    (a[k + 1], v[k + 1], za[k + 1]),
                ],
            )

    ribbon('asphalt', lo, rim, zw, ze)
    ribbon('border', lo - 0.16, lo, zw + 0.007, zw)
    ribbon('grass', back, lo - 0.16, foot, zw + 0.007)
    # Tapered shoulders on the east side beyond the two returns.
    outer = rim + 1.39
    edge = measure.world(np.stack([outer, v, np.zeros_like(v)], 1))
    h = bed.height(*edge[:, :2].T, default=-1.15) - mass.PAD - 0.101
    ribbon('grass', rim, outer, ze - 0.018, h)
    ribbon('border', rim, rim, ze, ze - 0.06)
    return report, g, (v, rim, ze)


def path(g, curve):
    v, rim, e = curve
    samples = [SOUTH, *v[(v > SOUTH) & (v < NORTH)], NORTH]

    def edge(y):
        return float(np.interp(y, v, rim))

    def side(y):
        return float(np.interp(y, v, e))

    def level(x, y):
        if x > TOE:
            return CAP + 0.005 * min(1.0, (x - TOE) / 0.24)
        if x > TOE - 0.86:
            return CAP
        t = min(1.0, (TOE - 0.86 - x) / (TOE - 0.86 - edge(y)))
        return CAP + t * (side(y) + 0.012 - CAP)

    def strip(left, right, top, y, h):
        return [
            (left(y), y, top(left(y), y)),
            (right(y), y, top(right(y), y)),
            (right(h), h, top(right(h), h)),
            (left(h), h, top(left(h), h)),
        ]

    # Shallow gutter at the new edge, grout under the granite, then a
    # continuous apron veneer terminating inside the first door reveal.
    for a, b in zip(samples, samples[1:]):
        g.patch('border', strip(edge, lambda y: edge(y) + 0.215, level, a, b))
        g.patch(
            'joint', strip(lambda y: edge(y) + 0.213, lambda y: TOE, lambda x, y: level(x, y) - 0.005, a, b)
        )
        g.patch(
            'granite',
            [(edge(a), a, level(edge(a), a) - 0.017)]
            + [
                (edge(a), a, level(edge(a), a)),
                (edge(b), b, level(edge(b), b)),
                (edge(b), b, level(edge(b), b) - 0.017),
            ],
        )
    # Copings at the two ends are full depth down to the terrain.
    for y in (SOUTH, NORTH):
        stops = [edge(y), TOE - 0.86, TOE]
        for x, w in zip(stops, stops[1:]):
            pts = [(x, y, -1.15), (w, y, -1.15), (w, y, level(w, y)), (x, y, level(x, y))]
            g.patch('granite', pts if y == SOUTH else pts[::-1])
    # Bridge the last 30 mm in front of the bottom riser.
    g.patch('granite', [(TOE, SOUTH, CAP), (-98.994, SOUTH, CAP), (-98.994, NORTH, CAP), (TOE, NORTH, CAP)])
    rng = np.random.default_rng(710)
    pavers = 0

    def tile(quad):
        nonlocal pavers
        top = [(x, y, level(x, y)) for x, y in quad]
        mean = np.mean(top, axis=0)
        if min(np.linalg.norm(np.subtract(p, q)[:2]) for p, q in zip(top, top[1:] + top[:1])) < 0.039:
            raise ValueError('Short end paver')
        # Closed chamfered slab on the setting bed. Uneven long edges
        # are subdivided where the crossfall changes.
        t = np.array(top)
        m = t.copy()
        m[:, 2] -= 0.003
        b = m.copy()
        b[:, 2] -= 0.022
        roof = t.copy()
        roof[:, :2] += (mean[:2] - t[:, :2]) * 0.010
        rows = [(0, 1, 2, 3), (8, 11, 10, 9)]
        for i in range(4):
            j = (i + 1) % 4
            rows.extend(((i, i + 4, j + 4, j), (i + 4, i + 8, j + 8, j + 4)))
        shade = rng.integers(0, 91)
        g.poly(
            'paving' if shade < 83 else ('border' if shade < 89 else 'paving_light'),
            np.vstack((roof, m, b)),
            rows,
        )
        pavers += 1

    def run(y0, y1, x0, x1, n):
        ys = np.linspace(y0, y1, n + 1)
        for i, (south, north) in enumerate(zip(ys, ys[1:])):
            a, b = south + 0.0021, north - 0.0021

            def lo(y):
                return x0(y) + 0.0021

            hi = x1 - 0.0021
            length = 0.90
            last = hi
            length0 = length if i % 2 == 0 else length * 0.5
            while last - length0 > max(lo(a), lo(b)) + 0.174:
                start = last - length0 + 0.004
                tile([(start, a), (last, a), (last, b), (start, b)])
                last -= length0
                length0 = length
            tile([(lo(a), a), (last, a), (last, b), (lo(b), b)])

    run(SOUTH, NORTH, lambda y: edge(y) + 0.216, TOE, 112)
    # The existing portico floor ends just inside the threshold.
    run(-29.429, PORTAL - 0.277, lambda y: -99.011, WEST, 22)
    for y in (-22.5, -15.9, -9.3, -2.7, 3.9, 10.5, 17.1, 23.7, 30.3):
        for s in (-1, 1):
            x = edge(y) + 0.106
            g.box('steel', x, y + 0.278 * s, side(y) + 0.006, 0.045, 0.576, 0.012)
        for b in np.linspace(y - 0.55, y + 0.55, 24):
            x = edge(b) + 0.106
            g.box('dark', x, b, level(x, b), 0.156, 0.024, 0.004)
    # Timber refuse basket. In the archival view only the upper part
    # of the front slats and the frame are legible.
    cy = -13.61
    cx = edge(cy) + 0.74
    bottom = level(cx, cy)
    g.box('steel', cx, cy, bottom - 0.012, 0.474, 0.73, 0.703)
    for k in range(7):
        z = bottom + 0.024 + k * 0.096
        for d in (-1, 1):
            g.box('wood', cx + 0.269 * d, cy, z, 0.059, 0.809, 0.066)
            g.box('wood', cx, cy + 0.39 * d, z, 0.495, 0.048, 0.066)
    return pavers


def squares(g):
    # Back-painted glass with separate slightly frosted metallic centres.
    # The original coloured infill is occluded by the red outer leaves.
    # Model only the visible flash-finished film at the existing pitch.
    p = mass.WEST + mass.DEPTH - 0.163
    base = mass.RISE + 2.89
    u = (mass.NORTH - mass.WALL - 2 * mass.REVEAL) / 30
    v = (mass.TOP - 1.308 - base) / 9
    for k in range(30):
        y = mass.NORTH - mass.REVEAL - (k + 0.5) * u
        for j in range(9):
            g.box('gallery_frit', p, y, base + (j + 0.258) * v, 0.0021, 0.503 * u, 0.52 * v)
    return 270


def tracks(site):
    heights = []
    for folder, key in (('walk', 'people'), ('avenue', 'cars'), ('rail', 'rail')):
        with np.load(site / folder / (key + '.npz'), allow_pickle=False) as file:
            pts = local(file['pose'][..., :3]).reshape(-1, 3)
        offset = np.maximum([[-131.0, LOW - 4.0]] - pts[:, :2], pts[:, :2] - [[-68.0, HIGH + 4.0]])
        gap = float(np.linalg.norm(np.maximum(offset, 0), axis=1).min())
        heights.append([key, gap])
        if gap < 2:
            raise ValueError('Recheck street grade against animated paths')
    return heights


def build(site, out):
    site = site.resolve(strict=True)
    report, g, curve = pavement(site)
    report['paths'] = tracks(site)
    report['pavers'] = path(g, curve)
    report['frit'] = squares(g)
    note = 'West apron · VR note 4 kerb, 2025 step, 2021 control, OSM w99661842 · local inferred grade'
    data = g.save(out, 'XingyunApproach', 'MuseumApproach', note=note)
    if data.get('collapsed_at_storage'):
        raise ValueError('A face did not survive float storage')
    # Keep the photographic summer branches separate from the permanent
    # grade, the winter set and the actual tree points outside the porch.
    # Copy only the generated prototype. No site paths enter the packet.
    import hashlib
    from shutil import copyfile

    canopy = 'tree_plane_high'
    assets = {}
    for ext in ('.json', '.npz'):
        key = canopy + ext
        source = site / 'nursery' / key
        copyfile(source, out / key)
        assets[key] = hashlib.sha256(source.read_bytes()).hexdigest()
    report['summer_tree'] = assets
    report['geometry'] = data
    (out / 'court.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    print(
        'West rise',
        report['rise_slope_max'],
        'old kerb offset',
        report['shift_xy_max'],
        report['shift_z_max'],
        'pavers',
        report['pavers'],
        data['triangles'],
    )


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('landscape', type=Path)
    parser.add_argument('output', type=Path)
    a = parser.parse_args()
    a.output.mkdir(parents=True)
    build(a.landscape, a.output)
