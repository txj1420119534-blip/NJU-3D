"""Metres. Plan dimension chains and inferred masonry, see north-study-03 notes."""
CENTRAL_BAY = 10.485  # includes lateral shoulders
SPAN = 2 * (8.195 + 18.845) + CENTRAL_BAY
DEPTH = 7.785 + 3.820 + 7.385
UPPER_PROJECTION = 2.540
# Fit of the plan and the two projected shaft widths, after corner reveals.
# Provisional wall lines. The two depth chains remain fixed.
TOWER = 10.02
TOWER_PROJECTION = 2.205
BALCONY = UPPER_PROJECTION - TOWER_PROJECTION
CY = -DEPTH / 2 - TOWER_PROJECTION + TOWER / 2
ENTRY_RUN = 5.095 - TOWER_PROJECTION
THRESHOLD = 1.065
assert abs(DEPTH - (6.305 + 4.120 + 8.565)) < 1e-8
assert abs(DEPTH + TOWER_PROJECTION + ENTRY_RUN - 24.085) < 1e-8
assert abs(DEPTH + UPPER_PROJECTION - 21.530) < 1e-8
