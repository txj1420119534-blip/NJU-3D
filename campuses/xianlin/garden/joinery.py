"""High-detail foreground woodwork of the lake room. Dimensions in metres.

See the two fixed lenses in door_fit.py. Only the large rails are constrained
in both views. The small mouldings, depth and metalwork are interpretations.
"""

from math import cos, sin, tau, pi

from tiles import WOOD

TRIM = 'tint_724340'
PAINT = 'paint_633833'
PITCH = 0.556375
BASE = 0.980136
TOP = 2.352662
FRONT = -2.015954


def sash(g, x, w, *, depth=FRONT):
    """Two tall open fields per leaf and a continuous key fret surround."""
    y = depth
    g.box('glass_green', x, y + 0.023, BASE + 0.007, w - 0.02, 0.018, TOP - BASE - 0.014)
    for sign in [-1, 1]:
        px = x + sign * (w / 2 - 0.0155)
        g.box(WOOD, px, y + 0.003, BASE, 0.029, 0.065, 2.714 - BASE)
        g.box(TRIM, px - sign * 0.009, y - 0.031, BASE + 0.027, 0.009, 0.008, TOP - BASE - 0.047)
        g.box(TRIM, x, y, BASE - 0.015 if sign < 0 else TOP - 0.015, w - 0.021, 0.073, 0.03)
    # Wooden spandrel above the top light, with a double raised frame.
    g.box(PAINT, x, y + 0.004, TOP + 0.021, w - 0.039, 0.038, 2.706 - TOP - 0.021)
    inset(g, x, y - 0.016, TOP + 0.036, w - 0.072, 0.134)
    g.box(WOOD, x, y - 0.004, TOP + 0.192, w - 0.036, 0.079, 0.037)
    mid = (TOP + BASE) * 0.5
    g.box(TRIM, x, y - 0.002, mid - 0.009, w - 0.05, 0.039, 0.018)
    for lower, upper in [(BASE + 0.032, mid - 0.012), (mid + 0.012, TOP - 0.026)]:
        centre = 0.5 * (lower + upper)
        # The long central rectangles span about 56 percent of the panel.
        a, b, c = w * 0.281, w * 0.377, w * 0.433
        extent = 0.5 * (upper - lower)

        def z(t):
            return centre + extent * t

        def along(i, j, t, dz=0.011):
            g.box(TRIM, x + (i + j) * 0.5, y - 0.006, z(t) - dz * 0.5, abs(j - i) + 0.002, 0.022, dz)

        def up(i, s, t, dx=0.011):
            g.box(PAINT, x + i, y - 0.004, z(min(s, t)), dx, 0.024, extent * abs(s - t))

        for side in (-1, 1):
            u, v, r = side * a, side * b, side * c
            up(u, -0.7, 0.7, 0.013)
            for sign in (-1, 1):
                up(v, sign * 0.345, sign * 0.87)
                up(r, sign * 0.035, sign * 0.937)
                along(u, v, sign * 0.355)
                along(u, r, sign * 0.692)
                along(v, r, sign * 0.87)
                along(v, r, sign * 0.11, 0.009)
                along(r, u, sign * 0.051, 0.009)
                up(u, sign * 0.699, sign * 0.877)
                along(side * 0.122 * w, u, sign * 0.867)
                up(side * 0.122 * w, sign * 0.865, sign * 0.971, 0.01)
                up(side * 0.187 * w, sign * 0.698, sign * 0.866, 0.009)
                up(side * 0.225 * w, sign * 0.72, sign * 0.865, 0.009)
                along(side * 0.108 * w, side * 0.228 * w, sign * 0.725)
            up(v, -0.051, 0.051, 0.009)
        for sign in (-1, 1):
            along(-c, c, sign * 0.96, 0.012)
            along(-0.122 * w, 0.122 * w, sign * 0.855, 0.011)
            along(-0.228 * w, 0.228 * w, sign * 0.69, 0.014)


def inset(g, x, y, z, w, h):
    g.box(PAINT, x, y + 0.002, z, w, 0.036, h)
    for k in (-1, 1):
        g.box(WOOD, x + k * (w / 2 - 0.011), y - 0.009, z, 0.024, 0.028, h)
        g.box(TRIM, x + k * (w / 2 - 0.029), y - 0.021, z + 0.015, 0.011, 0.013, h - 0.029)
        g.box(WOOD, x, y - 0.007, z + h / 2 + k * (h / 2 - 0.01) - 0.01, w - 0.017, 0.023, 0.021)
        g.box(TRIM, x, y - 0.018, z + h / 2 + k * (h / 2 - 0.023) - 0.006, w - 0.053, 0.016, 0.012)


def handle(g, x, dz, locked=False):
    # Two narrow brass backplates, domed studs and hanging ring at each pair.
    for k in (-1, 1):
        px = x + 0.022 * k
        g.box('brass_old', px, FRONT - 0.043, 0.787, 0.036, 0.012, 0.188)
        g.box('bronze', px, FRONT - 0.051, 0.797, 0.024, 0.007, 0.168)
        for z in [0.803, 0.884 + dz, 0.959]:
            g.sphere('brass_old', (px, FRONT - 0.06, z), (0.006, 0.007, 0.006), 8, 4)
        g.tube('bronze', (px, FRONT - 0.053, 0.892 + dz), (px, FRONT - 0.08, 0.892 + dz), 0.007, n=12)
        path = []
        for j in range(21):
            t = tau * j / 20
            path.append((px + 0.013 * cos(t), FRONT - 0.076 + 0.002 * sin(t), 0.87 + dz + 0.024 * sin(t)))
        for a, b in zip(path, path[1:]):
            g.tube('brass_old', a, b, 0.0032, n=8)
    if locked:
        cx = x + 0.014
        g.box('brass_old', cx, FRONT - 0.101, 0.844, 0.047, 0.028, 0.048, -13)
        g.box('bronze', cx - 0.009, FRONT - 0.119, 0.855, 0.004, 0.002, 0.009)
        wire = []
        for i in range(15):
            t = pi * i / 14
            wire.append((cx + 0.014 * cos(t), FRONT - 0.098 + 0.014 * sin(t), 0.883 + 0.029 * sin(t)))
        for a, b in zip(wire, wire[1:]):
            g.tube('bronze', a, b, 0.0039, n=8)


def doors(g):
    for j in range(6):
        x = PITCH * (j - 2.5)
        w = PITCH - 0.003
        y = FRONT
        g.box(WOOD, x, y + 0.002, 0.038, w, 0.072, BASE - 0.028)
        inset(g, x, y - 0.028, 0.106, w - 0.061, 0.68)
        inset(g, x, y - 0.029, 0.804, w - 0.055, 0.165)
        for k in (-1, 1):
            g.box(PAINT, x + k * (w / 2 - 0.016), y + 0.001, 0.043, 0.031, 0.083, BASE - 0.044)
        for z, h in [(0.074, 0.038), (0.787, 0.026), (0.974, 0.025)]:
            g.box(TRIM, x, y - 0.035, z - 0.5 * h, w - 0.011, 0.026, h)
        sash(g, x, PITCH)
    for i in (-2, 0, 2):
        handle(g, i * PITCH, 0.002 * i, i == 2)
    g.box(WOOD, 0, -1.976, 0.01, 3.389, 0.2, 0.089)
