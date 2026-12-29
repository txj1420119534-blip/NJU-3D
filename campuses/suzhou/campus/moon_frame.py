"""The two circular doorways and two oblique screens in the glazed walk.

The spine frame, metres. The published images constrain the relative sizes.
An assumed 5.25 m storey, the west slot and the section set the scale and
placement. The taps in survey/moonfit.py can be re-fitted independently.
"""
from math import cos, sin, radians, tan

from geometry import wing

# Plan centres of the *north faces*, degrees measured from local west toward north.
PANELS=((-5.82,-68.72,15.662),(-4.032,-72.253,48.362),
        (-3.728,-77.715,66.310),(-5.82,-84.820,-11.120))
SPAN, HEIGHT = 2.577, 5.141
CENTRE, RADIUS, NECK = 1.106, .9515, .429
EAST, WEST, FIRST, PITCH = .399, -8.758, -70.898, 7.9825
COLUMNS=[(x,FIRST-j*PITCH) for x in (EAST,WEST) for j in range(5 if x==EAST else 3)]

# Project in the original photo or the reduced 756 x 425 FPV frame.
VIEWS=[
 ('A23','MoonShift',(1080,602),(2.500,-61.374,1.330,-114.736,.015,513.657,538.420,467.426)),
 ('F99','MoonIn',(756,425),(-5.529,-69.142,.799,-95.188,.127,350.651,373.354,212.748)),
 ('F100','MoonPass',(756,425),(-5.925,-71.869,.958,-90.547,-.765,346.916,379.224,212.521)),
 ('F101','MoonLine',(756,425),(-5.929,-75.259,1.277,-87.484,-2.567,344.153,378.484,211.440)),
 ('F102','MoonOut',(756,425),(-6.240,-79.800,.921,-83.219,-2.106,344.144,379.467,211.995))]


def point(x,y,z):
    return *wing(x,y),z


def local(panel,u,h,v=0.):
    x,y,a=panel
    a=radians(a)
    return x-u*cos(a)+v*sin(a),y+u*sin(a)+v*cos(a),h


def views(s):
    for ref,key,(w,h),(x,y,z,a,e,f,cx,cy) in VIEWS:
        a,e=radians(a),radians(e)
        s.camera(key,'月洞屏风 · '+ref,point(x,y,z),
                 point(x+20*cos(a),y+20*sin(a),z+20*tan(e)),
                 f*36/w,offset=(cx/w-.5,(cy-h/2)/w))
    for key,label,a,b,lens in [
        ('MoonAxis','月洞门 · 南望',(-5.82,-62.16,1.59),(-5.82,-84.82,2.24),24.3),
        ('MoonReed','月洞门 · 回望',(-6.42,-90.56,1.6),(-4.9,-77.66,2.31),21.3),
        ('MoonWindow','月洞门 · 狭院',(-7.51,-81.26,1.54),(-10.88,-73.09,3.64),22.4),
        ('SpineEast','中庭 · 自北向南',(3.31,-62.93,1.67),(3.91,-91.41,3.25),20.7),
        ('SpineWest','中庭 · 自南向北',(2.87,-100.61,2.94),(4.24,-63.91,3.21),20.1),
        ('SpineSeat','中庭 · 岛台与阅读角',(-2.61,-89.56,1.71),(3.68,-83.23,1.25),22.),
        ('ArcFlight','悬梯 · 朝北上行',(9.12,-105.19,3.46),(10.37,-95.01,5.53),20.9),
        ('ArcUpper','悬梯 · 转向教室',(9.61,-85.73,8.58),(7.87,-76.84,10.87),19.7),
        ('ArcBelow','悬梯 · 侧后方',(14.26,-97.24,1.65),(6.75,-82.5,4.61),20.8)]:
        s.camera(key,label,point(*a),point(*b),lens)
