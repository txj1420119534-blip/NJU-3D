"""The two rooflines north of Jinling Avenue. All dimensions are estimates.

Before frame.grid, in the avenue axes. Red eave endpoints define v=0.
The materials centre name follows the guide, not the unnamed rear wing.
"""
from math import cos,sin,radians


SURVEY=(-382.952472,337.069046,19.278739,10.951327,14.355613,23.555595,
        13.313422,7.606452,1.035544,-2.116114,18.505980,6.418448,
        3.479617,3.459404,10.441855,14.249920,-.796594,35.138411,
        44.692287,25.724055,10.250355,1.009213)
(X,Y,YAW,H,R,W,I,C,D,F,T,L,J,B,K,E,U,V,WIDTH,LENGTH,M,TURN)=SURVEY
ANGLE=radians(YAW)
HALL=ANGLE+radians(TURN)


def world(u,v,*z):
    return (X+u*cos(ANGLE)-v*sin(ANGLE),Y+u*sin(ANGLE)+v*cos(ANGLE),*z)


def rear(u,v,*z):
    x,y=world(U,V)
    return (x+u*cos(HALL)-v*sin(HALL),y+u*sin(HALL)+v*cos(HALL),*z)


def eave():
    return [(-W,0.),(-I,0.),(-I,D),(-C,D),(-C,F),
            (C,F),(C,D),(I,D),(I,0.),(W,0.)]


def curb():
    return [(-T,L),(-J,L),(-J,B),(J,B),(J,L),(T,L),(T,K),(-T,K)]

# Entrance is obscured at ground level. Provisional steps and threshold.
LANDING=-2.314
GO=.354
RISE=.148
TOE=LANDING-2*GO
THRESHOLD=2.949
PAD=THRESHOLD-3*RISE


# Tie the three court openings directly to the existing Jinling Avenue
# segment. Local u increases eastward along the ridge of the red building.
WEST,EAST=-31.167,29.211
WK,EK=2.453,2.441
FRONT=3.712
FOOT,HALF=-5.713,6.385
CROSS=25.126
YARD=2.422
END=36.372
# North_entrance.avenue overlays the tie east of Xishan Road at +83 mm
# over the DEM. The other two openings use the older 77 mm surface.
RANGES=((WEST,WK,2.227),(0.,FRONT,PAD),(EAST,EK,PAD+.006))
TOP=1.299
OUTER=31.821


def local(x,y):
    return (x-X)*cos(ANGLE)+(y-Y)*sin(ANGLE),(y-Y)*cos(ANGLE)-(x-X)*sin(ANGLE)


def limit(u,d=5.5):
    # Street edge 5.50 m to the left of the centreline. Use the same
    # physical segment as ground.Site.paths_main, independent of sampling.
    from math import hypot
    n,m=-70./hypot(205.,70.),205./hypot(205.,70.)
    t=cos(ANGLE)*n+sin(ANGLE)*m
    w=-sin(ANGLE)*n+cos(ANGLE)*m
    return (d-t*u-n*(X+550.)-m*(Y-259.))/w


def grade(site):
    import numpy as np
    # A small trough in the DEM is between two other graded streets.
    # Smooth only the south approaches. Do not flatten the track corner.
    u,v=local(site.xx,site.yy)
    zone=(u>=-35.)&(u<=42.)&(v>=-33.)&(v<=13.)
    u,v=u[zone],v[zone]
    def blend(z):
        t=np.clip(z,0.,1.)
        return t*t*(3.-2.*t)
    a=blend((u+35.)/9.)*blend((42.-u)/5.)
    b=blend((v+33.)/9.)*blend((13.-v)/15.)
    height=2.15+(PAD-.077-2.15)*blend((u+22.)/11.)
    site.zz[zone]+=a*b*(height-site.zz[zone])


def config():
    return dict(frame=[X,Y,ANGLE],lanes=RANGES,edge=[limit(0.),limit(1.)-limit(0.)],
                front=[HALF,FOOT,TOP,TOE,GO,RISE,PAD,F+.653],
                rear=[CROSS,END,YARD,OUTER])


def top(u,v):
    if v<limit(u):return
    if abs(u)<HALF and FOOT<=v<=TOP:
        if abs(u)>2.922:return PAD if v<=F+.653 else None
        return PAD+RISE*sum(v>=TOE+GO*j-.00001 for j in range(3))
    if abs(u)<=FRONT and v<FOOT:return PAD
    if WEST-WK<=u<=OUTER and CROSS<=v<=END:return YARD
    if v>=CROSS:return
    for x,w,z in (RANGES[0],RANGES[2]):
        if abs(u-x)<=w:return z+(YARD-z)*max(0.,v-FOOT)/(CROSS-FOOT)


def walks():
    for key,title,pace,pairs in [
        ("BankCentre","金陵大道 · 研究中心登阶",1.371,
         [(16.12461,-19.65712),(12.667,-19.98),(8.134,-19.94),(4.,-19.71),(2.303,-19.141),
          (.946,-18.148),(.256,-16.92),(.051,-15.1),(.021,-12.3),
          (.0,-8.126),(.0,-5.581),(.0,-3.754),(.0,-1.765),(.0,.359)]),
        ("BankCentreOut","红檐下返回西山路",1.249,
         [(-.947,.326),(-.945,-1.21),(-.946,-3.521),(-.93,-6.75),(-.818,-11.88),
          (-.615,-15.43),(.074,-17.59),(1.681,-18.942),(3.203,-19.363),
          (5.316,-19.533),(9.183,-19.67),(13.635,-19.884),(16.12461,-19.65712)]),
        ("BankService","球场边路 · 西侧进后院，东侧出",1.558,
         [(-24.,limit(-24.,0.)),(-27.438,-19.542),(-29.155,-19.169),
          (-30.584,-17.718),(WEST,-15.686),(WEST,-9.78),(WEST,-1.73),
          (WEST,6.542),(WEST,16.658),(WEST,23.799),(-30.86,26.19),
          (-29.83,27.721),(-27.98,28.783),(-25.35,29.213),
          (-20.,29.431),(-11.77,29.811),(-2.,29.92),(8.,29.38),
          (16.,29.651),(23.51,29.878),(26.28,29.763),(28.18,28.77),
          (29.017,26.994),(EAST,22.033),(EAST,10.66),(EAST,1.564),
          (EAST,-8.778),(EAST,-14.43),(28.581,-17.02),(27.047,-18.726),
          (24.061,-19.71),(18.51,-19.91),(13.6,-19.958)])]:
        yield key,title,pace,[world(*p) for p in pairs]
