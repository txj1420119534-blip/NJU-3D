"""#31. Patio outline from both guides, corrected for the three camera views."""
from math import hypot
from functools import lru_cache
import shapely as sh
from terrain import chaikin
from club_frame import FLOORS

# Open reveal under the first floor, alternating panes above.
# The subdivision curve is specified counterclockwise.
POINTS=[(-50.62,104.328),(-49.806,113.669),(-44.49,120.728),(-37.11,125.898),
        (-35.785,131.678),(-35.785,165.349),(-35.13,169.571),(-30.41,169.981),
        (-7.204,169.981),(20.61,169.981),(37.87,169.981),(39.72,168.172),
        (39.85,157.87),(40.95,151.153),(48.56,148.693),(48.821,146.427),
        (48.821,135.821),(48.87,132.692),
        (48.673,130.729),(50.395,128.33),(50.395,109.338),(50.395,97.92),
        (50.03,94.617),(47.974,93.494),(42.03,93.62),(33.741,94.682),
        (25.415,94.503),(19.96,93.071),(13.616,90.168),(5.882,87.284),
        (-2.24,86.023),(-11.231,87.19),(-19.64,91.429),(-24.116,93.78),
        (-33.43,93.19),(-40.62,92.746),(-47.336,94.752),(-50.359,99.856)][::-1]
WAY=44.682
FOOT=136.187
RUN=5.23
CROSS=FOOT+RUN
WIDTH=1.079
SLOT=sh.box(WAY-2.184,FOOT-.029,WAY+2.184,CROSS+2.27)
STRIP=(WAY-2.662,FOOT-2.773,WAY+2.662,CROSS+2.638)
GATE=(10.,-24.)


@lru_cache(maxsize=1)
def outline():
    return sh.orient_polygons(sh.Polygon(chaikin(POINTS,3,True)))


def perimeter(inset=0.,step=1.632):
    rim=sh.orient_polygons(outline().buffer(-inset,quad_segs=3)).exterior
    n=round(rim.length/step)
    if n%2:n+=1
    return [rim.interpolate(i/n,normalized=True).coords[0] for i in range(n)]


def openings(loop):
    # Double doors at the front, rear and west on the inner glass line.
    doors=[(GATE[0],89.5),(GATE[1],170.),(-49.5,106.)]
    def best(x,y):
        return min(range(len(loop)),key=lambda j:hypot(loop[j][0]-x,loop[j][1]-y))
    return [best(*pt) for pt in doors]


def landings():
    for i,(a,b) in enumerate(zip(FLOORS,FLOORS[1:])):
        mid=(a+b)/2.
        yield i,a,mid,b


def water():
    points=[(19.529,98.266),(25.94,97.655),(33.201,99.6),(34.526,103.845),
            (31.22,108.963),(38.127,112.437),(38.78,117.3),(31.662,120.76),
            (30.961,125.51),(27.717,127.92),(21.274,126.224),(18.291,118.485),
            (16.762,103.916)]
    return sh.Polygon(chaikin(points,3,True))
