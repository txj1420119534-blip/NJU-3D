"""East service gallery of Dining Hall 15. All coordinates before insertion
are in the meal frame of dining.py, in metres. The street and the cameras
are separate from that frame and stay fixed throughout the comparison.
"""
import dining as d


def windows():
    import rear
    import clinic
    a,b,c,e,_=clinic.sensor_cameras()
    north=d.campus(rear.EYE["2-12"])
    south=d.campus(rear.EYE["2-11"])
    return {
        "LoadNorth":("2-12","r",north,1050,0,0,1050,801),
        "LoadFlight":("2-12","r",north,4096,2464,1363,1616,1004),
        "LoadPass":("2-12","r",north,4506,1848,1407,968,1035),
        "LoadGutter":("2-12","b",north,1536,0,112,867,948),
        "LoadLane":("2-12","b",north,922,0,0,922,784),
        "LoadSouth":("2-11","l",south,948,0,0,948,741),
        "LoadSteps":("2-11","l",south,4301,746,872,995,1344),
        "LoadReturn":("2-11","b",south,1280,699,137,581,695),
        "LoadAbove":("2-17","d",d.meal_camera(d.HILL),3830,2279,1444,740,1221),
        "LoadBays":("3-13","l",e,6528,1965,4046,1281,616),
        "LoadTrees":("3-11","b",b,7572,5256,3748,833,592),
        "LoadEast":("3-05","l",a,8448,713,5318,1078,613),
        "LoadTop":("3","b",c,8448,6358,4424,970,714),
    }


# Refit from the two opposing eaves and the intermediate north and south
# returns. Kept separate from dining.py so its P25 solve stays repeatable.
WEST,EAST,SPAN,CROWN=43.637884,54.781896,9.139188,19.770734
LINTEL,GLASS,LOW,HIGH,POST=14.690512,8.189433,16.574012,17.924171,4.404799
SILL,HEAD,LEVEL,SOFFIT=11.674797,14.619703,1.775611,5.643010
BAYS=((-28.54,-26.39,3),(-25.72,-21.45,6),(-20.72,-17.56,4),
      (-16.91,-13.65,4),(-12.94,-10.18,4),(10.5,12.86,3),(13.52,17.29,5),
      (17.83,20.67,4),(21.49,25.,5),(25.58,28.54,4))
LEVELS=((2.464,5.458),(6.783,9.736),(SILL,HEAD))
ROAD=.326
RAMP_TOE=21.092
EDGE=54.316
# A reinforced cheek on the north. The narrower throat at the jamb
# continues directly to the landing. The stairs on the south are inferred.
CLEAR=EAST-.673
ARCH=SPAN-.663
LAND=2.144
GRATES=((55.65,5.35),(55.63,9.79),(55.61,12.84),(55.6,14.78),
        (55.59,16.32),(55.58,18.30),(55.57,20.17))


# Axis 0 increases eastwards. Axis 1 increases northwards. Distance along
# the flight is signed here to keep the controls in the surveyed frame.
# Entries give across-centre, total width, toe, signed run, risers,
# back of landing, apron height and landing height after the axis flag.
TRUCK=(1,39.877,7.048,-35.048,.328,12,-d.HALF,ROAD,2.113)
SOUTH=(0,-27.531,2.79,55.742,-.279,12,d.DEPTH,ROAD,2.184)
NORTH=(0,30.578,2.414,49.478,-.281,12,44.212,ROAD,LAND)
CAFE=(1,16.203,8.034,34.974,-.326,11,d.HALF,0.,1.847)
GALLERY=(1,(d.DEPTH+EDGE)*.5,EDGE-d.DEPTH,-12.476,.315,10,-SPAN,ROAD,LEVEL)
FLIGHTS=(TRUCK,SOUTH,NORTH,CAFE,GALLERY)
# Ground-level data only. Do not offer the plant room and balconies as
# public rooms. A ramp and a separate flight lead to the service doors.
RAMP=(1,(d.DEPTH+EDGE)*.5,EDGE-d.DEPTH,RAMP_TOE,SPAN-RAMP_TOE,0,SPAN,ROAD,LEVEL)
PORCH=(1,(d.DEPTH+EDGE)*.5,EDGE-d.DEPTH,-SPAN,2.*SPAN,0,SPAN,LEVEL,LEVEL)
PROFILES=(*FLIGHTS,RAMP,PORCH)


def tread(row):
    axis,centre,width,toe,run,count,end,foot,top=row
    return toe+(count-1)*run,abs(run),(top-foot)/count


def local_level(x,y):
    for axis,centre,width,toe,run,count,end,foot,top in PROFILES:
        u,v=(y,x) if axis else (x,y)
        if abs(v-centre)>width*.5:continue
        if count:
            t=(u-toe)/run+.5
            if t<0. or (u-end)*run>0.:continue
            return foot+(top-foot)*min(1.,t/count)
        if (u-toe)*(u-end)<=0.:
            return foot+(top-foot)*(u-toe)/(end-toe)
    return None


def service_height(x,y):
    level=local_level(*d.meal_local(x,y))
    return None if level is None else d.Z+level


# Only the mouth, retaining walls and the railings are visible. The
# indistinct end of the curved well is closed. No underground circulation
# is inferred. The inner wall continues in a straight run toward the yard.
RADIUS=8.845
WELL=4.481
ORIGIN=(48.37,30.036)
FIRST=51.749
CUT=24
DROP=2.516


def curve(side):
    from math import cos,pi,sin
    r=RADIUS+side
    u,v=ORIGIN
    return [(FIRST,v+r)]+[(u-r*sin(k*pi/(2*CUT)),v+r*cos(k*pi/(2*CUT)))
                          for k in range(CUT+1)]+[(u-r,d.HALF-.06)]


def hole():
    import shapely as sh
    a=WELL*.5+.092
    return sh.Polygon(curve(a)+curve(-a)[::-1])


def void():
    import shapely as sh
    return sh.Polygon([d.meal_world(*xy) for xy in hole().exterior.coords])


def grade(s):
    """Local bench below the yard, feathered to the unmodified spine."""
    import numpy as np
    x,y=d.meal_local(s.xx,s.yy)
    def smooth(t):
        t=np.clip(t,0.,1.)
        return t*t*(3.-2.*t)
    # The two vehicle lanes at the outer edges keep their own levels.
    blend=smooth((x-3.)/4.)*smooth((57.59-x)/4.)
    blend*=smooth((y+41.606)/4.435)*smooth((46.599-y)/5.228)
    h=d.Z-.089+smooth((x-21.09)/12.872)*(ROAD+.007)
    s.zz+=blend*(h-s.zz)


def cameras(c):
    base=ROAD+1.66
    def shot(key,name,xy,at,f=22.):
        c.camera("Supply"+key,"第十五食堂 · "+name,d.meal_world(*xy),d.meal_world(*at),f)
    shot("North","由北向南望东廊",(56.219,41.514,base),(52.101,15.396,6.991),24.)
    shot("South","由南向北望东廊",(58.314,-40.067,base),(52.886,-13.508,5.663),23.)
    shot("Ramp","北坡口",(53.468,25.563,base),(52.889,8.745,3.454),24.5)
    shot("Rise","坡道上行",(53.014,15.321,3.02),(52.713,5.716,3.624),19.)
    shot("Bay","廊下北望",(52.903,-6.873,LEVEL+1.66),(52.839,7.09,2.998),21.4)
    shot("Pass","向南下楼",(52.923,3.233,LEVEL+1.66),(52.723,-8.716,2.864),19.)
    shot("Return","南侧廊梯",(53.704,-16.118,base),(52.365,-8.219,2.812),20.)
    shot("SouthDoor","东南转角梯",(57.67,-30.972,base),(51.883,-27.688,2.87),19.)
    shot("Truck","南面宽梯",(39.428,-41.256,base),(39.51,-29.465,4.71),20.2)
    shot("Niche","北面窄梯",(53.118,35.687,base),(45.61,30.11,2.851),23.2)
    shot("Upper","窄梯平台",(45.503,30.754,LAND+1.66),(44.713,29.315,3.46),18.45)
    shot("Cable","北侧雨篷",(22.931,40.168,1.683),(15.711,30.449,5.977),19.27)
    shot("Lower","弯墙内侧",(53.332,39.577,base),(41.716,36.866,.794),21.)
    shot("Curve","弯墙外侧",(34.176,41.684,base),(44.266,34.273,2.78),21.34)
    shot("Grille","西北角格栅",(6.477,40.802,1.66),(2.876,33.333,.986),22.52)
    shot("Red","退廊与白柱",(66.238,-4.211,10.679),(53.149,.487,9.747),10.162)
    shot("High","水箱与条窗",(62.063,36.78,28.103),(48.411,13.738,17.42),24.7)
    shot("Plan","四面出入口",(26.006,4.653,82.554),(26.006,5.215,.431),17.62)
