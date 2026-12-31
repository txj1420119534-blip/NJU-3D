"""Jinling Avenue at Yun Lake and the forecourt between houses 26–29.

Metres on the local avenue grid. The approach keeps both tie tangents.
Road sides in the school tour and way 89782168 constrain this curve.
Through width, service access and elevation profile are estimates.
"""
import shapely as sh

import yun as u

JINLING=[
    (-655.+16./47.,110.),(-655.+19./47.,113.),(-654.118,117.514),
    (-653.184,122.154),(-651.403,129.635),(-648.337,140.708),
    (-645.242,150.771),(-641.058,162.328),(-635.934,174.582),
    (-631.285,184.78),(-626.51,194.199),(-620.845,204.69),
    (-615.442,213.451),(-610.372,220.019),(-604.53,226.471),
    (-597.105,232.54),(-589.163,238.242),(-580.921,243.97),
    (-573.46,249.021),(-566.781,252.532),
    (-559.,259.-9.*70./205.),(-550.,259.)]
WIDTH=11.
OFFSET=.077
COURT=.082
WALK=.091
CROSS_Y=173.067
PITCH=.00456
WIDTH_IN=6.227
BAY_Y=2.465
BAY_EDGE=3.831
TWIN_X=-714.098
MARGIN=2.78
HUT=(-662.314,181.213,6.242,3.897)
BLUE=(-657.354,156.158,4.252,11.831,5.692)
STORE=(-778.64,177.018,10.892,17.632,5.953)
REAR=(-779.826,253.21,10.342,19.686,6.48)
BAYS=[(-765.543,-747.39,-1),(-741.84,-722.687,-1),(-756.124,-749.601,1),
      (-740.32,-721.253,1),(-707.174,-688.242,1),(-679.26,-672.791,1),
      (-706.968,-694.433,-1),(-679.63,-667.338,-1)]

# Station along the curve, offset toward its outer edge, colour.
# Stopped in the university panorama. No schedule or access implied.
COACHES=[(13.623,6.317,"coach_green"),(38.585,6.354,"coach_ivory")]


def yn(x):
    return CROSS_Y-PITCH*(x+714.)


def district():
    """Existing way near the north fields, with an extended grade tie."""
    return sh.LineString([*JINLING,(-454.,259.+96.*70./205.)])


def side(dist,offset,chord=.381):
    """East/southeast is positive. Yaw measured CCW from a local +Y nose."""
    from math import atan2,cos,sin
    line=sh.LineString(JINLING)
    a,b=(line.interpolate(t) for t in (dist-chord,dist+chord))
    q=line.interpolate(dist)
    angle=atan2(a.x-b.x,b.y-a.y)
    return q.x+offset*cos(angle),q.y+offset*sin(angle),angle


def pocket():
    ts=[(2.027,5.301),(4.158,6.681),(6.348,7.922),(8.23,8.263),
        (12.196,8.296),(17.439,8.296),(21.736,8.316),(28.097,8.351),
        (31.942,8.384),(37.105,8.383),(42.543,8.381),(47.377,8.391),
        (50.301,7.948),(54.037,5.301)]
    return sh.Polygon([side(d,w)[:2] for d,w in ts]+[side(d,4.802)[:2] for d,w in ts[::-1]])


def court():
    return sh.LineString([(x,yn(x)) for x in (-769.62,-761.,TWIN_X,-677.,-635.88)])


def north():
    return sh.LineString([(-781.082,218.531),(-773.706,218.663),
                          (TWIN_X,218.279),(-692.157,218.192),
                          (-685.465,218.112),(-671.457,217.643),
                          (-659.23,216.992),(-647.959,215.932),
                          (-636.263,214.546),(-624.161,212.543),(-615.884,211.92)])


def corridor():
    return sh.LineString([(TWIN_X,yn(TWIN_X)),(TWIN_X,202.21),(TWIN_X,218.279)])


def spur():
    return sh.LineString([(-781.082,218.531),(-782.043,222.038),(-784.248,230.03),
                          (-788.122,239.76),(-788.378,257.893),(-788.442,267.89)])


def garden():
    return sh.LineString([(-698.451,218.22),(-698.984,239.284),(-699.872,257.943),
                          (-702.994,281.762),(-705.415,314.016)])


def join():
    return sh.LineString([(-647.94,142.38),(-642.118,138.831),(-627.826,129.617)])


def portal(num):
    """Predicted opening centre, and inward normal."""
    import math
    direction=1 if num>=28 else -1
    start=u.world(num,u.entry(num),u.GARDEN if num>=28 else u.BACK-.153)
    return (*start,-math.sin(u.AZ)*direction,math.cos(u.AZ)*direction)


def grade(site,ramp):
    """Smooth the dip south of 26 and a bump north of the bend.

    Preserve the hospital, established ball courts and crest of the
    wooded hill. Grade over the local DEM, before surfacing the roads.
    """
    import numpy as np
    import net_site
    route=district()
    use=(site.xx>=-680.)&(site.xx<=-450.)&(site.yy>=101.)&(site.yy<=307.)
    x,y,z=site.xx[use],site.yy[use],site.zz[use]
    pts=sh.points(x,y)
    pos=sh.line_locate_point(route,pts)
    d=sh.distance(pts,route)
    lift=ramp((pos-2.)/29.)*.18
    high=1.17*ramp((pos-73.)/61.)
    down=1.8*ramp((pos-136.)/119.)
    target=2.6+lift+high-down
    weight=ramp((23.5-d)/11.)*ramp((y-108.)/4.)*ramp((-456.-x)/25.)
    u,v=net_site.local(x,y)
    weight*=1.-ramp((u+107.)/10.)*ramp((v+35.)/6.)
    site.zz[use]=z+(target-z)*weight

    # Along the two branches retain a smooth join to the avenue.
    use=(site.xx>=-797.)&(site.xx<=-561.)&(site.yy>=110.)&(site.yy<=332.)
    x,y,z=site.xx[use],site.yy[use],site.zz[use]
    pts=sh.points(x,y)
    d=sh.distance(pts,route)
    beside=ramp((d-6.)/6.5)

    def level(line,h,w,b):
        dist=sh.distance(pts,line)
        z[:]+=(h-z)*ramp((w+b-dist)/b)*beside
    level(north(),2.78+.798*ramp((x+672.)/50.),7.8,8.8)
    level(garden(),2.78+.227*ramp((y-226.)/75.),6.4,10.8)
    # Broad low shoulder south of the revised path. Preserve the grade
    # between the clinic lane and the entrance to the parking bays.
    east=sh.LineString([*join().coords,(-619.,121.),(-583.,123.81)])
    dist=sh.distance(pts,east)
    apron=ramp((y-113.)/4.)*ramp((-567.-x)/33.)
    # Include the diagonal at (-616,136) in the 8 m preview. The
    # adjoining hillside must start beyond the triangles in the lane.
    z+=(2.78+1.587*ramp((x+642.)/60.)-z)*ramp((21.-dist)/7.8)*beside*apron
    site.zz[use]=z
