"""Build a removable exhibition set. Kept out of the permanent campus."""

from math import cos, sin, pi, degrees, atan2
from pathlib import Path
import json
import numpy as np
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pave import new, measure
from event import solve

# Direction, span, free-edge twist, drop and top deflection for each flag.
FALLS = (
    (2.12, 0.715, -0.64, 2.89, 0.268),
    (2.82, 0.78, -0.51, 2.89, 0.111),
    (-1.36, 0.81, -1.12, 2.61, 0.137),
    (1.459, 1.176, -0.39, 2.804, 0.231),
    (1.535, 0.991, -0.45, 2.802, 0.105),
    (1.741, 0.885, -0.31, 2.781, 0.09),
)


def ground():
    g = new()
    for i in range(9):
        w = 1.011
        g.box('exhibit_walk', -83.18, -18.13 - (i + 0.5) * w, 0.0433, 23.386, w - 0.003, 0.008)
        if i:
            g.box('exhibit_welt', -83.18, -18.13 - i * w, 0.0499, 23.385, 0.009, 0.0022)
    return g


def flat(kind, bottom, top):
    return {
        'print': kind,
        'points': measure.world([*bottom, *top[::-1]]).tolist(),
        'uv': [(0, 0), (1, 0), (1, 1), (0, 1)],
        'faces': [(0, 1, 2, 3)],
    }


def panels(g, doc):
    q0, q3, q2, q1 = np.array(doc['corners'])
    along = q1 - q0
    span = np.linalg.norm(along)
    u = along / span
    n = np.array([-u[1], u[0], 0])
    yaw = degrees(atan2(*u[1::-1]))
    c = (q0 + q1) * 0.5 + n * 0.066
    h = q2[2] - q0[2]
    g.box('exhibit_case', *c, span, 0.129, h, yaw)
    for t in np.linspace(0.28, span - 0.26, 7):
        base = q0 + u * t + n * 0.148
        g.box('steel', *base, 0.074, 0.043, h - 0.04, yaw)
        g.box('steel', *base, 0.76, 0.28, 0.023, yaw)
    for t in np.linspace(0.15, span - 0.1, 13):
        base = q0 + u * t + n * 0.029
        g.box('exhibit_case', *base, 0.019, 0.076, h + 0.01, yaw)
    # Side plate of a freestanding directional sign.
    a = np.array([-98.55, -17.441, 0.079])
    b = a + np.array([0.891, 0.053, 0])
    for p in (a, b):
        t = p + np.array([0, 0.26, 1.02])
        g.tube('steel', p, t, 0.014, n=10)
        g.tube('steel', p + [0, 0.539, 0], t, 0.014, n=10)
        for y in (0, 0.535):
            g.tube('steel', p + [0, y, -0.032], p + [0, y, 0.023], 0.042, n=10)
    g.bar('steel', a, b, 0.046, 0.021)
    g.bar('steel', a + [0, 0.26, 1.02], b + [0, 0.26, 1.02], 0.028, 0.032)
    tilt = np.array([0.0, 0.25, 0.991])
    return [flat('Screen', [q0, q1], [q3, q2]), flat('Stand', [a, b], [a + tilt, b + tilt])]


def pole(g, j, xyz):
    x, y, z = xyz
    origin = np.array([x, y, 0.044])
    for k, (begin, end, r) in enumerate(
        ((0.055, 0.36, 0.023), (0.36, 1.63, 0.018), (1.63, 2.95, 0.014), (2.95, z, 0.012))
    ):
        g.tube('exhibit_tube', (x, y, begin), (x, y, end), r, n=12)
        g.tube('steel', (x, y, end - 0.032), (x, y, end), r + 0.005, n=12)
    g.sphere('exhibit_tip', xyz, (0.023, 0.023, 0.032), n=12, m=6)
    if j < 3:
        g.tube('exhibit_foot', origin, origin + [0.0, 0.0, 0.065], 0.419, 0.376, n=28)
        g.tube('exhibit_foot', origin + [0, 0, 0.065], origin + [0, 0, 0.135], 0.37, 0.187, n=28)
    else:
        g.box('steel', *origin, 0.793, 0.523, 0.031, angle=6.0)
        g.tube('exhibit_tube', origin + [0, 0, 0.031], origin + [0, 0, 0.076], 0.143, n=18)
    for k in range(3):
        t = 2 * pi * k / 3 + 0.57 * j
        tip = origin + [0.33 * cos(t), 0.294 * sin(t), 0.046]
        g.tube('exhibit_tube', origin + [0, 0, 0.807], tip, 0.012, n=8)
        g.tube('dark', tip - [0, 0, 0.05], tip + [0, 0, 0.007], 0.018, n=8)
    ang, width, spin, drop, lean = FALLS[j]
    ray = np.array([width * cos(ang), width * sin(ang), -lean])
    g.tube('exhibit_tube', xyz - [0, 0, 0.03], xyz + 1.02 * ray - [0, 0, 0.03], 0.009, n=9)
    for h in np.arange(0.025, drop - 0.01, 0.52):
        g.tube('exhibit_foot', xyz - [0, 0, h + 0.019], xyz - [0, 0, h], 0.022, n=10)
    points = []
    faces = []
    uv = []
    rows, cols = 42, 16
    for i in range(rows + 1):
        t = i / rows
        a = ang + spin * t**1.62 - 0.073 * sin(8 * t + 2 * j) * t
        for k in range(cols + 1):
            s = k / cols
            f = 0.72 + 0.13 * sin(j * 17.18)
            r = (0.027 + (width - 0.037) * s) * (1.0 - 0.11 * t * abs(sin(10 * t + 3 * j)))
            ripple = (
                (
                    0.075 * sin(15 * s - 7 * t + j)
                    + 0.042 * sin(25 * s + 8 * t + j * 2)
                    + 0.019 * sin(39 * s + 15 * t)
                )
                * (t**0.55)
                * s**0.31
            )
            ripple += f * 0.146 * s * sin(6 * t) * t
            w = (
                z
                - 0.051
                - t * (drop - 0.04)
                - s * lean * (1.0 - t) ** 4
                - 0.05 * s * t * sin(9 * t + 2 * j)
            )
            points.append((x + cos(a) * r - sin(a) * ripple, y + sin(a) * r + cos(a) * ripple, w))
            uv.append((s if j == 2 else 1.0 - s, 1.0 - t))
            if i and k:
                p = i * (cols + 1) + k
                faces.append((p, p - 1, p - cols - 2, p - cols - 1))
    return {'print': 'Pennant', 'points': measure.world(points).tolist(), 'uv': uv, 'faces': faces}


def build(root):
    g = ground()
    doc = solve()
    parts = panels(g, doc)
    parts.extend(pole(g, k, p) for k, p in enumerate(np.array(doc['masts'])))
    doc['hardware'] = g.save(
        root, 'Exhibition', 'Winter2022', note='Study of temporary structures · Dec 2022 to Mar 2023'
    )
    with (root / 'print.json').open('x') as f:
        json.dump(parts, f, separators=(',', ':'))
    with (root / 'event.json').open('x') as f:
        json.dump(doc, f, indent=2)
    print(doc['pixels'], doc['hardware']['triangles'])


if __name__ == '__main__':
    build(Path(sys.argv[1]))
