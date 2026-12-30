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
# Projected at the estimated trim height. The pointed tips and shaded
# eastern bed are approximate. Key stations are in palm_fit.BEDS.
GARDEN="palmcourt"
# Centre x, northing, clipped width.
TRIMS=(
    ((-404.484,37.832,1.14),(-404.518,35.119,1.813),(-404.475,33.608,1.49),
     (-404.117,32.134,2.427),(-404.178,29.733,4.557),(-404.518,27.315,5.857),
     (-404.651,24.163,5.061),(-404.949,22.741,5.002),(-405.134,19.649,4.98),
     (-405.533,16.925,3.467),(-405.867,13.446,1.856),(-405.862,11.012,1.391),
     (-405.361,7.187,1.587)),
    ((-410.008,37.924,.509),(-409.352,34.289,1.192),(-410.201,31.185,1.509),
     (-411.483,28.216,1.124)),
    ((-411.907,18.278,1.419),(-411.271,16.016,1.622),(-411.033,13.952,1.371),
     (-411.538,11.342,1.135)),
    ((-395.762,37.745,1.537),(-396.153,34.828,2.099),(-397.232,31.656,1.745),
     (-396.276,28.174,1.297)),
    ((-398.748,17.117,1.284),(-398.602,14.631,1.512),(-398.685,11.803,1.637),
     (-398.727,8.707,.941)))
# Tree silhouettes at the feet of the buttresses in 3-01, and
# between the utility building and the road in 3-06.
BUSHES=((-416.112,40.219,.593),(-416.471,33.287,.784),
        (-417.289,29.746,.897),(-417.279,21.773,.804),(-411.441,23.535,.391),
        (-394.742,33.893,.791),(-394.885,28.964,.729),(-394.782,21.902,.741),
        (-394.923,10.108,.642),(-395.122,3.721,.584),(-415.584,14.747,.724))
SCREEN=((-382.489,61.522),(-382.307,56.16),(-382.239,52.045),(-382.267,46.877),
        (-382.478,42.478),(-382.628,36.52),(-382.711,30.34),
        (-385.251,25.428),(-385.351,19.575),(-385.269,14.705),(-385.214,7.62))
# The three tall trunks are obscured in 3-13, bracketed by the
# exposed corner of the adjoining roof and the eastern wall of 9.
STREET=((-430.172,21.35,1.117),(-430.359,25.88,1.124),(-430.541,30.917,1.15),
         (-430.754,35.714,1.069),(-431.085,39.249,1.076),(-431.351,43.628,1.204),
         (-431.828,47.331,1.004),(-432.382,59.34,1.105),
         (-383.365,-14.574,1.048),(-384.305,-17.73,.887),
         (-382.211,-7.196,1.048),(-379.596,2.689,.926))
# Near the rocks, behind the north return and along the slope towards
# 7. The winter obliques indicate a mixed clump, not individual sizes.
# Type 0/1 low, 2/3 rounded, 4 high fork.
COPSE=((-382.344,-6.306,1.137,0),(-380.634,-3.437,1.178,1),
       (-378.694,-1.967,1.067,0),(-382.817,-10.493,1.114,1),
       (-378.391,-9.307,1.169,4),(-374.944,-4.536,1.256,4),
       (-369.726,1.424,.958,4),(-364.366,5.486,1.108,4),
       (-367.097,11.463,.891,3),(-366.779,19.296,.994,4),
       (-364.215,25.224,.918,4),(-370.074,32.687,.924,2),
       (-376.596,32.721,.886,3),(-381.641,34.106,.892,1))
CAP=2.421
ANGLE=radians(UNIT[5])
STATION="substation"
WINDOWS=(7.752,10.71,13.911,16.413)
DOORS=((1.535,1.894),(18.026,1.562))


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
    # Keep the wall of the station out of the interpolated southern
    # toe of the hill under block 8. Ease the shoulder of the rise
    # where it shares a triangle with the ring at preview scale.
    shelf=(s.xx>=-384.)&(s.xx<=-368.)&(s.yy>=8.)&(s.yy<=32.)
    s.zz[shelf]=np.minimum(s.zz[shelf],CAP-.094)
    if s.step==8:
        k=(s.xx==-376.)&(s.yy==40.)
        s.zz[k]=np.minimum(s.zz[k],3.551)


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
    low=[(-389.598,6.804),(-389.601,18.221),(-389.401,32.216),(-388.817,39.087),
         (-387.617,44.667),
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
