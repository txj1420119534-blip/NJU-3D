"""Close model of the crane on the east pavilion in Xiangxuehai.

The orbit in NJU 357501, 302.7–304.3 s, shows the open bill, S profile,
tiered coverts, drooping rear feathers and square panels. Relief, eyes
and individual castings interpret forms smaller than the source pixels.
Coordinates are local metres. Preserve the original mounting ring.
"""

from math import pi
import numpy as np

BRASS, DARK = 'brass', 'bronze'
OLD, GREEN = 'brass_old', 'verdigris'
PALE, GREY = 'grit_cfc7b7', 'grit_55545a'


def smooth(rows, n):
    """Shape-preserving cubic samples, including each given profile."""
    x = np.asarray(rows, dtype=float)
    if n == 1:
        return x
    d = np.diff(x, axis=0)
    a, b = d[:-1], d[1:]
    same = a * b > 0
    mid = np.divide(2 * a * b, a + b, where=same, out=np.zeros_like(a))
    m = np.vstack((d[0], mid, d[-1]))
    t = (np.arange(n) / n)[:, None, None]
    q = (1 - t) * x[:-1] + t * x[1:]
    q += t * (1 - t) * ((1 - t) * (m[:-1] - d) + t * (d - m[1:]))
    return np.vstack((q.swapaxes(0, 1).reshape(-1, x.shape[1]), x[-1]))


def unit(v):
    length = np.linalg.norm(v, axis=-1, keepdims=True)
    if not np.all(length > 1.0e-12):
        raise ValueError('Singular tangent in the bronze finial')
    return v / length


def circle(n):
    a = np.arange(n) * (2 * pi / n)
    return np.stack((np.cos(a), np.sin(a), np.zeros(n)), axis=1)


class Chase:
    def __init__(self):
        self.pieces = []

    def cast(self, pigment, rings):
        """Join closed rings. All solid casts have two planar end caps."""
        rows, n, _ = rings.shape
        ix = np.arange(n * rows).reshape(rows, n)
        left, right = ix[:-1], np.roll(ix[:-1], -1, axis=1)
        walls = np.stack(((left, right, right + n), (left, right + n, left + n)), axis=0)
        walls = walls.transpose(2, 3, 0, 1).reshape(-1, 3)
        a = ix[0, 1:-1]
        ends = np.stack((a * 0, a + 1, a), axis=-1)
        f = np.vstack((walls, ends, ends[:, ::-1] + n * (rows - 1)))
        v = rings.reshape(-1, 3)
        self.pieces.append((pigment, v, f))

    def post(self, pigment, levels, sides=24, chamfer=False):
        if chamfer:
            # Rounded bevels on the edges of the four lantern fields.
            curve = []
            for k in range(4):
                a = (np.arange(5) / 4 + k) * (pi / 2)
                u, v = np.array([[1, 1], [-1, 1], [-1, -1], [1, -1]])[k]
                curve.extend(
                    zip(0.89 * u + 0.11 * np.cos(a), 0.89 * v + 0.11 * np.sin(a), np.zeros_like(a))
                )
            line = np.asarray(curve)
        else:
            line = circle(sides)
        z, r = np.array(levels).T
        self.cast(pigment, line[None] * r[:, None, None] + (z[:, None] * [0, 0, 1])[:, None])

    def turn(self, pigment, rows, sides=36, steps=4):
        # Interpolate the silhouette before recovering the centre line.
        samples = np.asarray(rows, dtype=float).copy()
        samples[:, 0] -= samples[:, 3]
        samples[:, 3] = samples[:, 0] + 2 * samples[:, 3]
        q = smooth(samples, steps)
        q[:, 3] = (q[:, 3] - q[:, 0]) * 0.5
        q[:, 0] += q[:, 3]
        rings = circle(sides)[None] * q[:, None, [3, 4, 3]]
        self.cast(pigment, rings + q[:, None, :3])

    def fillet(self, pigment, rows, across=(0, 1, 0), sides=12, steps=3):
        q = smooth(rows, steps)
        path = q[:, :3]
        tangent = unit(np.gradient(path, axis=0))
        axis = unit(np.cross(tangent, across))
        side = np.cross(axis, tangent)
        c = circle(sides)
        first = (q[:, 3:4] * side)[:, None] * c[None, :, 0:1]
        last = (q[:, 4:5] * axis)[:, None] * c[None, :, 1:2]
        self.cast(pigment, path[:, None] + first + last)

    def oval(self, pigment, p, r, sides=20, steps=12):
        t = np.linspace(-pi * 0.456, pi * 0.456, steps)
        rings = circle(sides)[None] * np.cos(t)[:, None, None]
        rings[:, :, 2] = np.sin(t[:, None])
        self.cast(pigment, p + r * rings)

    def finish(self):
        vertices, indices, colours = [], [], []
        offset = 0
        for pigment, v, f in self.pieces:
            vertices.append(v)
            indices.append(f + offset)
            colours.extend([pigment] * len(f))
            offset += len(v)
        v, f = np.vstack(vertices), np.vstack(indices)
        normal = np.zeros_like(v)
        # The end cap may be much larger than the bevel it touches.
        # Average by corner angle, so a long fan does not flatten a rim.
        for j in range(3):
            a, b, c = v[np.roll(f, -j, axis=1)].transpose(1, 0, 2)
            u, w = unit(b - a), unit(c - a)
            angle = np.arccos(np.clip((u * w).sum(1), -1, 1))
            np.add.at(normal, f[:, j], unit(np.cross(u, w)) * angle[:, None])
        return v, f, colours, unit(normal)


def lantern(g):
    g.post(
        PALE, [(0, 0.218), (0.026, 0.219), (0.053, 0.204), (0.066, 0.177), (0.084, 0.147), (0.094, 0.14)], 6
    )
    g.post(
        GREEN, [(0.083, 0.145), (0.095, 0.15), (0.102, 0.15), (0.112, 0.132), (0.124, 0.127)], chamfer=True
    )
    g.post(GREY, [(0.108, 0.13), (0.165, 0.114), (0.177, 0.134), (0.186, 0.139)], chamfer=True)
    g.post(OLD, [(0.167, 0.124), (0.18, 0.151), (0.195, 0.163), (0.202, 0.166)], chamfer=True)
    g.post(
        DARK,
        [(0.199, 0.162), (0.213, 0.169), (0.219, 0.169), (0.223, 0.163), (0.476, 0.163), (0.485, 0.156)],
        chamfer=True,
    )
    g.post(
        OLD, [(0.478, 0.158), (0.484, 0.166), (0.493, 0.166), (0.499, 0.153), (0.506, 0.15)], chamfer=True
    )
    g.post(GREEN, [(0.499, 0.151), (0.521, 0.141), (0.537, 0.122), (0.551, 0.111)], chamfer=True)
    g.post(BRASS, [(0.541, 0.117), (0.55, 0.125), (0.56, 0.122), (0.565, 0.115)], chamfer=True)
    # Raised plum branches on each of the four recessed panels.
    for sign in (-1, 1):
        for rot in (0, 1):
            face = np.eye(3)[rot] * sign
            axis = np.cross([0, 0, 1], face)

            def panel(x, z, y=0.164):
                return axis * x + face * y + [0, 0, z + 0.351]

            for centre in ((0.134, 0.119), (-0.134, 0.119), (0.134, -0.119), (-0.134, -0.119)):
                g.oval(OLD, panel(*centre), [0.008] * 3, 10, 6)
            for level in (0.0, 0.013):
                m, h = 0.129 - level, 0.116 - level
                path = [
                    panel(x, z)
                    for x, z in (
                        (-m + 0.011, -h),
                        (m - 0.011, -h),
                        (m, -h + 0.011),
                        (m, h - 0.011),
                        (m - 0.011, h),
                        (-m + 0.011, h),
                        (-m, h - 0.011),
                        (-m, -h + 0.011),
                        (-m + 0.011, -h),
                    )
                ]
                g.fillet(OLD, [(*p, 0.0033, 0.0033) for p in path], face, 8, 2)
            # Ornament is an interpretation. No lettering is legible here.
            branches = [
                [(-0.109, -0.088), (-0.047, -0.056), (-0.014, -0.009), (0.028, 0.001), (0.087, 0.053)],
                [(-0.054, -0.059), (-0.073, -0.018), (-0.079, 0.028)],
                [(-0.017, -0.014), (-0.03, 0.023), (-0.009, 0.069)],
                [(0.014, -0.003), (0.056, -0.035), (0.094, -0.047)],
            ]
            for chain in branches:
                g.fillet(
                    OLD,
                    [(*panel(x, z), 0.005, 0.0056 - 0.0007 * j) for j, (x, z) in enumerate(chain)],
                    face,
                    8,
                    4,
                )
            for x, z in [(-0.078, 0.034), (-0.008, 0.061), (0.072, 0.049), (0.061, -0.037)]:
                for a in np.linspace(0, 2 * pi, 5, endpoint=False):
                    pt = panel(x + 0.015 * np.cos(a), z + 0.015 * np.sin(a), 0.167)
                    g.oval(OLD, pt, [0.011] * 3, 10, 7)
                g.oval(BRASS, panel(x, z, 0.173), [0.009] * 3, 10, 7)


def casting():
    """Original massing retained at the seat and tip, reconstructed between."""
    g = Chase()
    lantern(g)
    # Breast, throat and neck are a single smooth loft.
    g.turn(
        BRASS,
        [
            (0.071, 0, 0.846, 0.009, 0.009),
            (0.068, 0, 0.856, 0.043, 0.034),
            (0.051, 0, 0.869, 0.074, 0.046),
            (0.037, 0, 0.895, 0.098, 0.058),
            (0.023, 0, 0.918, 0.128, 0.066),
            (0.005, 0, 0.948, 0.145, 0.071),
            (-0.006, 0, 0.97, 0.145, 0.071),
            (-0.021, 0, 0.982, 0.132, 0.066),
            (-0.064, 0, 0.999, 0.088, 0.052),
            (-0.094, 0, 1.013, 0.058, 0.044),
            (-0.113, 0, 1.032, 0.035, 0.032),
            (-0.116, 0, 1.048, 0.027, 0.024),
            (-0.106, 0, 1.07, 0.021, 0.019),
            (-0.084, 0, 1.101, 0.0195, 0.017),
            (-0.061, 0, 1.135, 0.0175, 0.015),
            (-0.056, 0, 1.152, 0.015, 0.014),
            (-0.059, 0, 1.17, 0.0155, 0.0148),
            (-0.069, 0, 1.182, 0.018, 0.016),
            (-0.089, 0, 1.196, 0.019, 0.018),
            (-0.099, 0, 1.21, 0.011, 0.01),
        ],
        52,
        5,
    )
    g.oval(BRASS, [-0.098, 0, 1.204], [0.039, 0.024, 0.0245], 36, 22)
    g.oval(OLD, [-0.095, 0, 1.218], [0.025, 0.0185, 0.011], 24, 13)
    # A raised double bill. The space between the two cast halves stays open.
    g.fillet(
        DARK,
        [
            (-0.110, 0, 1.205, 0.017, 0.014),
            (-0.134, 0, 1.215, 0.011, 0.0084),
            (-0.163, 0, 1.226, 0.008, 0.006),
            (-0.207, 0, 1.245, 0.0041, 0.0034),
            (-0.236, 0, 1.256, 0.0013, 0.0012),
        ],
        sides=16,
    )
    g.fillet(
        OLD,
        [
            (-0.109, 0, 1.191, 0.014, 0.009),
            (-0.133, 0, 1.201, 0.011, 0.006),
            (-0.182, 0, 1.212, 0.006, 0.0044),
            (-0.227, 0, 1.229, 0.0015, 0.0012),
        ],
        sides=14,
    )
    for s in (-1, 1):
        g.oval(OLD, [-0.11, s * 0.022, 1.2065], [0.008, 0.0025, 0.007], 16, 8)
        g.oval(DARK, [-0.111, s * 0.024, 1.2065], [0.0047, 0.003, 0.0047], 14, 8)
        g.fillet(
            OLD,
            [
                (-0.125, s * 0.013, 1.214, 0.0015, 0.0015),
                (-0.11, s * 0.022, 1.214, 0.0024, 0.0016),
                (-0.092, s * 0.022, 1.213, 0.0025, 0.0017),
                (-0.078, s * 0.018, 1.208, 0.0014, 0.0014),
            ],
            (0, 0, 1),
            8,
            4,
        )
        # Long straight shanks and tapering thighs. Three fitted toes
        # reach in front of the shank on the bronze cover.
        y = s * 0.037
        x = 0.029 + 0.012 * s
        g.fillet(
            BRASS,
            [
                (x, y, 0.56, 0.009, 0.01),
                (x - 0.001, y, 0.571, 0.011, 0.011),
                (x, y, 0.583, 0.008, 0.008),
                (x + 0.006, y, 0.744, 0.0066, 0.007),
                (x + 0.008, y, 0.792, 0.008, 0.0087),
                (x + 0.006, y, 0.8, 0.0097, 0.0096),
                (x + 0.003, y, 0.808, 0.008, 0.008),
                (x - 0.007, y, 0.825, 0.014, 0.015),
                (x - 0.023, y, 0.856, 0.022, 0.026),
                (x - 0.043, y, 0.911, 0.027, 0.033),
            ],
            sides=18,
        )
        for k in (-1, 0, 1):
            g.fillet(
                OLD,
                [
                    (x + 0.004, y, 0.569, 0.006, 0.0055),
                    (x - 0.023, y + k * 0.009, 0.568, 0.0053, 0.0046),
                    (x - 0.065 + 0.011 * abs(k), y + k * 0.02, 0.565, 0.0026, 0.0022),
                ],
                sides=10,
            )
        # Pendant tail feathers. Broad faces with staggered rounded ends.
        for k in range(4):
            g.fillet(
                OLD if k in (0, 2) else BRASS,
                [
                    (0.085, s * (0.019 + 0.009 * k), 0.94, 0.012, 0.015),
                    (0.122 + 0.007 * k, s * (0.012 + 0.012 * k), 0.89, 0.015, 0.018),
                    (0.159 + 0.017 * k, s * (0.011 + 0.01 * k), 0.827 + 0.012 * k, 0.014, 0.017),
                    (0.169 + 0.017 * k, s * (0.01 + 0.008 * k), 0.794 + 0.012 * k, 0.01, 0.01),
                    (0.173 + 0.017 * k, s * (0.009 + 0.008 * k), 0.788 + 0.012 * k, 0.004, 0.003),
                ],
                sides=14,
                steps=4,
            )
        # Folded wing. Convex stepped strips catch a moving high light.
        g.oval(OLD, [0.058, s * 0.051, 0.94], [0.119, 0.032, 0.069], 36, 22)
        for k in range(6):
            h = 0.993 - k * 0.019
            y = 0.081 - 0.0017 * (k - 2.5) ** 2
            end = 0.155 + 0.021 * k - 0.0025 * k * k
            z = h - 0.031 + 0.004 * k
            ribbon = [
                (-0.041, s * (y - 0.026), h - 0.016, 0.008, 0.007),
                (0.002, s * y, h, 0.011, 0.009),
                (0.053, s * (y + 0.006), h + 0.002, 0.013, 0.011),
                (0.117, s * (y - 0.001), h - 0.005, 0.013, 0.01),
                (end - 0.012, s * (0.044 + 0.003 * k), z + 0.004, 0.0085, 0.007),
                (end, s * 0.044, z, 0.003, 0.003),
            ]
            g.fillet(BRASS, ribbon, sides=16, steps=5)
            # Short, offset rows of coverts partly conceal each quill.
            for j in range(3):
                x = -0.06 + 0.027 * j + 0.002 * (k - 2) ** 2
                top = h - 0.002 * k - 0.002 * (j % 2)
                w = y + 0.009 * j - 0.014
                g.fillet(
                    OLD if j == 0 else BRASS,
                    [
                        (x - 0.022, s * (w - 0.016), top, 0.004, 0.004),
                        (x + 0.003, s * w, top, 0.009, 0.012),
                        (x + 0.022, s * (w + 0.006), top - 0.01, 0.009, 0.009),
                        (x + 0.03, s * (w + 0.005), top - 0.012, 0.003, 0.003),
                    ],
                    sides=12,
                    steps=3,
                )
    return g.finish()
