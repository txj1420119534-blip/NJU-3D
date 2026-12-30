"""Canteen 17. Estimates in the Ren court frame, metres, +X east.

F ending sequence, 1200 x 675 measurement plane. The first three poses
were fitted with the roof. The last two use the housing alone. The original
frames, school maps and media are not required at build time.
"""
from math import radians,cos,sin,tan
from ren_frame import site

GATES=[
    ('RenTurnA',110.84,(103.477856,78.758458,21.724644,187.868532,2.525185,373.559051,599.160923,335.533476,-.584541)),
    ('RenTurnB',112.,(93.998496,97.961582,24.658636,200.024929,.446689,368.16126,602.807208,338.893475,-.531202)),
    ('RenTurnE',114.80,(63.403241,134.067942,34.779245,229.658815,-3.295008,396.773144,600.648828,338.262918,-.298658)),
    ('RenTurnC',112.84,(89.486022,111.351046,26.061331,208.508766,.416988,392.774075,597.949537,338.596235,-.491357)),
    ('RenTurnD',114.20,(70.869045,125.339242,31.868652,221.757131,-2.335106,379.335019,598.672346,336.751258,-.392383))]

# Plan measurements, the outer eave heights, return, extension and landing.
DIM=(64.9331,40.8505,.3498,77.7621,6.3435,12.1347,10.8355,12.0191,
     4.0462,11.4604,25.9585,119.3664,44.7394,77.2963,93.5331,9.7665,11.930)
(XS,YS,SKEW,YM,LOW,HIGH,REAR,N_TOP,DECK,WIDTH,XN,YN,XA,YA,YB,ZA,ZB)=DIM
ENTRY=.069
N_START=82.54


def east_s(y):return XS-(y-YS)*SKEW
def east_n(y):return XN-(y-YN)*SKEW
def porch(y):return XA-(y-YA)*SKEW


def views(s):
    def pt(x,y,z):return *site(x,y),z
    for key,sec,pose in GATES:
        x,y,z,a,b,f,u,v,r=pose
        t=radians(a)
        s.camera(key,f'仁园 · 十七食堂 F{sec:g}',pt(x,y,z),
                 pt(x+58*cos(t),y+58*sin(t),z+58*tan(radians(b))),
                 36*f/1200,roll=r,offset=((u-600)/1200,(v-337.5)/1200))
    for key,label,eye,target,f in [
        ('MealRiver','双折檐正面',(109.01,101.,10.86),(44.,79.49,5.66),24.1),
        ('MealGate','穿过首层门廊',(55.1,39.04,1.677),(54.,50.28,1.72),19.6),
        ('MealFins','临河遮阳板',(68.51,64.94,1.594),(49.,82.,5.344),21.8),
        ('MealBridge','架空平台下',(53.7,85.4,1.66),(32.53,80.2,2.55),20.43),
        ('MealRound','南端半圆与斜屋面',(79.5,42.,11.61),(57.42,51.4,4.),22.4),
        ('MealNorth','北端与勇园丙',(27.86,134.11,5.419),(17.98,116.84,6.15),23.2),
        ('MealRoof','西侧三角形平台',(12.3,72.11,59.63),(36.97,80.,6.99),24.14),
        ('MealEye','门前草地回望',(48.73,98.36,1.521),(42.,86.36,4.22),21.2),
        ('MealEnd','北餐厅端面与林荫道',(43.6,118.36,7.231),(24.,115.,6.81),20.57),
        ('MealSky','两座餐厅沿河展开',(96.,130.,74.),(37.,75.,7.46),26.5),
        ('MealLane','仁园己与北餐厅',(11.75,112.1,1.594),(11.92,95.,4.63),20.21),
        ('MealWall','二楼深窗近看',(59.73,73.64,6.564),(48.,86.37,6.37),23.63)]:
        s.camera(key,'十七食堂 · '+label,pt(*eye),pt(*target),f)


# West walls, interior hall doorlines and the exterior flight centre line.
SW=east_s(YM)-WIDTH
NW=XN-WIDTH
LIFT=(17.10,88.67)
STAIR_TOP=84.18
FLIGHT=3.68
LAND=1.557
STAIR_LENGTH=2*FLIGHT+LAND
STAIR_WIDTH=2.346
FACTOR=(1+SKEW*SKEW)**.5


def stair_xy(t,o=0.):
    """Travel from upper to lower landing, with true normal offset."""
    return (porch(STAIR_TOP)-1.978+(o-SKEW*t)/FACTOR,
            STAIR_TOP+(t+SKEW*o)/FACTOR)


def stair_z(t):
    k=max(0.,min(FLIGHT,t))+max(0.,min(FLIGHT,t-FLIGHT-LAND))
    return DECK-(DECK-ENTRY)*k/(2*FLIGHT)
