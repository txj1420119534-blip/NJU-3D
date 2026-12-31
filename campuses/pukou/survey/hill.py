"""Walkable design of the two garden flights, in avenue metres.

The west flight is reconstructed from two views. On the east the hedge,
bamboo and the wall hide part of the bottom. The path structure and the
step count there are adjustable estimates. See crossing_fit.py.
"""
from math import hypot,cos,sin,pi
from bisect import bisect_right
from functools import lru_cache
import century as c
import verge
import ridge

# First nose center, height *before* it, azimuth from north (radians),
# riser size, tread depths and half-width.
WEST=(-313.349,-201.955,7.013,2.798,.132,[.316]*15,.879)
EAST=(-289.359,-201.324,7.481,-3.019,.153,[.338]*13+[.637,.659],.954)
PORCH=(*c.place(c.R+.794,.427),c.DECK-.286,-pi/2,.143,[.344,.451],.988)
FLIGHTS=(WEST,EAST,PORCH)


def point(f,t=0.,offset=0.):
    x,y,z,a,r,ds,w=f
    return x+t*sin(a)+offset*cos(a),y+t*cos(a)-offset*sin(a)


def top(f):
    return (*point(f,sum(f[5])),f[2]+len(f[5])*f[4])


def at(f,x,y):
    a=f[3]
    u,v=x-f[0],y-f[1]
    return u*sin(a)+v*cos(a),u*cos(a)-v*sin(a)


def edge(f):
    ds=[0.]
    for d in f[5]:ds.append(ds[-1]+d)
    return ds


def step_height(f,x,y,pad=.011):
    u,v=at(f,x,y)
    if abs(v)>f[6]+pad or not -.004<=u<=sum(f[5])+.004:return None
    return f[2]+min(len(f[5]),bisect_right(edge(f),max(0.,u)))*f[4]


JOIN=(-293.641,-213.654,11.274)
WALK_IN=(*point(WEST),WEST[2])
EAST_IN=(*point(EAST),EAST[2])
END=(*point(PORCH),PORCH[2])
STEPS_IN=c.place(c.R+1.317,.427)
# Heights define the top face of the walking stone, not the soil.
TRACKS={
    "west":(1.742,[
        top(WEST),(-311.475,-206.988,9.119),(-310.339,-208.771,9.433),
        (-308.685,-210.422,9.789),(-306.081,-212.218,10.26),
        (-303.811,-212.823,10.548),(-300.425,-212.981,10.838),
        (-297.853,-213.083,11.081),(-295.658,-213.399,11.217),JOIN]),
    "east":(1.672,[
        top(EAST),(-290.233,-207.967,9.957),(-290.807,-208.863,10.189),
        (-291.576,-209.697,10.53),(-292.39,-210.761,10.841),
        (-292.987,-211.831,11.036),JOIN]),
    "spur":(1.761,[JOIN,(-293.336,-214.912,11.389),(-293.021,-216.381,11.483),
             (-292.794,-217.756,11.492),(*STEPS_IN,11.492)]),
    "west_toe":(1.706,[(*point(WEST,-2.278),WEST[2]),WALK_IN]),
    "east_toe":(1.856,[(-290.865,-195.024,7.381),(-290.311,-196.834,7.417),
                       (-289.648,-198.764,7.453),(-289.378,-200.215,7.481),EAST_IN])
}


@lru_cache(maxsize=None)
def interpolate(label,spacing=.243):
    import numpy as np
    from scipy.interpolate import CubicSpline,PchipInterpolator
    xyz=np.array(TRACKS[label][1])
    knots=np.r_[0,np.linalg.norm(np.diff(xyz[:,:2],axis=0),axis=1).cumsum()]
    t=np.linspace(0.,knots[-1],max(3,int(knots[-1]/spacing)+1))
    xy=CubicSpline(knots,xyz[:,:2],bc_type="natural")(t)
    z=PchipInterpolator(knots,xyz[:,2])(t)
    return np.c_[xy,z]


@lru_cache(maxsize=None)
def ribbon(label):
    """Oriented cross sections. Cut back three branches to a common patch."""
    import numpy as np
    pts=interpolate(label)
    tangent=np.gradient(pts[:,:2],axis=0)
    tangent/=np.linalg.norm(tangent,axis=1)[:,None]
    right=np.stack([tangent[:,1],-tangent[:,0]],axis=1)
    for i,flight in [(0,{"west":WEST,"east":EAST}.get(label)),
                     (-1,{"west_toe":WEST,"east_toe":EAST}.get(label))]:
        if flight:right[i]=(cos(flight[3]),-sin(flight[3]))
    cut={"west":slice(None,-8),"east":slice(None,-8),"spur":slice(8,-3)}.get(label,slice(None))
    return pts[cut],right[cut]


@lru_cache(maxsize=1)
def junction():
    import numpy as np
    boundary=[]
    for label,i,control in [
        ("west",-1,(-294.272,-214.27,11.315)),
        ("spur",0,(-292.811,-213.753,11.281)),
        ("east",-1,(-294.299,-212.804,11.194))]:
        pts,right=ribbon(label)
        delta=np.r_[right[i],0.]*TRACKS[label][0]*(.5 if i==-1 else -.5)
        boundary.append((pts[i]-delta,pts[i]+delta,np.asarray(control)))
    edge=[]
    for i,(a,b,q) in enumerate(boundary):
        edge.extend([a,b])
        d=boundary[(i+1)%3][0]
        edge.extend((1-t)**2*b+2*t*(1-t)*q+t*t*d for t in (.2,.4,.6,.8))
    return np.array(edge)


def join_height(x,y):
    if not (-295.75<=x<=-292.15 and -215.86<=y<=-211.36):return None
    ox,oy,z=JOIN
    dx,dy=x-ox,y-oy
    edge=junction()
    for a,b in zip(edge,(*edge[1:],edge[0])):
        u,v,k=a-JOIN
        p,q,w=b-JOIN
        area=u*q-v*p
        r,s=(dx*q-dy*p)/area,(dy*u-dx*v)/area
        if min(r,s,1.-r-s)>=-1.e-7:return z+k*r+w*s
    return None


def deck(x,y,margin=.01):
    u,v=c.local(x,y)
    return ((abs(u)<=c.R+margin and abs(v)<=c.R+margin)
            or (abs(u-c.B)<=c.R+margin and abs(v+c.B)<=c.R+margin))


@lru_cache(maxsize=1)
def tracks():
    import numpy as np
    raw=[(a,b,w*.5) for k,(w,_) in TRACKS.items()
                   for a,b in zip(interpolate(k),interpolate(k)[1:])]
    a,b,w=map(np.asarray,zip(*raw))
    d=b-a
    return a,d,w,np.sum(d[:,:2]**2,axis=1)


def path_height(x,y):
    import numpy as np
    a,d,w,len2=tracks()
    delta=[x,y]-a[:,:2]
    t=np.clip((d[:,:2]*delta).sum(axis=1)/len2,0.,1.)
    dist2=((delta-d[:,:2]*t[:,None])**2).sum(axis=1)
    j=dist2.argmin()
    if dist2[j]<(w[j]+.04)**2:return float(a[j,2]+d[j,2]*t[j])
    return None


def height(x,y):
    if x>-284.:return ridge.height(x,y)
    if not (-316.<x<-286. and -226.<y<-194.):return None
    for f in FLIGHTS:
        h=step_height(f,x,y)
        if h is not None:return h
    if deck(x,y,.068):return c.DECK
    if hypot(x-STEPS_IN[0],y-STEPS_IN[1])<1.241:return PORCH[2]
    z=join_height(x,y)
    if z is not None:return z
    return path_height(x,y)


def guide():
    return dict(steps=FLIGHTS,ridge=ridge.guide(),rails=c.ring(),deck=c.DECK,
                landing=STEPS_IN,center=[c.X,c.Y,c.ANGLE],r=c.R,b=c.B,
                join=JOIN,perimeter=junction().round(5).tolist(),
                walks=[(w,interpolate(label).round(5).tolist()) for label,(w,_) in TRACKS.items()])


def markers(key):
    return [q[:2] for q in TRACKS[key][1]]


def climb(f):
    length=sum(f[5])
    return [point(f,t) for t in (.54,1.652,length-1.42,length-.531)]


def walks():
    w=markers("west_toe")+climb(WEST)+markers("west")
    e=markers("east_toe")+climb(EAST)+markers("east")
    # The northern railing is continuous. Enter from the return on its
    # eastern side, then through the diagonal gap into the second square.
    porch=markers("spur")[1:-1]+[
        c.place(3.071,.981),c.place(2.904,.604),c.place(2.696,.453),
        c.place(2.414,.427),c.place(2.099,.427),c.place(1.607,.427),
        c.place(1.227,.427),c.place(.842,.396),c.place(.624,.253),
        c.place(.54,.018),c.place(.637,-.354),c.place(.927,-.871),
        c.place(1.182,-1.178),c.place(1.449,-1.462),
        c.place(1.883,-1.886),c.place(2.37,-2.347),c.place(2.572,-2.54)]
    # Smooth over the shared Y junction in the traversing walk.
    connection=w[:-1]+[(-294.359,-213.467),(-293.724,-213.276),(-293.434,-212.871)]+e[-2::-1]
    return [
      ("HillsideWest","百年纪念亭 · 西阶登亭",.941,w+porch),
      ("HillsideEast","百年纪念亭 · 由双顶下东阶",.915,(e+porch)[::-1]),
      ("HillsideBoth","百年纪念亭 · 两阶间的山径",1.054,connection),
      ("HillsideRoad","百年亭 · 沿黄线弯道至草坪南段",1.479,
       [verge.road(s,-1.581) for s in (-7.52,-1.484,6.61,12.74,19.23,25.347,
                 31.5,36.77,42.831,47.31,52.716,58.184,63.6,70.881,78.75,88.6,98.119)]),
      ("HillsideLane","百年亭 · 从弯道到林中步道口",1.426,
       [(-341.912,-193.884),(-338.26,-196.207),(-334.872,-200.217),
        (-332.779,-202.035),(-330.785,-202.683),(-327.494,-202.351),
        (-323.79,-201.861),(-317.54,-200.554),(-313.981,-199.756),
        (-309.718,-198.748),(-303.416,-197.258),(-295.812,-195.848),
        (-290.593,-194.941),(-287.612,-194.432),(-284.292,-193.82),
        verge.BARRIER,(-279.63,-192.974),(-276.586,-192.245)]),
      *ridge.walks()]


def gaze(key,x,y,z,u,v,h,t,blend):
    # Move between look targets continuously, including the tight diagonal.
    def shift(b,tx,ty,tz):
        return u+b*(tx-u),v+b*(ty-v),h+b*(tz-h)
    def look(yaw,pitch):
        a=yaw*pi/180
        return x+4.8*sin(a),y+4.8*cos(a),z+pitch
    if key=="HillsideWest":
        # Show some tread even during the steeper first flight.
        h-=1.113*blend(t,11.327,5.582)
        u,v,h=shift(blend(x,-307,-298),c.X,c.Y,c.BEAM)
        # See through the diagonal between the two shared columns.
        yaw=196.+66.*blend(t,27.48,32.47)-131.*blend(t,31.76,36.27)
        yaw+=34.*blend(t,38.27,39.95)
        pitch=1.482-1.836*blend(t,27.,33.6)+.629*blend(t,34.,38.)
        return shift(blend(t,25.7,30.59),*look(yaw,pitch))
    if key=="HillsideEast":
        yaw=-44.+109.*blend(t,1.92,3.99)-77.*blend(t,4.02,8.3)
        u,v,h=shift(blend(t,10.79,7.692),*look(yaw,.117-.436*blend(t,1.75,5.47)))
        # At a nearly level exit an eye-height ray would miss the
        # paving completely, especially above the steeper east slope.
        h-=.307*hypot(x-u,y-v)*blend(t,1.41,5.79)*blend(t,31.,26.1)
    if key=="HillsideRoad":
        # Turn briefly to the dark stone as its crest comes into view.
        length=hypot(u-x,v-y)
        phi=.373*blend(t,6.,19.)*blend(t,35.,26.)
        phi+=.78*blend(t,42.,58.)*blend(t,76.,62.)
        cx,cy=(u-x)/length,(v-y)/length
        return (x+5.*(cx*cos(phi)-cy*sin(phi)),y+5.*(cx*sin(phi)+cy*cos(phi)),
                z+.438*sin(phi)-.139)
    if key=="HillsideLane":
        angle=-.723*blend(t,17.,25.)*blend(t,34.,27.)
        angle-=.774*blend(t,42.,50.)*blend(t,58.,53.)
        return (x+(u-x)*cos(angle)-(v-y)*sin(angle),y+(u-x)*sin(angle)+(v-y)*cos(angle),
                h+.194-2.061*blend(x,-286.,-277.))
    if key.startswith(("HillsideWood","HillsideRise")):
        d,_=ridge.at(x,y)
        flight=blend(d,-5.,-.6)*blend(d,ridge.END+3.77,ridge.END-1.1)
        h-=(.119+.172*flight)*hypot(u-x,v-y)
    if key=="HillsideBoth":h-=.894
    return u,v,h
