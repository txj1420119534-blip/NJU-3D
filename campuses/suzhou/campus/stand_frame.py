"""#32, joint two-camera estimate of the stand and #30 east wing.

Metres in guide-map axes. Ground-camera x,y are relative to the
centre mark, airborne x,y to #30. See survey/standwest.py.
"""
from geometry import SCALE
from gym_frame import ORIGIN
from civic import xyz,station

FIELD=(366.,452.)
DX=(FIELD[0]-ORIGIN[0])*SCALE
AIR=(383.4332434,-1707.1715853,455.4669468,98.2420651,-18.2785405,
     9202.5928748,1919.7268046,1080.0502875,.0016948)
GRASS=(18.5100768,.1004662,1.5810401,179.9349761,.0271567,
       740.9574358,731.838197,483.6814783,-.000494)
SCREEN=(-77.038662,50.8756161,6.2690202,24.2583128)
CANOPY=(-56.6944459,-64.3214013,68.9851731,8.6506419)
STAND=(-47.55,-57.396429,62.3045641,4.2244527,23.4716447,
       40.1017217,12.9192737,2.4003836,2.9741801,.9554366)
FRONT,BACK,SPAN,DECK,INNER,OUTER,PORTAL,HEAD,SETBACK,END=STAND
COVER,REAR,LENGTH,TOP=CANOPY
X,W,B,H=SCREEN
TUNNELS=[(-OUTER,2.693),(-INNER,2.693),(0.,PORTAL),(INNER,2.693),(OUTER,2.693)]
AISLE=1.567
REAR_Y=56.724
STAIRS=7.936
ALCOVE=9.87
MEZZ=5.487
BRIDGE=59.352-DX
STRIP=6.67
HALF=1.415


def frame(s,anchor,key,label,pose,w,h,start=(0.,0.)):
    station(s,anchor,key,label,(w,h),[*pose[:6],pose[6]-start[0],pose[7]-start[1]],roll=pose[8])


def views(s):
    frame(s,FIELD,'FieldWestPhoto','看台正面 · 操场 G09',GRASS,1470,1470*2000/4485)
    frame(s,ORIGIN,'FieldFlight','文体中心 · 校方航拍 V125',AIR,1310,737,(815.,35.))
    frame(s,ORIGIN,'FieldRoof','主馆与看台 · V125 局部',AIR,744,418,(913.,219.))
    for key,title,p,q,f in [
            ('FieldRim','看台 · 新月筛墙',(-61.97,3.877,5.934),(-78.4,.17,14.672),14.83),
            ('FieldAisle','看台 · 后排座席',(-60.418,-51.377,5.87),(-47.322,12.413,3.118),23.751),
            ('FieldRear','看台 · 后廊',(-72.964,59.698,1.67),(-62.79,29.05,3.838),17.37),
            ('FieldCanopy','看台 · 斜俯视',(-11.945,-103.18,61.31),(-57.9,4.679,6.131),21.611),
            ('FieldMouth','看台 · 穿场口',(-36.432,4.28,1.621),(-53.,.17,2.359),19.47),
            ('FieldCorner','体育馆 · 东翼转角',(-60.338,-65.578,11.061),(-84.53,-44.543,15.237),20.16),
            ('FieldSouth','看台 · 侧洞',(-42.74,-37.224,1.654),(-51.12,-39.447,1.758),18.61)]:
        s.camera(key,title,xyz(FIELD,*p),xyz(FIELD,*q),f)
    for key,title,p,q,f in [
            ('FieldBridge','通向上层门厅',(-59.611,-5.378,5.861),(-80.74,1.311,7.381),19.72),
            ('FieldUnder','廊下空间',(-71.333,-17.172,1.672),(-78.133,-5.022,3.021),17.01),
            ('FieldEntry','俯看球场',(-83.912,-1.076,7.126),(-39.,6.18,3.511),19.31)]:
        s.camera(key,title,xyz(FIELD,*p),xyz(FIELD,*q),f)


def surface(t,f,screen=SCREEN):
    """Inward bow at the head, concave plan at centre. t in [-1,1]."""
    from math import exp,cos,sin,pi
    x,L,l,h=screen
    y=L*t
    d=exp(-((y/9.17)**2))
    return (x-(1.84+2.67*f)*d+.104*sin(f*pi)*cos(t*pi),
            y*(1.-.043*d*(.41+.59*f)),l+(h-l)*f-.063*d*f*f)
