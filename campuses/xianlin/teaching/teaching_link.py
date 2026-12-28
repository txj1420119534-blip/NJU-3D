"""Link hall and low courtyard rooms. Frame follows the first classroom court."""

from math import pi
from kit import distance, edges, rings
from facade import glazing, rail
from teaching_windows import lower
from teaching_stairs import rise
from teaching_terrace import terrace


def court_rooms(g, row):
    if row['id'] == 'w1518270556':
        terrace(g)
    g.slab('basalt', row, -2.02, 0.0)
    g.slab('deck', row, 3.36, 3.60)
    for a, b in edges(next(rings(row))):
        f = g.side(a, b)
        w = distance(a, b)
        n = max(1, round(w / 1.82))
        for j in range(n):
            seed = (j + 1) % 4
            f.repeat(
                'teach_l_0_' + str(seed),
                lambda target: lower(target, seed, 0),
                (j + 0.5) * w / n,
                0.0,
                0.0,
                w / (n * 1.8),
            )
        f.box('course_warm', w / 2, 0.113, 3.6, w, 0.227, 0.374)
        f.box('course_return', w / 2, 0.126, 3.974, w, 0.281, 0.046)


def ribbon(f, width, z, h):
    n = max(1, round(width / 1.80))
    span = width / n
    for i in range(n):
        x = (i + 0.5) * span
        for side in (-1, 1):
            f.box('course_alabaster', x + side * 0.389 * span, 0.141, z, 0.222 * span, 0.282, h)
        glazing(f, x, 0.19, z + 0.42, 0.556 * span, h - 0.664, 'glass_silver', 1)
        f.box('course_warm', x, 0.129, z, 0.556 * span, 0.258, 0.42)
        f.box('course_warm', x, 0.129, z + h - 0.244, 0.556 * span, 0.258, 0.244)
        f.box('course_stone', x, 0.067, z + 0.386, 0.567 * span, 0.352, 0.043)
    f.box('darkroom', width / 2, 1.936, z, width, 0.127, h)


# Plan of the lantern. North edge fixed by w189263726. The tower
# continues 10 m behind the re-entrant corner; see the two aerial ties.
TOWER = 19.76
PAD = 1.70


def lantern(g, *, signs=True):
    # Open the undercroft at y=73.2 and leave the first flight at y=82
    # outside the side access. Two window walls meet in a steel post.
    for x0, x1 in ((25.10, 28.51), (28.51, 38.22)):
        if x0 < 28.0:
            g.box('course_warm', (x0 + x1) / 2, 81.034, PAD, x1 - x0, 0.371, TOWER - PAD)
        else:
            g.box('course_warm', (x0 + x1) / 2, 81.034, 5.925, x1 - x0, 0.371, 0.258)
            g.box('course_warm', (x0 + x1) / 2, 81.034, 15.98, x1 - x0, 0.371, TOWER - 15.98)
    g.box('course_warm', 38.04, 64.903, 8.396, 0.36, 9.806, TOWER - 8.396)
    g.box('course_warm', 38.04, 75.517, 15.98, 0.36, 11.398, TOWER - 15.98)
    g.box('course_warm', 25.24, 77.993, 1.7, 0.281, 6.449, TOWER - 1.7)
    g.box('course_warm', 25.24, 65.13, 8.396, 0.281, 10.261, TOWER - 8.396)
    g.box('course_warm', 25.24, 72.552, 6.114, 0.281, 4.582, TOWER - 6.114)
    # Two side gallery windows modelled with genuine reveals.
    for x0, x1 in ((25.1, 26.47), (29.75, 38.22)):
        g.box('course_warm', (x0 + x1) / 2, 60.154, 8.396, x1 - x0, 0.308, TOWER - 8.396)
    g.box('course_alabaster', 28.11, 60.154, 12.89, 3.28, 0.308, TOWER - 12.89)
    glazing(g, 28.11, 60.167, 8.419, 3.28, 4.44, 'glass_shop', 3)
    for z in (6.034, 10.96, 15.847):
        g.box('course_alabaster', 33.774, 76.11, z, 10.524, 11.91, 0.179)
        g.box('course_alabaster', 26.812, 75.43, z, 3.396, 10.55, 0.179)
        if z > 7.0:
            g.box('paver', 31.66, 65.075, z, 13.12, 10.15, 0.179)
    g.box('deck', 31.66, 70.61, 18.827, 13.12, 21.216, 0.273)
    g.box('pewter', 31.653, 81.102, TOWER, 13.239, 0.324, 0.109)
    g.box('pewter', 38.112, 70.60, TOWER, 0.331, 21.28, 0.109)
    g.box('pewter', 25.224, 70.60, TOWER, 0.304, 21.28, 0.109)
    g.box('pewter', 31.653, 60.109, TOWER, 13.239, 0.324, 0.109)
    for x, y, width, ang in ((39.12, 82.12, 10.61, pi), (39.12, 70.09, 12.03, pi / 2)):
        face = g.turn(x, y, ang)
        glazing(face, width / 2, 0.04, 6.18, width, 9.80, 'glass_shop', round(width / 1.34), False)
        for z in (6.23, 7.5, 9.925, 10.96, 13.256, 14.71, 15.864):
            face.box('darkmetal', width / 2, -0.057, z, width, 0.177, 0.081)
        for j in range(round(width / 1.34) + 1):
            face.box('darkmetal', j * width / round(width / 1.34), -0.115, 6.177, 0.081, 0.123, 9.772)
        for z in (6.012, 15.973):
            face.box('course_charcoal', width / 2, -0.011, z, width + 0.21, 0.43, 0.176)
        for z in (10.844, 15.667):
            for j in range(5):
                face.box('lamp_white', (j + 0.5) * width / 5, 0.582, z, 0.264, 0.477, 0.067)
    if signs:
        f = g.turn(26.44, 81.247, pi)
        for j, glyph in enumerate('思善堂'):
            f.letters(glyph, 0.0, 0.0, 18.317 - j * 1.366, 1.069, 'course_bronze')
    g.box('course_warm', 37.111, 78.932, PAD, 2.218, 4.575, 4.334)
    g.box('course_warm', 37.111, 78.932, -0.26, 2.217, 4.575, 1.96)
    g.box('course_warm', 29.31, 77.03, 1.70, 1.58, 0.712, 4.334)
    g.box('course_warm', 35.14, 77.03, 1.70, 1.733, 0.712, 4.334)
    for x in (31.16, 33.24):
        glazing(g.turn(x, 77.378, pi), 0.0, 0.0, PAD + 0.016, 2.08, 4.224, 'glass_shop', 2)
    # Raised section confined to the entry, north of the covered path.
    g.box('ashlar', 31.66, 79.657, -0.39, 13.12, 6.206, PAD + 0.39)
    for x in (30.3, 34.3):
        g.box('lamp_course', x, 79.235, 5.991, 0.144, 3.146, 0.044)


def link(g, row):
    front = g.kit.data['buildings']['r2531860']
    f = g.turn(*front['anchor'], front['yaw'])
    g.slab('basalt', row, -2.06, 0.0)
    for z in (3.8, 7.60):
        f.box('paver', 12.49, 63.44, z - 0.223, 25.18, 13.10, 0.223)
        f.box('paver', 27.49, 43.55, z - 0.223, 22.64, 26.68, 0.223)
        f.box('paver', 31.74, 63.44, z - 0.223, 13.31, 13.10, 0.223)
    f.box('deck', 12.49, 63.44, 8.121, 25.18, 13.10, 0.247)
    f.box('deck', 27.405, 43.55, 8.121, 22.555, 26.68, 0.247)
    f.box('deck', 31.74, 63.44, 8.121, 13.31, 13.10, 0.247)
    for x, y, width, ang in (
        (-0.24, 56.96, 16.37, 0.0),
        (16.13, 56.96, 26.83, -pi / 2),
        (38.22, 30.12, 39.88, pi / 2),
        (25.10, 70.08, 25.38, pi),
        (-0.28, 70.08, 13.12, -pi / 2),
    ):
        face = f.turn(x, y, ang)
        for z in (0.0, 3.8):
            if x == 25.10 and z:
                ribbon(face, 3.07, z, 3.8)
                ribbon(face.turn(10.3, 0.0), width - 10.3, z, 3.8)
                glazing(face, 6.685, 0.131, z + 0.03, 7.22, 3.67, 'glass_shop', 6)
            else:
                ribbon(face, width, z, 3.8)
        face.box('course_warm', width / 2, 0.041, 7.6, width, 0.291, 0.83)
        face.box('course_return', width / 2, 0.062, 8.43, width, 0.339, 0.068)
    lantern(f)
    apron(f)


def apron(f):
    # Raised common w1518303613, with exposed north and east granite return.
    # The OSM polygon includes the paving at the foot of the stairs.
    for j in range(10):
        reach = 108.87 - 0.302 * j
        right = 42.79 - 0.302 * j
        f.box(
            'ashlar',
            (11.28 + right) / 2,
            (82.76 + reach) / 2,
            j * PAD / 10,
            right - 11.28,
            reach - 82.76,
            PAD / 10,
        )
    connections(f, PAD)


def connections(f, pad, *, guards=((84.75, 3.98), (99.35, 12.14))):
    for sign in (-1, 1):
        x = 18.37 + sign * 1.646
        base = f.turn(x, 82.76, pi)
        rise(base, 0.0, pad, 2.78, 6.61, 3.80 - pad, 14)
        base.box('course_stone', 0.0, 9.624, 3.411, 3.301, 6.028, 0.389)
        base.box('course_warm', sign * 1.148, 7.148, -0.317, 0.541, 0.539, 3.733)
    for y, w in guards:
        rail(f.turn(11.276, y, pi / 2), w / 2, 0.0, pad, w, 'steel', 1.01, 5)
    # Eastern approach w1518303612; deck bridges the north/south footway.
    from teaching_stairs import slope

    g = f.turn(11.29, 90.446, pi / 2 - 0.0171)
    slope(g, 'ashlar', 0.0, 0.0, 6.267, 11.78, pad, 3.80 - pad, 0.292)
    for s in (-1, 1):
        x = s * 3.111
        slope(g, 'course_warm', x, 0.0, 0.211, 11.78, pad + 0.60, 3.80 - pad, 0.911)
        g.rod('steel', (x, 0.0, pad + 0.88), (x, 11.78, 4.68), 0.054, 8)
        for k in range(12):
            g.box(
                'steel',
                x,
                0.981 * (k + 0.5),
                pad + 0.60 + (3.8 - pad) * (k + 0.5) / 12,
                0.041,
                0.041,
                0.279,
            )
