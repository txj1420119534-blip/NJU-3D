"""Nine flamed granite rises, a continuous landing and the two paths to the gallery."""

from random import Random

import teaching_link
from court_axis import DECK, E, GRADE, N, PACE, STONE
from facade import rail

LIGHT = ('granite', 'granite2', 'granite', 'granite', 'granite3')
DARK = ('riser', 'riser2', 'riser', 'riser3', 'riser')
SOUTH = 82.76
WEST = 11.28
EAST = 49.13
NORTH = 114.26


def tiles(g, rng, x0, x1, y0, y1, level, low, pitch):
    g.box('joint', (x0 + x1) / 2, (y0 + y1) / 2, low, x1 - x0, y1 - y0, level - low - 0.012)
    nx, ny = max(1, round((x1 - x0) / pitch)), max(1, round((y1 - y0) / pitch))
    dx = (x1 - x0) / nx
    dy = (y1 - y0) / ny
    for i in range(nx):
        for j in range(ny):
            mat = rng.choice(('tile', 'tile', 'tile', 'tile2', 'tile2', 'tile3'))
            g.box(
                mat, x0 + (i + 0.5) * dx, y0 + (j + 0.5) * dy, level - 0.014, dx - 0.006, dy - 0.006, 0.014
            )


def run(g, rng, x, y, z):
    # Use the whole slab of the corner on the north flight. Stop the
    # perpendicular course at its inside edge. An exposed stone on the end
    # shows the sawn face of the cap.
    dx = x - WEST
    dy = y - SOUTH
    g.box('joint', x - dx / 2, y - dy / 2, z - 0.02, dx - 0.031, dy - 0.031, STONE + 0.011)
    g.box('granite', x - PACE / 2, y - PACE / 2, z + STONE - 0.038, PACE + 0.014, PACE + 0.014, 0.038)
    for i in (0, 1):
        span = (dx, dy)[i] - PACE
        count = round(span / 1.09)
        step = span / count
        for k in range(count):
            left = step * (k + 0.5)
            a, b = (WEST + left, y - PACE / 2) if not i else (x - PACE / 2, SOUTH + left)
            w, d = (step - 0.005, PACE + 0.019) if not i else (PACE + 0.019, step - 0.005)
            g.box(rng.choice(LIGHT), a, b, z + STONE - 0.038, w, d, 0.038)
        count = round((span + PACE) / 0.642)
        step = (span + PACE) / count
        for k in range(count):
            left = step * (k + 0.5)
            a, b = (WEST + left, y - 0.009) if not i else (x - 0.009, SOUTH + left)
            w, d = (step - 0.003, 0.018) if not i else (0.018, step - 0.003)
            g.box(rng.choice(DARK), a, b, z + 0.002, w, d, STONE - 0.042)
        if not i:
            g.box('joint', x - dx / 2, y - 0.006, z + STONE - 0.051, dx, 0.019, 0.01)
        else:
            g.box('joint', x - 0.006, y - dy / 2, z + STONE - 0.051, 0.019, dy, 0.01)


def forecourt(g):
    rng = Random(505)
    # GRADE is 56 mm above the terrain sample at the bottom of the
    # steps. Slightly lift the outer paving away from the camera to track the
    # northward rise of the graded space. Leave the ginkgo avenue intact.
    tiles(g, rng, WEST, E + 0.25, SOUTH, N + 0.25, GRADE, -0.275, 1.28)
    tiles(g, rng, E + 0.25, EAST, SOUTH, N + 0.25, GRADE, 0.081, 1.101)
    start = len(g.geometry[0])
    tiles(g, rng, WEST, EAST, N + 0.25, NORTH, GRADE, 0.111, 1.02)
    # Smooth out the last 52 mm of rise over the full paving depth.
    v = g.geometry[0]
    for k in range(start, len(v)):
        x, y, z = v[k]
        dy = g.local(x, y)[1] - N - 0.25
        v[k] = (x, y, z + 0.052 * dy / (NORTH - N - 0.25))
    for i in range(9):
        run(g, rng, E - i * PACE, N - i * PACE, GRADE + i * STONE)
    tiles(g, rng, WEST, E - 9 * PACE, SOUTH, N - 9 * PACE, DECK, GRADE, 0.945)
    for i in range(50):
        x = WEST + (i + 0.5) * (E - WEST) / 50
        g.box('cap', x, N + 0.097, GRADE - 0.003, (E - WEST) / 50 - 0.012, 0.098, 0.006)
        for j in range(7):
            g.box('seal', x + 0.082 * (j - 3), N + 0.097, GRADE + 0.001, 0.019, 0.074, 0.003)
    rail(g, 23.684, SOUTH + 0.024, DECK, 3.162, 'steel', 1.034, 5)
    teaching_link.connections(g, DECK, guards=((82.78, 4.45), (93.64, N - 9 * PACE - 93.68)))


def side(g):
    # A smaller return is visible at the far end of the stairs. Keep a
    # guarded landing up to the east side of the open passage.
    x0 = 38.22
    width = E - 9 * PACE - x0
    g.box('feet', x0 + width / 2, 76.43, -0.201, width, 12.66, DECK + 0.162)
    g.box('granite', x0 + width / 2, 76.43, DECK - 0.039, width, 12.66, 0.039)
    rail(g.turn(x0, 70.117), width / 2, 0, DECK, width, 'steel', 1.038, 4)
    rail(g.turn(x0 + width - 0.018, 70.109, 1.570796326795), 2.04, 0, DECK, 4.08, 'steel', 1.038, 4)
    for j in range(10):
        x = E - j * PACE * 0.9
        z = 0.24 + j * (DECK - 0.24) / 10
        g.box('riser', x - 0.45 * PACE, 78.48, z - 0.163, 0.9 * PACE, 8.56, (DECK - 0.24) / 10 + 0.125)
        g.box(
            'granite2',
            x - 0.45 * PACE,
            78.48,
            z + (DECK - 0.24) / 10 - 0.038,
            0.9 * PACE + 0.012,
            8.56,
            0.038,
        )
    g.box('apron', 47.53, 78.48, -0.121, 5.14, 8.56, 0.361)
