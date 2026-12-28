"""Freestanding cases in the 2009 photograph of the lending hall.

Data shared by the hall builder and the projection test (case_fit.py).
The posts, labels and bound volumes are interpretive. Local coordinates
are in metres before the common library rotation and campus translation.
"""

from math import cos, sin

# Eastmost centre / common Y / pitch, from the nearest row to the far one.
ROWS = ((33.278, 25.749, 2.356), (33.600, 8.228, 2.357))
WIDTH, DEPTH, HEIGHT = 0.947, 0.939, 1.211
BASE_FRACTION = 0.96
FLOOR = 4.8


def centres():
    return [(x - i * pitch, y) for x, y, pitch in ROWS for i in range(3)]


def volume(g, x, y, z, w, d, height, angle, cloth, reverse=False):
    """A sewn book block with a paper fore-edge, wrappers and a label."""

    def piece(mat, u, v, t, dx, dy, dz):
        g.box(
            mat,
            x + cos(angle) * u - sin(angle) * v,
            y + sin(angle) * u + cos(angle) * v,
            z + t,
            dx,
            dy,
            dz,
            angle,
        )

    piece('paper', 0, 0, height / 2, w - 0.006, d - 0.008, height - 0.004)
    for h in (0.001, height - 0.001):
        piece(cloth, 0, 0, h, w, d, 0.002)
    edge = 1 if reverse else -1
    piece(cloth, edge * (w / 2 - 0.0014), 0, height / 2, 0.0025, d, height - 0.004)
    piece('slip', -edge * w * 0.32, -edge * 0.17 * d, height + 0.0006, 0.032, d * 0.43, 0.0012)
    for j in range(5):
        piece(
            'ivory', edge * (w / 2 - 0.006), (0.39 - j * 0.195) * d, height + 0.0007, 0.01, 0.0022, 0.0014
        )
    for j in range(1, 3):
        piece('slip', -edge * (w / 2 - 0.0028), 0, height * j / 3, 0.0005, d - 0.011, 0.0006)


def make(g):
    w, d = WIDTH, DEPTH
    a, b = w * BASE_FRACTION, d * BASE_FRACTION
    top = 0.907
    cloth = ('flax', 'cover', 'walnut', 'ivory', 'shade', 'console')
    for i, (x, y) in enumerate(centres()):
        # Recess two faces inside the four square corner posts. Shadows
        # under the overhanging black top are visible from the mezzanine.
        g.box('console', x, y, FLOOR + 0.452, a - 0.063, b - 0.063, 0.868)
        for sign in (-1, 1):
            for side in (-1, 1):
                g.box(
                    'console',
                    x + sign * (a - 0.065) * 0.5,
                    y + side * (b - 0.065) * 0.5,
                    FLOOR + 0.435,
                    0.065,
                    0.065,
                    0.87,
                )
            g.box('shade', x + sign * (a / 2 - 0.03), y, FLOOR + 0.438, 0.009, b - 0.158, 0.69)
        g.box('console', x, y, FLOOR + top - 0.022, w + 0.041, d + 0.041, 0.044)
        # The cap has five separate panes. A hollow case lets reflections
        # and the visible side thickness coexist with the books inside.
        base = FLOOR + top
        h = HEIGHT - top
        for sign in (-1, 1):
            g.box('clear', x + sign * (w - 0.006) / 2, y, base + (h - 0.006) / 2, 0.006, d, h - 0.006)
            g.box(
                'clear', x, y + sign * (d - 0.006) / 2, base + (h - 0.006) / 2, w - 0.012, 0.006, h - 0.006
            )
            g.box('frame', x + sign * (w - 0.004) / 2, y, base + h - 0.008, 0.004, d, 0.0036)
            g.box('frame', x, y + sign * (d - 0.004) / 2, base + h - 0.008, w - 0.008, 0.004, 0.0036)
        g.box('clear', x, y, base + h - 0.003, w, d, 0.006)
        for row in range(2):
            for j in range(3):
                u = x + (j - 1) * 0.271 + 0.01 * (row - 0.5)
                v = y - 0.252 + row * 0.334
                t = 0.042 - 0.004 * ((i + j) % 4)
                angle = 0.057 * sin(3 * j + i + row) - 0.015
                cover = cloth[(j + 2 * row + i * 3) % len(cloth)]
                volume(g, u, v, base, 0.231, 0.302, t, angle, cover, reverse=bool((j + i) % 2))
                if (i + row * 3 + j) % 5 == 1:
                    volume(
                        g,
                        u - 0.009,
                        v + 0.006,
                        base + t + 0.0015,
                        0.19,
                        0.266,
                        0.023,
                        angle - 0.075,
                        'ivory',
                    )
        for j in range(3):
            g.box('slip', x + (j - 1) * 0.254, y + 0.347, base + 0.001, 0.162, 0.073, 0.002)
