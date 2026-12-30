"""F42.32, F43 and an intermediate frame. East local metres, yaw in degrees.

See survey/islandfit.py. Camera roll uses radians about local positive Z.
"""
from math import radians,cos,sin,tan
from geometry import wing

AXIS_Y=57.
POSES=(
    (62.051695,59.465258,5.408823,189.409764,-6.129124,433.206844,528.765151,300.431498,-.056367),
    (55.988453,57.544589,4.742303,186.909760,-5.242771,433.451951,525.693894,299.308635,-.075353),
    (58.802369,58.444851,5.057564,188.286868,-5.663471,433.462977,527.148674,299.720499,-.068774))
KEYS=[('F42.32','GateF42'),('F43','GateF43'),('F42.68','GateMid')]
GATES=[(label,key,(1060,596),pose[:8]) for (label,key),pose in zip(KEYS,POSES)]
# Rounded to millimetres for reproducibility. The uncertainties are much larger.
ROCK,HALF,CREST=44.372,4.064,2.520
ARM_X,ARM_Y,ARM_Z,TIP=46.394,9.553,.989,5.256
BRICK,OFFSET,TOP=40.956,10.053,4.007
GLASS,RETURN,EAVE=43.723,10.558,3.543
END,FLAT,ROAD,LIGHT=51.576,3.956,9.215,52.021


def views(s):
    for key,title,p,q,lens in (
        ('GateDeck','桥面与草岛',(57.4,53.,45.),(57.4,53.,0.),29.),
        ('GateNE','北侧引桥',(64.513,74.51,9.),(49.803,71.2,.657),24.6),
        ('OnBridge','南侧人行道',(68.70,46.1,1.672),(50.903,43.89,1.315),23.6),
        ('OuterRamp','南闸机向东',(43.92,39.3,1.648),(62.,39.33,1.79),20.53),
        ('OuterNorth','北闸机向东',(43.91,73.,1.648),(62.,73.1,1.82),20.53),
        ('GateTree','桥头树撑',(53.1,40.455,1.65),(53.387,43.708,1.47),27.7),
        ('GateBrace','岗亭外树撑',(49.512,41.83,1.64),(49.402,44.874,1.49),28.1)):
        s.camera(key,'东门 · '+title,(*wing(*p[:2]),p[2]),(*wing(*q[:2]),q[2]),lens)
    for (ref,key,(w,h),(x,y,z,a,e,f,u,v)),pose in zip(GATES,POSES):
        a,e=radians(a),radians(e)
        s.camera(key,'东门 · 入口复核 '+ref,(*wing(x,y),z),
                 (*wing(x+20*cos(a),y+20*sin(a)),z+20*tan(e)),
                 f*36/w,offset=(u/w-.5,(v-h/2)/w),roll=pose[8])
        s.meta.setdefault('photo_gates',{})[key]=[w,h]
