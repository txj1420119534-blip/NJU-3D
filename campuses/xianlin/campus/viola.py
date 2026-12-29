"""Curved, marked winter violas for the entrance bed, in metres, never billboards.

The two rear petals are longer. Lateral petals shelter a rounder lower lip.
Treat the open sheets as two-sided. Veins and pigment follow the folds with
varying thickness. Reuse the same few stools and let the plan rotate them.
"""

from math import cos, sin, pi, tau

import numpy as np


def colour(hexcode):
    return ((np.array(list(bytes.fromhex(hexcode))) / 255 + 0.055) / 1.055) ** 2.4


VARIANTS = [
    ('342066', '4d41a2', '7764cd', 'afa4f2'),
    ('33215c', '6352b3', '8a72cc', 'c6b6e6'),
    ('574270', '826997', 'ad97bd', 'eed4e4'),
    ('754355', '996279', 'c4a2ab', 'e5c8c5'),
]
TINTS = np.array([[colour(c) for c in shades] for shades in VARIANTS])
SAP = np.array([colour(c) for c in ('253c21', '49602c', '608147', '738939')])
NECTAR = colour('f7c346')
EYE = colour('211230')


def between(A, B, f):
    return A + (B - A) * f[..., None]


def grid(mesh, tag, xyz, col, values):
    a, b = xyz.shape[:2]
    i = (np.arange(a - 1)[:, None] * b + np.arange(b - 1)).ravel()
    faces = np.vstack((np.stack((i, i + b, i + b + 1), 1), np.stack((i, i + b + 1, i + 1), 1)))
    points = xyz.reshape(-1, 3)
    mesh.batch(tag, points, faces, True)
    if col.shape != xyz.shape:
        raise ValueError('Check plant colour grid')
    values.append(col.reshape(-1, 3))


def petal(mesh, rand, centre, axis, scale, shade, values):
    across = np.cross([0, 0, 1], axis)
    across /= np.linalg.norm(across)
    top = np.cross(axis, across)
    roll = rand.uniform(-0.39, 0.39)
    tone = rand.uniform(0.83, 1.1)
    # Bias two radial samples towards the eye at the base.
    t, s = np.meshgrid(
        np.array([0.033, 0.087, 0.142, 0.255, 0.382, 0.531, 0.722, 0.853, 0.948, 1.0]),
        np.linspace(-1.0, 1.0, 15),
        indexing='ij',
    )
    for j, a in enumerate((0.516, -0.599, 1.698, -1.762, pi)):
        a += roll + rand.uniform(-0.076, 0.076)
        direction = cos(a) * top + sin(a) * across
        broad = sin(a) * top - cos(a) * across
        length = (0.038 if j < 2 else 0.03 if j < 4 else 0.035) * scale * rand.uniform(0.91, 1.075)
        spread = [0.63, 0.61, 0.68, 0.686, 0.773][j] * rand.uniform(0.96, 1.065)
        phase = rand.uniform(0, tau)
        radius = t * (1 - 0.297 * abs(s) ** 3.6 - 0.041 * s * s)
        radius += 0.033 * t**4 * np.sin(12 * s + phase) + 0.019 * t**3 * np.sin(22 * s + phase)
        width = (0.084 + 0.916 * t**0.762) * (0.877 + 0.257 * np.sin(2.32 * t))
        width *= s * spread * (1 - 0.307 * t**4 * np.abs(s) ** 3)
        curl = 0.182 * np.sin(2.9 * t) - 0.064 * t * t
        crown = curl + (j - 2.0) * 0.049 * t - 0.124 * s * s * t
        crown += (
            t
            * t
            * (
                0.045 * np.sin(5.4 * s + phase)
                + 0.019 * np.sin(15.5 * s + phase)
                + 0.012 * np.sin(33 * s - phase)
            )
        )
        crown += 0.051 * t * s * rand.uniform(-1.0, 1.0)
        vertex = (
            centre
            + axis * (j - 0.8) * 0.00052
            + length * (radius[..., None] * direction + width[..., None] * broad + crown[..., None] * axis)
        )
        primary = 1 if j < 2 else 2
        rim = np.clip((t - 0.59) * 1.71, 0.0, 1.0) ** 2
        rgb = between(shade[primary], shade[primary + 1], rim)
        if j >= 2:
            # Dense proximal radiating stripes, fading toward the irregular edge.
            end = 0.423 + 0.076 * np.cos(5.0 * s + phase) + 0.039 * np.cos(17 * s + phase) - 0.29 * s * s
            blotch = np.clip((end - t) * 20.0, 0.0, 1.0)
            veins = (0.5 + 0.5 * np.cos(20 * s + np.sin(7 * t) * 0.36 + phase * 0.085)) ** 3
            tex = np.minimum(1.0, blotch * 0.868 + veins * np.clip((0.745 - t) * 1.89, 0.0, 1.0))
            rgb = between(rgb, EYE, tex)
            throat = (0.173 if j == 4 else 0.147) - 0.146 * s * s
            rgb = between(rgb, NECTAR, np.clip((throat - t) * 24.0, 0.0, 1.0))
        else:
            rgb = between(rgb, shade[0], np.clip((0.363 - t) * 2.42, 0.0, 1.0))
        rgb *= np.array([1.041, 0.962, 0.864]) * (1.0 - 0.087 * (1 - t[..., None]))
        fibre = 0.91 + 0.057 * np.sin(s * 44 + phase) + rand.normal(0.0, 0.046, s.shape)
        grid(mesh, 'velvet', vertex, np.clip(rgb * tone * fibre[..., None], 0.0, 1.0), values)
    mesh.sphere('eye', centre + axis * 0.0023, (0.0021, 0.0021, 0.0019), 12, 6)


def leaf(mesh, rng, origin, yaw, scale, values):
    # Tilt the margins and scallop each blade. Petiole joins the stem
    # before the lamina, leaving a narrow central vein.
    el = rng.uniform(-0.4, 0.92)
    ahead = np.array([cos(yaw) * cos(el), sin(yaw) * cos(el), sin(el)])
    side = np.array([-sin(yaw), cos(yaw), 0.0])
    normal = np.cross(ahead, side)
    t, s = np.meshgrid(np.linspace(0.016, 0.976, 9), np.linspace(-1.0, 1.0, 7), indexing='ij')
    length = scale * rng.uniform(0.051, 0.084)
    span = (0.023 + 0.341 * np.sin(pi * t) ** 0.73 * (0.91 + 0.32 * t)) * s
    span *= 1.0 + np.cos(30 * t) * 0.122 * s**4
    arc = 0.171 * np.sin(pi * t) + 0.037 * np.abs(s) + 0.102 * s * t
    arc -= t**3 * rng.uniform(0.05, 0.41)
    P = origin + length * (t[..., None] * ahead + span[..., None] * side + arc[..., None] * normal)
    green = SAP[rng.integers(0, len(SAP))]
    centre = np.exp(-s * s * 70.0) * 0.39
    tone = 0.682 + 0.187 * t + centre + 0.175 * s * s + rng.normal(0, 0.045, t.shape)
    grid(mesh, 'blade', P, tone[..., None] * green, values)


def folded(mesh, p, yaw, axis, shade, size, values):
    """A drooping, unexpanded flower with five short, pointed green sepals."""
    e = np.array([-sin(yaw), cos(yaw), 0.0])
    k = np.cross(axis, e)
    # Closed petal mass, narrowing just beneath a slightly ragged point.
    t, s = np.meshgrid(np.linspace(0.012, 0.994, 7), np.linspace(0.0, tau, 15), indexing='ij')
    phase = s + 1.08 * t
    lobe = np.cos(phase * 5.0)
    width = 0.00049 + 0.00556 * (1 + 0.109 * lobe) * np.sin(pi * t**0.795) ** 0.68
    side = np.cos(s)[..., None] * e + np.sin(s)[..., None] * k
    stem = (0.018 * t + 0.00081 * t**4 * lobe)[..., None] * axis
    folded = p + size * (stem + side * width[..., None])
    silk = between(shade[0], shade[2], 0.379 * t + 0.413 * t**3 + 0.149 * (lobe + 1) / 2)
    grid(mesh, 'velvet', folded, silk, values)
    t, s = np.meshgrid(np.linspace(0.0, 1.0, 5), np.linspace(-1.0, 1.0, 5), indexing='ij')
    for j in range(5):
        turn = j * tau / 5.0 + yaw
        radial = cos(turn) * e + sin(turn) * k
        tangent = cos(turn) * k - sin(turn) * e
        along = 0.01158 * t - 0.00067
        high = 0.00108 + 0.00623 * (1.0 - (1.0 - t) ** 2.46) - 0.00111 * np.abs(s) ** 1.63
        wide = (0.00028 + 0.00235 * np.sin(pi * t**0.649)) * s
        v = p + size * (along[..., None] * axis + high[..., None] * radial + wide[..., None] * tangent)
        grid(
            mesh, 'blade', v, between(SAP[0], SAP[2], 0.129 + 0.578 * t + 0.21 * (1.0 - np.abs(s))), values
        )


def stool(mesh, seed):
    rng = np.random.default_rng(6184 + seed)
    values = []
    for i in range(19):
        a = i * 2.39996
        radius = rng.uniform(0.044, 0.125)
        height = rng.uniform(0.145, 0.24) - radius * 0.093
        x, y = cos(a), sin(a)
        toe = np.array((0.21 * radius * x, 0.21 * radius * y, -0.048))
        bud = np.array((radius * x, radius * y, height))
        fork = toe + 0.577 * (bud - toe) + np.array([x * 0.016, y * 0.016, -0.008])
        mesh.tube('stipe', toe, fork, 0.0026, 0.0019, n=6)
        for j, t in enumerate(np.linspace(0.47, 1.0, 4)):
            leaf(mesh, rng, toe + (fork - toe) * t, a + (0.9 if j % 2 else -0.9), 1.0, values)
        if i < 14:
            # The flower stem turns into the calyx behind the corolla.
            el = rng.uniform(0.287, 1.408)
            axis = np.array([cos(el) * x, cos(el) * y, sin(el)])
            join = bud - axis * 0.005
            mesh.tube('stipe', fork, join, 0.00191, 0.00122, n=6)
            mesh.tube('stipe', join, bud, 0.00124, 0.0016, n=6)
            option = seed if rng.random() < 0.733 else int(rng.integers(2))
            for dy in range(3):
                leaf(mesh, rng, join, a + dy * 2.0944, 0.23, values)
            petal(mesh, rng, bud, axis, rng.uniform(0.749, 1.127), TINTS[option], values)
        else:
            # Give the shorter stems distinct buds. Keep a separate random
            # stream so an edit here leaves all large flowers in place.
            sprout = np.random.default_rng(373193 + 31 * seed + i)
            neck = fork + sprout.uniform(0.361, 0.76) * (bud - fork)
            drop = sprout.uniform(-0.954, 0.286)
            axis = np.array([x * cos(drop), y * cos(drop), sin(drop)])
            base = neck + 0.009 * axis + [0.0, 0.0, 0.0019]
            mesh.tube('stipe', fork, neck, 0.00183, 0.00111, n=6)
            mesh.tube('stipe', neck, base, 0.00114, 0.00094, n=6)
            folded(mesh, base, a, axis, TINTS[seed], sprout.uniform(0.76, 1.21), values)
    # Mesh writes batches in order, followed by unbatched tubes and
    # the tiny yellow centres. Check the vertex stream before packing.
    if len(values) != len(mesh.batches) or any(len(v) != len(b[0]) for b, v in zip(mesh.batches, values)):
        raise ValueError('Plant colours lost their binding to the mesh')
    return np.vstack(values).astype('f')
