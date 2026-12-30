"""West branch of the dormitory ring and the sunken garden.

Aerial curb positions are optical estimates in campus coordinates.
South entry station 3-06 is reported by upper_fit. See palm_fit.py
for the lawn edge, recovered palms and the roof of the substation.
"""
from math import cos,radians,sin
from functools import lru_cache
import lixing as l

KEY="palmwalk"
NAME="力行馆西路"
ROAD=4.462
FALL=.089
UP=l.WEST-.005
REAR=l.crossing(-425.437)
LINE=((-390.548,-7.357),(-393.41,-5.919),(-397.578,-5.533),
      (-402.343,-5.326),(-403.682,-5.194),(-405.923,-4.503),
      (-407.863,-2.602),(-421.354,10.889),(-424.828,14.502),(-426.274,16.734),
      (-426.856,19.278),(-426.971,24.17),(-427.252,36.065),
      (-428.149,49.321),(-428.439,55.471),(-428.307,63.793),(-427.771,69.285),
      (-425.76,86.274),(-425.671,98.454),(-425.552,112.123),REAR)
# Vertical alignment along the long northern section. Draped onto
# the existing ring at both ends. The raised centre sits on fill.
RIDGE=((6.5,3.069),(10.93,3.164),(16.48,3.528),(24.15,3.957),(36.,4.118),
       (45.2,UP),(59.76,UP),(69.24,4.156),(77.38,4.077),(85.,3.816),
       (105.,1.434),(112.,.473),(120.,-.368))
PALMS=((-397.438,-2.508,2.616,7.81),(-402.27,-2.244,2.609,7.98),
       (-407.412,1.227,2.823,8.238),(-411.193,4.975,2.854,8.721),
       (-414.858,9.109,2.915,8.838),(-418.695,13.037,2.978,9.249))
UNIT=(-381.43731,8.56673,8.22291,19.18066,7.85387,-2.09722)
CAP=2.421
ANGLE=radians(UNIT[5])


def station(u,v,z=None):
    x,y=UNIT[:2]
    pt=x+u*cos(ANGLE)-v*sin(ANGLE),y+u*sin(ANGLE)+v*cos(ANGLE)
    return pt if z is None else (*pt,z)


@lru_cache(maxsize=1)
def road():
    from shapely import LineString
    return LineString(LINE).buffer(ROAD*.5,cap_style="flat")


def openings():
    """Connection to the west road and to the low terrace."""
    from shapely import Point,Polygon
    return Point(REAR).buffer(4.38).union(Point(LINE[0]).buffer(4.937)).union(
        Polygon([l.world(u,v) for u,v in ((25.98,l.LOW_Y-.55),(37.,l.LOW_Y-.55),
                                         (37.,-15.731),(25.98,-15.731))]))


def grade(s):
    """Only cut under the pavement. Preserve the gable and porch levels."""
    import numpy as np
    def mix(t):
        q=np.clip(t,0.,1.)
        return q*q*(3.-2.*q)
    # A shallow, almost level lawn at the very foot of the steps.
    # Stay just below the stone on both grid resolutions.
    mask=(s.xx>=-426.)&(s.xx<=-392.)&(s.yy>=16.)&(s.yy<=56.)
    x,y=s.xx[mask],s.yy[mask]
    z=s.zz[mask]
    w=mix((y-15.81)/20.)*mix((57.95-y)/7.)*mix((x+424.17)/5.62)
    z+=w*(2.029-.00023*(x+409.)-.0007*(y-45.)-z)
    # The two triangles containing the lawn edge must stay below
    # both intersecting flights. Include the far node on the 8 m grid.
    band=(x>=-424.)&(y>=44.)&(y<=56.)
    z[band]=l.LOWER-.020
    s.zz[mask]=z
    # The 8 m terrain interpolated the edge of a 5 m shelf through
    # the road at the descent. Keep the north end of the ring unchanged.
    left=-432.
    right=-416. if s.step==8 else -420.
    k=(s.xx>=left)&(s.xx<=right)&(s.yy>11.)&(s.yy<120.)
    x,y=s.xx[k],s.yy[k]
    top=np.interp(y,*zip(*RIDGE))-.172
    z=np.minimum(s.zz[k],top)
    # Retain earth at the east return of 11. The road is on the
    # lower side. Its carriageway must clear this bank on both grids.
    shoulder=(x==-432.)&(y>=80.)
    z[shoulder]=s.zz[k][shoulder]
    if s.step==8:
        # The west corner and first riser lie in the same grid cell.
        z[(x==-424.)&(y>=48.)&(y<=56.)]=l.LOWER-.020
        z[shoulder]=np.minimum(z[shoulder],np.interp(y[shoulder],
                               [80.,96.,104.,112.],[4.16,3.884,2.996,1.181]))
        edge=(x==-424.)&(y>=88.)
        z[edge]=np.interp(y[edge],[88.,96.,104.,112.],[3.144,1.481,-.345,-.946])
    s.zz[k]=z


def walks():
    # Reach the terrace from the inner court, then cross the western
    # rises. The road turns behind the main dormitory group.
    west=[(-394.819,-6.142),*LINE[2:12],(-426.685,31.001),LINE[12],
          (-426.629,44.977),(-426.569,48.871),(-426.391,49.466),(-425.896,49.887),
          l.world(-2.445,-18.639),l.world(2.201,-18.633),l.world(5.76,-18.619),
          l.world(7.496,-18.589),l.world(8.396,-18.354),l.world(8.853,-17.806),
          l.world(8.961,-17.292)]
    rim=[(-427.297,47.537),*LINE[13:-1],(-425.478,119.659),(-425.201,121.875),
         (-424.646,122.776),(-423.791,123.104),(-422.873,122.684),*l.BACK[7:10]]
    low=[(-387.5,6.804),(-387.326,18.221),(-387.008,32.216),(-386.798,44.667),
         (-386.947,47.495),(-387.364,48.736),(-388.288,49.683),
         (-389.661,50.244),l.world(29.757,-18.064),l.world(24.798,-18.068),
         l.world(18.644,-18.045),l.world(12.117,-18.022),l.world(7.346,-18.044)]
    return [("PalmWay","原八食堂 · 棕榈斜路到力行馆西台阶",1.175,west),
            ("PalmRidge","九舍路口沿十舍、十一舍东侧下坡",1.316,rim),
            ("PalmEast","站房前树荫道经东侧路口到力行馆",1.276,low)]


def height(grid,x,y,street):
    import student_entries
    z=l.height(*l.local(x,y))
    if z is not None:return z
    if grid is not None:
        h=student_entries.height(grid,x,y)
        if h is not None:return h
    return street+.012


def gaze(key,x,y,z,u,v,h,d,blend):
    if key=="PalmWay":
        turn=blend(y,36.,49.)*blend(x,-420.,-426.)
        return u,v,h+.238-.654*turn
    if key=="PalmEast":
        turn=blend(y,25.,45.)*blend(x,-404.,-393.)
        return u-1.746*turn,v,h+.124+.693*turn
    return u,v,h+.039
