"""West athletics field, five portals and suspended panels."""
from geometry import SCALE,mapxy
from facade import glazed
from stand_frame import FIELD,surface as vertex
from west_stand import build as tribune

EYE=(385.6163,452.,1.798)
TARGET=(253.,452.,27.537)
LENS=21.7592


def screen(s):
    import veil
    veil.facade(s)
    veil.solid_wing(s)
    veil.link(s)
    p=s.site('06_sport','gym_inner_door','文体中心 | 东厅连门',*FIELD,tags=(30,))
    # The ground route continues below the upper gallery.
    for a,b in [(-22.68,-7.22),(-4.78,4.78),(7.22,22.68)]:
        glazed(p,(-86.71,a),(-86.71,b),.027,5.096,1.251,'clear','steel')
    for sign in (-1,1):
        for y in (3.11,7.34,12.16,16.14):
            p.beam('scarlet',(-92.8,sign*y,.031),(-92.8,sign*(y+4.467),4.992),.531,1.19)
        p.box('light',-93.16,sign*3.43,2.54,.116,2.33,4.694)
    # Match the open stops on the two adjacent skins. The diagonal
    # bracing still occupies the inner edge of the portal.
    for a,b in [(-18.625,-7.22),(-4.78,4.78),(7.22,18.625)]:
        p.box('vision',-94.1,(a+b)*.5,2.572,.11,b-a,5.084)
    for y in (-7.23,-4.73,4.73,7.23):
        p.box('steel',-94.03,y,1.735,.133,.088,3.477)
    for sign in (-1,1):
        p.box('steel',-94.03,sign*6.,3.494,.137,2.59,.098)
        p.box('vision',-94.1,sign*6.,4.284,.11,2.44,1.631)
    for sign in (-1,1):
        p.beam('vermilion',(-86.91,sign*4.42,.016),(-86.91,sign*2.863,5.085),.954,1.642)
        p.box('light',-87.25,sign*3.49,2.964,.508,1.445,4.025)
        p.box('teak',-88.9,sign*1.39,1.372,.325,.187,2.733)
    for j in range(12):
        p.box('steel',-94.03,-17.6+j*3.2,2.527,.153,.191,5.098)


def cameras(s):
    from gym_frame import views
    views(s)
    import stand_frame
    stand_frame.views(s)
    def world(x,y,z):
        return (*mapxy(FIELD[0]+x/SCALE,FIELD[1]-y/SCALE),z)
    def station(key,label,eye,target,lens):
        s.camera(key,label,world(*eye),world(*target),lens)
    s.camera('WestField','西区运动场中轴',(*mapxy(*EYE[:2]),EYE[2]),
             (*mapxy(*TARGET[:2]),TARGET[2]),LENS)
    station('WestPass','看台下的穿场通道',(-43.59,.084,1.606),(-83.,0,1.92),27.11)
    station('StadiumRear','看台背面架空步道',(-71.45,-38.,1.61),(-60.13,13.38,3.74),23.)
    station('WestAisle','西看台入口',(-42.01,-14.59,1.61),(-54.61,-17.,3.63),19.3)
    station('WestVeil','文体中心筛墙',(-66.88,-19.61,4.1),(-84.37,4.11,10.31),20.2)
    station('TribuneAir','运动场看台低空',(-6.1,-83.,42.26),(-57.,.0,6.48),29.64)


def hall(s,park):
    import gym_shell
    gym_shell.build(s,park)
    from gym_ground import dropoff
    dropoff(s,park)
