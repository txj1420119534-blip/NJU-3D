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


# Measured on the inner kerb in 3-11_b. Gradually return from the
# straight at the dorm to the eastern pavement edge of Xishan Road.
INNER=[(-462.598,125.802),(-464.289,126.094),(-466.464,126.035),
       (-468.224,125.704),(-470.064,125.353),(-472.021,124.519),
       (-473.847,123.422),(-476.239,121.604),(-478.262,119.703)]
WHITE=[(-461.144,124.791),(-461.871,125.643),(-463.157,126.134),
       (-465.154,126.449),(-466.891,126.308),(-468.782,126.004),
       (-470.013,125.738)]


def turn():
    import shapely as sh
    return sh.Polygon([*INNER,(-481.395,119.719),(-481.151,129.253),
                       (-465.21,128.762),(-462.291,126.693)])


def infill():
    import shapely as sh
    import banks,sentry_site
    main=sh.LineString(banks.LINE).buffer(banks.WIDTH*.5)
    west=sh.LineString(sentry_site.WAY).buffer(sentry_site.WIDTH*.5)
    return turn().difference(main.union(west))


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
    turnpath=[(-480.62,113.91),(-480.068,118.043),(-479.102,120.873),(-477.124,123.073),
              (-474.626,124.846),(-471.526,126.134),(-468.248,127.199),(-465.462,127.633),
              (-462.336,127.383),(-460.606,126.978),(-459.428,126.351),(-458.739,125.629)]
    yield "BankElevenTurn","西山路 · 沿弧形路缘折入十一舍",1.229,turnpath+enter11(0,1)[:5]
