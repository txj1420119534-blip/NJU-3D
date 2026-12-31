"""West lawn north of Xiping. Coordinates relative to Jinling Avenue.

The fitted values are estimates. The last four numbers for each distant
station adjust the local rendering only. See service_fit.py for units.
"""
from math import cos,sin,degrees
import dining as d
import residence
import yun

# SW corner, length, depth, parapet height. Auxiliary angle in radians.
FLAT=(-97.043168,-17.855696,17.923148,8.246513,5.136393)
ROT=.006326
# NW corner, length, depth, high and low edges, awning extension & edge,
# apparent height of the distant foot, dimensions and top of the N return.
ROOF=(-68.673033,-11.792839,17.962771,6.774176,4.478176,2.819417,
      1.976109,2.380114,.499139,4.307476,5.380229,3.600675)
SHIFT=(-.005642,-.336557,-2.11424,-.275592,5.512269,.895341,-2.26379,-.00109)
FIT=FLAT+(ROT,)+ROOF+SHIFT
LANE=-39.143
NORTH_LIMIT=-37.231
SOUTH_LIMIT=-41.061
TURN=-80.414
FENCE=(-72.826,-48.868,-37.035,-20.713)
GAP=(-61.732,-58.418)
# Two unobtrusive boxes, outside corners and the silhouette of the pole.
# Only the perspective constrains depth here. Keep within the green verge.
CASES=((-46.691,-28.054,.722,.668,.471,2.215),
       (-45.72,-20.814,.635,1.116,.339,2.571))
MAST=(-45.176,-35.879,7.311,2.434)
# Crops in the raw square face, legacy name, side, x, y, width, height,
# projection factor and code for the numeric fit.
VIEWS={
    "MeadowFlat":("2-06","l",8448,2291,6183,1726,1884,.57,"flat"),
    "MeadowRed":("2-06","d",8448,0,4710,2410,1978,.44,"roof"),
    "MeadowWing":("2-06","l",8448,1029,7178,2242,1266,.49,"wing"),
    "MeadowDoor":("2-03","b",5632,0,2560,2560,930,.68,"east"),
    "MeadowGate":("2-03","b",5632,0,2038,2560,1372,.56,"gate"),
    "MeadowFar":("2-20","f",8704,4608,5120,2048,1024,.63,"winter"),
    "MeadowField":("2-17","r",8704,1536,6656,2560,2048,.55,"high"),
    "MeadowYard":("2-17","r",8704,1570,7710,1486,988,.76,"yard"),
    "MeadowBike":("2-06","b",8448,6018,7419,1414,1020,.77,"bike"),
    "MeadowBend":("2-03","r",5632,3622,2658,2010,866,.62,"bend"),
    "MeadowPost":("2-03","r",5632,3081,1391,2296,1849,.36,"pole")}


def point(x,y):
    a,b=x+70.,y+14.
    return -70.+a*cos(ROT)-b*sin(ROT),-14.+a*sin(ROT)+b*cos(ROT)


def replace(x,y):
    if not (-757.<x<-652. and -193.<y<-98.):return False
    a,b=d.local(x,y)
    return (-128.<a<-48.4 and -41.6<b<43.3 or
            -48.4<=a<-38.95 and -41.8<b<45.8)


def stations(delta):
    # x, south, z, degrees clockwise, pitch and roll. Shift the distant
    # views in ENU. 2-06 and 2-03 stay fixed to the Hall 15 solution.
    x,s,z,yaw,p,r=yun.stations()[2]
    u,v=d.local(x,-s)
    hill=(u,-v,z-d.Z,yaw+degrees(d.ANGLE),p,r)
    def adjusted(camera,change):
        x,s,z,yaw,p,r=camera
        a,b,c,h=change
        return x+a,s-b,z+c,yaw+h,p,r
    def hall(camera):
        return camera[0]+d.DX,camera[1]-d.DY,*camera[2:]
    return {"2-03":hall(d.EYE),"2-06":hall(d.AIR),
            "2-17":adjusted(hill,delta[:4]),"2-20":adjusted(residence.WINTER,delta[4:])}


def windows():
    eyes=stations(SHIFT)
    return {name:(k,f,d.campus(eyes[k]),round(n*t),round(x*t),round(y*t),round(w*t),round(h*t))
            for name,(k,f,n,x,y,w,h,t,_) in VIEWS.items()}
