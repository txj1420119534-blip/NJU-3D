"""Recess, lit gallery and glass overhang. Open views run under the full corner."""

from math import pi
from court_axis import X, Y, RIGHT, FACE, WALL, BACK, DECK, HEAD, HEIGHT, TOP, BOTTOM, P, Q, R, S
from facade import rail, glazing


def facing(f, x0, x1, z, end, tag='quartz'):
    # Leave fine vertical control joints in the ceramic skin. Positive Y
    # points into the reveal from both the north and the east.
    n = max(1, round((x1 - x0) / 0.298))
    dx = (x1 - x0) / n
    f.box('joint', (x0 + x1) / 2, 0.174, z, x1 - x0, 0.313, end - z)
    for j in range(n):
        x = x0 + (j + 0.5) * dx
        f.box(tag if j % 7 not in (2, 5) else 'quartz2', x, 0.012, z, dx - 0.006, 0.024, end - z)
    h = z + 0.618
    while h < end - 0.1:
        f.box('joint', (x0 + x1) / 2, 0.001, h, x1 - x0, 0.004, 0.005)
        h += 0.618


def case(f, w):
    count = 8
    a, b = BOTTOM + 0.185, TOP - 0.185
    f.box('case', w * 0.5, 0.014, a, w - 0.049, 0.019, b - a)
    f.box('liner', w * 0.5, 0.394, b, w, 0.88, 0.148)
    f.box('liner', w * 0.5, 0.394, BOTTOM + 0.026, w, 0.88, 0.148)
    for k in range(count + 1):
        x = w * k / count
        thick = 0.147 if k in (0, count) else 0.072
        f.box('seal', x, 0.011, a, thick + 0.022, 0.077, b - a)
        f.box('mullion', x, -0.056, a, thick, 0.109, b - a)
        f.box('mullion', x, 0.122, a, thick, 0.152, b - a)
        for z in (a + 0.28, 9.85, b - 0.29):
            f.box('tie', x, 0.235, z, 0.142, 0.126, 0.114)
    for z in (a, 7.348, 9.46, 11.74, 13.99, b):
        f.box('seal', w * 0.5, 0.003, z - 0.031, w + 0.014, 0.057, 0.062)
        f.box('mullion', w * 0.5, -0.050, z - 0.026, w, 0.059, 0.052)
        f.box('mullion', w * 0.5, 0.11, z - 0.027, w, 0.131, 0.054)
    for z in (BOTTOM, b):
        f.box('mullion', w * 0.5, -0.031, z, w + 0.17, 0.258, 0.185)
        f.box('tie', w * 0.5, -0.163, z + 0.013, w + 0.19, 0.019, 0.026)
        for i in range(count):
            f.box('mullion', (i + 0.5) * w / count, -0.162, z + 0.046, w / count - 0.011, 0.009, 0.138)


def gallery(g):
    # A deep opening is visible all the way to the south side. Circulation
    # and lighting inside the visible area are indicative.
    edge = RIGHT - P
    back = FACE - Q
    center = (edge + X) / 2
    for z in (BOTTOM, 9.47, TOP - 0.189):
        g.box('inside', center, (Y + back) / 2, z, X - edge + 0.06, Y - back + 0.048, 0.157)
        if z != BOTTOM:
            f = g.turn(edge, back)
            f.box('inside', (X - edge) / 2, -0.93, z, X - edge, 1.86, 0.16)
        g.box('liner', WALL + (edge - WALL) / 2, (back + Y) / 2, z, edge - WALL, Y - back, 0.158)
    g.box('inside', center, (BACK + back) / 2, 9.47, X - edge, back - BACK, 0.157)
    g.box('shadow', center, BACK + 3.3, 9.62, X - edge, 0.26, 5.65)
    g.box('door', center - 0.6, BACK + 3.51, 9.63, 2.34, 0.23, 2.42)
    for z in (6.086, 9.631):
        f = g.turn(edge + 0.26, back + 0.38)
        rail(
            f.turn(0, Y - back - 0.78, pi), -(X - edge - 0.77) / 2, 0, z, X - edge - 0.77, 'steel', 1.035, 3
        )
        rail(
            f.turn(X - edge - 0.77, 0, pi / 2),
            (Y - back - 0.78) / 2,
            0,
            z,
            Y - back - 0.78,
            'steel',
            1.035,
            3,
        )
        for i in range(4):
            f.box('door', 0.62 + 1.45 * i, 0.418, z, 1.344, 0.345, 0.735)
            f.box('bench', 0.62 + 1.45 * i, 0.414, z + 0.734, 1.411, 0.417, 0.053)
            f.box('wire', 0.52 + 1.45 * i, 0.55, z + 0.864, 0.412, 0.105, 0.282)
            f.box('tie', 0.52 + 1.45 * i, 0.553, z + 0.783, 0.071, 0.073, 0.136)
        f.box('inside', 2.032, 4.09, z, 0.346, 0.346, 3.385 if z < 8 else 5.49)
        f.box('inside', 5.55, 4.09, z, 0.346, 0.346, 3.385 if z < 8 else 5.49)
    for z in (9.47, TOP - 0.189):
        for x in (29.9, 32.84, 35.78, 37.91):
            g.box('liner', x, 76.49, z - 0.21, 0.192, 9.36, 0.218)
        for j in range(5):
            g.box('liner', 34.15, 72.62 + 1.88 * j, z - 0.214, 8.74, 0.21, 0.216)
        for x, y in ((31.30, 75.46), (34.3, 77.22), (36.79, 75.47), (31.31, 79.33), (36.86, 79.29)):
            g.box('cap', x, y, z - 0.067, 1.437, 1.117, 0.071)
            g.box('tube', x, y, z - 0.075, 1.39, 1.064, 0.012)
    for j in range(5):
        # Lamps run inside the lintel. A wider row illuminates the upper
        # spandrel, as seen in the architectural photograph.
        x = 30.94 + 1.368 * j
        g.box('board', x, 80.76, 14.391, 0.33, 0.382, 0.696)
        g.box('lamp', x, 80.964, 14.382, 0.216, 0.126, 0.142)
        g.box('tube', x, 80.836, 14.264, 0.219, 0.281, 0.12)


def passage(g):
    # The glazing ends above an open passage. Solid piers flank the
    # northern opening, one returns to carry the east corner.
    f = g.turn(X, Y, pi)
    facing(f, 0, R, DECK, BOTTOM)
    facing(f, S, X - WALL, DECK, BOTTOM)
    facing(f, R, S, HEAD, BOTTOM)
    g.box('inside', X - R / 2, Y - 1.47, DECK, R - 0.028, 2.30, BOTTOM - DECK)
    g.box('inside', (WALL + X - S) / 2, Y - 2.17, DECK, X - S - WALL - 0.021, 3.7, BOTTOM - DECK)
    g.box('recess', (WALL + X - S) / 2, Y - 5.11, DECK, X - S - WALL - 0.021, 2.32, BOTTOM - DECK)
    g.box('inside', X - 7.28, 71.54, DECK, 6.12, 0.342, BOTTOM - DECK)
    g.box('inside', X - 1.28, 72.31, DECK, 2.49, 1.49, BOTTOM - DECK)
    g.box('shadow', X - 6.13, 71.75, DECK, 1.944, 0.134, 2.478)
    g.box('door', X - 6.13, 71.817, DECK + 0.028, 1.851, 0.041, 2.357)
    for s in (-1, 1):
        g.box('tie', X - 6.13 + s * 0.127, 71.86, DECK + 0.64, 0.033, 0.075, 0.75)
    for j in range(3):
        x = X - R - 0.5 - 1.65 * j
        g.box('liner', x, Y - 4.52, HEAD + 0.032, 0.292, 8.59, BOTTOM - HEAD - 0.024)
        for k in range(2):
            g.box('tube', x, Y - 1.47 - 3.3 * k, HEAD + 0.014, 0.233, 1.032, 0.03)
    # The floor plate continues through to the landing. Jointed facing
    # stones stop at the north and east openings.
    g.box('feet', (X + WALL) / 2, (82.76 + 70.09) / 2, -0.31, X - WALL, 82.76 - 70.09, DECK + 0.309)
    g.box('granite', (X + WALL) / 2, (82.76 + 70.09) / 2, DECK - 0.018, X - WALL, 82.76 - 70.09, 0.018)
    g.box(
        'liner', (RIGHT + WALL) / 2, (FACE + 70.09) / 2, BOTTOM + 0.017, RIGHT - WALL, FACE - 70.09, 0.143
    )
    g.box('reveal', (X - R + X - S) / 2, Y - 0.565, HEAD, S - R, 0.842, BOTTOM - HEAD)
    for x in (30.682, 32.774, 34.971):
        g.box('lamp', x, Y - 0.49, HEAD - 0.013, 0.166, 0.125, 0.022)
    for u in (74.17, 76.88):
        g.box('liner', 34.49, u, HEAD + 0.321, 7.484, 0.273, BOTTOM - HEAD - 0.303)
        g.box('tube', 34.247, u, HEAD + 0.303, 1.12, 0.214, 0.025)


def hall(g):
    passage(g)
    f = g.turn(X, Y, pi)
    facing(f, 0, X - WALL, TOP, HEIGHT)
    facing(f, P - (RIGHT - X), X - WALL, BOTTOM, TOP)
    f = g.turn(X, BACK, pi / 2)
    k = FACE - Q - BACK
    facing(f, 0, k - 1.46, 8.396, TOP)
    facing(f, k - 1.46, k, 8.396, 9.412)
    glazing(f, k - 0.73, 0.149, 9.412, 1.46, 4.516, 'case', 1, False, 'mullion')
    facing(f, k - 1.46, k, 13.928, TOP)
    facing(f, 0, Y - BACK, TOP, HEIGHT)
    facing(f, Y - BACK - 2.665, Y - BACK, DECK, BOTTOM)
    facing(f, k - 0.83, k + 0.545, DECK, BOTTOM)
    # Return cheeks within the blocked corner, from supporting wall to mullion.
    g.box('quartz2', RIGHT - P + 0.056, (FACE + Y) / 2, BOTTOM, 0.109, FACE - Y, TOP - BOTTOM)
    g.box('quartz2', (RIGHT + X) / 2, FACE - Q + 0.056, BOTTOM, RIGHT - X, 0.109, TOP - BOTTOM)
    case(g.turn(RIGHT, FACE, pi), P)
    case(g.turn(RIGHT, FACE - Q, pi / 2), Q)
    # Small southern and western gallery slots as in the two obliques.
    f = g.turn(WALL, BACK)
    facing(f, 0, X - WALL, 13.14, HEIGHT)
    for z0, top in ((8.396, 9.08), (9.08, 13.14)):
        if top < 10:
            facing(f, 0, X - WALL, z0, top)
        else:
            facing(f, 0, 1.35, z0, top)
            facing(f, 4.48, X - WALL, z0, top)
            glazing(f, 2.915, 0.15, z0, 3.13, top - z0, 'case', 3, True, 'mullion')
    f = g.turn(WALL, Y, -pi / 2)
    facing(f, 0, Y - BACK, 13.12, HEIGHT)
    facing(f, 0, Y - 70.09, DECK, 9.37)
    facing(f, Y - 70.09, Y - BACK, 8.396, 9.37)
    prev = 0
    for x, w in [(2.48, 2.84), (6.68, 1.18), (12.93, 6.26), (19.09, 0.71)]:
        facing(f, prev, x - w / 2, 9.37, 13.12)
        glazing(f, x, 0.11, 9.37, w, 3.75, 'case', max(1, round(w / 1.28)), True, 'mullion')
        prev = x + w / 2
    facing(f, prev, Y - BACK, 9.37, 13.12)
    gallery(g)
    g.box('roof', (WALL + X) / 2, (BACK + Y) / 2, HEIGHT - 1.221, X - WALL - 0.378, Y - BACK - 0.378, 0.235)
    g.box('liner', 33.55, 69.9, HEIGHT - 0.986, 0.91, 0.883, 0.733)
    g.box('cap', 33.55, 69.9, HEIGHT - 0.253, 0.973, 0.961, 0.081)
    for x in (WALL + 0.115, X - 0.115):
        g.box('cap', x, (BACK + Y) / 2, HEIGHT - 0.057, 0.287, Y - BACK + 0.054, 0.057)
    for y in (Y - 0.107, BACK + 0.107):
        g.box('cap', (X + WALL) / 2, y, HEIGHT - 0.059, X - WALL, 0.289, 0.059)
