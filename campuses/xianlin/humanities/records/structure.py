"""Recessed landing and two further flights, pale rear and east wall, coping and roof equipment."""

from math import atan2, sin, pi

from bays import FOOT, COPING, DEPTH, HALF, NOTCH, REACH, RISE, WALL, X0


def planter(g):
    # Two cycads either side of the opening. Shape and fronds are illustrative.
    g.rod('pot', (0, 0, -0.01 - RISE), (0, 0, 0.334 - RISE), 0.316, 18, 1.17)
    g.rod('pot', (0, 0, 0.334 - RISE), (0, 0, 0.361 - RISE), 0.38, 18)
    g.rod('mud', (0, 0, 0.36 - RISE), (0, 0, 0.368 - RISE), 0.324, 18)
    for i in range(21):
        r = 0.181 + 0.243 * ((i * 7) % 13) / 13
        h = 0.953 - (r - 0.167) * 1.14
        s = g.turn(0, 0, i * 2.4)
        for j in range(5):

            def at(t):
                return (r * t, 0, 0.363 - RISE + (h - 0.363) * t + 0.142 * sin(t * pi))

            s.rod(
                'poinciana', at(j * 0.2), at(j * 0.2 + 0.2), 0.034 - j * 0.004, 5, 0.48 if j == 4 else 0.90
            )
            if j:
                for side in [-1, 1]:
                    x, _, z = at(j * 0.2)
                    s.rod('poinciana', (x, 0, z), (x + 0.064, side * 0.056, z + 0.024), 0.018, 5, 0.1)


def apron(g):
    # Top landing behind the facade plane. Three risers at the door,
    # with a small sloped strip at the left end as seen in both photographs.
    def stairs(y, high, n, run, rise, w, centre, strip):
        for j in range(n):
            front = y - j * run
            z = high - j * rise
            bottom = -FOOT - 0.359
            g.box('riser', centre, front + 0.5 * run, bottom, w, run - 0.003, z - bottom - 0.037)
            count = max(4, round(w / 1.24))
            for i in range(count):
                x = centre + w * ((i + 0.5) / count - 0.5)
                g.box(
                    'step', x, front + 0.5 * run - 0.014, z - 0.038, w / count - 0.003, run - 0.002, 0.038
                )
        if strip:
            # Sloped cap follows the nosings.
            g.slope(
                'marble', strip, y - 0.5 * n * run, high - n * rise - 0.011, 1.18, n * run, rise * n, 0.044
            )
        return y - n * run

    y = stairs(1.431, 0, 3, 0.389, RISE / 3, 2 * HALF - 0.008, 0, -2.85)
    g.box(
        'step',
        0,
        (WALL + 1.004 + 1.431 + 0.389) * 0.5,
        -0.331,
        2 * HALF,
        WALL + 1.004 - 1.431 - 0.389,
        0.331,
    )
    g.box('ink', 0, WALL + 0.041, -0.004, 2 * HALF - 0.041, 0.314, 0.021)
    g.box('step', 0, 0.5 * y, -0.68, 2 * HALF + 0.03, y + 0.06, 0.68 - RISE)
    for a in [-1, 1]:
        planter(g.turn(a * (HALF + 0.41), -0.541, a))
    # Preserve the inherited threshold at +1.65 above the building datum.
    # Length along the street is constrained by the former set-down area.
    n = 4
    w = 20.6
    centre = -1.18
    front = -6.95

    # Upper paved terrace. Small variations in paver colour come from the material.
    def terrace(lo, hi, height):
        g.box('riser', centre, (lo + hi) / 2, -2.02, w, hi - lo, height + 2.0)
        m = max(1, round((hi - lo) / 0.78))
        for i in range(21):
            for j in range(m):
                g.box(
                    'step',
                    centre + w * ((i + 0.5) / 21 - 0.5),
                    lo + (j + 0.5) * (hi - lo) / m,
                    height - 0.028,
                    w / 21 - 0.003,
                    (hi - lo) / m - 0.003,
                    0.028,
                )

    terrace(front + 0.346, 0.02, -RISE)
    rise = (FOOT - RISE) / 9
    y = stairs(front, -RISE, n, 0.346, rise, w, centre, -4.13)
    landing = -RISE - n * rise
    toe = y - 1.62
    terrace(toe + 0.346, y + 0.346, landing)
    foot = stairs(toe, landing, 5, 0.346, rise, w, centre, -4.13)
    for a in (-1, 1):
        x = centre + a * (w * 0.5 + 0.134)
        g.box('wall', x, front * 0.5, -2.38, 0.263, -front, 2.73 - RISE)
        g.slope('wall', x, (front + foot) * 0.5, -FOOT - 0.076, 0.263, front - foot, FOOT - RISE, 0.439)
        g.box('wall', x, (front + foot) * 0.5, -2.38, 0.263, front - foot, 2.38 - FOOT)
    return foot + 0.346


def skin(g):
    # The aerial photographs show three pale, largely blind belts, a return of
    # dark panels around the notch and a long red return with sparse vents.
    a, b, y = NOTCH
    z = -1.86
    for side, x in ((-1, -X0), (1, REACH)):
        g.box('kiln', x - side * 0.181, DEPTH * 0.5, z, 0.363, DEPTH, COPING - z)
        for index in range(3):
            for i, t in enumerate([7.56, 10.11, 12.95, 15.96, 19.22, 23.31]):
                u = COPING - 2.84 - index * 3.46
                squared = i == 1
                size = 0.901 if squared else 0.356
                if squared:
                    u -= 1.08
                g.box('ink', x + 0.018 * side, t, u - size * 0.5, 0.086, size, size)
                g.box(
                    'pane' if squared else 'zinc',
                    x + 0.064 * side,
                    t,
                    u - size * 0.5 + 0.026,
                    0.029,
                    size - 0.052,
                    size - 0.052,
                )
                if squared:
                    g.box('zinc', x + side * 0.091, t, u - size * 0.5, 0.037, 0.054, size)
                    g.box('back', x + side * 0.091, t, u - size * 0.5 - 0.02, 0.21, size + 0.123, 0.05)
    for x, w in ((-X0, a + X0), (b, REACH - b)):
        g.box('back', x + w * 0.5, DEPTH - 0.176, z, w, 0.346, COPING - z)
        for k in range(2):
            g.box('zinc', x + w * 0.5, DEPTH, COPING - 4.38 - k * 3.51, w, 0.142, 0.129)
    for j in range(3):
        for k in range(5):
            x = 4.68 + k * 8.41 + (j % 2) * 1.18 - X0
            g.box('iron', x, DEPTH + 0.021, COPING - 4.26 - j * 3.51, 0.157, 0.069, 2.936)
    for j in range(19):
        g.box('iron', a - 2.63 - j * 0.16, DEPTH + 0.044, COPING - 6.99, 0.044, 0.194, 2.15)
    for p, q in [((a, DEPTH), (a, y)), ((a, y), (b, y)), ((b, y), (b, DEPTH))]:
        length = ((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2) ** 0.5
        wall = g.turn(*p, atan2(q[1] - p[1], q[0] - p[0]))
        wall.box('ink', length * 0.5, -0.162, z, length, 0.22, COPING - z)
        for j in range(3):
            wall.box('shade', length * 0.5, -0.027, COPING - 4.4 - j * 3.51, length, 0.15, 2.461)
        for k in range(10):
            wall.box('zinc', k * length / 9, 0.046, z, 0.045, 0.06, COPING - z)
    for x in (0, 2.36, 5.4, 12.81, 14.62, 19.4, 25.44, 30.05, 31.89, 33.83, 35.57, 56.40, 57.8):
        g.box('render', x - X0 + 0.61, DEPTH + 0.714, -1.37, 1.051, 0.938, 1.24)
        g.rod(
            'shade', (x - X0 + 0.61, DEPTH + 0.72, -0.137), (x - X0 + 0.61, DEPTH + 0.72, -0.102), 0.32, 18
        )
        for i in range(7):
            g.box('iron', x - X0 + 0.61, DEPTH + 1.191, -1.183 + i * 0.117, 0.943, 0.037, 0.028)


def roof(g):
    a, b, y = NOTCH

    def lintel(x, end, lo, hi, z, top):
        g.box('stock', (x + end) / 2, (lo + hi) / 2, z, end - x, hi - lo, top - z)

    # Floors do not cross the entrance void. Keep the full first storey
    # visible through the top lights.
    for z in (-0.291, 3.341, 6.649, COPING - 0.756):
        d = 0 if z > 6.61 else WALL + 1.0
        lintel(-X0 + 0.27, REACH - 0.27, max(0.56, d), y, z, z + 0.232)
        lintel(-X0 + 0.27, a - 0.048, y, DEPTH - 0.11, z, z + 0.232)
        lintel(b + 0.048, REACH - 0.27, y, DEPTH - 0.11, z, z + 0.232)
        if d:
            lintel(-X0 + 0.27, -HALF - 0.09, 0.56, d, z, z + 0.232)
            lintel(HALF + 0.09, REACH - 0.27, 0.56, d, z, z + 0.232)
    lintel(-X0 + 0.27, -HALF - 0.09, 0.26, WALL, -2.38, -0.274)
    lintel(HALF + 0.09, REACH - 0.27, 0.26, WALL, -2.38, -0.274)
    lintel(-X0 + 0.27, REACH - 0.27, WALL, y, -2.38, -0.274)
    lintel(-X0 + 0.27, a - 0.048, y, DEPTH - 0.11, -2.38, -0.274)
    lintel(b + 0.048, REACH - 0.27, y, DEPTH - 0.11, -2.38, -0.274)
    loop = [(-X0, 0), (REACH, 0), (REACH, DEPTH), (b, DEPTH), (b, y), (a, y), (a, DEPTH), (-X0, DEPTH)]
    for p, q in zip(loop, loop[1:] + loop[:1]):
        dx, dy = q[0] - p[0], q[1] - p[1]
        wall = g.turn(*p, atan2(dy, dx))
        w = (dx * dx + dy * dy) ** 0.5
        wall.box('render', 0.5 * w, 0.102, COPING - 0.032, w + 0.092, 0.298, 0.051)
        wall.box('stock', 0.5 * w, 0.151, COPING - 0.612, w, 0.244, 0.565)
    z = COPING - 0.524
    m = g.turn(-X0, 0)
    for x, t in (
        (35.0, 12.6),
        (31.0, 10.2),
        (26.7, 9.1),
        (5.0, 11.5),
        (55.0, 19.0),
        (57.7, 6.1),
        (54.6, 21.87),
    ):
        m.rod('iron', (x, t, z), (x, t, z + 0.697), 0.111, 12)
        m.rod('nickel', (x, t, z + 0.641), (x, t, z + 0.865), 0.22, 12, 1.09)
    for x in [20.3, 22.1]:
        m.box('render', x, 10.2, z, 1.42, 1.51, 1.03)
        m.rod('iron', (x, 10.2, z + 1.018), (x, 10.2, z + 1.07), 0.476, 20)
    m.box('stock', 56.7, 15.2, z, 2.85, 3.61, 0.949)
    for route in [
        [(55.0, 16.0), (55.0, 7.0), (15.2, 7.0), (15.2, 25.0)],
        [(54.9, 15.9), (40.3, 15.9), (40.3, 24.0), (8.0, 22.5), (8.0, 25.45)],
    ]:
        for (u, v), (x, t) in zip(route, route[1:]):
            m.rod('render', (u, v, z + 0.338), (x, t, z + 0.338), 0.097, 8)
            n = int(((u - x) ** 2 + (v - t) ** 2) ** 0.5 / 3.2) + 1
            for j in range(n):
                f = (0.5 + j) / n
                m.box('iron', u + (x - u) * f, v + (t - v) * f, z, 0.121, 0.114, 0.292)
