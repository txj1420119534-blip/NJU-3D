"""Two roadside rooms at the upper dorms. Metres in the avenue frame.

Corners, feet and paired barred windows are visible. Estimate one common
envelope at two independent poses, with the doorway on the east. Use the
northeastern roof corner projected to the toe as the plan origin.
"""
from math import cos,sin,radians

SURVEY=(-337.0035387,60.6918077,-.3997402,1.0050902,
        -460.269352,120.9934347,-.0598221,4.2729425,
        7.5410203,3.4023901,3.6997615,1.0232029,
        2.140582,1.1457826,.9241423,2.7049319)
ROOMS={8:SURVEY[:4],11:SURVEY[4:8]}
WIDTH,DEPTH,HEIGHT,NOTCH,FIRST,SPAN,SILL,LINTEL=SURVEY[8:]
# Keep the second bay out of the fit. Nominal 3.13 m axis interval.
PITCH=3.13


def world(i,u,v,*extra):
    x,y,ang,z=ROOMS[i]
    a=radians(ang)
    return x+u*cos(a)-v*sin(a),y+v*cos(a)+u*sin(a),*extra


KEY="hilly"
# In Y the white lines spread around the only clearly visible entrance.
# Cut both the kerb and paint over the asphalt bellmouth.
MOUTH=-458.485
SPLAY=[(-461.547,125.211),(-460.997,124.451),(-460.678,123.765),
       (-460.436,122.896),(-460.266,121.282),(-460.172,120.816),
       (-456.741,120.816),(-456.585,121.755),(-456.195,122.853),
       (-455.625,123.566),(-454.764,124.021)]


def tie():
    import shapely as sh
    return sh.Polygon([(-463.89,129.02),(-462.477,125.712),*SPLAY,
                       (-453.769,124.369),(-452.28,128.33)])


def landing():
    import shapely as sh
    import banks
    lane=sh.LineString(banks.LINE).buffer(banks.WIDTH*.5)
    # Fit the rear of the pavement under all four staircases, retain the
    # exposed lawn around the off-white room and the shelter to its west.
    deck=sh.Polygon([(-471.719,114.37),(-435.689,114.177),(-435.692,116.753),
                      (-438.411,117.686),(-438.487,121.368),(-460.142,121.263),
                      (-460.198,117.338),(-468.027,117.325),(-468.034,121.614),
                      (-474.725,121.829),(-474.718,116.351),(-471.725,116.147)])
    return deck.union(tie()).difference(lane),lane


def enter11(j,k):
    import gables as g
    import student_entries as e
    mid=e.MIDS[k]
    at=lambda v:g.place(11,j,mid,v)
    x,y=at(e.HIGH)
    u=MOUTH
    d=1. if x>u else -1.
    path=[(u,y) for y in (124.33,123.345,122.,120.528,118.395)]
    if abs(x-u)>3.53:
        path.extend([(u,117.368),(u+d*.287,116.273),(u+d*.88,115.871),
                     (u+d*1.621,115.736),((u+x)*.5,115.751),
                     (x-d*1.455,y+.226),(x-d*.722,y+.135),(x-d*.237,y-.138)])
    else:path.extend([(x+.33,y+1.25),(x+.068,y+.487)])
    path.extend([at(v) for v in (12.066,11.628,10.467,9.538,8.652,7.186,6.646)])
    return path


def walks():
    approach=[(-450.785,126.431),(-453.032,126.79),(-455.615,127.037),
              (-456.771,127.034),(-457.608,126.604),(-458.189,125.857),
              (-458.454,125.15)]
    # The clearance check continues to the sill. Hold a wider view
    # inside the loggia at the end of the public camera move.
    import gables as g
    import student_entries as e
    end=enter11(0,0)[:-2]+[g.place(11,0,e.MIDS[0],8.006)]
    yield "BankEleven","十一舍 · 从球场南路进青棚到西门廊",1.01,approach+end
    yield "BankElevenOut","十一舍 · 由东端门廊向外看球场",1.035,enter11(1,1)[::-1]+approach[::-1]
