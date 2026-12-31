"""Local metres at the southeast eave of the office beside the courts.

This is a visible-envelope approximation, not an as-built site plan.
See sentry_fit.py for the image constraints, accuracy and weak heights.
"""
from math import cos,sin,radians

KEY="xishan"
SURVEY=(-475.8968111,163.6804716,.3497399,29.7212829,26.5342019,
        11.7304784,7.0252624,6.1122805,6.5650801,8.179653,
        10.1104442,9.7105557,4.172022)
X,Y,A,W,H,SHORT,SPAN,WEST,EAST,EAVE,RIDGE,LOW,FLOOR=SURVEY
YAW=radians(A)
C,S=cos(YAW),sin(YAW)
TAIL=H-SPAN
LEFT=WEST-W
KNOT=TAIL+.5*SPAN*(LOW-EAVE)/(RIDGE-EAVE)
# Window centres seen in the down face of 3-11. East elevation.
CENTRES=(1.64,5.84,9.65,13.89,17.76)
# Visible courtyard doors in the same tour's left face.
DOORS=(15.204,16.886)


def world(u,v,*z):
    return X+C*u-S*v,Y+S*u+C*v,*z


def local(x,y):
    return C*(x-X)+S*(y-Y),C*(y-Y)-S*(x-X)

# Keep all already surveyed intersections through blocks 9 and 10.
# The short rise north of the hill turns towards the courtyard. In 3-11
# the driveway widens inside and narrows along the southern edge.
THROAT=-4.307
MOUTH=-9.85
TARMAC=FLOOR-.156
DATUM=TARMAC-.098
# White edges, road hump and two tree rows beside the former seventh
# canteen. Fit 2-17, check 3-13. Keep the controls from y=-44 northwards.
HILLSIDE=[(-491.811,-211.009),(-491.924,-145.099),(-491.779,-116.579),
          (-491.479,-100.098),(-491.36,-82.733),(-491.033,-72.85),
          (-490.26,-63.564),(-489.17,-53.94),(-489.,-44.)]
WAY=[(-493.,-322.),*HILLSIDE,(-487.21,92.04),
     (-486.69,96.61),(-485.38,100.74),(-483.464,105.451),
     (-482.13,109.04),(-481.636,113.38),(-481.419,119.751),(-481.201,127.361),
     (-480.898,135.769),(-480.464,143.015),world(THROAT,MOUTH-5.431),world(THROAT,MOUTH)]
TURN=WAY[-1]
WIDTH=7.2
APRON=.098
HUTS=(-31.471,-19.184,-7.632,-3.736)


def grade(s):
    import numpy as np
    # The original DEM includes canopy. Support a single near-horizontal
    # forecourt and blend to the wooded bank beyond the western gable.
    x,y,z=s.xx,s.yy,s.zz
    def ease(t):
        t=np.clip(t,0.,1.)
        return t*t*(3.-2.*t)
    box=(x>-540.)&(x<-464.)&(y>=136.)&(y<220.)
    a,b=x[box],y[box]
    blend=ease((a+534.)/22.)*ease((-466.-a)/6.)*ease((b-135.)/17.)*ease((213.-b)/21.)
    z[box]+=blend*(DATUM-z[box])
    # The old pad blending made a local trough behind the T junction.
    # Tie the 136 m contour to the P34 shoulder at (-480,136) and
    # interpolate onto the courtyard without disturbing the sports wall.
    box=(x>=-492.)&(x<=-476.)&(y>=136.)&(y<152.)
    a,b=x[box],y[box]
    shoulder=4.264-.015*(a+480.)
    if s.step==4:
        # Spread the grade break across the two triangles at the northeast
        # corner of the junction. Keep the cut under the basketball deck
        # east of -468 and the two approaches to the office unchanged.
        z[(x==-476.)&(y==132.)]=4.442
        shoulder[a==-476.]=4.112
        z[(x==-472.)&(y==136.)]=3.716
    z[box]=shoulder+(DATUM-shoulder)*ease((b-136.)/16.)
    if s.step==8:
        # The preview skips the x=-476 shoulder. Prevent its first two
        # neighbouring triangles from dipping below the road endpoint.
        box=(x==-472.)&(y>=136.)&(y<152.)
        z[box]=DATUM+.01*(152.-y[box])/16.
    # Reduce the old cross-fall at the western end of block 11. Never
    # touch the entry terrain at y=84 or its uphill kerb.
    box=(x>=-492.)&(x<=-472.)&(y>92.)&(y<120.)
    a,b=x[box],y[box]
    along=np.interp(b,(92.,96.,104.,112.,120.),(3.911,3.984,4.198,4.425,4.558))
    centre=np.interp(b,*np.array(WAY).T[::-1])
    high=ease((a+480.)/8.)*ease((120.-b)/11.)
    rise=.011*(a-centre)+np.where(a==-492.,.322,.0)
    # Retain a small shoulder at the wall. Its foundation starts below
    # 4 m, independently of the surface of the driveway.
    z[box]=along+rise+.226*high
    # Cut only the high shoulder across the street. The ramp landing,
    # measured trunks in the court and all nodes east of -488 stay put.
    col=int(np.flatnonzero(s.X==-488.)[0])
    edge=col-1
    yy=s.Y
    lead=ease((yy-30.)/19.)*ease((113.-yy)/17.)
    z[:,edge]+=lead*(z[:,col]+.024*s.step-z[:,edge])


def patio(v):
    return TARMAC+SLOPE*(v-MOUTH)

# Delineate the same foot surface in the scene and in the web viewer.
WEST_JAMB=THROAT-WIDTH*.5
EAST_JAMB=THROAT+WIDTH*.5
PAD=[(WEST_JAMB,MOUTH),(EAST_JAMB,MOUTH),(EAST_JAMB,MOUTH+.436),(-.581,-8.787),(.063,-8.116),
     (2.237,-7.961),(4.924,-7.72),(4.922,-4.29),(4.922,24.72),
     (-31.183,24.72),(-31.183,-7.338),(-11.42,-7.338),(-9.815,-7.78),(WEST_JAMB,-9.323)]
SLOPE=.0028
TIE=WAY[-6:]


def guide():
    return dict(frame=(X,Y,YAW),pad=PAD,levels=(MOUTH,TARMAC,SLOPE,APRON,WIDTH),way=TIE)


def surface(x,y,base):
    u,v=local(x,y)
    inside=False
    for j,(a,b) in enumerate(PAD):
        l,r=PAD[j-1]
        if (r>v)!=(b>v) and u<(a-l)*(v-r)/(b-r)+l:
            inside=not inside
    if inside:return patio(v)
    if v>MOUTH or y<TIE[0][1]:return None
    for (a,b),(l,r) in zip(TIE,TIE[1:]):
        if b<=y<=r and abs(a+(l-a)*(y-b)/(r-b)-x)<.5*WIDTH:
            return base+APRON-.073
    return None


def walks():
    yield "BankXishan","西山路向北走到坡脚院子",1.306,[*TIE[1:-1],*[world(*p) for p in [
        (-4.741,-11.356),(-5.079,-8.762),(-5.544,-6.651),(-6.502,-4.081),
        (-7.583,-1.622),(-7.802,1.617),(-7.773,6.412),(-7.684,10.043),
        (-7.737,13.992),(-8.471,16.692),(-10.153,17.678),(-12.025,17.915),
        (-15.625,18.041),(-19.234,18.057),(-21.337,17.642),(-22.08,16.301),
        (-22.291,14.636),(-22.629,12.631),(-23.379,10.203),
        (-23.394,7.071),(-22.807,5.178),(-21.246,4.312),(-19.335,3.982)]]]
    yield "BankXishanEave","西山路东厢的窗列与长棚",1.247,[world(u,v) for u,v in [
        (-3.084,-8.116),(-2.943,-6.473),(-2.49,-5.321),(-1.729,-4.796),
        (.273,-4.641),(1.798,-4.199),(2.379,-3.517),(2.716,-2.276),
        (2.826,-.042),(2.849,3.819),(2.883,7.236),(2.901,13.941),
        (2.769,19.508),(2.63,21.36),(2.391,23.27)]]


def gaze(key,x,y,z,a,b,s,blend):
    if key=="BankXishan":
        t=.466*blend(s,14.,20.)*blend(s,31.,25.)-.315*blend(s,35.,41.)*blend(s,49.,46.)
    else:
        t=.744*blend(s,9.,14.)*blend(s,27.,22.)
    dx,dy=a-x,b-y
    return x+dx*cos(t)-dy*sin(t),y+dx*sin(t)+dy*cos(t),z-.102
