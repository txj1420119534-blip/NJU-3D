"""Level-three landing, corridor, foyer and one physically connected classroom."""

from math import pi
from kit import SWATCHES
from teaching_room import FRONT, SILL, ZONE, HEIGHT, seminar
from teaching_route import DOOR
from teaching_booths import waiting
from facade import glazing

SWATCHES.update(
    {
        'foyer_cement': 'b6b3a5',
        'foyer_lining': 'e7e3d9',
        'foyer_brown': '826453',
        'foyer_walnut': '997a64',
        'foyer_blue': '4d7983',
        'foyer_silver': 'b9b6af',
        'foyer_joint': '897b69',
        'foyer_white': 'ece9e1',
    }
)
SOUTH = 18.37
WEST = -24.62
EAST = 25.02
ENTRANCE = 12.00


def side(f, z):
    f.box('course_stone', 0.0, 0.0, z, 0.318, 9.97, 7.481)
    for u in (-1, 1):
        for j in range(1, 8):
            f.box('course_joint', u * 0.16, 0.0, z + j * 0.887, 0.011, 9.95, 0.013)
    f.box('class_rail', 0.0, 0.0, z, 0.341, 9.92, 0.168)


def screen(f, w):
    # A pair of fixed sidelights beside a wide opening.
    f.box('class_dark', 0.0, 0.0, ZONE + 2.573, w, 0.168, 0.116)
    glazing(f, 0.0, 0.0, ZONE + 2.69, w, 0.59, 'glass_silver', 6, False)
    for sign in (-1, 1):
        gap = (w - 4.45) / 2
        u = sign * (w - gap) / 2
        glazing(f, u, 0.0, ZONE + 0.011, gap, 2.56, 'glass_blue', 1, False)
        f.box('class_rail', u, -0.043, ZONE + 0.049, gap, 0.101, 0.125)
        for v in (1.113, 1.224):
            f.box('class_panel', u, -0.024, ZONE + v, gap - 0.056, 0.015, 0.027)


def shutters(f, width, n):
    # Adjacent rooms are indicated by the corridor wall only.
    span = width / n
    f.box('foyer_lining', width / 2, 0.0, ZONE, width, 0.173, HEIGHT)
    f.box('class_stone', width / 2, -0.088, ZONE + 0.018, width, 0.03, 0.123)
    for j in range(n):
        x = (j + 0.5) * span
        f.box('foyer_brown', x, -0.103, ZONE, 1.445, 0.14, 2.428)
        for sign in (-1, 1):
            x1 = x + sign * 0.313
            f.box('foyer_walnut', x1, -0.185, ZONE + 0.045, 0.612, 0.031, 2.297)
            f.box('class_screen', x1, -0.21, ZONE + 1.19, 0.287, 0.017, 0.932)
            f.box('aluminium', x + sign * 0.093, -0.234, ZONE + 0.92, 0.026, 0.053, 0.311)


def trim(f, w):
    f.box('foyer_silver', w / 2, 0.0, ZONE + 3.092, w, 2.83, 0.118)
    for j in range(12):
        f.box('foyer_white', w / 2, 0.226 * (j - 5.5), ZONE + 3.021, w, 0.103, 0.11)
    f.box('lamp_course', w / 2, 0.0, ZONE + 3.006, w - 0.016, 0.156, 0.078)
    for u in (0.358, w - 0.358):
        f.box('foyer_white', u, -0.032, ZONE + 3.006, 0.067, 2.58, 0.132)


def notice(f):
    f.box('class_black', 0.0, 0.0, ZONE + 1.265, 0.426, 0.051, 0.564)
    f.box('class_panel', 0.0, -0.026, ZONE + 1.294, 0.383, 0.016, 0.512)
    f.box('foyer_blue', 0.0, -0.04, ZONE + 1.699, 0.386, 0.012, 0.091)
    for n in range(4):
        f.box('foyer_silver', -0.018, -0.042, ZONE + 1.598 - 0.079 * n, 0.281, 0.009, 0.016)


def entrance(g):
    # Looking inward from the north, rising past the side pier.
    g.box('foyer_cement', ENTRANCE, 25.27, ZONE, 6.814, 10.16, 0.012)
    g.box('foyer_white', ENTRANCE, 25.27, ZONE + 7.307, 6.493, 10.16, 0.16)
    for j in range(6):
        g.box('foyer_lining', ENTRANCE, 21.12 + 1.74 * j, ZONE + 7.08, 6.63, 0.118, 0.297)
    for j in (-1, 0, 1):
        g.box('foyer_lining', ENTRANCE + 1.64 * j, 25.27, ZONE + 7.087, 0.134, 10.16, 0.272)
    for sign in (-1, 1):
        side(g.turn(ENTRANCE + sign * 3.571, 25.315), ZONE)
        y = 26.0
        for k in range(4):
            x = ENTRANCE + sign * (3.22 - k * 0.008)
            g.box('foyer_joint', x, y, ZONE + 1.031, 0.024, 0.943, 0.012)
            y -= 1.2
    for x in (10.3, 13.7):
        for y in (22.4, 25.8, 29.2):
            g.box('foyer_silver', x, y, ZONE + 7.314, 0.58, 0.58, 0.061)
            g.box('lamp_course', x, y, ZONE + 7.301, 0.47, 0.47, 0.019)
    screen(g.turn(ENTRANCE, 21.17), 6.82)
    g.box('foyer_white', ENTRANCE, 20.25, ZONE + 3.093, 6.536, 0.269, 4.39)
    g.box('class_stone', ENTRANCE, 20.27, ZONE + 2.91, 6.513, 0.292, 0.183)
    for j in range(8):
        g.box('foyer_joint', ENTRANCE, 21.71 + j * 1.11, ZONE + 0.011, 6.485, 0.012, 0.003)


def corridor(g):
    x = (WEST + EAST) / 2
    y = (SOUTH + SILL) / 2
    width = EAST - WEST
    g.box('class_tile', x, y, ZONE, width, SILL - SOUTH, 0.014)
    for i in range(55):
        g.box('class_slip', WEST + 0.452 + 0.9 * i, y, ZONE + 0.013, 0.011, SILL - SOUTH - 0.14, 0.002)
    for sign in (-1, 1):
        g.box('class_stone', x, y + sign * 1.17, ZONE + 0.013, width, 0.079, 0.003)
    shutters(g.turn(WEST, SILL), FRONT - WEST, 2)
    shutters(g.turn(15.67, SILL), EAST - 15.67, 2)
    shutters(g.turn(8.84, SOUTH, pi), 8.84 - WEST, 4)
    shutters(g.turn(EAST, SOUTH, pi), EAST - 15.16, 2)
    screen(g.turn(ENTRANCE, SOUTH, pi), 6.317)
    for cx in (WEST, EAST):
        glazing(g.turn(cx, y, pi / 2), 0.0, 0.0, ZONE, 2.88, 3.22, 'glass_blue', 3)
        g.box('class_panel', cx, y, ZONE + 0.103, 0.239, 2.77, 0.371)
    for k in range(11):
        trim(g.turn(WEST + width * k / 11, y), width / 11)
    g.box('class_cashmere', 8.15, SILL, ZONE, 1.02, 0.173, HEIGHT)
    for u in (DOOR + 1.174, -2.834):
        notice(g.turn(u, SILL - 0.123))
    x0 = -24.12
    x1 = 25.0
    n = 12
    for k in range(n):
        w = (x1 - x0) / n
        glazing(g.turn(x0 + (k + 0.5) * w, 11.92), 0.0, 0.0, ZONE + 0.059, w, 3.095, 'glass_sage', 3)
    for t in (WEST + 1.71, -10.508, -2.089, 5.308, 17.494):
        g.box('class_cashmere', t, 15.08, ZONE, 0.16, 5.98, HEIGHT)


def build(g):
    entrance(g)
    corridor(g)
    waiting(g)
    seminar(g)
