"""Former #7. Photo-scale estimates for the roof and the northern return.

Parameter order is U, V, length, depth, top elevation and (on the
return) width and depth of the notch, yaw measured on the U/V plan.
See seven_back_fit.py.  U increases to the west, V to the north.
"""
from math import atan2,cos,sin,radians
import seven as b

BOXES={
    "copper":(32.13313458,24.98668774,2.830984,2.04334262,13.88481447),
    "metal":(32.09145249,33.16185168,2.91678762,1.79813401,14.97473002),
    "lean":(5.73254094,55.19513560,2.68395081,1.90952209,14.66207967)}
NORTH=(27.55886007,70.28752741,28.34955195,11.96296393,
       16.88863430,3.42088932,4.54156840,.69386534)
SKEW=atan2(68.871-b.SETBACK[2],26.623-b.SETBACK[0])
U,V,L,D,H,NOTCH,CUT,ANGLE=NORTH
A=radians(ANGLE)
C,S=cos(A),sin(A)
RING=((0.,0.),(0.,D),(L,D),(L,CUT),(L-NOTCH,CUT),(L-NOTCH,.0))
# Main groups of short white stacks from the 2-17 roof image.
STACKS=(
    (20.783,14.444),(20.615,19.656),(20.764,24.9),(20.495,29.983),
    (10.791,19.884),(10.571,25.035),(10.851,30.099),(10.895,34.802),
    (10.764,40.871),(10.784,47.14),(10.899,52.629),(10.635,58.889),
    (24.661,35.071),(23.132,41.117),(23.235,46.965),(23.02,52.703),
    (32.264,41.),(31.902,46.784),(32.139,52.446),(32.178,58.429),
    (31.998,64.184),(32.259,68.371),(32.343,30.076),(39.933,52.338),
    (39.955,58.185),(15.798,58.943),(20.407,59.104),(26.413,59.031),
    (26.5,64.917),(35.606,29.927),(20.926,64.787))


def uv(x,y):
    return U+C*x-S*y,V+S*x+C*y


def xy(x,y):
    return b.world(*uv(x,y))


# The east return is a higher storey of the kitchen yard. Its support
# slab is at the upper yard level. The plan below is not a survey.
FLOOR=7.916
LOFT=11.669
ROOF=16.438
LOW_ROOF=12.021
RIM=12.6869681
LOW=((11.1422369,D),(11.1422369,16.735016),(16.8206495,19.6503646),
     (L,19.6503646),(L,D))
WELL=(17.4557,18.9639,12.1979)
TANK=(26.346,18.136)


def local(u,v):
    return C*(u-U)+S*(v-V),-S*(u-U)+C*(v-V)
