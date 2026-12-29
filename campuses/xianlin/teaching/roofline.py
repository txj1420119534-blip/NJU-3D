"""Optional P27 period study. Run after building the campus terrain.

Eight apparent rim ellipses from KrUDSO4's 2010 南大仙林教学楼.jpg, CC BY-SA
3.0. See README.md for the photograph, attribution and ambiguities. The
observed centre and main diameter constrain the model only in that image.
"""

import argparse
import json
from math import cos, sin, pi, tau, degrees, radians, sqrt
from pathlib import Path
import sys

import numpy as np
import shapely as sh

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'campus')]
from fit import axes, backproject, oblique, solve, uv
from mesh import Mesh, vector, xy
from ground import rect
from drape import Skin

# Centre and major diameter in uncropped pixels. Approximate axial ratio,
# clockwise slope in the photograph and proposed rim centre above ground.
RIMS = (
    (1261, 879, 36, 0.30, 74, 22.06),
    (1324, 861, 54, 0.39, 39, 22.49),
    (1348, 848, 54, 0.34, 40, 23.12),
    (1398, 859, 28, 0.53, 36, 22.49),
    (1765, 849, 112, 0.605, 10, 23.08),
    (1955, 853, 112, 0.585, 16, 23.08),
    (2152, 859, 114, 0.478, 24, 23.08),
    (2556, 892, 82, 0.444, 32, 22.26),
)
DECK = 19.30


def dish(m, eye, size, sample):
    u, v, d, ratio, tilt, z = sample
    centre = backproject(eye, size, u, v, 2, z)
    ray = vector(centre - eye[:3])
    # Orthographic ellipse at the chief ray, then size by a perspective re-projection.
    a = radians(tilt)
    right, down, _ = axes(eye).T
    lateral = vector(np.cross(ray, right * sin(a) - down * cos(a)))
    up = vector(np.cross(lateral, ray))
    n = ratio * ray + sqrt(1 - ratio**2) * up
    y = vector(np.cross(n, lateral))
    span = np.ptp(uv(eye, [centre + lateral, centre - lateral], size), axis=0)
    r = d / np.linalg.norm(span)
    if not (0.3 < r < 2.45 and n[2] > 0.08):
        raise ValueError(('Unreasonable dish attitude', n, r))
    apex = centre - n * (0.256 * r)
    x0, y0, h = apex
    if not (abs(x0) < 37.58 and abs(y0) < 29.70 and (x0 > 25.40 or y0 < -14.67)):
        raise ValueError(('Keep base on roof', apex))

    # Form a two-sided reflector with an edge band, rear ribs and central hub.
    def point(i, w, offset=0.0):
        t = tau * i / 48
        return apex + ((lateral * cos(t) + y * sin(t)) * w + n * (0.256 * w * w + offset)) * r

    for i in range(48):
        for j in range(5):
            s, t = j / 5, (j + 1) / 5
            for back in (0.0, -0.016):
                ring = [point(i, s, back), point(i, t, back), point(i + 1, t, back)]
                if j:
                    ring.append(point(i + 1, s, back))
                m.poly('ivory', ring[::-1] if back else ring, smooth=True)
            if i % 3 == 0:
                m.bar('alum', point(i, s, -0.024), point(i, t, -0.024), 0.029 * r, 0.043 * r)
        m.poly('alum', [point(i, 1), point(i, 1, -0.016), point(i + 1, 1, -0.016), point(i + 1, 1)])
        m.tube('ivory', point(i, 1), point(i + 1, 1), 0.022 * r, n=6, caps=False)
    for j in (4, 20, 36):
        m.bar('alum', point(j, 0.91), apex + n * 0.996 * r, 0.029 * r)
    m.tube('ivory', apex + n * 0.955 * r, apex + n * 1.081 * r, 0.108 * r, 0.057 * r, n=12)
    m.tube('alum', apex - n * 0.316 * r, apex + n * 0.025 * r, 0.087 * r, 0.128 * r, n=12)
    m.box('cement', x0, y0, DECK, 0.83, 0.81, 0.248)
    m.tube('steel', (x0, y0, DECK + 0.20), apex, 0.087 * r, n=12)
    for k in (-1, 1):
        m.bar('steel', (x0 + 0.327 * k, y0, DECK + 0.213), apex - n * 0.21 * r, 0.061)
    rim = np.array([point(k, 1) for k in range(48)])
    if rim[:, 2].min() < DECK + 0.1:
        raise ValueError('Reflector below roof')
    image = uv(eye, rim, size)
    residual = np.linalg.norm((image.min(axis=0) + image.max(axis=0)) / 2 - [u, v])
    diameter = np.linalg.norm(image[0] - image[24])
    if residual > 1.0 or abs(diameter - d) > 0.10:
        raise ValueError(('Rim drift', residual, diameter, d))
    return dict(centre_m=centre.tolist(), diameter_m=2 * r, centre_error_px=residual, span_px=diameter)


def vents(m):
    # Thin catch rail at the cap, with short upstands. The inner gallery
    # is separately framed in the original five-storey building.
    for k in (-1, 1):
        # Light inside face of the perimeter parapet. The measured 21.30 m
        # outer cap, the court opening and its lower rail remain untouched.
        m.box('ivory', 0.0, k * 29.659, DECK, 74.667, 0.037, 1.962)
        m.box('ivory', k * 37.359, 0.0, DECK, 0.037, 59.268, 1.962)
        for i in (0, 1):

            def at(t, h):
                return (k * 38.01, t, h) if i else (t, k * 30.31, h)

            w = 30.31 if i else 38.01
            m.bar('steel', at(-w, 21.660), at(w, 21.660), 0.065)
            for t in np.linspace(-w, w, round(2 * w / 1.44) + 1):
                m.tube('alum', at(t, 21.237), at(t, 21.67), 0.021, n=6)
    for x, y in [(-35.22, 27.31), (28.31, -6.13), (30.71, -1.06), (32.8, -2.87)]:
        m.box('ivory', x, y, DECK, 1.886, 2.126, 3.13)
        for k in (-1.0, 1.0):
            m.box('steel', x + k * 0.951, y, DECK + 0.374, 0.02, 1.881, 2.518)
            for h in np.arange(DECK + 0.407, DECK + 2.875, 0.127):
                m.box('alum', x + k * 0.977, y, h, 0.067, 1.89, 0.029)
    m.tube('ivory', (-7.6, -20.0, DECK), (-7.6, -20.0, 24.79), 0.051, 0.032, n=8)


def cycles(m, src, frame):
    # Existing wheel contact dimensions come from campus/street.py. Leave
    # gaps at the stair, the crossing and all the individual tree wells.
    x0, y0, angle = frame
    a = radians(angle)
    clearance = []
    coverage = sh.from_wkb(json.loads((src / 'grid/layers.json').read_text())['road'])
    for file in [*sorted((src / 'groves').glob('*.points.npz')), src / 'street/Furniture.points.npz']:
        with np.load(file, allow_pickle=False) as d:
            for kind in d:
                p = (d[kind][:, :2] - [x0, y0]) @ [[cos(a), -sin(a)], [sin(a), cos(a)]]
                clearance.extend(p[(abs(p[:, 1] - 55.65) < 2.1) & (abs(p[:, 0]) < 43.0)])
    points = np.asarray(clearance).reshape(-1, 2)
    surf = Skin(
        src / 'surface',
        {'lawn', 'turf', 'grass', 'woods', 'paving_dark', 'path', 'paving', 'granite', 'stone_path'},
    )
    apron = []
    parked = []
    rng = np.random.default_rng(2531861)
    for left, right in ((-36.0, 6.0), (18.0, 32.0)):
        x = left
        while x + 0.89 <= right:
            if np.all(abs(points[:, 0] - x - 0.445) > 1.41):
                tile = rect(frame, x + 0.445, 55.65, 0.89, 2.29)
                if coverage.intersects(tile):
                    raise ValueError('Rack intrudes into road')
                apron.append(tile)
                if rng.random() < 0.826:
                    u, v = xy(frame, x + 0.445, 55.65 + rng.uniform(-0.079, 0.079))
                    parked.append((u, v, a + rng.uniform(-0.055, 0.055) + rng.choice([0.5, 1.5]) * pi))
            x += 0.89
    if len(parked) < 18:
        raise ValueError('Review tree clearance')
    rise = 0.031
    _, area = surf.transfer(m, 'stone_84675e', apron, rise)
    u, v, h = np.array(parked).T
    offsets = np.array([-0.491, 0.491])[:, None]
    wheel = surf.height(u + offsets * np.cos(h), v + offsets * np.sin(h))
    if not np.isfinite(wheel).all() or abs(wheel[0] - wheel[1]).max() > 0.19:
        raise ValueError('Verify rack against triangulated terrain')
    pitch = np.arctan2(wheel[0] - wheel[1], 0.982)
    for j, z in enumerate(wheel.mean(axis=0)):
        kind = 'bike_' + str(rng.choice([1, 1, 1, 1, 1, 1, 2, 3]))
        m.instance(
            kind, u[j], v[j], z + rise + 0.002, h[j], pitch=pitch[j], tilt=rng.uniform(-0.039, 0.039)
        )
    return dict(clearance_points=len(points), bikes=len(parked), area_m2=area)


def build(site, out):
    row = json.loads((site / 'buildings/plates.json').read_bytes())['buildings']['r2531861']
    src = site / 'landscape'
    base = json.loads((src / 'grid/pads.json').read_bytes())['levels']['r2531861']
    frame = (*row['anchor'], degrees(row['yaw']))
    c, check = solve(*oblique())
    size = oblique()[0]
    roof = Mesh(frame, base)
    stats = [dish(roof, c, size, measure) for measure in RIMS]
    vents(roof)
    street = Mesh()
    bicycle = cycles(street, src, frame)
    out.mkdir(parents=True, exist_ok=False)
    doc = dict(frame=frame, base=base, camera=check, reflectors=stats, rack=bicycle)
    for k, part in [('Roof', roof), ('Bicycles', street)]:
        result = part.save(
            out, 'P27' + k, 'TeachingStudy', note='P27 · 2010 · KrUDSO4 · CC BY-SA 3.0, dimensions inferred'
        )
        if result.get('collapsed_at_storage'):
            raise ValueError(('Check surface triangulation', k))
        print(k, result['verts'], result['triangles'])
    (out / 'study.json').write_text(json.dumps(doc, indent=2))
    print(bicycle)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('site', type=Path)
    p.add_argument('output', type=Path)
    opt = p.parse_args()
    build(opt.site, opt.output)
