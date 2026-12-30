"""Purple Garden #56. Local x,y match the administration building.
Use z in campus metres, the street level, not the administration podium.
"""
from civic import OFFICE,PODIUM,xyz
from geometry import mapxy,rotate,AXIS

ORIGIN=mapxy(*OFFICE)
Z=.036
DOOR=13.467
XW=-62.94
HALL=(-31.34415,42.87555,.40748,11.65668,12.17991,9.59253,5.86627,1.18222)
TOWER=(2.431,63.322,2.498)
STEPS=15
RIDGE=9.371
CAM_123=(-566.349378,-761.130905,342.039839,51.3195304,-20.8776478,
         14924.259,1913.2238,1081.47920,.00138623654)


def pos(x,y,z=Z):
    return xyz(OFFICE,x,y,z-PODIUM)


def step(x,y,z=Z):
    u,v,h=pos(x,y,z)
    return (*rotate(u,v,-AXIS),h)


def hall(x,y,z=Z):
    u,v=rotate(x,y,HALL[2])
    return HALL[0]+u,HALL[1]+v,z


def views(s):
    from stand_frame import frame
    from hall_frame import FLIGHTS
    _,_,gate,pose=FLIGHTS[0]
    f=gate[0]/3840.
    frame(s,OFFICE,'VioletEarlier','紫园 · V123.32',CAM_123,1480.,832.5,(12.,311.))
    frame(s,OFFICE,'VioletLater','紫园 · V125 侧翼遮挡',(*FLIGHTS[1][-1],0.),
          464.,261.,(1435.,285.))
    for key,w,x,y in [('VioletFlight',1653.,0.,221.),('VioletDetail',912.,32.,416.)]:
        frame(s,OFFICE,key,'紫园 · V124 裁窗',(*pose,0.),w*f,w*f*9/16,(x*f,y*f))
    for key,label,a,b,lens in [
        ('VioletEye','西墙月窗',(-70.47,2.426,1.71),(-62.685,18.731,2.243),24.361),
        ('VioletEntry','西门',(-75.41,13.48,1.739),(-62.84,13.471,2.948),23.118),
        ('VioletInside','进园',(-61.45,13.32,1.666),(-48.31,27.161,2.41),20.736),
        ('VioletWall','东望云墙',(-47.51,25.128,1.69),(-29.78,36.06,2.817),23.197),
        ('VioletHall','院内厅堂',(-29.411,22.622,1.657),(-34.32,39.031,3.74),25.13),
        ('VioletCourt','厅堂正面',hall(.0,-11.164,1.681),hall(.0,0.,4.963),13.734),
        ('VioletLane','西墙外',(-65.728,45.19,1.666),(-62.917,31.034,1.942),22.288),
        ('VioletDeck','小亭西望',(2.988,63.291,4.137),(-12.323,62.211,1.732),18.533),
        ('VioletSeat','堂内',hall(.442,3.127,1.901),hall(-.182,-7.23,1.746),18.46),
        ('VioletEastDoor','堂内望东',hall(-4.147,1.372,1.901),hall(7.153,-.213,1.672),21.2),
        ('VioletStairs','后场看行政楼',(-2.361,49.213,1.666),(0.,27.391,6.847),19.61),
        ('VioletTurn','北廊',(-24.784,48.11,1.763),(-7.462,56.11,3.734),21.333),
        ('VioletTower','园亭',(-6.94,61.738,1.69),(3.912,64.02,3.61),19.124),
        ('VioletSide','北侧背墙',(-11.866,87.14,9.72),(-36.335,33.467,3.18),32.91),
        ('VioletOffice','园外看行政楼',(-44.2,25.6,13.62),(-1.451,12.6,11.722),30.415),
        ('VioletAir','全园斜视',(-111.49,1.521,54.41),(-29.684,31.421,1.732),33.641),
        ('VioletRoof','屋面、前庭和北侧小院',(-1.923,15.11,25.681),(-33.65,41.12,2.32),26.37),
        ('VioletWest','门内向西',(-52.29,13.48,1.642),(-63.136,13.25,2.47),21.57),
        ('VioletNorth','北门与小亭',(13.45,46.25,1.668),(-12.113,55.17,3.43),21.411)]:
        s.camera(key,'紫园 · '+label,pos(*a),pos(*b),lens)
    s.camera('VioletPlan','紫园 · 院落关系',pos(-26.,36.,145.),pos(-26.,36.,0.),36.,162.)


def roof_marks(values):
    x,y,a,l,d,z,h,tip=values
    def f(u,v,w):
        X,Y=rotate(u,v,a)
        return x+X,y+Y,w
    r=l/2
    return [f(-r,0,z),f(r,0,z),f(-r-.978,-d/2,h+tip),
            f(r+.978,-d/2,h+tip),f(-r-.978,d/2,h+tip)]

# Straight controls are walkable in both directions. Buffer them to
# form the actual paths. The two entry surfaces share the street datum.
WALK_IN=[(-65.63,DOOR),(-55.42,DOOR),(-51.84,16.566),(-51.103,22.37),
         (-47.412,27.364),(-49.327,33.819),(-45.564,37.293),hall(-11.54,0.)[:2]]
WALK_OUT=[hall(11.54,0.)[:2],(-17.57,46.116),(-15.5,43.978),(-9.521,43.978),
          (-3.522,43.173),(0.,43.103),(0.,42.278)]
FRONT=[WALK_IN[4],(-43.094,29.582),(-36.566,28.392),(-31.379,30.09),
       hall(0.,-8.147)[:2],(-21.22,35.811),(-18.861,41.045),WALK_OUT[2]]
COURT=[WALK_IN[1],(-57.718,17.611),(-57.841,26.501),(-58.177,29.625),
       (-55.46,31.446),WALK_IN[5]]
NORTH=[WALK_IN[-2],(-45.132,44.431),(-41.038,44.618),(-39.592,46.601),(-35.03,50.327),
       (-31.31,53.967),(-29.638,58.612),(-26.419,59.396),(-25.16,55.31),
       (-24.271,51.711),(-20.716,52.103),WALK_OUT[0]]
BEND=[WALK_OUT[0],(-19.92,51.749),(-20.381,55.631),(-19.884,58.317),
      (-14.266,61.144),(-8.334,63.322),(-5.981,63.322)]
WEST=[(-65.326,DOOR),(-65.269,28.747),(-65.386,45.016),(-65.189,50.832)]
