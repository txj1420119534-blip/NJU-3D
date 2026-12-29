"""Editable local dimensions for the two arts courts in metres."""
from math import radians,cos,sin

GRADE=-2.02
PAVING=-1.937
CENTER=-353.869
GALLERY=-258.05
STREET=-241.
EYE=(-240.988535,355.212347,PAVING+1.566662,126.615421,.056153,-.878335)
HORIZON=(.07503285,.99915276)
AIR=(-328.233007,264.719806,25.873925,-9.18626,.023585,-.394225)
RIG=(("north",0.,7.),("west",270.,9.),("south",180.,3.),("salon",124.,6.))


def views():
    # Rectilinear study views in the working frame. Preserve camera height.
    x,south,z=EYE[:3]
    for key,heading,pitch in RIG:
        a,b=radians(heading),radians(pitch)
        yield ("2-15_"+key,key,(x,-south,z),
               (x+20.*sin(a)*cos(b),-south+20.*cos(a)*cos(b),z+20.*sin(b)),24.)
