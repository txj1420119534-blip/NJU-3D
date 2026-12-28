"""Huaian Hall. +X along the entrance, +Y inwards, Z zero at the upstairs threshold."""

# OSM w99814421, edge 1 -> 2. Approximate orientation in the human-sciences
# library. The original easting, northing, yaw and podium height are retained.
SPAN = 59.763
DEPTH = 25.866
BASE = 1.65
ORIGIN = (-29.85953, -12.93109)
TURN = -0.00006424
# The counts in the west part of the building are inferred. 28 full modules
# and an end pier are compatible with a four-module rhythm at the rear.
RATIO = 0.27
PITCH = SPAN / (28 + RATIO)
POST = PITCH * RATIO
HALF = 2 * PITCH - 0.5 * POST
REACH = 6 * PITCH + 0.5 * POST
X0 = SPAN - REACH
# Nose to backing wall, lintel bottom & top, ceiling, trim,
# level change in the entry, and door setback from the backing wall.
SECTION = (4.65, 2.925, 4.50, 6.61, 0.302, 0.475, 0.14)
WALL, BOTTOM, TOP, CEILING, EDGE, RISE, SETBACK = SECTION
LEVELS = (0.935, 4.435, 7.996)
CLEAR = (2.058, 2.103, 2.122)
COPING = 11.56
# Rear notch from OSM. The small discrepancy with the front axis is intentional.
NOTCH = (42.658 - X0, 50.390 - X0, 17.26)

# Face of the lowest tread is at Y -11.338. Filtered grade at its ends
# lies about 0.38 to 0.44 m below the building pad. Model the end landing.
FOOT = 2.069
