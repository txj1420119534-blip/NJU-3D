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
WAY=[(-493.,-322.),(-490.,-198.),(-489.,-44.),(-487.21,92.04),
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
    return TARMAC+.0028*(v-MOUTH)
