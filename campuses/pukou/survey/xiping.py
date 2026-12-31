"""Xiping, utility buildings and South Gate 2 in the dining grid, metres.

Roof corners are multiview estimates. Axis-aligned rectangles simplify the
small observed departures from the Jinling Avenue grid. Individual facades,
floors, fittings, stalls and planting are revisable proxies.
"""
import dining

# Along-ridge origin, perpendicular coordinate, bay length, flat link,
# half depth, ridge and eave heights. The east row runs south to north.
SOUTH=(-127.402334,-113.886242,25.848484,3.119748,7.026319,6.826402,4.884777)
NORTH=(-125.971155,-50.634493,24.219127,4.976967,7.253151,7.104188,4.197621)
EAST=(-100.088093,-69.904342,15.239216,6.529993,8.092476,7.926032,5.247855)
# Same order without a second span.
WEST=(-104.228790,-116.195623,29.154240,11.307344,9.897356,5.379302)
# Historical output for xiping_fit.box. This was a southwest corner
# and dimensions, not the centre used by the old model. See service_green.
UTILITY_P27=(-103.027524,-14.970917,18.441615,8.030604,4.984842)
PUMP_P27=(-74.73,-14.77,18.72,8.49,4.74,3.43)
SITE=-.019
CENTRE=(-94.204,-81.972)
# Ground around the booth, directly opposite 2-20_d.
BASE=-1.517
STREET=(-37.459636,288.759904,.093,2.725812,-.672148,1.036206)
POSTS=(-44.844507,-27.587990,-253.458867,4.668633)
LODGE=(-55.020905,-47.787483,-252.589344,-243.352148,3.968812)
SHELTER=(-24.795769,-21.308393,-268.767770,-255.243276,3.174425)
BOOTH=(-38.569380,-37.142793,-263.626438,-260.720245,2.877400)

# Partially hidden flight, 2-06_b. East string x, north end y, width,
# going, rise, number of risers. Axis along -Y, ground landing at BASE_STEP.
BASE_STEP=.076
FLIGHT=(-59.52514,-70.80403,1.64387,.27236,.15063,11)
HIGH=BASE_STEP+FLIGHT[4]*FLIGHT[5]
END=-76.472
META=[dining.X,dining.Y,dining.Z,dining.ANGLE,BASE_STEP,END,FLIGHT]


def height(x,y):
    u,v=dining.local(x,y)
    east,toe,width,going,rise,count=FLIGHT
    if east-width-.08<=u<=east+.05 and END<=v<toe+2.33:
        return dining.Z+BASE_STEP+rise*max(0.,min(count,.5+(toe-v)/going))
    return None

# Stadium corner viewpoints. 2-20_f and the adjacent nadir share a narrow
# strip at (−101,−246). Only the long curved fence is projected here.
DIRT=-.729
DIAMOND=((-60.12,-185.64),(-77.03,-185.06),(-89.77,-184.21),(-133.52,-180.24),
         (-133.11,-195.29),(-130.6,-207.02),(-122.4,-224.21),(-114.99,-234.30),
         (-101.21,-246.28),(-94.89,-250.78),(-85.64,-254.25),(-79.86,-256.44),
         (-71.36,-258.34),(-64.59,-259.31),(-64.25,-249.94),(-62.60,-230.14),
         (-61.49,-211.08),(-60.50,-197.05))
BASES=((-63.62,-191.24),(-65.89,-210.05),(-85.72,-209.04),(-84.02,-190.42))
