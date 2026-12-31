"""Pavement controls at the lower stairs. Axes follow Central Avenue.

Ground picks and holdouts are in avenue_observe. A strip needs two
coordinates for its heading. Explicitly store both ends of each row so
the sheltered parking to the north can follow its own verge.
"""
from typing import NamedTuple


class Row(NamedTuple):
    name:str
    start:tuple
    end:tuple
    side:int
    depth:float
    count:int

    def point(self,index,reach=0.):
        from math import hypot
        a,b=self.start
        x,y=self.end
        n=hypot(x-a,y-b)
        # Choose the perpendicular pointing away from the road.
        c=(1. if y>b else -1.)*self.side
        return (a+(x-a)*index/self.count+c*(y-b)/n*reach,
                b+(y-b)*index/self.count-c*(x-a)/n*reach)


WEST=Row("west",(-7.971,-278.284),(-8.253,-299.716),-1,4.794,9)
EAST=Row("east",(9.936,-281.655),(9.894,-315.516),1,4.607,14)
SIDE=Row("parallel",(-3.844,-245.953),(-3.638,-230.327),-1,2.193,3)
FAR=Row("farParallel",(-3.551,-219.045),(-3.318,-208.681),-1,2.193,2)
ROWS=(WEST,EAST,SIDE,FAR)
PARALLEL=(SIDE,FAR)

# Pavement sawcuts in teaching coordinates (east, north). The dark
# roughened repair is visible looking down, west, north and south.
PATCH=(82.829,90.371,-6.841,2.258)
# Street lids, grate. The more distant pair is on the Yuhui slope.
LIDS=((-7.274,-255.731,.293),)
# The central eastern cover, at (12.138,-256.107) in campus axes,
# already lies on the inclined shoulder of the arcade.
EAST_LIDS=((97.40333,12.43635,.292),(102.247,12.996,.338),(102.604,-8.236,.337))
GRATE=(100.125,-5.073)
BAND=(101.939,103.586,-6.034)
TILES=(72.753,75.454,79.201,82.829,86.517,90.371,94.017,97.573,100.119)

# Toward South Gate, from the inner dividers in 1_b. End counts are
# estimates. The last few lines all but disappear in the distance.
SOUTH_W=Row("southWest",(-8.546,-320.665),(-10.081,-377.164),-1,4.87,22)
SOUTH_E=Row("southEast",(9.912,-317.841),(9.908,-374.341),1,4.712,22)
SOUTH=(SOUTH_W,SOUTH_E)

# Cross-slab behind the T, with a short narrower glazed joint.
JOINT=(-316.621,-314.587)
HATCH=(3.644,4.365)

# South to north, avenue axes. Junction flares from 1_b and the pair
# of wedge lamps in 1-14. The curb stops on either side of the tee.
SOUTH_TURN=((-13.813,-320.89),(-14.272,-319.167),(-15.294,-317.972),
            (-17.829,-316.955),(-21.454,-316.159),(-28.422,-315.612),(-36.37,-315.151))
NORTH_TURN=((-36.37,-307.318),(-29.72,-306.555),(-24.773,-305.954),
            (-20.705,-305.052),(-17.082,-303.852),(-14.951,-302.618),
            (-13.841,-301.134),(-13.463,-299.716))
EXIT=((-15.394,-382.5),(-15.198,-377.641),SOUTH_TURN[0])
ENTRY=((15.031,-382.5),(14.811,-375.41),(14.786,-317.843),(14.71,-295.818),(14.84,-280.844))
# West of the axis the lawn curves around the parallel bays.
NORTHWEST=((-12.434,-256.453),(-12.426,-250.618),(-11.276,-250.54),
           (-9.741,-250.357),(-8.418,-249.86),(-7.198,-248.936),
           (-6.598,-247.996),(-6.213,-246.908),(-6.145,-245.955),
           (-5.94,-230.322),(-5.86,-220.223),(-5.719,-209.711),
           (-6.217,-204.955),(-9.48,-198.61),(-12.675,-192.))
# The sheltered road in front of Yuhui runs up the lower incline of
# the two visible approaches. These two coordinates use Yuhui axes.
SOUTH_LIP=-12.346
ISLAND_EDGE=100.719
NORTH_LIP=16.51
HEIGHT=.086606
LEVEL=.098


def renew(group,x,y):
    # The provisional poles and cars would land in the cross-slab or
    # across the white lines. Retain unrelated people and lawn trees.
    if group in ("lighting","bikes","cars","walkers"):
        return -21.2<x<19.2 and -383.14<y<-197.36
    if group in ("grove","garden","copse"):
        return ((-21.15<x<21.46 and -383.14<y<-299.21) or
                (-16.25<x<22.1 and -299.21<=y<-197.36))
    return False
