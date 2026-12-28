"""Arcade, sash windows and metal joinery in metres. Positions refer to the face of each pier."""

from math import pi, cos, sin, atan2
from random import Random

from bays import (
    BOTTOM,
    TOP,
    WALL,
    SETBACK,
    HALF,
    RISE,
    CEILING,
    EDGE,
    COPING,
    POST,
    PITCH,
    LEVELS,
    CLEAR,
    X0,
    REACH,
)


def window(g, w, z, h, bar, frame, body, glass, border=0.052):
    for x in (-0.5 * w + border * 0.5, 0.5 * w - border * 0.5):
        g.box(frame, x, 0.0, z, border, body, h)
    for v in [0, h - border]:
        g.box(frame, 0, 0.0, z + v, w - 2 * border, body, border)
    if bar:
        g.box(frame, 0, 0.0, z + bar, w - 2 * border, body, border)
    g.box(glass, 0, 0.0, z + border, w - 2 * border, 0.007, h - 2 * border)


def drape(g, x, width, z, h, phase):
    # Behind the glass. A slightly wavy border follows the pleats.
    count = 11

    def point(i):
        return (
            x + width * i / count,
            0.445 + 0.054 * cos(phase + i * pi * 0.8),
            z + 0.028 * sin(phase + i * 1.35),
        )

    for i in range(count):
        u, v, t = point(i)
        a, b, r = point(i + 1)
        length = ((u - a) ** 2 + (v - b) ** 2) ** 0.5

        s = g.turn((a + u) * 0.5, (b + v) * 0.5, atan2(b - v, a - u))
        s.box('linen' if b > v else 'pleat', 0, 0, z, length + 0.004, 0.013, h - 0.022)
        s.box('border', 0, -0.008, 0.5 * (r + t) + h * 0.334, length + 0.005, 0.008, h * 0.095)
        s.box('linen', 0, -0.011, 0.5 * (r + t) + h * 0.326, length + 0.003, 0.007, 0.009)


def bay(g, n, j):
    z, h = LEVELS[j], CLEAR[j]
    rng = Random(19 * n + j)
    w = PITCH - POST
    floor = (-RISE, 3.7, 7.23)[j]
    high = (3.7, 7.23, COPING - 0.171)[j]
    # The rain canopy runs across four bays below the third storey.
    if -2 <= n < 2:
        floor = CEILING + EDGE
    g.box('warm', 0, 0.284, floor, w, 0.294, z - floor)
    g.box('warm', 0, 0.284, z + h, w, 0.294, high - z - h)
    g.box('ink', 0, 0.233, z - 0.002, w, 0.18, 0.032)
    g.box('nickel', 0, 0.169, z - 0.025, w, 0.18, 0.034)
    g.box('reveal', 0, 0.566, z, w + 0.015, 0.049, h)
    g.box('shade', 0, 0.601, z + 0.013, w, 0.037, h - 0.033)
    # Backing is behind the sill and fabric.
    for shift in (0, 1):
        x = (shift - 0.5) * w * 0.5
        leaf = g.turn(x, 0.246)
        width = w * 0.5 - 0.004
        if j == 2 and n in (-1, 1) and (shift == 1 or n == 1):
            window(leaf, width, z + h * 0.52, h * 0.48, 0, 'zinc', 0.071, 'pane')
            a = 1 if shift else -1
            sash = leaf.turn(a * width * 0.5, -0.014, a * 0.52)
            window(sash.turn(-a * width * 0.5, 0), width, z, h * 0.52, 0, 'zinc', 0.053, 'pane')
            sash.box('ink', -a * (width - 0.047), -0.034, z + 0.37, 0.02, 0.038, 0.155)
        else:
            window(leaf, width, z, h, h * 0.505, 'zinc', 0.081, 'pane')
        if rng.random() > 0.048:
            section = width * rng.uniform(0.41, 0.861)
            drape(
                g,
                x - width * 0.5 + (width - section) * shift,
                section,
                z + 0.016,
                h - 0.018,
                rng.random() * 4,
            )
    g.box('fog', 0, 0.707, z, w + 0.084, 0.094, h)


def jambs(g):
    for k in range(-22, 7):
        start = CEILING + EDGE if abs(k) < 2 else -1.82
        g.box('warm', k * PITCH, 0.239, start, POST, 0.478, COPING - 0.17 - start)
    for k in range(-22, 6):
        for j in range(3):
            if j < 2 and -2 <= k < 2:
                continue
            bay(g.turn((k + 0.5) * PITCH, 0), k, j)
    n = 38
    for i in range(n):
        w = (REACH + X0) / n
        g.box('render', -X0 + (i + 0.5) * w, 0.126, COPING - 0.172, w - 0.009, 0.376, 0.175)


def plaque(g, x, y, w, z, h):
    g.box('badge', x, y, z, w, 0.043, h)
    g.box('zinc', x, y - 0.024, z + 0.021, w - 0.043, 0.003, h - 0.04)
    for dx in (-1, 1):
        for dz in (-1, 1):
            cx = x + dx * (w * 0.5 - 0.035)
            height = z + h * 0.5 + dz * (h * 0.5 - 0.031)
            g.rod('chrome', (cx, y - 0.029, height), (cx, y - 0.046, height), 0.009, 8)


def leaf(g, w, h, handle):
    g.box('lobby', 0, 0, 0.016, w, 0.015, h - 0.017)
    for a in (-1, 1):
        g.box('chrome', a * (w * 0.5 - 0.115), 0, 0.013, 0.219, 0.027, 0.070)
    g.box('chrome', handle * (w / 2 - 0.092), 0, h - 0.065, 0.18, 0.034, 0.061)
    for face in (-1, 1):
        x = (w * 0.5 - 0.078) * handle
        y = 0.095 * face
        g.rod('chrome', (x, y, 0.518), (x, y, 1.556), 0.029, 12)
        for dz in (0.671, 1.408):
            g.rod('nickel', (x, 0, dz), (x, y, dz), 0.029, 10)


def screens(g):
    w = 2 * HALF
    y = WALL + SETBACK
    # Entry glazing. Four door leaves in two pairs and two sidelights at each end.
    for j in range(9):
        x = (j - 4) * w / 8.0
        if j in (0, 1, 2, 6, 7, 8):
            g.box('iron', x, y, 0.015, 0.067, 0.134, BOTTOM - 0.016)
        elif j in (3, 5):
            g.box('iron', x, y, 2.322, 0.075, 0.134, BOTTOM - 2.322)
        else:
            g.box('nickel', x, y, 2.322, 0.043, 0.065, BOTTOM - 2.322)
        g.box('iron', x, y, TOP, 0.072, 0.113, CEILING - TOP)
    g.box('iron', 0, y, 2.305, w, 0.161, 0.098)
    g.box('ink', 0, y, 2.887, w, 0.13, 0.068)
    g.box('frost', 0, y, 2.66, w, 0.014, 0.227)
    g.box('lobby', 0, y, 2.389, w, 0.014, 0.27)
    for a in (-1, 1):
        g.box('lobby', 3 * w * a / 8, y, 0.04, w / 4, 0.009, 2.29)
        g.box('ink', 3 * w * a / 8, y, 0.016, w / 4, 0.122, 0.076)
        g.box('blue', 3 * w * a / 8 + a * 0.215, y - 0.116, 0.997, 0.678, 0.025, 0.991)
        g.box('card', 3 * w * a / 8 + a * 0.215, y - 0.133, 1.055, 0.618, 0.018, 0.797)
        for t in range(7):
            g.box('blue', 3 * w * a / 8 + a * 0.215, y - 0.145, 1.12 + t * 0.074, 0.484, 0.005, 0.005)
    for j in range(4):
        shift = (j - 1.5) * w / 8
        leaf(g.turn(shift, y), w / 8 - 0.035, 2.296, 1 if not j % 2 else -1)
    # Tenebrous foyer and a glazed mezzanine. Depth is not known beyond this point.
    g.box('ink', 0, y, TOP, w, 0.123, 0.075)
    g.box('nickel', 0, y, TOP + 1.342, w, 0.092, 0.044)
    g.box('lobby', 0, y, TOP + 0.03, w, 0.012, CEILING - TOP - 0.03)
    g.box('frost', 0, y + 0.02, CEILING - 0.33, w, 0.016, 0.325)
    g.box('dark', 0, y + 4.59, 0.0, w, 0.179, CEILING)
    for i in range(9):
        p = (i - 4) * 0.774
        g.box('iron', p, y + 2.844, TOP + 0.023, 0.047, 0.128, CEILING - TOP)
        g.box('shade', p + 0.071, y + 3.281, TOP + 0.341, 0.212, 0.093, 0.714)
    g.box('fog', 0, y + 1.95, -0.054, w, 4.8, 0.066)
    for a in (-1, 1):
        g.box('fog', a * (HALF - 0.29), y + 2.37, 0.014, 0.391, 4.79, CEILING - 0.016)
        g.box('linen', a * 2.77, y + 1.79, 0.014, 0.326, 0.36, 2.76)
        g.box('render', a * 2.87, y + 0.91, 0.005, 0.632, 0.381, 0.942)
        for j in range(4):
            g.box('ink', a * (j + 0.4) * 0.803, y + 3.165, TOP, 0.084, 0.112, 1.79)
            g.box('wall', a * (j + 0.3) * 0.768, y + 3.32, TOP, 0.75, 0.071, 0.641)
    g.box('ink', 0, y + 1.67, 2.93, w, 3.52, 0.196)


def porch(g):
    w = 2 * HALF
    for a in (-1, 1):
        g.box('kiln', a * (HALF + 0.211), WALL * 0.5, -RISE, 0.418, WALL, RISE + CEILING)
    wall = g.turn(-HALF + 0.032, 0.55, pi * 0.5)
    for i in range(4):
        for j in range(3):
            plaque(wall, 0.59 * i, -0.005, 0.515, 1.426 + 0.42 * j, 0.345)
    g.box('kiln', 0, WALL + 0.176, BOTTOM, w, 0.352, TOP - BOTTOM)
    g.box('iron', 0, WALL + 0.06, TOP - 0.017, w, 0.169, 0.024)
    g.box('soffit', 0, WALL * 0.504, CEILING, w, WALL * 1.05, EDGE)
    g.box('ink', 0, -0.014, CEILING - 0.008, w, 0.119, 0.043)
    for i in range(3):
        g.box('soffit', (i - 1) * w / 3, -0.109, CEILING, w / 3 - 0.017, 0.103, EDGE)
    for i in range(4):
        for j in range(2):
            x = (i - 1.5) * 1.82
            y = 0.72 + j * 2.361
            g.rod('iron', (x, y, CEILING - 0.017), (x, y, CEILING + 0.006), 0.18, 18)
            g.rod('glow', (x, y, CEILING - 0.021), (x, y, CEILING - 0.016), 0.131, 18)
    for i in range(1, 6):
        g.box('zinc', 0, i * 0.831, CEILING - 0.002, w, 0.006, 0.004)
    screens(g)
