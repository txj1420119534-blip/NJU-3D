"""An independent early shoreline and lantern prototype in Du Xia architectural metres."""

import math
import random

import bpy
from mathutils import Vector

from model import Batch, collection, place
from plan import xyz
from surface import finish


def palette():
    for key, colour, rough, metal, variation in (
        ('belt', '6f6d6b', 0.71, 0, 0.26),
        ('wall', '978f8d', 0.64, 0.04, 0.239),
        ('return', '756e73', 0.521, 0.021, 0.313),
        ('arc', '857d76', 0.62, 0.03, 0.23),
        ('cap', 'bbb5aa', 0.59, 0.09, 0.20),
        ('stripe', '302c28', 0.57, 0, 0.14),
        ('guard', '353133', 0.39, 0.48, 0.09),
        ('wire', '534a43', 0.48, 0.71, 0.1),
        ('flange', 'b4a892', 0.27, 0.8, 0),
        ('toe', '615a54', 0.712, 0.12, 0.27),
        ('slab', 'a2988d', 0.65, 0, 0.13),
        ('bark', '493933', 0.85, 0.01, 0.26),
        ('skin', '5c483b', 0.80, 0, 0.31),
        ('reed', '957753', 0.64, 0, 0.15),
        ('blade', '585039', 0.6, 0.03, 0.19),
        ('twig', '454530', 0.78, 0.02, 0.22),
        ('shrub', '404629', 0.67, 0, 0.28),
        ('bronze', '534a39', 0.403, 0.4, 0.23),
        ('grey', '6d6b70', 0.54, 0.07, 0.22),
        ('fade', '878b8c', 0.624, 0.04, 0.21),
        ('clear', '374152', 0.2, 0.55, 0.03),
    ):
        finish('era_' + key, colour, rough, metal, variation)
    finish('era_spark', 'ffe7b9', 0.3, 0.01, lamp=22.2)
    finish('era_lens', 'dcd4b5', 0.457, 0.07, 0.18, 4.6, lamp=0.31)
    finish('era_faint', 'ffde96', 0.44, 0.07, lamp=1.65)


def stick(g, mat, a, b, r0, r1=None, n=6):
    a, b = Vector(a), Vector(b)
    if (b - a).length < 0.0001:
        raise ValueError('Zero length strut')
    axis = (b - a).normalized()
    right = axis.orthogonal().normalized()
    top = axis.cross(right)
    disc = [right * math.cos(j * math.tau / n) + top * math.sin(j * math.tau / n) for j in range(n)]
    g.solid('era_' + mat, [tuple(a + r0 * d) for d in disc], [tuple(b + (r1 or r0) * d) for d in disc])


def lanterns(spec):
    h = spec['parameters'][13]
    cap = spec['parameters'][12]
    g = Batch()
    g.post('era_guard', 0, 0, 0, 0.233, 0.228, 24, 0.198)
    g.post('era_flange', 0, 0, 0.222, 0.203, 0.027, 24)
    g.post('era_lens', 0, 0, 0.241, 0.188, h - 0.704, 24, 0.164)
    for i in range(27):
        z = 0.258 + i * (h - 0.747) / 26
        g.post('era_wire', 0, 0, z, 0.198 - 0.024 * i / 26, 0.022, 24)
    g.post('era_guard', 0, 0, h - 0.47, 0.195, 0.217, 24, 0.181)
    g.post('era_flange', 0, 0, h - 0.26, 0.185, 0.114, 24, 0.285)
    g.post('era_spark', 0, 0, h - 0.163, 0.268, 0.107, 32, 0.431)
    g.post('era_spark', 0, 0, h - 0.065, 0.436, 0.057, 32, 0.482)
    g.post('era_flange', 0, 0, h - 0.011, 0.49, 0.023, 32, 0.349)
    g.post('era_spark', 0, 0, h + 0.011, 0.352, 0.033, 32, 0.164)
    for i in range(6):
        a = math.tau * i / 6

        def at(r, z):
            return r * math.cos(a), r * math.sin(a), z

        stick(g, 'guard', at(0.202, 0.201), at(0.172, h - 0.373), 0.013)
        stick(g, 'wire', at(0.126, h - 0.305), at(0.476, h - 0.021), 0.017, 0.011)
    g.finish('old_light')
    for idx, (x, y) in enumerate(spec['lights']):
        place('XL_Dusk_Quay', 'old_light', x, y, cap)
        lamp = bpy.data.lights.new('Quay · ' + str(idx + 1), 'POINT')
        ob = bpy.data.objects.new(lamp.name, lamp)
        collection('XL_Dusk_Quay').objects.link(ob)
        lamp.shadow_soft_size = 0.363
        lamp.energy = 32.9
        lamp.color = (1.0, 0.602, 0.241)
        ob.location = xyz(x, y, cap + h - 0.17)


def stonework(spec):
    x, y, pool, cap, _, _, _, _, end = spec['parameters'][9:]
    front = -54.64
    g = Batch()

    # Stretchers in alternating rows with dark mortar and intermittent drainage holes.
    def course(a, b):
        A, B = Vector(a), Vector(b)
        axis = (B - A).normalized()
        wet = Vector((axis.y, -axis.x))
        length = (B - A).length

        def span(m, z0, z1, width, offset, s, e):
            p = A + s * axis + wet * offset
            q = A + e * axis + wet * offset
            z = 0.5 * (z0 + z1)
            g.line('era_' + m, (*p, z), (*q, z), width, z1 - z0)

        span('belt', pool - 0.35, cap, 0.4, -0.205, 0, length)
        span('toe', pool - 0.3, pool + 0.14, 0.196, -0.019, 0, length)
        row = (cap - 0.245 - pool - 0.061) / 4
        for j in range(4):
            for k in range(-1, math.ceil(length / 1.02)):
                left = (k + 0.5 * (j % 2)) * 1.02
                start, r = max(0, left), min(length, left + 1.02)
                if r - start < 0.04:
                    continue
                z = cap - 0.246 - j * row
                mat = 'arc' if (k * 7 - j) % 11 in (2, 7) else 'wall'
                # Shadowed, splash-darkened masonry along the return.
                # Match the local mean only. The type of stone is unknown.
                if wet.x > 0.9 and mat == 'wall':
                    mat = 'return'
                span(mat, z - row + 0.004, z, 0.088, 0.013, start + 0.005, r - 0.004)
        for i in range(math.ceil(length / 1.734)):
            start = i * 1.734
            if length - start < 0.05:
                continue
            span('cap', cap - 0.234, cap, 0.421, -0.088, start + 0.004, min(start + 1.726, length))
            p = A + (start + 0.417) * axis
            if start + 0.5 < length:
                z = cap - 0.417
                stick(g, 'stripe', (*(p + 0.036 * wet), z), (*(p + 0.083 * wet), z), 0.027, n=9)
                if i % 4 == 1:
                    stick(g, 'toe', (*(p + 0.049 * wet), z), (*(p + 0.207 * wet), z - 0.011), 0.046, n=10)

    course((end, y), (x, y))
    course((x, y), (x, 90.0))
    course((end, front), (end, y))
    course((28.7, front), (end, front))
    course((28.7, -65.0), (28.7, front))
    g.box(
        'era_slab', 0.5 * (x - 108.0), 0.5 * (y + 92.0), (cap - 2.31) * 0.5, x + 108.0, 92.0 - y, cap + 2.31
    )
    g.box(
        'era_slab',
        0.5 * (end - 104.0),
        0.5 * (front + y),
        (cap - 2.32) * 0.5,
        end + 104.0,
        y - front,
        cap + 2.32,
    )
    g.box('era_slab', -34.65, 0.5 * (front - 65.0), (cap - 2.3) * 0.5, 126.7, 65.0 + front, cap + 2.3)
    # A small inset stair ran into the water before the recent low boardwalk.
    for j in range(12):
        z = cap - (j + 1) * 0.155
        u = end + 0.203 + j * 0.408
        g.box('era_arc', u, y - 1.221, 0.5 * (pool - 0.53 + z), 0.412, 2.442, z - pool + 0.53)
        g.box('era_cap', u + 0.011, y - 1.223, z, 0.428, 2.44, 0.048)
    for j in range(6):
        span = (end - 28.7) / 6
        u = 28.7 + span * j
        for a in (0, 0.5):
            g.box('era_guard', u + a * span, front + 0.26, cap + 0.482, 0.081, 0.081, 0.969)
        for a in (0.17, 0.47, 0.74, 0.979):
            g.box('era_guard', u + span * 0.5, front + 0.26, cap + a, span, 0.076, 0.051)
        for a in (0, 1):
            g.box('era_cap', u + span * a, front + 0.26, cap + 0.481, 0.296, 0.313, 0.985)
            g.box('era_wall', u + span * a, front + 0.26, cap + 0.987, 0.371, 0.384, 0.044)
    for j in range(8):
        u = 28.7 - j * 3.24
        g.box('era_wall', u, front + 0.209, cap + 0.413, 0.207, 0.318, 0.808)
        g.box('era_cap', u - 1.615, front + 0.209, cap + 0.828, 3.24, 0.26, 0.11)
        for k in range(9):
            g.box('era_cap', u - 0.337 * (k + 1), front + 0.214, cap + 0.404, 0.053, 0.144, 0.839)
    # Distant background masses seen between the trees in the study.
    for i, (u, v, width, depth, h) in enumerate(
        [
            (-116, -35, 27, 61, 17),
            (-128, 16, 42, 58, 23),
            (22, 178, 66, 36, 21),
            (48, 193, 93, 22, 12),
            (119, 188, 60, 45, 16),
        ]
    ):
        g.box('era_fade' if i % 2 else 'era_grey', u, v, h / 2, width, depth, h)
        for floor in range(max(1, int(h / 4))):
            z = 2.8 + floor * 3.75
            for k in range(int(width / 3.8)):
                g.box('era_clear', u - width * 0.5 + 1.95 + k * 3.8, v - depth * 0.5, z, 2.54, 0.079, 1.983)
            g.box('era_clear', u + width * 0.5, v, z, 0.053, depth - 0.834, 1.826)
    g.finish('historic_bank', 'XL_Dusk_Quay')


def branches(g, rng, start, direction, length, r, order):
    v = Vector(direction).normalized()
    tip = Vector(start) + v * length
    bark = 'skin' if rng.random() < 0.35 else 'bark'
    stick(g, bark, start, tip, r, max(0.003, r * 0.56), 6 if order > 1 else 4)
    if order == 0:
        return
    count = rng.choice((2, 3, 3))
    first = rng.uniform(0, math.tau)
    for j in range(count):
        angle = first + math.tau * j / count + rng.uniform(-0.31, 0.31)
        nv = (
            v * rng.uniform(0.61, 1.34)
            + Vector((math.cos(angle) * 0.58, math.sin(angle) * 0.58, rng.uniform(0.1, 0.54)))
        ).normalized()
        base = tip - v * length * (0 if j == 0 else rng.uniform(0.064, 0.29))
        branches(
            g,
            rng,
            base,
            nv,
            length * rng.uniform(0.385, 0.697),
            max(0.003, r * rng.uniform(0.42, 0.62)),
            order - 1,
        )


def plant(spec):
    rng = random.Random(12891)
    for j in range(4):
        g = Batch()
        stick(g, 'bark', (0, 0, -0.101), (0.048, -0.024, 2.36), 0.089, 0.072, 9)
        for i in range(5):
            a = i * math.tau / 5 + rng.uniform(-0.24, 0.24)
            z = 2.04 + rng.uniform(-0.13, 0.26)
            lean = rng.uniform(0.263, 0.921)
            branches(
                g,
                rng,
                (0.044, -0.024, z),
                (math.cos(a) * lean, math.sin(a) * lean, 1.0),
                rng.uniform(0.88, 1.37),
                0.052,
                3,
            )
        for i in range(3):
            a = i * math.tau / 3 + rng.uniform(-0.08, 0.08)
            stick(g, 'reed', (0.93 * math.cos(a), 0.93 * math.sin(a), 0.0), (0, 0, 1.89), 0.029)
        g.post('era_wire', 0.035, -0.019, 1.839, 0.095, 0.116, n=11)
        g.finish('winter' + str(j))
    x, y, _, z = spec['parameters'][9:13]
    for j, (u, v) in enumerate(
        [(24, -51.3), (47.4, -51.6), (58.2, y + 2.32), (63.9, y + 2.36), (69.5, y + 2.4)]
        + [(x - 1.4, d) for d in (-40.0, -34.0, -23.25, -13.47, -5.0, 4.0, 15.0, 28.0, 37.0, 50.0, 63.0)]
    ):
        ob = place('XL_Dusk_Quay', 'winter' + str(j % 4), u, v, z, rng.random() * math.tau)
        ob.scale *= rng.uniform(0.872, 1.16)
    for j in range(4):
        g = Batch()
        for i in range(47):
            a = rng.random() * math.tau
            dr = rng.uniform(0.05, 0.66)
            u, v = math.cos(a) * dr, math.sin(a) * dr
            h = 1.43 + rng.uniform(-0.63, 0.52) - dr * 0.318
            stick(g, 'twig', (0.24 * u, 0.24 * v, -0.01), (u, v, h), 0.017, 0.008, 4)
            for _ in range(15):
                az = rng.uniform(-math.pi, math.pi)
                t = rng.uniform(0.44, 1.0)
                pt = Vector((u * t, v * t, h * t))
                limb = Vector((0.118 * math.cos(az), 0.118 * math.sin(az), rng.uniform(-0.086, 0.176)))
                normal = Vector((-0.043 * math.sin(az), 0.043 * math.cos(az), rng.uniform(-0.029, 0.029)))
                tint = 'blade' if rng.random() < 0.184 else 'shrub'
                g.faces(
                    'era_' + tint,
                    [
                        tuple(pt),
                        tuple(pt + limb * 0.45 - normal),
                        tuple(pt + limb),
                        tuple(pt + limb * 0.45 + normal),
                    ],
                    [(0, 1, 2, 3)],
                )
        g.finish('wintershrub' + str(j))
    for j in range(79):
        u, v = (57.0 + j * 0.68, y + 3.16) if j < 18 else (x - 2.122, y + 4.2 + (j - 18) * 1.376)
        ob = place(
            'XL_Dusk_Quay',
            'wintershrub' + str(j % 4),
            u + rng.uniform(-0.26, 0.26),
            v + rng.uniform(-0.26, 0.26),
            z,
            rng.random() * math.tau,
        )
        ob.scale *= rng.uniform(0.689, 1.28)

    # A broken winter hedge behind the low stone balustrade. Replicate
    # the four woody shrub meshes, with individual crown width and height.
    for j in range(54):
        if j in (7, 22, 23, 42):
            continue
        u = -36.2 + 1.19 * j
        v = y + rng.uniform(1.1, 2.4)
        ob = place(
            'XL_Dusk_Quay', 'wintershrub' + str((j + 2) % 4), u, v, z, rng.uniform(-math.pi, math.pi)
        )
        scale = rng.uniform(1.01, 1.75)
        ob.scale *= scale
        ob.scale.z *= rng.uniform(0.864, 1.243)
    for j, u in enumerate((-29.1, -16.5, -9.48, 9.3, 19.28)):
        ob = place('XL_Dusk_Quay', 'winter' + str(j % 4), u, y + 3.17, z, rng.uniform(-math.pi, math.pi))
        ob.scale *= rng.uniform(0.958, 1.41)
