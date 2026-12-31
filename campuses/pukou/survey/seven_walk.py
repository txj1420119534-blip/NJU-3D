"""Two floors of the former seventh canteen, with a stepped west access."""
from math import atan2,cos,degrees,hypot,radians,sin
import seven as b
import seven_west as w


KEYS=("SevenFan","SevenFanDown","SevenDining","SevenExit","SevenPorch","SevenMeals","SevenLanterns")
UPPER=KEYS[:2]+(KEYS[6],)
LO=w.START
HI=w.END
ARC_IN=31.129
SOUTH=10.438
SIDE=7.436


def metadata(lower,upper,end,rear):
    return dict(frame=[b.X,b.Y,b.CS,b.SN],plates=[lower,upper],
                corner=[b.LIP,b.TOE,b.RISE,b.RUN,b.WIDTH,end],
                arc=[w.X,w.Y,w.IN,w.OUT,w.WALL,LO,w.FINISH,HI],
                levels=[b.FOOT,b.STEP,w.LEVEL,rear],
                flight=w.TRACE,doors=[w.chord(k) for k in (w.EXIT,w.ENTRY)],
                approach=ARC_IN)


def polar(u,v):
    return degrees(atan2(u-w.X,w.Y-v)),hypot(u-w.X,v-w.Y)


def level(key,x,y,base):
    u,v=b.uv(x,y)
    angle,r=polar(u,v)
    if key in UPPER:
        if LO<=angle<=HI and w.IN<=r<=w.OUT:
            z=b.STEP
            for _,t,h in w.TRACE:
                if angle<t-1.e-6:break
                z=h
            return z
        # The skylights are beyond the far edge of the fitted arc.
        # Stay upstairs through the straight part of the hall as well.
        if u>23. or v>5.:return w.LEVEL
    t=min(u,v)
    if t<b.TOE:return base+.019
    if t>=b.LIP:return b.STEP
    for n in range(3):
        if t<b.TOE+(n+1)*b.RUN:return b.FOOT+(n+1)*b.RISE
    return b.STEP


def stairs():
    return ([(16.664,-12.929),(16.637,-6.108),(16.684,-2.84),(16.738,-1.542),
             (16.756,-.833),(16.809,.154),(16.989,.857),(17.344,1.383),
             (18.142,1.817),(18.776,1.926)]
            +[w.circle(t,r) for t,r in [(-7.75,20.012),(-6.2,19.971),(-5.1,19.938),
                (-1.57,19.841),(2.75,19.774),(6.67,19.731),(9.18,19.652),(13.44,19.582),
                (17.824,19.533),(21.137,19.529),(24.38,19.497),(27.36,19.421),
                (29.02,19.214),(30.81,18.61),(ARC_IN,17.903),(ARC_IN,17.234),
                (ARC_IN,16.611),(ARC_IN,15.817),(ARC_IN,14.763),(30.082,13.433)]]
            +[(27.064,12.607),(26.232,16.336),(26.15,21.624),(25.766,26.043),
              (24.431,29.033),(19.073,32.971),(18.447,37.47),(18.537,41.635)])


def walks():
    west=stairs()
    # Front run uses the easterly of the paired openings. The return
    # takes the other aperture. The outer arcade also works independently.
    lobby=[(10.412,-15.911),(10.435,-7.341),(10.443,-3.863),(10.438,-1.953),
           (10.423,-.975),(10.416,.116),(10.376,1.347),(10.214,2.632),
           (9.837,4.456),(9.757,5.487),(9.926,6.373),(10.258,6.923),
           (10.968,7.85),(11.537,9.523),(11.209,12.181),(10.637,16.28),(10.488,20.66)]
    out=[(17.279,15.29),(16.883,11.98),(15.617,9.494),(13.653,8.118),
         (12.282,7.184),(11.818,6.388),(11.384,5.536),(10.933,4.717),
         (10.706,3.363),(10.62,1.53),(10.507,.15),(10.475,-1.599),
         (10.431,-4.458),(10.372,-9.348)]
    arcade=[(-6.171,5.671),(-2.638,5.642),(-1.128,5.615),(-.27,5.593),
            (1.114,5.511),(2.034,5.251),(3.428,3.873),(4.827,2.648),
            (6.706,1.781),(8.917,1.733),(11.541,1.709),(13.412,1.753),
            (15.209,1.632),(16.118,1.086),(16.559,.374),(16.609,-1.774),
            (16.812,-5.336)]
    meals=[lobby[-1],(10.419,24.777),(10.352,31.794),(10.794,35.45),
           (12.672,36.796),(15.874,37.051),(20.131,37.164),(23.372,36.961),
           (24.386,36.481),(24.376,31.063),(24.182,26.117),(23.518,24.952),
           (21.132,24.431),(18.793,24.209),(17.582,23.36),(17.368,20.907),out[0]]
    light=[west[-1],(18.541,46.746),(18.142,50.194),(16.784,51.375),
           (14.572,50.358),(12.015,48.982),(10.654,47.427),(10.401,43.656),
           (10.477,39.81),(11.077,37.024),(13.292,35.606),(15.432,35.718),
           (17.621,36.72),(18.284,38.928),west[-1]]
    entries=[("弧形外梯至天窗下",.928,west),("出二层门下弧梯",.929,west[::-1]),
             ("入一层用餐区",.931,lobby),("经相邻门口回到前场",1.085,out),
             ("穿过两面柱廊",1.119,arcade),("一层就餐区与取餐窗",.976,meals),
             ("天窗下绕二层座席",.932,light)]
    return [(key,"原七食堂 · "+title+(" · 室内推定" if key!=KEYS[4] else ""),
             pace,[b.world(*point) for point in line]) for key,(title,pace,line) in zip(KEYS,entries)]


def gaze(key,x,y,z,u,v,h,blend):
    a,d=b.uv(x,y)
    angle,r=polar(a,d)
    if key in UPPER:
        # Look down each flight while leaving the upper floor,
        # then towards the opening over the second-floor dining room.
        f=blend(angle,-11.,-5.)*blend(angle,30.,19.)*blend(r,13.,16.)
        h-=f*(.365 if key==KEYS[0] else .819)
        if key==KEYS[0] and d>23.:
            g=blend(d,23.,36.)*.841
            tx,ty=b.world(18.524,46.116)
            u+=g*(tx-u)
            v+=g*(ty-v)
            h+=g*(14.872-h)
    if key==KEYS[5]:
        # Finish looking at the counter before turning back towards
        # the south. Keep the look point beyond the next occupied row.
        q=blend(d,34.4,37.8)*(.623-.411*blend(a,18.,23.64))
        tx,ty=b.world(a,40.827)
        u+=q*(tx-u)
        v+=q*(ty-v)
        h+=q*(5.71-h)
    if key==KEYS[6]:
        q=blend(a,12.416,17.733)*blend(d,50.7,47.43)*.483
        tx,ty=b.world(18.281,46.129)
        u+=q*(tx-u)
        v+=q*(ty-v)
        h+=q*(14.731-h)
    if key==KEYS[4]:
        q=blend(a,3.,8.)*blend(a,14.,10.742)*.816
        tx,ty=b.world(11.06,6.447)
        u+=q*(tx-u)
        v+=q*(ty-v)
        h+=q*(4.752-h)
    return u,v,h
