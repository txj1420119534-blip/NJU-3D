"""Optional teaching precinct build for landmarks/build.py --film --classroom."""

from math import pi
from facade import glazing, rail
from teaching_frame import NORTH, SOUTH, slabs, envelope, courtyard
from teaching_stairs import north_access, south_access, footbridge
import teaching_hall
import teaching_link
import teaching_finish


def openings(g, block):
    stair = 13.49 if block.first else 17.60
    f = g.turn(-block.hx, -block.hy)
    south_access(f, stair)
    for sign in (-1, 1):
        f.box('course_stone', stair + sign * 3.803, 3.231, 6.837, 0.342, 7.406, 8.243)
    for j in range(4):
        f.box('course_alabaster', stair, 1.0 + 1.503 * j, 14.768, 7.246, 0.211, 0.312)
    rail(f, stair, 1.403, 7.6, 7.232, 'steel', 1.11, 3)
    rail(f, stair, 6.72, 11.50, 7.201, 'steel', 1.11, 3)
    glazing(f, stair, 9.12, 3.806, 6.61, 3.41, 'glass_sage', 6)
    # Raised walkway spandrels.
    t = g.turn(block.hx, block.hy, pi)
    x = 72.0 if block.first else 64.0
    for sign in (-1, 1):
        t.box('course_stone', x + sign * 1.837, 2.981, 6.851, 0.326, 6.97, 12.13)
    for k in range(3):
        z = 7.6 + 3.90 * k
        rail(t, x, 0.156, z, 3.096, 'steel', 1.053, 3)
        glazing(t, x, 5.86, z + 0.053, 3.11, 3.06, 'glass_shadow', 3)


def east_entrances(g):
    f = g.turn(38.0, -30.30, pi / 2)
    for sign in (-1, 1):
        f.box('course_stone', 33.50 + 3.811 * sign, 3.274, 6.824, 0.371, 7.557, 4.357)
        f.box('course_warm', 33.50 + 3.79 * sign, 3.30, 0.0, 0.387, 7.32, 6.824)
        f.box('course_warm', 16.52 + 2.11 * sign, 2.22, 0.0, 0.339, 2.23, 3.78)
    for j in range(4):
        f.box('course_warm', 33.50, 0.486 + 1.71 * j, 10.942, 7.246, 0.219, 0.239)
        f.box('lamp_white', 33.50, 0.486 + 1.71 * j, 10.908, 0.385, 0.137, 0.034)
    f.box('course_warm', 33.5, 7.021, 7.051, 7.242, 0.45, 0.55)
    rail(f, 33.5, 6.953, 7.6, 7.212, 'steel', 1.125, 4)
    glazing(f, 33.50, 9.928, 7.7, 7.244, 3.27, 'glass_sage', 5)
    glazing(f, 33.50, 9.905, 3.85, 7.24, 3.376, 'glass_shop', 6)
    glazing(f, 33.50, 1.51, 0.013, 7.30, 3.45, 'glass_shadow', 6)
    glazing(f, 16.52, 3.21, 0.013, 4.03, 3.427, 'glass_shop', 4)
    for j in (-1, 1):
        f.box('aluminium', 16.52 + j * 0.163, 3.09, 0.867, 0.041, 0.089, 0.57)
    f.box('course_stone', 16.52, 1.884, 3.356, 4.22, 2.913, 0.212)


def build(g, row, index, info):
    teaching_finish.apply(g.kit)
    if index:
        if row['id'] == 'w189263726':
            teaching_link.link(g, row)
        else:
            teaching_link.court_rooms(g, row)
        return
    f = g.turn(*row['anchor'], row['yaw'])
    block = SOUTH if info['key'] == 'teach1' else NORTH
    slabs(f, block)
    envelope(f, block)
    courtyard(f, block)
    openings(f, block)
    if block.first:
        footbridge(g)
    else:
        east_entrances(f)
        north_access(f)
        teaching_hall.build(f)
    g.kit.film.roof(g, row, 19.30, teaching=True)
