"""West shops. Local +u down the flight, local +v towards the lane."""
from math import cos,sin,radians
import laneway as l

X,Y=-353.032456,-132.650646
A=radians(16.702384)
C,S=cos(A),sin(A)
WIDTH=1.392718
STEP,RISE,N,GROUND=.310784,.151006,13,5.52921
END=(N-1)*STEP
FLOOR=GROUND+N*RISE
E=WIDTH*.5


def at(u,v):
    return X+C*u-S*v,Y+S*u+C*v


def local(x,y):
    return C*(x-X)+S*(y-Y),C*(y-Y)-S*(x-X)


def flight(u):
    if u>END:return GROUND
    if u<0.:return FLOOR
    return FLOOR-(1+min(N-2,int(u/STEP)))*RISE


# The east and south boundaries under the shop fronts are approximate.
# Return the vertices, not a GIS object, for the offline viewer.
def deck():
    return [at(.0,E),at(.0,-E),at(END,-E),(-344.148,-130.913),
            (-344.112,-142.756),(-343.986,-144.883),(-355.024,-145.396),
            (-358.784,-144.811),l.shop(15.512,6.077),l.shop(19.33,6.077),
            l.shop(19.33,.108),(-356.182,-133.824),(-355.81,-132.589)]


def guide():
    return dict(x=X,y=Y,angle=A,width=WIDTH,step=STEP,rise=RISE,risers=N,
                ground=GROUND,deck=deck(),floor=FLOOR,
                note="13 including the weak last band. 12 also possible.")

def contains(loop,x,y):
    valid=False
    for (u,v),(p,q) in zip(loop,loop[1:]+loop[:1]):
        if (v>y)!=(q>y) and x<(y-v)*(p-u)/(q-v)+u:valid=not valid
    return valid


TERRACE=deck()


def height(x,y,road):
    u,v=local(x,y)
    if 0<=u<=END and abs(v)<=E:return flight(u)
    if contains(TERRACE,x,y):return FLOOR
    return road


# Keep the high landing clear of the narrow notch below the stair edge.
ACCESS=[(-337.728,-123.817),(-340.213,-124.628),(-342.303,-125.621),
        (-343.756,-127.312),(-345.003,-129.035),(-346.58,-130.467),
        *[at(u,v) for u,v in [(5.372,.032),(4.182,.007),(3.434,-.001),(1.646,0.),
                               (.277,.005),(-.483,.021),(-1.016,-.083),(-1.387,-.421)]],
        (-354.138,-134.198),(-353.425,-135.958),(-351.675,-137.479),
        (-349.387,-138.189),(-346.721,-138.747)]
SIDE=[(-319.139,-121.291),(-323.892,-121.618),(-327.36,-121.891),(-330.114,-122.718),
      (-332.151,-123.853),(-333.267,-125.291),(-334.002,-127.847),
      (-334.413,-131.948),(-334.628,-136.44),(-334.259,-139.561),(-334.825,-141.761)]
KEYS=("TwinStall","TwinKiosk","TwinPassage")
WALKS=[(KEYS[0],"育英路 · 西梯上至店前小院",.848,ACCESS),
       (KEYS[1],"育英路 · 从店前平台下街",.794,ACCESS[::-1]),
       (KEYS[2],"育英路 · 红棚东侧低巷",1.365,SIDE)]


def gaze(key,x,y,z,u,v,h,d,blend):
    if key==KEYS[2]:
        t=blend(d,6.1,14.4)*blend(d,27.3,20.1)
        return u+2.248*t,v,z+.281+2.311*t
    run,offset=local(x,y)
    edge=blend(offset,-3.,-.9)*blend(offset,3.1,1.2)
    if key==KEYS[0]:
        h=z+.181+.798*edge*blend(run,-.78,2.35)*blend(run,9.48,5.31)
    else:
        h=z-.17-1.567*edge*blend(run,-2.73,-.219)*blend(run,4.44,1.081)
    return u,v,h
