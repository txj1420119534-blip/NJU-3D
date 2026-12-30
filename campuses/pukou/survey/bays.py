"""Two roadside rooms at the upper dorms. Metres in the avenue frame.

Corners, feet and paired barred windows are visible. Estimate one common
envelope at two independent poses, with the doorway on the east. Use the
northeastern roof corner projected to the toe as the plan origin.
"""
from math import cos,sin,radians

SURVEY=(-337.0035387,60.6918077,-.3997402,1.0050902,
        -460.269352,120.9934347,-.0598221,4.2729425,
        7.5410203,3.4023901,3.6997615,1.0232029,
        2.140582,1.1457826,.9241423,2.7049319)
ROOMS={8:SURVEY[:4],11:SURVEY[4:8]}
WIDTH,DEPTH,HEIGHT,NOTCH,FIRST,SPAN,SILL,LINTEL=SURVEY[8:]
# Keep the second bay out of the fit. Nominal 3.13 m axis interval.
PITCH=3.13


def world(i,u,v,*extra):
    x,y,ang,z=ROOMS[i]
    a=radians(ang)
    return x+u*cos(a)-v*sin(a),y+v*cos(a)+u*sin(a),*extra
