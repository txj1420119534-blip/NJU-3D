"""Two transverse links in Nanyong, in local metres from the north threshold.

A28 and M2 set the two stations. A19 and G08 resolve the deck levels.
The surface photographs are never required at runtime.
"""
from math import cos, sin, radians, tan
from geometry import wing

NORTH, SOUTH = 40.94, 112.1
LEFT, RIGHT = -13.24, 10.19
HALF, SOFFIT, PARAPET = 1.87, .304, 4.803
REVEAL, PITCH = .475, 1.44
LINKS = ((-NORTH, 3), (-SOUTH, 3))
# azimuth from +x, elevation, focal px, centre px
VIEWS = [
    ('A19','LinkA19',(1014,796),(-1.40854,-137.87498,5.66351,89.87338,.00036,561.60775,491.30163,700.03539)),
    ('G08','LinkG08',(1070,713),(12.69183,192.53981,26.71668,-92.7847,.48174,1444.56216,532.47732,366.6818)),
]
# Pre-iteration gates stay frozen for exact before/after pairs.
FIXED = [
    ('A19','LinkShift',(1014,796),(-1.88443,-138.17533,5.9492,89.87117,.00047,594.38193,492.32437,701.2053)),
    ('G08','LinkFifty',(1070,713),(3.80761,191.86226,27.32009,-90.43813,.30254,1444.37641,534.65212,365.78163)),
]


def point(x,y,z):
    return *wing(x,y),z


def gates(s,views):
    for ref,key,(w,h),(x,y,z,a,e,f,u,v) in views:
        a,e=radians(a),radians(e)
        s.camera(key,'南雍楼 · 实景复核 '+ref,point(x,y,z),
                 point(x+20*cos(a),y+20*sin(a),z+20*tan(e)),
                 f*36/w,offset=(u/w-.5,(v-h/2)/w))
        s.meta.setdefault('photo_gates',{})[key]=[w,h]


def views(s):
    gates(s,VIEWS+FIXED)
    for key,label,p,q,lens in [
        ('LinkSide','连桥 · 自山脊北侧南望',(-2.51,-21.84,11.702),(-3.601,-54.986,16.123),21.62),
        ('LinkPorch','连桥 · 北桥下方',(-4.251,-35.139,11.932),(-2.436,-57.09,16.2),17.718),
        ('LinkTop','连桥 · 南北端与草坡',(-42.5,-140.53,80.12),(-3.01,-73.59,9.18),29.16),
        ('LinkGarden','连桥 · 草坡曲径',(-3.21,-124.42,6.951),(-3.47,-92.35,11.249),20.42),
        ('LinkBack','连桥 · 向运动场',(-3.137,-89.94,10.79),(-2.01,-118.41,12.89),18.651),
        ('LinkGable','连桥 · 南玻璃高墙逆光',(-6.51,-137.92,6.553),(10.11,-125.81,13.39),16.66),
        ('LinkNorth','北桥 · 回望西廊',(6.52,-40.72,15.443),(-12.08,-41.34,15.419),21.3),
        ('LinkSouth','南桥 · 西廊往东',(-8.19,-112.43,15.42),(12.,-111.911,15.52),21.33),
        ('LinkDrop','南桥 · 俯看天窗',(-3.53,-112.16,15.416),(-2.513,-123.76,6.622),18.8),
        ('SpineLong','东翼 · 五层南望',(14.382,-59.42,19.707),(14.231,-90.22,19.72),22.9),
        ('SpineNorth','东翼 · 北侧端景',(14.392,-42.11,19.684),(14.82,-18.32,19.78),21.3),
        ('SpineSouth','东翼 · 南侧端景',(13.576,-126.229,19.69),(13.917,-146.36,19.2),20.1),
        ('EastReflect','东翼 · 南端山墙',(4.91,-160.525,2.04),(20.45,-134.38,12.79),17.67),
        ('EastFloor','东翼 · 五层梯厅',(23.92,-108.42,19.695),(20.6,-110.25,19.61),18.5),
        ('RidgeAbove','东翼 · 全长采光面',(-31.27,-165.31,39.64),(5.51,-97.748,9.71),30.54),
        ('NanyongTerrace','南雍楼 · 四层外廊',(-20.188,-117.471,15.412),(-11.83,-108.63,15.316),20.1)]:
        s.camera(key,label,point(*p),point(*q),lens)
