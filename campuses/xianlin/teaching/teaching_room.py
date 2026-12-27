"""Accessible upper teaching strip.

Room furniture is an interpretation of the documented teaching types. The
position within the block is provisional and intentionally has no room number.
"""

from math import sin, cos, pi
from kit import SWATCHES
from teaching_route import DOOR, AISLE

SWATCHES.update(
    {
        'class_cashmere': 'ddd7ca',
        'class_rail': '777879',
        'class_groove': '8a8780',
        'class_tile': 'b9b6ad',
        'class_curtain': 'b4c2c6',
        'class_trim': 'b7a37e',
        'class_oak': 'bd9669',
        'class_veneer': 'ab8056',
        'class_maple': 'd7b88e',
        'class_steel': '474744',
        'class_panel': 'ede8d9',
        'class_dark': '303130',
        'class_blackboard': '355248',
        'class_slip': 'a39988',
        'class_canvas': 'f7f4e8',
        'class_screen': '464e54',
        'class_felt': '777e78',
        'class_green': '23795f',
        'class_stone': '968477',
        'class_black': '20232a',
        'class_birch': 'ccad88',
        'class_linen': 'ddcfb4',
        'class_whiteboard': 'b9b9ae',
    }
)
FRONT = -7.68
BACK = 7.64
SILL = 21.25
REAR = 29.65
ZONE = 7.60
HEIGHT = 3.60


def bevel(g, mat, x, y, z, w, d, h, r):
    # Small plan radii keep the table tops and stand corners readable from the aisle.
    ring = []
    for k, (i, j) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for n in range(4):
            a = pi * (k + n / 3) / 2
            ring.append((x + i * (w / 2 - r) + r * cos(a), y + j * (d / 2 - r) + r * sin(a)))
    m = len(ring)
    verts = [(a, b, z + t) for t in (0.0, h) for a, b in ring]
    faces = [tuple(reversed(range(m))), tuple(range(m, 2 * m))]
    faces.extend((i, (i + 1) % m, (i + 1) % m + m, i + m) for i in range(m))
    g.add(mat, verts, faces)


def twin(g, variant):
    # Pair module aligned to the horizontal edge of the board.
    wood = ('class_birch', 'class_maple', 'class_birch')[variant]
    bevel(g, 'class_veneer', 0.0, 0.206, 0.731, 1.242, 0.441, 0.031, 0.029)
    bevel(g, wood, 0.0, 0.206, 0.762, 1.242, 0.441, 0.009, 0.029)
    g.box('class_veneer', 0.0, 0.402, 0.405, 1.18, 0.022, 0.311)
    g.box('class_rail', 0.0, 0.359, 0.556, 1.143, 0.044, 0.05)
    g.box('class_rail', 0.0, 0.263, 0.591, 1.143, 0.248, 0.021)
    for sign in (-1, 1):
        x = sign * 0.514
        g.box('class_steel', x, 0.228, 0.0, 0.057, 0.31, 0.032)
        g.box('class_rail', x, 0.231, 0.032, 0.045, 0.074, 0.695)
        g.box('class_rail', x, 0.118, 0.701, 0.053, 0.339, 0.036)
        g.box('class_steel', x, -0.24, 0.0, 0.065, 0.296, 0.032)
        g.box('class_rail', x, -0.29, 0.028, 0.051, 0.075, 0.448)
        g.rod('class_rail', (x, -0.348, 0.446), (x, -0.442, 0.847), 0.034, 7)
        x = sign * 0.306
        bevel(g, wood, x, -0.227, 0.424, 0.481, 0.376, 0.032, 0.038)
        g.box('class_veneer', x, -0.399, 0.565, 0.479, 0.025, 0.291)
        g.box(wood, x, -0.378, 0.584, 0.459, 0.019, 0.262)
        g.box('class_rail', x, -0.28, 0.394, 0.453, 0.04, 0.033)
        g.box('class_rail', x, -0.372, 0.462, 0.397, 0.041, 0.053)
        for t in (-0.183, 0.183):
            g.rod('class_steel', (x + t, -0.36, 0.779), (x + t, -0.339, 0.779), 0.013, 7)
    if variant == 1:
        g.box('class_green', -0.211, 0.217, 0.771, 0.184, 0.243, 0.015)
        g.box('class_panel', -0.211, 0.217, 0.786, 0.174, 0.23, 0.011)
        g.box('class_dark', 0.058, 0.231, 0.771, 0.012, 0.134, 0.009)
    elif variant == 2:
        g.rod('class_trim', (0.439, 0.21, 0.773), (0.439, 0.21, 0.956), 0.074, 12)
        g.rod('class_steel', (0.439, 0.21, 0.956), (0.439, 0.21, 0.985), 0.076, 12)


def screen(g):
    # Two adjoining teaching surfaces, as seen in the 2025 competition.
    # Leave the display blank. No names, university crest or projected slide.
    g.box('class_cashmere', 0.0, 0.085, ZONE, 8.40, 0.174, HEIGHT)
    g.box('class_rail', 0.0, -0.014, ZONE + 0.016, 8.4, 0.034, 0.103)
    g.box('class_rail', 0.0, -0.076, ZONE + 0.853, 5.404, 0.104, 1.573)
    for sign in (-1, 1):
        tone = 'class_whiteboard' if sign < 0 else 'class_canvas'
        g.box(tone, sign * 1.323, -0.138, ZONE + 0.901, 2.614, 0.03, 1.475)
        g.box('class_rail', sign * 2.577, -0.165, ZONE + 0.986, 0.014, 0.029, 0.416)
        g.box('class_dark', sign * 3.44, -0.111, ZONE + 1.85, 0.217, 0.211, 0.451)
        g.box('class_felt', sign * 3.44, -0.225, ZONE + 1.87, 0.184, 0.024, 0.398)
    g.box('class_rail', 0.0, -0.172, ZONE + 0.844, 5.402, 0.166, 0.036)
    for i in range(3):
        g.box(
            ('class_dark', 'class_green', 'oxide')[i],
            1.849 + 0.19 * i,
            -0.225,
            ZONE + 0.88,
            0.128,
            0.023,
            0.024,
        )
    # Wall camera and a short-throw projector on an overhead bracket.
    bevel(g, 'class_panel', 0.0, -0.105, ZONE + 2.451, 0.245, 0.19, 0.186, 0.026)
    g.rod('class_rail', (0.0, -0.165, ZONE + 2.537), (0.0, -0.229, ZONE + 2.537), 0.136, 16)
    g.rod('class_dark', (0.0, -0.226, ZONE + 2.537), (0.0, -0.25, ZONE + 2.537), 0.093, 16)
    g.box('class_canvas', 0.0, -0.018, ZONE + 2.637, 0.052, 0.042, 0.659)
    g.box('class_rail', 1.283, -0.033, ZONE + 2.624, 0.107, 0.06, 0.416)
    g.box('class_canvas', 1.283, -0.416, ZONE + 2.898, 0.103, 0.821, 0.051)
    bevel(g, 'class_panel', 1.283, -0.726, ZONE + 2.675, 0.556, 0.378, 0.217, 0.051)
    g.rod('class_screen', (1.301, -0.56, ZONE + 2.76), (1.301, -0.516, ZONE + 2.76), 0.098, 16)
    for j in range(16):
        g.box('class_groove', 1.468 - 0.019 * j, -0.919, ZONE + 2.719, 0.009, 0.009, 0.081)
    # Equipment rack beside the projection surface.
    g.box('class_dark', 2.926, -0.214, ZONE + 0.103, 0.513, 0.428, 0.631)
    for h in (0.29, 0.42, 0.53):
        g.box('class_screen', 2.926, -0.441, ZONE + h, 0.439, 0.049, 0.086)
        g.box('class_green', 3.094, -0.474, ZONE + h + 0.033, 0.033, 0.018, 0.017)
    g.box('class_rail', 2.926, -0.268, ZONE + 0.734, 0.619, 0.541, 0.044)
    g.box('class_steel', 2.926, -0.04, ZONE + 1.451, 0.179, 0.091, 0.087)
    g.box('class_steel', 2.926, -0.162, ZONE + 1.467, 0.047, 0.246, 0.044)
    g.box('class_black', 2.926, -0.288, ZONE + 1.307, 0.456, 0.043, 0.287)
    g.box('class_screen', 2.926, -0.316, ZONE + 1.328, 0.426, 0.024, 0.251)
    g.box('class_panel', 2.926, -0.028, ZONE + 0.793, 0.052, 0.05, 0.612)
    # Four-castor mobile teaching desk. Small rounded edges remain visible.
    f = g.turn(-1.133, -1.268)
    f.rod('class_panel', (0.0, 0.0, ZONE + 0.138), (0.0, 0.0, ZONE + 1.04), 0.115, 12)
    bevel(f, 'class_rail', 0.0, 0.0, ZONE + 1.019, 0.804, 0.503, 0.031, 0.045)
    bevel(f, 'class_panel', 0.0, 0.0, ZONE + 1.05, 0.804, 0.503, 0.017, 0.045)
    for sign in (-1, 1):
        f.box('class_panel', 0.0, sign * 0.169, ZONE + 0.091, 0.659, 0.087, 0.065)
        f.box('class_panel', 0.0, 0.0, ZONE + 0.082, 0.129, 0.339, 0.085)
        for p in (-1, 1):
            f.rod(
                'class_dark',
                (p * 0.29, sign * 0.169 - 0.028, ZONE + 0.061),
                (p * 0.29, sign * 0.169 + 0.028, ZONE + 0.061),
                0.107,
                12,
            )
    f.box('class_green', -0.11, 0.017, ZONE + 1.067, 0.246, 0.231, 0.012)
    f.box('class_canvas', -0.11, 0.017, ZONE + 1.079, 0.239, 0.217, 0.017)
    f.box('class_steel', 0.097, 0.061, ZONE + 1.068, 0.017, 0.139, 0.012)
    f.rod('class_steel', (0.248, 0.129, ZONE + 1.067), (0.248, 0.129, ZONE + 1.297), 0.069, 12)


def curtain(g, x, width, seed):
    # One folded, solid drape with a shallow inward curl at the hem.
    n = round(width / 0.063) * 3
    rings = []
    for k, z in enumerate((0.64, 0.703, 1.09, 1.72, 2.31, 3.04, 3.11)):
        ring = []
        for j in range(n + 1):
            a = j / n
            u = x + (a - 0.5) * width * (1 - 0.028 * k) + 0.019 * sin(3 * a + k * 0.63 + seed)
            v = 29.409 + (0.045 + 0.001 * k) * cos(a * n * 0.972 + seed * 0.69) + 0.01 * sin(4 * a + k)
            h = ZONE + z + (0.021 * sin(7 * a + seed) if k == 0 else 0.0)
            ring.append((u, v, h))
        ring.extend((u, v + 0.017, h) for u, v, h in reversed(ring[:]))
        rings.append(ring)
    m = len(rings[0])
    vertices = [pt for ring in rings for pt in ring]
    faces = []
    for j in range(n):
        end = (len(rings) - 1) * m
        faces.append((j, m - 1 - j, m - 2 - j, j + 1))
        faces.append((end + j, end + j + 1, end + m - 2 - j, end + m - 1 - j))
    for k in range(len(rings) - 1):
        for j in range(m):
            a = k * m + j
            b = k * m + (j + 1) % m
            faces.append((a, b, b + m, a + m))
    g.add('class_linen', vertices, faces)


def equipment(g):
    # Curtains visible from the court and from the reverse classroom view.
    g.box('class_rail', 0.0, 29.437, ZONE + 3.101, 15.19, 0.081, 0.082)
    g.box('class_panel', 0.0, 29.318, ZONE + 3.049, 15.30, 0.175, 0.213)
    for i, (x, w) in enumerate(
        ((-7.07, 0.93), (-4.14, 1.01), (-0.20, 1.421), (4.07, 0.978), (6.78, 1.287))
    ):
        curtain(g, x, w, i)
    # The rear writing surface and camera are a teaching type, not a room ID.
    g.box('class_rail', BACK - 0.027, AISLE, ZONE + 0.821, 0.079, 5.405, 1.493)
    g.box('class_blackboard', BACK - 0.081, AISLE, ZONE + 0.864, 0.034, 5.319, 1.42)
    g.box('class_steel', BACK - 0.111, AISLE, ZONE + 0.812, 0.141, 5.411, 0.047)
    g.box('class_panel', BACK - 0.072, AISLE, ZONE + 2.706, 0.157, 0.239, 0.488)
    g.rod(
        'class_dark',
        (BACK - 0.051, AISLE, ZONE + 2.788),
        (BACK - 0.215, AISLE, ZONE + 2.788),
        0.131,
        12,
    )
    # Two shaded ceiling grilles with central return.
    for cx in (-3.42, 2.28):
        x = cx + 0.42
        y = 25.53
        g.box('class_rail', x, y, ZONE + 3.219, 0.726, 0.754, 0.044)
        g.box('class_panel', x, y, ZONE + 3.195, 0.581, 0.618, 0.036)
        for j in range(11):
            g.box('class_felt', x + 0.05 * (j - 5), y, ZONE + 3.188, 0.012, 0.55, 0.011)


def door(g, x, direction):
    # Leaf held inward against the side jamb. Clear width about 1.36 m.
    f = g.turn(x, SILL)
    for sign in (-1, 1):
        f.box('class_birch', sign * 0.731, 0.0, ZONE, 0.062, 0.274, 2.349)
    f.box('class_birch', 0.0, 0.0, ZONE + 2.349, 1.523, 0.274, 0.076)
    f.box('class_cashmere', 0.0, 0.0, ZONE + 2.425, 1.526, 0.173, 1.175)
    u = 0.659 * direction
    f.box('class_veneer', u, 0.734, ZONE + 0.021, 0.064, 1.388, 0.986)
    f.box('class_veneer', u, 0.734, ZONE + 2.11, 0.064, 1.388, 0.231)
    for s in (-1, 1):
        f.box('class_veneer', u, 0.734 + s * 0.612, ZONE + 1.007, 0.064, 0.164, 1.103)
    f.box('glass_silver', u, 0.734, ZONE + 1.011, 0.017, 1.069, 1.082)
    f.rod('steel', (u - 0.078, 1.279, ZONE + 0.956), (u + 0.081, 1.279, ZONE + 0.956), 0.025, 8)
    for sign in (-1, 1):
        f.rod(
            'steel',
            (u + 0.081 * sign, 1.279, ZONE + 0.956),
            (u + 0.081 * sign, 1.147, ZONE + 0.956),
            0.021,
            7,
        )


def suspended(g, x0, y0, x1, y1, z):
    w, d = x1 - x0, y1 - y0
    x, y = (x1 + x0) / 2, (y0 + y1) / 2
    g.box('class_panel', x, y, z, w, d, 0.086)
    for n in range(1, round(w / 0.6)):
        g.box('class_slip', x0 + 0.6 * n, y, z - 0.002, 0.012, d, 0.003)
    for n in range(1, round(d / 0.6)):
        g.box('class_slip', x, y0 + 0.6 * n, z - 0.003, w, 0.012, 0.003)
    for n in range(1, int(w / 2.2) + 1):
        for m in range(1, int(d / 1.95) + 1):
            u = x0 + w * (n - 0.5) / int(w / 2.2)
            v = y0 + d * (m - 0.5) / int(d / 1.95)
            g.box('class_rail', u, v, z - 0.068, 1.262, 0.18, 0.056)
            g.box('lamp_course', u, v, z - 0.083, 1.193, 0.171, 0.018)


def seminar(g):
    g.box('class_tile', (FRONT + BACK) / 2, (REAR + SILL) / 2, ZONE, BACK - FRONT, REAR - SILL, 0.014)
    screen(g.turn(FRONT, AISLE, pi / 2))
    for j in range(7):
        for k, y in enumerate((22.84, 24.16, 26.68, 28.0)):
            seed = 1 if (j, k) == (4, 2) else 2 if (j, k) == (2, 0) else 0
            f = g.turn(-3.348 + 1.038 * j, y, pi / 2)
            f.repeat(
                'teach_twin_' + str(seed), lambda target: twin(target, seed), 0.0, 0.0, ZONE + 0.014
            )
    door(g, -3.94, -1)
    door(g, DOOR, 1)
    for left, right in ((FRONT, -4.703), (-3.177, DOOR - 0.763), (DOOR + 0.763, BACK)):
        g.box('class_cashmere', (left + right) / 2, SILL, ZONE, right - left, 0.173, HEIGHT)
        g.box('class_rail', (left + right) / 2, SILL, ZONE + 0.013, right - left, 0.198, 0.091)
    g.box('class_cashmere', BACK + 0.079, AISLE, ZONE, 0.158, 8.44, HEIGHT)
    equipment(g)
    suspended(g, FRONT, SILL + 0.087, BACK, REAR, ZONE + 3.27)
