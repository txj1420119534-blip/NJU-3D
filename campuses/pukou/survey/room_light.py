"""Nominal fill-light boundaries in the pre-grid campus frame, metres.

Each renderer gets the same three vec4s for each room. The forward axis
points from the centre of the semicircle towards the avenue. The dining
axes follow the service counter instead. No campus positions live here.
"""
from math import cos,hypot,isfinite,sin
import struct


WINGS=(16,17,19,20,22,23)
COUNT=1+len(WINGS)
ABSENT=[0.]*12


def areas(scene):
    meta=scene["metadata"]
    result=[list(ABSENT) for i in range(COUNT)]
    hall=meta.get("dining")
    if hall and "dining15" in scene["assets"]:
        x,y,base,az,patches=hall
        floor=base+patches[1][-1]
        # Spot the small vestibule before the dining room fans out.
        # Include the market sign, without flooding the exterior walls.
        result[0]=[x,y,floor-.034,floor+3.557,cos(az),sin(az),-2.413,25.912,
                   -22.672,22.672,1.914,4.048]
    grid=meta.get("residence")
    if grid:
        x,y,base,az=grid[:4]
        c,s=cos(az),sin(az)
        limits={n:(lo,hi,h,radius2) for n,lo,hi,h,radius2 in grid[15]} if len(grid)>15 else {}
        for n,u,v,direction,*_,top in grid[13]:
            if f"home{n}" not in scene["assets"]:continue
            if direction not in (-1,1):raise ValueError("Invalid portal direction")
            # Old scene manifests did not include the asymmetric returns.
            lo,hi,h,radius2=limits.get(n,(-12.26,12.26,3.092,21.33))
            result[1+WINGS.index(n)]=[x+c*u-s*v,y+s*u+c*v,base+top-.024,base+top+h,
                                     c*direction,s*direction,grid[7]-.01,radius2**.5,
                                     lo,hi,.014,radius2]
    for row in result:
        if row==ABSENT:continue
        if not (all(map(isfinite,row)) and row[2]<row[3] and
                abs(hypot(*row[4:6])-1.)<1.e-6 and row[6]<row[7] and
                row[8]<row[9] and row[11]>0):
            raise ValueError("Invalid room")
    return result


def trailer(scene):
    # The native reader accepts pre-P60 files too. Retain the PKE2
    # camera layout so compact and survey rigs can reuse the same data.
    values=[v for room in areas(scene) for v in room]
    return struct.pack(f"<4sI{COUNT*12}f",b"PKL1",COUNT,*values)
