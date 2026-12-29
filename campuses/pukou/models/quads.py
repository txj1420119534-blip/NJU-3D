"""Humanities block on the west side of the central axis."""
from math import pi
from blocks import wing
from details import stairs,canopy,glass_wall,sign


def humanities(c):
    key=c.group("humanities","文科综合楼",ref="w835972451 · VR 1-03 / 08 / 17",xy=(-79,-91))
    p=c.part(key,"entry")
    z=-3.08
    # Recessed glazing below the strict rhythm of the stone face.
    for x in (-110,-39.5):
        wing(c,key,x,-91,z,37.6,17.3,3,"office",h=3.75,angle=pi/2,lift=3.91,
             mat="clad",supports=False,bay=4.45)
        with p.at(x,-91,z):
            p.box(0,0,1.89,16.4,36.7,3.78,"dark")
            for s in (-1,1):
                with p.at(s*8.36,0,0,s*pi/2):
                    glass_wall(p,0,0,0,37.1,3.57,1,19,"frost")
                    p.box(0,-.66,3.53,37.8,1.46,.129,"rail")
            for s in (-1,1):
                with p.at(0,s*18.47,0,pi if s>0 else 0):
                    glass_wall(p,0,0,0,16.48,3.58,1,8,"frost")
            p.box(0,0,.1,18.3,38.1,.22,"slate")
        c.obstacle(key,x,-91,16.8,37.2,z,16)
    wing(c,key,-75,-75,z,53.1,10.45,4,"office",h=3.8,mat="clad")
    wing(c,key,-75,-109,z,53.1,10.5,4,"office",h=3.8,mat="clad")
    p.box(-75,-116,z+2.31,16,5.65,4.55,"wall")
    glass_wall(p,-75,-118.89,z,14.45,3.87,1,8)
    canopy(p,-75,-120,z+3.78,16.9,3.2)
    stairs(p,-75,-123,z-.36,15.5,6,.38,.14,base=z-.65)
    sign(p,"文科综合楼",-30.73,-107.51,z+10.19,.86,"gold",yaw=pi/2,spacing=1.64,vertical=True,serif=True)
    c.obstacle(key,-75,-116,16,5.65,z,4.6)
