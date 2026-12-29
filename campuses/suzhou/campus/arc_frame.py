"""Nanyong suspended stair in wing metres.

The storeys and the two east exits are shared with the circulation frame.
Landing extents, widths and riser distribution are inferred from A21, A26 and
F93–96. Change the scale/curve here to revisit these choices after a survey.
"""
from math import hypot,ceil
from geometry import wing

# South to north. Centreline x(y) and dx/dy at each station.
BENDS=((-98.44,8.11,.196),(-94.98,8.931,.263),(-90.48,10.19,.288),
       (-87.72,10.982,.17),(-86.1,11.128,.016),(-82.25,10.74,-.19),
       (-79.62,10.08,-.273),(-77.14,9.435,-.236),(-75.52,9.07,-.222),
       (-71.44,7.875,-.32),(-68.58,7.095,-.108),(-66.93,7.159,.165),
       (-62.10,8.434,.287),(-59.38,8.865,.0),(-58.47,8.865,0.))

# y at first riser, y at end of last tread, initial & final z, risers.
FLIGHTS=((-94.98,-90.28,.016,2.306,14),
         (-85.771,-79.687,2.306,5.25,18),
         (-75.362,-71.408,5.25,7.221,12),
         (-66.935,-62.189,7.221,9.52,14))
START,END=BENDS[0][0],BENDS[-1][0]
WIDTH=2.299
# The unguarded east strips continue directly onto the two bridges.
EXITS=((-78.61,-76.09,5.25),(-61.65,END,9.52))


def curve(y):
    for (a,x,u),(b,X,v) in zip(BENDS,BENDS[1:]):
        if y>b:continue
        L=b-a
        t=(y-a)/L
        centre=x+(X-x)*t*t*(3-2*t)+L*t*(1-t)*(u*(1-t)-v*t)
        slope=(X-x)*6*t*(1-t)/L+u*(1-t)*(1-3*t)-v*t*(2-3*t)
        return centre,slope
    return BENDS[-1][1],0.


def offset(y,d=0.):
    x,slope=curve(y)
    dx=d/hypot(1.,slope)
    return x+dx,y-slope*dx


def stations():
    """No step inside a landing. Include exact guard openings as break lines."""
    out=[]
    def flat(a,b,z):
        stops=[a]+[y for L,R,h in EXITS for y in (L,R) if a<y<b]+[b]
        for u,v in zip(stops,stops[1:]):
            n=max(1,ceil((v-u)/.32))
            out.extend((u+(v-u)*i/n,z) for i in range(n))
    last=START
    for a,b,h,t,n in FLIGHTS:
        flat(last,a,h)
        out.extend((a+(b-a)*i/n,h+(t-h)*i/n) for i in range(n))
        last=b
    flat(last,END,FLIGHTS[-1][3])
    return out+[(END,FLIGHTS[-1][3])]


def views(s):
    for key,label,a,b,lens in [
        ('ArcApron','悬梯 · 弧形起步台',(6.286,-92.72,1.539),(8.724,-100.381,2.),19.924),
        ('ArcHigh','悬梯 · 自上向下',(15.45,-73.74,14.873),(7.83,-74.282,2.864),14.9),
        ('EastMiddle','东中院 · 从过街廊下向东',(31.17,-85.2,1.644),(52.78,-85.28,4.318),20.2),
        ('EastShade','东中院 · 西望架空层',(54.167,-85.03,1.653),(24.73,-85.518,4.677),21.6),
        ('EastBird','东中院 · 两座教学翼之间',(69.396,-106.371,32.76),(40.65,-83.27,3.51),23.2),
        ('SouthSteps','南雍楼 · 运动场侧起步',(-.12,-166.311,1.526),(.15,-140.638,6.838),18.8),
        ('SouthRise','南雍楼 · 大阶梯北望',(-1.725,-151.3,3.94),(.71,-126.36,7.253),20.5),
        ('SouthBridge','南雍楼 · 南桥与草坡',(-3.887,-142.573,5.973),(-3.,-117.15,7.838),21.21),
        ('ArcEntry','悬梯 · 首层木平台',(7.14,-99.31,1.47),(8.85,-85.24,5.37),22.1),
        ('ArcMiddle','悬梯 · 东廊口',(10.56,-81.36,6.01),(11.81,-70.11,7.83),19.8),
        ('ArcRise','悬梯 · 上段扶手',(8.89,-74.17,7.508),(7.91,-65.13,10.39),19.85),
        ('ArcLook','悬梯 · 顶层向下',(16.91,-72.81,11.436),(7.39,-73.55,2.36),14.7),
        ('ArcWell','悬梯 · 下沉院北缘',(11.84,-69.11,1.64),(10.62,-78.88,1.974),19.61),
        ('ArcGlass','悬梯 · 二层侧廊',(16.85,-73.33,6.91),(9.83,-74.33,6.43),18.54)]:
        s.camera(key,label,(*wing(*a[:2]),a[2]),(*wing(*b[:2]),b[2]),lens)
