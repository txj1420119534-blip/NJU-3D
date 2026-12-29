"""P17 survey constants. These are estimates rounded for modelling in metres.
The south gate and calibration helpers deliberately share this small table.
"""
GATE = -394.
ENTRY = -5.15
SOUTH = 37.26
STONE = GATE - SOUTH
RADIUS = 6.22
TOP = 12.43
EAVE = 4.14
# slab length, base and top elevations above local datum, half thicknesses,
# and horizontal retreat of each internal edge from its ideal corner.
SLAB = (8.37, .47, 1.74, .24, .118, .074)
# x, south of towers, z above datum, heading, pitch, roll in degrees.
A = (-.473, 47.84, 1.722, .144, -2.606, 1.589)
B = (.034, 23.78, 1.445, 2.252, -.307, .404)
