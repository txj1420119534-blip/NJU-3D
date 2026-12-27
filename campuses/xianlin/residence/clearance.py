"""Keep planted tree trunks off the three residential entrance forecourts."""
import math



# Local +X runs left to right seen from the street; the building lies to +Y.
# Portal centre projected in metres from n1985941955, then edge angle in degrees.
RES02 = (-512.057, 19.800, -66.100)           # w194504449
RES03 = (-544.859, 4.977, 113.663)           # w187958207
FOURTH = (-437.349, -295.737, 113.470)       # w99814434
HUB = (-739.429, 995.606, 89.106)            # w350505117
SHOPS = (-686.799, 999.819, -93.667)         # r5229065
CHUANG = (-408.899325, -218.605263, -41.)   # n8129137087, approximate door bearing
SQUARE = (-417.251826, -221.804269, 23.90)  # xl-4-03 panorama origin


def rect(frame, x0, y0, x1, y1):
    import shapely as sh
    x, y, yaw = frame
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return sh.Polygon([(x + c*a - s*b, y + s*a + c*b)
                       for a, b in ((x0,y0), (x1,y0), (x1,y1), (x0,y1))])


def exclude():
    """World XY multipolygon. This mask governs automatic planting only."""
    import shapely as sh
    parts = [
        rect(RES02, -7.65, -18., 7.65, .48),
        rect(RES03, -7.65, -14.15, 7.65, .48),
        rect(FOURTH, -19., -27.5, 42.9, .28),
        rect(FOURTH, 14., -.3, 32., 18.4),  # upper stair inside the atrium
        rect(HUB, -11.5, -25.25, 9.93, .57),
        rect(SHOPS, -10.9, -19.7, 11.3, .25),
        rect(SQUARE, 2.95, -5.6, 13., 2.47),
    ]
    return sh.union_all(parts)
