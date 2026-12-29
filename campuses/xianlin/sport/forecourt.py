"""Separate south-west arrival court study, NJU photograph 10 (May 2025).

Generate a disposable detail layer for the existing surveyed red hall. The
layer does not rewrite a road, a floor level, the old stand or a camera.
Positive X follows the hall's south facade, positive Y its west facade.
"""

import argparse
from math import cos, sin, degrees, pi
from pathlib import Path
import sys
import json

import numpy as np
import shapely as sh

HERE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HERE / 'campus'), str(HERE / 'residence')]
from mesh import Mesh, script
from commons import bamboo
from components import typeface
from epigraphy import encode


# From the survey frame in landmarks/gym_survey.py. The podium mentioned in
# the east photograph has a different origin and rotation.
PIVOT = (-384.94050977, -159.18623819)
YAW = 0.6309684754962263
HEIGHT = -3.60
FRAME = (*PIVOT, degrees(YAW))
PLANE = 0.027
SEED = 421711


def pavement(m):
    # The service track crosses the south and west arms of the apron. Its
    # marking remains in the GIS layer. The 2025 view shows flush stone here.
    shape = sh.Polygon(
        [
            (-49.75, -51.646),
            (13.79, -51.646),
            (13.79, -32.69),
            (-32.74, -32.69),
            (-32.74, 32.21),
            (-49.75, 32.21),
        ]
    )
    m.horizontal('joint', shape, PLANE - 0.009, -0.524)
    rng = np.random.default_rng(SEED)
    count = 0
    for i in range(79):
        x = -49.75 + i * 0.81
        for j in range(104):
            y = -51.646 + j * 0.81
            if x >= 13.79 or y >= 32.21 or (i >= 21 and y >= -32.69):
                continue
            dx = min(0.81, 13.79 - x)
            dy = min(0.81, (32.21 if i < 21 else -32.69) - y)
            if dx < 0.085 or dy < 0.085:
                continue
            dark = i in (19, 20, 21) or j in (19, 20, 21) or i in (5, 6) or j in (4, 5)
            colour = int(rng.integers(0, 6))
            tag = (
                ['746c67', '7f7369', '807770', '716565', '6a635c', '807970']
                if dark
                else ['93897d', '988b7f', '8b8379', '8d8177', '968a80', 'a19288']
            )[colour]
            m.box('stone_' + tag, x + 0.5 * dx, y + 0.5 * dy, PLANE - 0.012, dx - 0.008, dy - 0.008, 0.012)
            count += 1
    # The two bands run south, away from the planters. Inverting clicks at
    # (1610,1048) and (1830,1063) gives X = -33.94 and -33.76 on this plane.
    # Location of the farther band near the parking row is less certain.
    for x, bottom, top, width in [(-33.956, -49.52, -37.85, 0.528), (-19.26, -48.51, -36.31, 0.513)]:
        bays = round((top - bottom) / 0.647)
        for k in range(bays):
            length = (top - bottom) / bays
            y = bottom + (k + 0.5) * length
            tone = ('stone_696765', 'stone_716d68', 'stone_5c5b58')[k % 3]
            m.box(tone, x, y, PLANE + 0.0008, width, length - 0.008, 0.003)
            for side in (-1, 0, 1):
                m.box(
                    'stone_918780', x + side * (width / 2 - 0.012), y, PLANE + 0.004, 0.023, length, 0.003
                )
            for j in range(8):
                v = y + ((j + 0.5) / 8 - 0.5) * length
                m.box('stone_968d85', x, v, PLANE + 0.004, width - 0.035, 0.018, 0.003)
    # Inspection covers in line with the return path in front of the bikes.
    for i in range(3):
        x, y = -41.36, -36.365 - i * 0.364
        m.box('steel', x, y, PLANE + 0.001, 0.704, 0.356, 0.005)
        m.box('stone_87817e', x, y, PLANE + 0.006, 0.664, 0.334, 0.002)
    return count


def west_tree(m):
    """Sparse tree above the utility cabinets on the left of photo 10."""
    rng = np.random.default_rng(SEED + 10)
    m.box('silt', -35.05, 7.14, PLANE, 1.19, 1.53, 0.068)

    def stem(i):
        return np.array([-35.05 + 0.1 * sin(i), 7.14 + i * 0.047, PLANE + i * 0.628])

    def outside(p):
        # Branches spreading toward the wall bend up at the ventilation screen.
        return np.array([min(-33.18, p[0]), p[1], p[2] + max(0, p[0] + 33.18)])

    for i in range(21):
        m.tube('tint_5c4c39', stem(i), stem(i + 1), 0.119 - 0.005 * i, 0.114 - 0.005 * i, n=9)
        if i < 4:
            continue
        a = i * 2.39996
        length = rng.uniform(2.3, 4.9) * min(1, (22 - i) / 6)
        axis = np.array([cos(a), sin(a), rng.uniform(0.16, 0.57)])
        mid = outside(stem(i) + axis * length * 0.42)
        end = outside(mid + axis * length * 0.58 + [0, 0, 0.61])
        m.tube('tint_5c4c39', stem(i), mid, 0.051, 0.029, n=7)
        m.tube('tint_594733', mid, end, 0.03, 0.008, n=6)
        for j in range(13):
            angle = a + (-1) ** j * rng.uniform(0.54, 1.52)
            b = mid + (end - mid) * j / 13
            shoot = np.array([cos(angle), sin(angle), rng.uniform(0.12, 1.26)])
            c = outside(b + shoot * rng.uniform(0.48, 1.39))
            m.tube('tint_554c38', b, c, 0.013, 0.004, n=5)
            # A short spray with one ridge line per leaf.
            for k in range(16):
                root = b + (c - b) * (0.36 + 0.04 * k)
                theta = angle + 2.39996 * k
                axis_leaf = np.array([cos(theta), sin(theta), rng.uniform(-0.64, 0.94)])
                wing = np.array([-sin(theta), cos(theta), 0]) * rng.uniform(0.029, 0.053)
                tip = root + axis_leaf * rng.uniform(0.118, 0.243)
                centre = (root + tip) / 2 + [0, 0, 0.032]
                hue = ('leaf_545a2c', 'leaf_6a7234', 'leaf_5c6d34', 'leaf_818c4a')[k % 4]
                m.poly(hue, (root, centre - wing, tip, centre + wing))


def mulch(m):
    """Shared soil around the two arms of the bamboo bed."""
    rng = np.random.default_rng(SEED + 11)
    for x, y, w, d in [(-34.232, -31.205, 2.586, 8.204), (-30.247, -34.127, 5.384, 2.36)]:
        m.box('silt', x, y, PLANE + 0.001, w, d, 0.042)
        for j in range(510):
            a = x + rng.uniform(-0.5, 0.5) * w
            b = y + rng.uniform(-0.5, 0.5) * d
            hue = ('tint_a77a53', 'tint_8d6947', 'tint_b69366', 'tint_706044')[j % 4]
            m.box(
                hue,
                a,
                b,
                PLANE + 0.039,
                rng.uniform(0.046, 0.166),
                0.035,
                rng.uniform(0.012, 0.039),
                rng.uniform(0, 2 * pi),
            )


def green(m):
    rng = np.random.default_rng(SEED)
    # Column height is bounded by the roof and the corner from the 2025 view.
    # Reuse the local bamboo asset, rotating the clumps around their own roots.
    rows = [
        (-34.321, -28.29),
        (-34.019, -31.16),
        (-33.842, -33.69),
        (-32.095, -33.82),
        (-29.76, -33.90),
        (-5.49, -33.854),
        (10.42, -33.97),
        (-33.99, 1.21),
        (-34.22, 17.186),
    ]
    west_tree(m)
    mulch(m)
    for i, (x, y) in enumerate(rows):
        if i >= 5:
            m.box('silt', x, y, PLANE + 0.003, 1.824, 1.765, 0.059)
        # Two taller flanks leave the red corner and the lower culms
        # visible between them in the west view.
        for side in (0,) if i == 2 else (0, 1):
            proxy = Mesh()
            bamboo(proxy, 0, 0, 0)
            a = i * 2.399 + side * 1.972
            dx = 1.198 if i in (0, 3, 5) else 0.96
            dz = (1.179, 1.107, 0.643, 1.14, 1.129, 1.23, 1.227, 1.024, 0.927)[i]
            dz *= 0.931 if not side else 0.79
            v = np.asarray(proxy.verts)
            v[:, :2] = v[:, :2] @ (np.array([[cos(a), sin(a)], [-sin(a), cos(a)]]) * dx)
            v[:, 0] += 0.26 * (side - 0.5)
            v[:, 1] += 0.415 * (side - 0.5)
            v[:, 2] *= dz
            # Tilt the high branches toward the doors on either side.
            if i < 5:
                k = 1 if i < 2 else 0
                v[:, k] += np.maximum(0, v[:, 2] - 2.2) * (0.195 if i != 2 else 0.053)
            # Keep branches projecting away from the backing wall.
            for axis, base in enumerate((x, y)):
                if base < -32.68:
                    limit = -32.872 - base
                    v[:, axis] = np.where(v[:, axis] < 0, v[:, axis], limit * np.tanh(v[:, axis] / limit))
            v += np.array([x, y, PLANE + 0.06])
            face = np.asarray(proxy.faces)
            for j, key in enumerate(proxy.mats):
                take = np.asarray(proxy.mids) == j
                if key.startswith('leaf_'):
                    key = {
                        'leaf_345224': 'leaf_61652a' if side else 'leaf_53702a',
                        'leaf_4a6227': 'leaf_899846' if side else 'leaf_a7a04a',
                        'leaf_546d2c': 'leaf_c1bc6a' if side else 'leaf_8c9b41',
                        'leaf_6f8237': 'leaf_beb65f' if side else 'leaf_7a9732',
                    }[key]
                used, idx = np.unique(face[take], return_inverse=True)
                m.batch(key, v[used], idx.reshape(-1, 3), np.asarray(proxy.soft)[take])
    for x0, x1, y0, y1 in [
        (-28.52, -17.21, -34.19, -33.06),
        (-34.56, -33.31, -27.21, -23.1),
        (-34.56, -33.31, -8.62, -0.16),
        (-3.14, 9.28, -34.19, -33.06),
    ]:
        m.box('silt', (x0 + x1) / 2, (y0 + y1) / 2, PLANE + 0.002, x1 - x0, y1 - y0, 0.051)
        for x in np.arange(x0 + 0.22, x1, 0.591):
            for y in np.arange(y0 + 0.18, y1, 0.561):
                kind = rng.choice(['shrub_gloss', 'hedge', 'shrub_gold'], p=[0.35, 0.44, 0.21])
                m.instance(
                    str(kind),
                    x + rng.uniform(-0.116, 0.116),
                    y + rng.uniform(-0.116, 0.116),
                    PLANE + 0.031,
                    rng.uniform(0, 2 * pi),
                    (0.906, 0.923, rng.uniform(0.76, 1.019)),
                )
    return len(rows)


def parking(m):
    # The far stalls are not a permanent inventory. Cars face the west end of
    # the frame in the photo and are clear of the centre of w187959997.
    for i, (key, x, y) in enumerate(
        [
            (1, -16.92, -37.28),
            (2, -13.86, -37.23),
            (3, -10.87, -37.13),
            (1, -7.88, -37.11),
            (2, -4.92, -37.21),
            (1, 5.52, -37.46),
            (3, 8.49, -37.32),
        ]
    ):
        m.instance('car_' + str(key), x, y, PLANE, pi / 2 + 0.043 * sin(i))
    for x in np.arange(-18.391, 13.18, 2.978):
        m.box('paint', x, -36.977, PLANE + 0.0008, 0.051, 4.923, 0.002)
    for i, (x, y) in enumerate(
        [(-36.85, -19.642), (-36.21, -20.62), (-36.74, -21.697), (-36.32, -23.938), (-35.63, 1.18)]
    ):
        m.instance(['bike_3', 'bike_1', 'bike_3', 'bike_2', 'bike_3'][i], x, y, PLANE, pi + 0.059 * sin(i))
    # White equipment cabinets to the left of the entrance.
    for j in range(6):
        y = 5.97 + j * 1.513
        m.box('steel', -34.079, y, PLANE, 0.94, 1.492, 2.123)
        m.box('paint', -34.561, y, PLANE + 0.158, 0.044, 1.388, 1.896)
        m.box('alum', -34.592, y - 0.632, PLANE + 0.952, 0.023, 0.021, 0.412)
        m.box('lip', -34.079, y, PLANE + 2.123, 1.019, 1.509, 0.032)


def entrance():
    # This frontage runs from north to south. The baseline of the numeral
    # therefore points toward -Y in the surveyed frame.
    m = Mesh((*PIVOT, degrees(YAW) - 90.0), HEIGHT)
    m.box('tint_191f26', 16.813, -32.89, 0.029, 9.197, 0.204, 4.156)
    m.box('stone_674650', 16.813, -33.352, 4.177, 9.663, 1.27, 0.158)
    m.box('lip', 16.813, -33.356, 4.117, 9.66, 1.263, 0.061)
    for x in (12.268, 21.347):
        m.box('bronze', x, -33.386, 0.029, 0.147, 1.037, 4.085)
    for j in range(6):
        x = 13.107 + j * 1.482
        m.box('frame', x, -33.013, 0.078, 1.457, 0.023, 2.945)
        m.box('glass_dark', x, -33.039, 0.176, 1.352, 0.019, 2.743)
        m.box('steel', x - 0.689, -33.058, 0.071, 0.053, 0.061, 2.876)
        m.box('alum', x + (0.546 if j % 2 == 0 else -0.546), -33.092, 1.015, 0.022, 0.045, 0.468)
    # A coloured numeral and smaller suffix set on separate light backings.
    # The numeral proportions are estimated rather than traced. Small text
    # is a local Noto transcription, distinct from the six roof characters.
    n = sh.Polygon(
        [
            (-0.405, -0.021),
            (0.003, 0.352),
            (0.221, 0.352),
            (0.221, -0.033),
            (0.347, -0.033),
            (0.347, -0.152),
            (0.221, -0.152),
            (0.221, -0.31),
            (0.056, -0.31),
            (0.056, -0.152),
            (-0.405, -0.152),
        ],
        [[(-0.192, -0.033), (0.056, -0.033), (0.056, 0.204)]],
    )
    for region, offset, depth, material in [
        (n.buffer(0.052, quad_segs=3), -33.071, 0.248, 'ivory'),
        (n, -33.092, 0.021, 'stone_b2363c'),
    ]:
        script(
            m,
            {'gate': encode([region])},
            'gate',
            0,
            (16.66, offset, 5.422),
            region.bounds[3] - region.bounds[1],
            depth,
            mat=material,
        )
    m.box('ivory', 17.463, -32.964, 5.227, 1.042, 0.193, 0.368)
    typeface(m, '号门', 17.491, -33.085, 5.416, 0.846, 0.256, 'stone_b2363c', 0.024)
    return m


def prepare(out):
    out.mkdir(parents=True, exist_ok=False)
    court = Mesh(FRAME, HEIGHT)
    tiles = pavement(court)
    parking(court)
    plants = Mesh(FRAME, HEIGHT)
    clumps = green(plants)
    layers = []
    for name, m in [('GymApron', court), ('GymGroves', plants), ('GymWestEntry', entrance())]:
        info = m.save(
            out,
            name,
            group='SportCourt',
            note='GymSW2025. Temporary west court reconstruction from photo 10',
        )
        if info.get('collapsed_at_storage'):
            raise ValueError(f'Review small details in {name}')
        layers.append(name)
        print(name, info['verts'], info['triangles'], info.get('points'))
    doc = dict(frame=FRAME, level=HEIGHT, tiles=tiles, clumps=clumps, layers=layers)
    (out / 'court.json').write_text(json.dumps(doc, indent=2))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('out', type=Path)
    prepare(ap.parse_args().out)
