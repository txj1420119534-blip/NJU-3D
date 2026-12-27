"""A quiet courtyard study deck derived from the published common-space photos."""

from math import cos, sin, pi
from kit import SWATCHES
from teaching_room import bevel

SWATCHES.update(
    {
        'terrace_shadow': '383536',
        'terrace_cloth': '832840',
        'terrace_ground': '648561',
        'terrace_green': '577f4e',
        'terrace_leaf': '65864d',
        'terrace_twig': '685638',
        'terrace_slat': '956a53',
        'terrace_reed': 'a6775b',
        'terrace_leg': '434343',
    }
)


def canopy(f):
    # Stretched canopy between two capped rings. Do not leave the hem open.
    pts = []
    faces = []
    rings = ((0.03, 2.65), (1.16, 2.438), (1.64, 2.21), (1.64, 2.18), (1.16, 2.402), (0.03, 2.615))
    for k, (r, z) in enumerate(rings):
        for i in range(12):
            a = pi * i / 6.0
            pts.append((r * cos(a), r * sin(a), z))
            if k:
                u = (k - 1) * 12 + i
                v = (k - 1) * 12 + (i + 1) % 12
                faces.append((u, u + 12, v + 12, v))
    faces.append(tuple(range(12)))
    faces.append(tuple(reversed(range(60, 72))))
    f.add('terrace_cloth', pts, faces)
    f.rod('terrace_leg', (0.0, 0.0, 0.0), (0.0, 0.0, 2.735), 0.071, 10)
    for j in range(6):
        u, v = cos(j * pi / 3), sin(j * pi / 3)
        f.rod('terrace_leg', (0.0, 0.0, 1.61), (u, v, 2.36), 0.023, 6)
        f.rod('terrace_leg', (u, v, 2.36), (1.62 * u, 1.62 * v, 2.19), 0.022, 6)


def study(f):
    f.rod('terrace_leg', (0.0, 0.0, 0.0), (0.0, 0.0, 0.04), 0.61, 18)
    f.rod('terrace_leg', (0.0, 0.0, 0.04), (0.0, 0.0, 0.731), 0.116, 8)
    bevel(f, 'terrace_shadow', 0.0, 0.0, 0.731, 1.108, 0.794, 0.044, 0.046)
    for j in range(4):
        a = j * pi / 2.0
        s = f.turn(0.821 * sin(a), -0.821 * cos(a), a)
        s.box('terrace_leg', 0.0, 0.0, 0.06, 0.583, 0.568, 0.327)
        s.box('terrace_shadow', 0.0, -0.23, 0.35, 0.625, 0.109, 0.437)
        s.box('foyer_jute', 0.0, 0.029, 0.382, 0.539, 0.437, 0.083)
        for sx in (-1, 1):
            s.box('terrace_shadow', sx * 0.291, 0.0, 0.357, 0.057, 0.602, 0.259)
            for sy in (-1, 1):
                s.box('terrace_leg', sx * 0.207, sy * 0.206, 0.0, 0.062, 0.062, 0.073)


def shrub(f):
    # Short, irregular clusters only. Main campus trees are placed by the assembler.
    for i in range(13):
        a = i * 2.39996
        x = 0.223 * cos(a)
        y = 0.223 * sin(a)
        z = 0.275 + 0.26 * sin(i * 0.81)
        f.rod('terrace_twig', (0.0, 0.0, 0.0), (x, y, z + 0.127), 0.013, 5)
        for j in range(4):
            b = 1.71 * j + a
            u, v = 0.158 * cos(b), 0.158 * sin(b)
            p, q = -0.07 * sin(b), 0.07 * cos(b)
            h = z + j * 0.046
            pts = (
                (x, y, h),
                (x + u * 0.5 + p, y + v * 0.5 + q, h + 0.049),
                (x + u, y + v, h + 0.096),
                (x + u * 0.5 - p, y + v * 0.5 - q, h + 0.049),
                (x + u * 0.54, y + v * 0.54, h + 0.083),
                (x + u * 0.54, y + v * 0.54, h + 0.022),
            )
            f.add(
                'terrace_green' if (i + j) % 3 else 'terrace_leaf',
                pts,
                [(k, (k + 3) % 4, 4) for k in range(4)] + [(k, (k + 1) % 4, 5) for k in range(4)],
            )


SWATCHES['foyer_jute'] = 'b69a86'


def terrace(g):
    source = g.kit.data['buildings']['r2531861']
    f = g.turn(*source['anchor'], source['yaw'])
    # Most of the courtyard is a paved circulation zone. All the study furniture
    # sits on the western rectangle of w1518270556, clear of its re-entrant edge.
    z = 3.60
    f.box('foyer_cement', -9.35, -7.118, z, 28.387, 13.037, 0.021)
    for j in range(35):
        f.box('foyer_joint', -22.944 + 0.793 * j, -7.118, z + 0.02, 0.014, 13.03, 0.005)
    for j in range(16):
        f.box('foyer_joint', -9.35, -13.006 + j * 0.792, z + 0.019, 28.369, 0.013, 0.005)
    f.box('terrace_ground', -8.86, -7.12, z + 0.023, 23.38, 7.931, 0.063)
    for i, x in enumerate((-17.19, -11.47, -5.75, -0.03)):
        f.box('terrace_slat', x, -7.18, z + 0.085, 5.63, 5.076, 0.127)
        for j in range(24):
            f.box('terrace_reed', x, -9.606 + 0.211 * j, z + 0.212, 5.627, 0.201, 0.021)
        f.repeat('teach_social', study, x, -7.18, z + 0.233)
        if i in (0, 3):
            f.repeat('teach_parasol', canopy, x, -7.18, z + 0.233)
        f.box('terrace_slat', x, -10.61, z + 0.084, 5.66, 0.621, 0.548)
        f.box('soil', x, -10.61, z + 0.604, 5.531, 0.548, 0.071)
        for n in range(8):
            plant = f.repeat('teach_shrub', shrub, x + 0.695 * (n - 3.5), -10.606, z + 0.675)
            plant.rotation_euler.z += 0.931 * n
            plant.scale.z = 0.811 + 0.192 * (n % 3)
