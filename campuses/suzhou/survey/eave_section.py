"""Control sections of the glass fold west of the eastern teaching wing.

Use stations in the ridge module, in metres. Supply tuples in (x,y,z)
for the local mesh. Protect the two storey corridor and bridge openings.
The inner fascia and its lamp centres stay on their own earlier datum.
"""
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from hill_plan import ridge,require,grade
import atrium_roof as original

START=66
END=130
# Sill at 110, two rates north of the link, end near the south stairs.
BASE=(4.560,6.020,.024,.16574,9.650,6.050)
# Station, x and z for the lower and upper joints. The surfaces of the
# bellows nearly meet at d=90. Do not drive a zero-length rib there.
FOLDS=(
    (78,10.56,16.882,10.16,17.522),
    (84,10.33,17.668,10.02,18.094),
    (90,9.834,18.812,9.770,19.046),
    (96,11.10,16.170,9.942,17.153),
    (102,11.21,13.996,10.092,15.148),
    (106,11.20,13.327,10.160,13.881),
    (110,11.15,12.632,10.190,13.343),
    (114,11.10,11.402,10.190,13.343),
    (120,11.28,9.561,10.190,13.343),
    (126,11.62,7.565,10.190,13.343),
    (130,11.92,6.140,10.190,13.343),
)


def sill(parameters,d):
    X,Z,r,t,v,k=parameters
    h=np.asarray(d)
    a=np.where(h<=110,X+r*(110-h),X+(v-X)*(h-110)/20)
    b=np.where(h<=110,Z+t*(110-h),Z+(k-Z)*(h-110)/20)
    return np.stack((a,-h,b),axis=-1)


def section(d,h):
    old=original_edge(d,h)
    if d<=START:return old
    require(d<=END,'south roof extent')
    x,z=sill(BASE,d)[[0,2]]
    u,v,w,l,g=np.array(FOLDS).T
    X,Z,A,H=(np.interp(d,u,k) for k in (v,w,l,g))
    t=np.clip((d-START)/12.,0.,1.)
    if t<1.:
        a=original_edge(START,ridge.height(START))
        x=4.453+t*(x-4.453)
        # Keep the inner valley on the hall side of the glass. The garden
        # rises to its outer sill with a separate upstand.
        z=original.fascia(d,h)*(1.-t)+t*z
        X,Z,A,H=((1.-t)*p+t*q for p,q in zip(
            (a[1][0],a[1][2],a[2][0],a[2][2]),(X,Z,A,H),strict=True))
    require(X>x+.42 and Z>z+.06 and A<X-.05 and H>Z+.17 and A<old[3][0],
            ('fold reversed',d))
    return [tuple(map(float,(a,-d,b))) for a,b in ((x,z),(X,Z),(A,H))]+[old[3]]


# Hold the original while generating an isolated alternative clerestory.
original_edge=original.edge


def trace(f=section):
    return np.array([f(d,ridge.height(d)) for d in range(60,131,2)],dtype=float)
