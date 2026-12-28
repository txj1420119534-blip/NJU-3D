"""Estimate the flowering branches at the left of the archive photograph.

The principal forks follow a handful of sight lines in the spring photograph.
Branch depth, flower clusters, terrace kerb and the lamp are study geometry.
"""

from math import sin, cos, tau
from mathutils import Vector
from random import Random

from bays import RISE

# Local coordinates relative to the archive threshold, in metres.
PIT = (-8.49, -4.85)
LIMBS = [
    (
        (0, 0, -RISE),
        (0.386, 0.29, 0.63),
        (1.09, 0.65, 1.82),
        (1.92, 0.94, 3.14),
        (2.77, 1.16, 4.62),
        (3.26, 1.03, 5.31),
        (3.87, 0.94, 6.72),
    ),
    ((1.09, 0.65, 1.82), (2.48, 0.382, 2.47), (3.62, 0.46, 3.063), (5.24, 0.26, 3.34)),
    ((1.92, 0.94, 3.14), (2.17, 1.97, 4.3), (2.48, 2.04, 5.52), (2.77, 2.1, 7.04)),
    ((2.77, 1.16, 4.62), (4.13, 1.46, 4.86), (5.81, 1.32, 4.79)),
    ((3.26, 1.03, 5.31), (4.17, 1.18, 5.61), (5.17, 0.991, 5.992)),
    ((3.26, 1.03, 5.31), (3.28, 0.41, 6.41), (3.18, 0.21, 7.72)),
    (
        (0.386, 0.29, 0.63),
        (0.262, -0.241, 1.78),
        (0.771, -0.71, 3.25),
        (0.948, -0.431, 4.42),
        (1.56, -0.57, 5.12),
    ),
    (
        (0, 0, -RISE),
        (-0.227, -0.227, 0.814),
        (-0.39, -0.62, 2.241),
        (-0.82, -1.25, 3.87),
        (-1.08, -1.37, 5.17),
    ),
    ((-0.39, -0.62, 2.241), (-0.101, -1.27, 3.33), (0.553, -1.51, 5.171), (0.721, -1.67, 6.5)),
]


def bloom(g, p, rng, shade):
    # A closed, shallow calyx at this working distance, with lobes rotated
    # about the branch. Open leaf cards are not needed at the portal.
    d = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.27, 1)))
    d.normalize()
    a = d.orthogonal().normalized()
    b = d.cross(a)
    r = rng.uniform(0.012, 0.032)
    s = rng.random() * tau
    ring = [p + (a * cos(0.2 * i * tau + s) + b * sin(0.2 * i * tau + s)) * r for i in range(5)]
    v = [p - r * 0.58 * d, p + d * 0.171 * r] + ring
    faces = []
    for i in range(5):
        j = i + 2
        k = (i + 1) % 5 + 2
        faces.extend(((0, k, j), (1, j, k)))
    g.add(shade, v, faces)


def spray(g, p, vec, rng, green):
    d = vec.normalized()
    a = d.orthogonal().normalized()
    b = d.cross(a)
    for i in range(5):
        theta = i * 2.43 + rng.uniform(-0.41, 0.41)
        u = a * cos(theta) + b * sin(theta)
        end = p + vec * (0.18 + i * 0.202)
        tip = end + d * rng.uniform(0.06, 0.237) + u * rng.uniform(0.061, 0.203)
        tip.z += 0.057
        g.rod('bark', end, tip, 0.007, 4, 0.54)
        for j in range(6 if green else 15):
            base = end.lerp(tip, 0.18 + 0.82 * rng.random())
            q = base + Vector(
                (rng.uniform(-0.043, 0.043), rng.uniform(-0.041, 0.041), rng.uniform(-0.024, 0.062))
            )
            tag = (
                rng.choice(('shoot', 'apricot'))
                if green
                else rng.choice(('blush', 'ivory', 'ivory', 'bud', 'ivory'))
            )
            bloom(g, q, rng, tag)


def garden(paths):
    rng = Random(63352)
    g = paths.turn(*PIT)
    g.box('mud', 0, 0, -RISE, 0.955, 0.955, 0.022)
    for j in range(4):
        g.turn(0, 0, j * tau / 4).box('step', 0.521, 0, -RISE, 0.093, 1.041, 0.068)
    for i, limb in enumerate(LIMBS):
        for j, (start, finish) in enumerate(zip(limb, limb[1:])):
            p, q = Vector(start), Vector(finish)
            width = (0.222 if i == 0 else 0.12 if i >= 6 else 0.068) * (1.0 - 0.78 * j / (len(limb) - 1))
            g.rod('bark', p, q, width, 8, 0.77)
            if q.z < 2.25:
                continue
            for k in range(6):
                v = p.lerp(q, (k + 0.5) / 6)
                end = v + Vector(
                    (rng.uniform(-0.72, 0.832), rng.uniform(-0.84, 0.68), rng.uniform(0.08, 0.737))
                )
                g.rod('bark', v, end, 0.019, 6, 0.38)
                sleeve = end - v
                spray(g, v, sleeve, rng, i >= 7)
                v += sleeve * 0.38
                end = v + Vector(
                    (rng.uniform(-0.47, 0.5), rng.uniform(-0.52, 0.44), rng.uniform(0.04, 0.39))
                )
                g.rod('bark', v, end, 0.012, 5, 0.44)
                spray(g, v, end - v, rng, i >= 7)
    g = paths.turn(-7.23, -3.07)
    g.rod('iron', (0, 0, -RISE), (0, 0, 2.97), 0.084, 14, 0.73)
    g.rod('iron', (0, 0, -RISE), (0, 0, -RISE + 0.221), 0.131, 14, 0.86)
    g.rod('iron', (0, 0, 2.84), (0, 0, 2.96), 0.081, 12, 3.24)
    g.rod('glow', (0, 0, 2.96), (0, 0, 3.178), 0.251, 12, 1.077)
    g.rod('iron', (0, 0, 3.177), (0, 0, 3.258), 0.341, 12, 0.51)
