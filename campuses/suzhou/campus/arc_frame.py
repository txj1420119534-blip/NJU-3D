"""Nanyong suspended stair in wing metres.

The storeys and the two east exits are shared with the circulation frame.
Landing extents, widths and riser distribution are inferred from A21, A26 and
F93–96. Change the scale/curve here to revisit these choices after a survey.
"""
from math import hypot,ceil,cos,sin,tan,radians
from geometry import wing

# A26 camera and lamps. The non-centred gate is used by the still renderers.
PHOTO=(6.67732,-108.55054,3.38126,81.4023,.0004,475.5089,543.49962,562.33837)
LIGHT=(4.48579,-105.44347,.92598,-2.20489)

# Twelve steps are shared in threes with the seating. The next two runs
# use eleven each. The lower turn is on a broad landing, south of the well.
AXIS_X,TURN,RUN=9.1422,-104.71124,.33312
WIDTH=2.20418
LOW_X=AXIS_X-WIDTH-.022
LAND=.016+12*(5.25-.016)/34
MID=.016+23*(5.25-.016)/34
SOUTH=(TURN+12*RUN,TURN,.016,LAND,12)
FINISH=TURN+11*RUN
# Northbound centreline x(y) and dx/dy. Both upper gallery exits
# have short flats left between rise transitions and the guard openings.
BENDS=((TURN,AXIS_X,0.),(FINISH,AXIS_X,0.),(-98.247,9.53,.239),
       (-94.62,10.772,.353),(-93.65,11.063,.241),(-91.31,11.478,.03),
       (-89.18,11.147,-.252),(-87.191,10.368,-.506),(-85.126,9.3,-.514),
       (-82.513,8.085,-.282),(-81.388,7.92,-.028),(-80.4,7.981,.139),
       (-77.91,8.598,.317),(-75.46,9.318,.227),(-73.87,9.56,.057),
       (-71.18,9.56,0.))

# y at first riser, y at end of last tread, initial & final z, risers.
FLIGHTS=((TURN,FINISH,LAND,MID,11),(-98.247,-94.62,MID,5.25,11),
         (-89.18,-85.126,5.25,7.221,12),(-80.4,-75.46,7.221,9.52,14))
START,END=BENDS[0][0],BENDS[-1][0]
EXITS=((-93.68,-90.81,5.25),(-74.917,END,9.52))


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
        if a>=b:return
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
    x,y,z,a,e,f,u,v=PHOTO
    s.camera('ArcShift','悬梯 · A26 移轴复核',(*wing(x,y),z),
             (*wing(x+15*cos(radians(a)),y+15*sin(radians(a))),z+15*tan(radians(e))),
             f*36/1080,offset=(u/1080-.5,(v-391.5)/1080))
    for key,label,a,b,lens in [
        ('ArcTier','悬梯 · 座阶和首跑',(6.805,-94.037,1.632),(6.91,-102.714,2.34),18.6),
        ('ArcTurn','悬梯 · 回转平台',(6.893,-105.813,3.479),(11.51,-98.88,4.16),18.5),
        ('ArcAcross','悬梯 · 对望二层',(7.852,-105.788,3.69),(16.33,-102.52,6.51),17.31),
        ('ArcReturn','悬梯 · 木栏回望',(10.901,-92.30,6.91),(8.464,-104.1,3.47),19.3),
        ('ArcLanding','悬梯 · 向北上行',(10.31,-96.82,5.599),(10.99,-85.521,7.12),17.612),
        ('ArcTurnHigh','悬梯 · 二层至三层',(10.91,-89.877,6.88),(8.91,-78.86,8.29),18.625),
        ('ArcApron','悬梯 · 弧形起步台',(6.286,-92.72,1.539),(8.724,-100.381,2.),19.924),
        ('ArcHigh','悬梯 · 自上向下',(12.34,-86.17,11.261),(8.37,-86.02,4.04),12.24),
        ('ArcCanopy','悬梯 · 侧看采光窗',(13.51,-91.5,6.92),(5.17,-84.49,7.704),19.403),
        ('ArcSeats','悬梯 · 座阶近景',(3.29,-97.33,1.65),(6.49,-104.15,2.43),20.33),
        ('ArcStart','悬梯 · 沿折廊回望',(7.706,-92.641,2.147),(6.542,-102.721,2.633),16.729),
        ('EastMiddle','东中院 · 从过街廊下向东',(31.17,-85.2,1.644),(52.78,-85.28,4.318),20.2),
        ('EastShade','东中院 · 西望架空层',(54.167,-85.03,1.653),(24.73,-85.518,4.677),21.6),
        ('EastBird','东中院 · 两座教学翼之间',(69.396,-106.371,32.76),(40.65,-83.27,3.51),23.2),
        ('SouthSteps','南雍楼 · 运动场侧起步',(-.12,-166.311,1.526),(.15,-140.638,6.838),18.8),
        ('SouthRise','南雍楼 · 大阶梯北望',(-1.725,-151.3,3.94),(.71,-126.36,7.253),20.5),
        ('SouthBridge','南雍楼 · 南桥与草坡',(-3.887,-142.573,5.973),(-3.,-117.15,7.838),21.21),
        ('ArcEntry','悬梯 · 入口与井边',(7.14,-99.31,1.47),(8.85,-85.24,5.37),22.1),
        ('ArcMiddle','悬梯 · 东廊口',(11.56,-91.34,6.93),(9.81,-79.01,8.73),19.8),
        ('ArcRise','悬梯 · 上段扶手',(8.13,-82.89,8.89),(9.46,-74.31,10.99),19.85),
        ('ArcLook','悬梯 · 顶层向下',(10.31,-73.88,11.156),(7.39,-86.55,4.37),16.7),
        ('ArcWell','悬梯 · 下沉院北缘',(11.84,-69.11,1.64),(10.62,-78.88,1.974),19.61),
        ('ArcGlass','悬梯 · 二层侧廊',(16.85,-73.33,6.91),(9.83,-74.33,6.43),18.54)]:
        s.camera(key,label,(*wing(*a[:2]),a[2]),(*wing(*b[:2]),b[2]),lens)
