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
UTILITY=(-103.027524,-14.970917,18.441615,8.030604,4.984842)
# South edge derived from W and R, north face provisional.
PUMP=(-74.73,-14.77,18.72,8.49,4.74,3.43)
SITE=-.019
CENTRE=(-94.204,-81.972)
# Ground around the booth, directly opposite 2-20_d.
BASE=-1.517
STREET=(-37.459636,288.759904,.093,2.725812,-.672148,1.036206)
POSTS=(-44.844507,-27.587990,-253.458867,4.668633)
LODGE=(-55.020905,-47.787483,-252.589344,-243.352148,3.968812)
SHELTER=(-24.795769,-21.308393,-268.767770,-255.243276,3.174425)
BOOTH=(-38.569380,-37.142793,-263.626438,-260.720245,2.877400)
