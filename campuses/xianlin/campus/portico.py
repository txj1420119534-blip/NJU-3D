"""The two faces of Xianlin's western gateway. See registration/west.py.

Apply the precinct scale once, before world translation. The local
ratios still use a span of 16.75 units to preserve the two photographs. The two shanks per plinth are visible from opposite sides of the gate.
The first row is the outward view, the second reads from the right in situ.
"""

from math import cos, pi, radians, sin

import numpy as np

# registration/precinct.py, fitted to two further public panoramas.
# Site is the centre of the arch. Scale and floor level are provisional.
SITE = (-819.439, 385.803, -71.652)
SCALE = 0.756606
SOURCE = 'xl-5-14 + xl-5-07'
# A short part of each return is embedded in the lintel. The exposed
# 40 / 63 local millimetres become about 30 / 48 mm on site.
FRONT_2013, DEPTH = -1.328, 0.052
REVERSE, RETURN = -1.351, 0.074
OUTER_2013 = ((-2.963, 9.534), (-1.136, 9.536), (0.765, 9.534), (2.720, 9.527))
# registration/relief.py uses the same rigid motion for all four letters.
# Move the granite panel with the raised type so the returns remain seated.
# The front and reverse faces have separate evidence, keep the reverse fixed.
REGISTRATION = 'West relief / 2013 + xl-5-14'
MOVEMENT = (0.12225, 0.05281, 0.02441)
FRONT = FRONT_2013 + MOVEMENT[1]
OUTER = tuple((x + MOVEMENT[0], z + MOVEMENT[2]) for x, z in OUTER_2013)
INNER = (
    (-3.27427, 9.57720),
    (-2.01651, 9.57272),
    (-0.68498, 9.61047),
    (0.67816, 9.57352),
    (1.94782, 9.61939),
    (3.12029, 9.60080),
)
SIZE = 1.325
REVERSE_SIZE = 0.869568
PLINTHS = (-7.373, -3.200, 3.200, 7.373)
SKIRT = 2.262
SHOULDER = 8.386
SPRING = 8.583
BEAM = 15.941, 2.576
TOP = 11.221


def fluted(stem, x, y):
    """Five recessed channels on *each* face, returning into the solid neck.

    A single closed cross-section runs through the transition and shaft.
    The reference does not resolve the groove profile or cut depth.
    """
    sample, sink = [], []
    for j in range(4):
        radius, length = (0.479, 0.50) if j % 2 == 0 else (0.50, 0.479)
        a = radians(90 * j)
        along = np.array((cos(a), sin(a)))
        normal = np.array((sin(a), -cos(a)))
        for u, depth in (
            [(-length + 0.014, 0.0)]
            + [
                (k * 0.144 + 0.052 * cos(t), 0.032 * sin(t))
                for k in range(-2, 3)
                for t in np.linspace(pi, 0.0, 9)
            ]
            + [(length - 0.014, 0.0)]
        ):
            sample.append([x, y] + u * along + radius * normal)
            sink.append(-normal * depth)
    n = len(sample)
    ring = np.asarray(sample)
    cut = np.asarray(sink)
    levels = (
        (SKIRT - 0.013, 1.0),
        (7.994, 1.0),
        (8.006, 0.86),
        (8.017, 0.5),
        (8.025, 0.0),
        (SHOULDER, 0.0),
    )
    rows = [np.column_stack((ring + s * cut, np.full(n, z))) for z, s in levels]
    idx = np.arange(n)
    pairs = np.column_stack((idx, (idx + 1) % n))
    faces = []
    for j in range(len(levels) - 1):
        lo = pairs + j * n
        hi = lo + n
        faces += [np.column_stack((lo, hi[:, 1])), np.column_stack((lo[:, 0], hi[:, ::-1]))]
    c = n * len(levels)
    faces += [
        np.column_stack((pairs[:, ::-1], np.full(n, c))),
        np.column_stack((pairs + c - n, np.full(n, c + 1))),
    ]
    stem.batch('granite', np.vstack([*rows, [x, y, levels[0][0]], [x, y, SHOULDER]]), np.vstack(faces))


def beam(m):
    width, depth = BEAM
    inset = MOVEMENT[1]
    # Inset 4 mm joints, also visible on the returns. Leave the underside solid.
    m.box('reveal', 0, inset / 2, SPRING + 0.003, width - 0.026, depth - inset - 0.026, 1.992)
    m.box('stone', 0, 0, SPRING - 0.003, width - 0.022, depth - 0.022, 0.029)
    for sign in (-1, 1):
        for j in range(10):
            for row in range(2):
                m.box(
                    'granite',
                    (j - 4.5) * width / 10,
                    sign * (depth / 2 - 0.016) + (inset if sign < 0 else 0),
                    SPRING + 0.998 * row,
                    width / 10 - 0.004,
                    0.032,
                    0.994,
                )
        for row in range(2):
            m.box(
                'granite', sign * (width / 2 - 0.016), inset / 2, SPRING + 0.998 * row,
                0.032, depth - inset - 0.07, 0.994
            )
    for x in PLINTHS:
        # A very shallow fascia break at each pier line.
        m.box('stone', x, 0, SPRING - 0.019, 1.107, depth - 0.192, 0.02)
    # Convex lower moulding, recessed intermediate step and swept cornice.
    m.box('reveal', 0, 0, 10.574, 16.31, 2.896, 0.037)
    m.box('granite', 0, 0, 10.61, 16.31, 2.896, 0.178)
    m.box('stone', 0, 0, 10.787, 16.39, 2.95, 0.047)
    m.box('granite', 0, 0, 10.83, 16.49, 3.106, 0.067)
    shape = np.linspace(0.0, pi / 2.0, 10)
    for a, b in zip(shape, shape[1:]):

        def outline(t):
            return 16.51 + 0.228 * (1.0 - cos(t)), 3.12 + 0.256 * (1.0 - cos(t)), 10.895 + 0.185 * sin(t)

        w, d, z = outline(a)
        w1, d1, z1 = outline(b)
        m.box('granite', 0, 0, z, w, d, z1 - z, taper=(w1 / w, d1 / d))
    # Inner slot and narrow curb visible from xl-5-07.
    m.box('reveal', 0, 0, 11.078, 16.75, 3.382, 0.002)
    for sign in (-1, 1):
        m.box('granite', 0, sign * 1.35, 11.078, 16.75, 0.682, TOP - 11.078)
        m.box('granite', sign * 7.85, 0, 11.078, 1.05, 2.018, TOP - 11.078)
        for x in np.linspace(-6.8, 6.8, 14):
            m.box('steel', x, sign * 0.982, 11.08, 0.089, 0.051, 0.086)


def build(arch, z, marks, dst):
    # Keep this module importable by Blender for independent geometry checks.
    from mesh import Mesh, pose, script

    m = Mesh(arch, z)
    stems = Mesh(arch, z)
    for x in PLINTHS:
        m.box('stone_706d66', x, 0, -0.40, 1.166, 2.582, 0.482)
        m.box('stone_78746e', x, 0, 0.081, 1.166, 2.582, SKIRT - 0.265)
        m.box('reveal', x, 0, SKIRT - 0.185, 1.162, 2.578, 0.01)
        m.box('stone_78746e', x, 0, SKIRT - 0.176, 1.161, 2.577, 0.176)
        for y in (-0.725, 0.725):
            fluted(stems, x, y)
            m.box('reveal', x, y, SHOULDER - 0.003, 1.011, 0.969, 0.024)
            m.box('granite', x, y, SHOULDER + 0.02, 1.011, 0.969, 0.088, taper=(1.123, 1.141))
            m.box('granite', x, y, SHOULDER + 0.107, 1.205, 1.186, 0.098)
    beam(m)
    m.save(
        dst,
        'WestLintel',
        'West',
        0.005,
        unit=SCALE,
        note=f'{SOURCE} · scale from two laboratory fronts, not a survey',
    )
    stems.save(
        dst,
        'WestFlutes',
        'West',
        0.0015,
        unit=SCALE,
        note='Eight shafts. Flute profile and depth estimated',
    )
    for name, key, anchors, size, az in [
        ('WestNJU', 'nju', OUTER, SIZE, 0),
        ('CentralUniversity', 'west', INNER, REVERSE_SIZE, 180),
    ]:
        title = Mesh(pose(arch, angle=az), z)
        face, thickness = (REVERSE, RETURN) if az else (FRONT, DEPTH)
        for i, (x, h) in enumerate(anchors):
            script(title, marks, key, i, (x, face, h), size, thickness)
        title.save(dst, name, 'West', 0.0019, unit=SCALE, note='' if az else REGISTRATION)
