"""Centennial pavilion. Adjustable estimates in avenue coordinates.

See century_fit.py for the independent rays. These are visual controls
rather than construction drawings or independently surveyed heights.
"""
from math import cos,sin,radians
import orchard

ROAD=(-335.95054,196.171,8.846627,138.766816,.174834,.111857)
X,Y=-295.780917,-219.80286
DECK,CAP,BEAM=11.777804,18.56772,15.063415
R,B=1.606181,2.361334
ANGLE=radians(.109484)
C,S=cos(ANGLE),sin(ANGLE)


def place(u,v):
    return X+C*u-S*v,Y+C*v+S*u


def local(x,y):
    a,b=x-X,y-Y
    return C*a+S*b,C*b-S*a


def ring():
    return [(-R,R),(-R,-R),(B-R,-R),(B-R,-B-R),(B+R,-B-R),
            (B+R,-B+R),(R,R-B),(R,R)]


def views():
    # The principal directions are changed to inspect the roof.
    # Full square cube-face comparisons remain separate.
    import dining
    return [(("Centenary"+str(i),label,(x,-south,z),(*place(B*.5,-B*.5),14.89),f),0.)
        for i,(label,(x,south,z,*_),f) in enumerate([
            ("2-09 路旁",ROAD,70.),("2-04 南侧",orchard.ORCHARD,83.),
            ("2 西北侧",orchard.GARDEN,94.),("2-17 竹山远景",dining.campus(dining.HILL),101.)])]

# Supplemental registration using the line paint. Keep the original
# ROAD and its render rig for the unchanged before/after camera pair.
JUNCTION=(-337.089133,195.885061,8.800278,138.340471,.004367,.014967)
COMMERCIAL=(-307.555052,127.622489,51.558311,-14.113137,.427324,.345101)
