"""East field in Nanyong metres. Only the field rotates within this grid."""
from math import radians
from geometry import AXIS,wing,rotate
from link_frame import point,gates

CX,CD=-4.021409,258.75424
TURN=radians(4.337787)
HEADING=AXIS-TURN
MAST=(40.724,173.451)
ADJUSTED=[('V127 · 跑道','LaneV127',(1920,1080),
           (46.33349,-219.8751,1.482127,114.52456,6.085298,1182.59289,976.7183,542.54163))]


def ground(x,y,z=0.):
    a,b=rotate(x,y,-TURN)
    return CX+a,-CD+b,z


def to_field(x,d):
    return rotate(x-CX,CD-d,TURN)


def field(s,key,label,**kw):
    return s.part('06_sport','lane_'+key,'东区运动场 | '+label,(*wing(CX,-CD),0.),HEADING,
                  tags=(33,),**kw)


def views(s):
    gates(s,ADJUSTED)
    for key,label,p,q,f in [
            ('LaneFly','由上看走向',(-12.,-282.,230.),(0.,-227.,0.),24.13),
            ('LaneNorth','看台和起跑线',(-47.934,-186.241,4.347),(5.,-166.22,5.234),16.38),
            ('LaneGround','球门和跳远区',(16.41,-191.23,1.594),(-7.16,-215.11,1.489),21.038),
            ('LaneCurve','东北弯道低视点',(43.272,-205.138,.809),(20.22,-162.,5.47),22.17),
            ('LaneEntry','林带内侧看向宽阶',(-34.42,-187.441,1.547),(-3.117,-157.38,4.252),19.37),
            ('LaneTrees','东侧树阵',(53.663,-200.004,1.541),(41.02,-168.57,6.78),21.951),
            ('LaneEdge','跑道排水口',(42.235,-195.982,.452),(37.245,-193.49,.055),28.133),
            ('LaneField','足球中圈',(1.54,-256.672,1.611),(-7.16,-175.19,9.68),36.17),
            ('LaneWest','西侧小看台',(-28.364,-232.,1.572),(-55.83,-257.91,2.123),24.488),
            ('LaneAisle','看台起步',(-44.792,-263.83,1.54),(-56.83,-265.02,2.662),19.91),
            ('LaneEast','临山一侧看向东南',(-62.11,-231.424,5.65),(13.49,-277.41,6.091),24.93),
            ('LaneSouth','场地南端看主楼',(-7.62,-343.32,1.553),(-1.4,-149.33,14.87),48.68)]:
        s.camera(key,'东区运动场 · '+label,point(*p),point(*q),f)
