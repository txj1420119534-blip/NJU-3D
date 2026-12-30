"""Two tram stops in the common campus grid. © OpenStreetMap contributors.

See survey/tram.json and survey/NOTICE.txt. Distinguish the station nodes,
edge lines and track centre lines. Platforms do not share a common width.
"""
import json
from math import atan2
import numpy as np
from geometry import rotate,AXIS,wing,SURVEY

RAW=json.loads((SURVEY/'tram.json').read_text())
PLACES={int(i):p['p'][0] for i,p in RAW['nodes'].items()}
WAYS={int(i):np.array(p['p']) for i,p in RAW['ways'].items()}
LINES={49:(566662578,566662591),50:(1216030147,1216030149)}
ROADS={49:(97414915,24451029),50:(1216030143,1216030141)}
NAMES={49:'南京大学南',50:'南京大学东'}
NODE={49:13592799618,50:11266918127}
Q=np.subtract(PLACES[13592799618],np.mean([PLACES[7457815131],PLACES[7457815132]],axis=0))
ANGLE={49:atan2(Q[1],Q[0]),50:AXIS}
ORIGIN={49:PLACES[13592799618],50:wing(155.,60.46)}


def local(i,points):
    return np.stack(rotate(*np.moveaxis(np.subtract(points,ORIGIN[i]),-1,0),-ANGLE[i]),axis=-1)


def place(i,x,y):
    X,Y=rotate(x,y,ANGLE[i])
    a,b=ORIGIN[i]
    return X+a,Y+b


def trace(i,key):
    P=local(i,WAYS[key])
    if P[-1,0]<P[0,0]:P=P[::-1]
    assert (np.diff(P[:,0])>0.).all()
    return P


def views(s):
    for i,key,title,a,b,lens in [
        (50,'StationEnd','东门桥上空',(63.,-98.,86.),(-24.,.27,1.22),29.1),
        (50,'StationEast','2 号线站台',(-40.91,-11.47,2.61),(-4.82,.327,1.611),31.4),
        (50,'StationPath','沿站台回望校园',(11.23,1.722,1.984),(-33.74,.926,3.27),23.2),
        (50,'StationFace','站台端部',(-28.78,.0,1.639),(.0,.4,2.781),24.11),
        (50,'StationName','南京大学东站牌',(-9.35,-9.46,2.92),(-8.69,-2.58,3.26),44.68),
        (49,'StationBoard','南京大学南站牌',(-4.17,7.96,2.25),(-4.92,1.15,3.),47.61),
        (50,'TrackJoin','岔道接缝',(38.118,-2.442,1.342),(41.541,-.612,.068),34.15),
        (50,'Points','渡线与尽端',(74.87,-14.227,18.154),(43.,-.911,.054),31.16),
        (50,'StationStreet','从东门向东',(-76.51,-2.82,1.611),(-16.12,.411,1.738),44.51),
        (50,'StationPier','东口步行桥',(-49.65,12.22,5.742),(-96.,.48,3.625),25.83),
        (50,'StationTurn','转向东门',(-23.621,.37,1.873),(-99.,-2.718,3.41),32.21),
        (49,'StationSouth','1 号线站台',(-37.21,12.64,2.701),(-4.14,.12,1.923),30.634),
        (49,'StationWalk','太湖大道过街',(-34.4,13.92,1.652),(-8.,.17,2.01),31.7),
        (49,'StationCanopy','站台下',(-12.11,-.854,1.981),(15.6,-.816,2.165),21.117),
        (49,'StationLink','南侧横道上空',(-58.73,61.82,65.645),(4.,1.42,.01),32.55),
        (49,'StationRoad','太湖大道全景',(247.,-218.,153.),(143.,41.,3.545),23.17),
        (49,'StationLoop','站台至南门',(-54.,-33.,18.938),(.0,.784,.743),39.611)]:
        def point(x,y,z):return *place(i,x,y),z
        s.camera(key,'有轨电车 · '+title,point(*a),point(*b),lens)
    for i,key in [(49,'SouthStop'),(50,'EastStop')]:
        s.camera(key,'有轨电车 · '+NAMES[i]+'站俯视',(*ORIGIN[i],130.),(*ORIGIN[i],0.),36.,211.)

# Limits of the detailed corridor in the stop's longitudinal coordinate.
LIMITS={49:(-304.77,1227.84),50:(-86.212,556.54)}
GAP=.7175
HEAD=.069
STREET=.029
WALK=.041
PLATFORM=.369
ENTRY={49:-21.7,50:-24.934}
END={49:18.72,50:17.106}
RAMP={49:-15.466,50:-18.055}
CROSS=-21.712


def lane(i,key):
    P=trace(i,key)
    if i==50 and key in ROADS[50]:
        extra=trace(i,1596831407 if key==1216030143 else 1596831408)
        P=np.vstack([extra[:-1],P])
    return P


def ordinate(i,key,x):
    return np.interp(x,*lane(i,key).T)


def ends(i,key):
    P=lane(i,key)
    a,b=LIMITS[i]
    return max(a,P[0,0]),min(b,P[-1,0])


def rim(i,sign,x):
    """The two OSM edge lines bound the east island. Keep the south
    platform inside the track gap. No observed platform edge at #49."""
    key=LINES[i][int(sign<0)]
    c=ordinate(i,key,x)
    if i==49:return c-sign*1.538
    line=ordinate(i,1216030155 if sign==1 else 1216030154,x)
    return sign*np.minimum(c*sign-1.568,line*sign)


def mid(i,x):return .5*(rim(i,1,x)+rim(i,-1,x))


def level(i,x):
    return WALK+(PLATFORM-WALK)*np.clip((x-ENTRY[i])/(RAMP[i]-ENTRY[i]),0.,1.)


def south_link():
    """Land at the edge of the existing calibrated south gate plaza."""
    from south_frame import BASE
    from library_frame import CENTER
    from civic import xyz
    return local(49,xyz(CENTER,BASE[0]-18.167,BASE[1]-28.749,0.)[:2])


def width(i,a,key):
    """Half-width of each carriageway. Keep the inner kerb outside the rails."""
    sign=1 if key==ROADS[i][0] else -1
    rail=LINES[i][int(sign<0)]
    d=sign*(ordinate(i,key,a)-ordinate(i,rail,a))
    return np.clip(d-2.119,2.563,4.974 if i==49 else 3.693)


def outside(i,key,x):
    sign=1. if key==ROADS[i][0] else -1.
    return ordinate(i,key,x)+sign*(width(i,x,key)+2.22)
