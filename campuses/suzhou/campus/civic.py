"""Camera gates for the west-campus administration and library precincts."""
from math import sin, cos, radians, tan
from geometry import SCALE, mapxy

OFFICE=(637.54,628.02)


def uv(center,x,y):
    return center[0]+x/SCALE,center[1]-y/SCALE


def xyz(center,x,y,z):
    return (*mapxy(*uv(center,x,y)),z)


def station(s,center,key,title,gate,pose):
    w,h=gate
    x,y,z,a,b,f,u,v=pose
    t=radians(a)
    at=xyz(center,x+60*cos(t),y+60*sin(t),z+60*tan(radians(b)))
    s.camera(key,title,xyz(center,x,y,z),at,36*f/w,
             offset=((u-w/2)/w,(v-h/2)/w))


def office_cameras(s):
    station(s,OFFICE,'OfficeShift','行政楼 · 南阶正面',(922,615),
            (-.149,-104.770,3.636,89.944,1.469,681.340,461.996,412.762))
    station(s,OFFICE,'OfficeOblique','行政楼 · 东南斜视',(799,449),
            (34.493,-55.916,2.631,121.975,5.257,553.562,403.526,294.588))
    for key,title,a,b,lens in [
        ('OfficeStair','行政楼 · 题字与台阶',(-13.18,-89.83,1.625),(.28,-31.54,7.41),23.),
        ('OfficePorch','行政楼 · 门廊东眺',(-11.74,-18.36,2.751),(7.19,-14.61,3.01),21.),
        ('OfficeFoyer','行政楼 · 塔下门厅',(-2.12,-9.43,2.77),(1.72,-1.12,3.18),18.6),
        ('OfficeExit','行政楼 · 回望前院',(.27,-3.9,2.76),(.63,-23.7,2.36),21.),
        ('OfficeTower','行政楼 · 白栏与星徽',(14.88,-31.1,14.47),(.09,-7.95,22.36),27.),
        ('OfficeAir','行政楼 · 西南俯看',(-66.93,-112.76,63.59),(2.18,-30.1,7.04),24.97),
        ('OfficeBack','行政楼 · 北侧',(-34.17,54.42,9.64),(-2.88,9.39,10.02),20.69),
        ('OfficeWalk','行政楼 · 两翼间的连廊',(-32.59,-6.4,2.77),(-53.4,-6.53,2.53),20.46),
        ('OfficeWing','行政楼 · 东翼红窗',(22.4,-74.46,2.776),(49.34,-45.25,6.47),22.),
        ('OfficeWingBack','行政楼 · 东翼与中央塔',(79.,-85.7,32.73),(27.67,-31.21,7.21),24.5)]:
        s.camera(key,title,xyz(OFFICE,*a),xyz(OFFICE,*b),lens)
    for key,label,a,b,span in [
        ('OfficeFront','行政楼 · 主楼正立面',(0,-66.,16.42),(0.,0.,16.42),77.73),
        ('OfficePlate','行政楼 · 无遮挡正投影',(0,-22.71,20.56),(0.,0.,20.56),72.87),
        ('OfficeNorth','行政楼 · 背立面',(0.,45.,15.61),(0.,0.,15.61),80.6),
        ('OfficePlan','行政楼 · 俯视',(0.,-30.,218.),(0.,-30.,0.),209.91)]:
        s.camera(key,label,xyz(OFFICE,*a),xyz(OFFICE,*b),35.,span)
