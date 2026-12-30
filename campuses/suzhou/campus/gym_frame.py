"""West gym. Metres relative to M1 253,452, grid north +y.

Photographs G05, G06 and V125. See survey/gymfit.py for the estimates,
the reserved observations and the limits of this two-view model.
"""
from math import cos,sin,tan,radians
from geometry import SCALE,mapxy

ORIGIN=(253.,452.)
FRONT=(-88.5030324,-.98094021,1.07849203,-.01553497,.05593414,
       296.62475589,401.21510874,265.56337182,.00112364)
OBLIQUE=(-69.44897751,-84.67153175,1.78646323,51.95946888,-.04423045,
         616.58807519,631.46822364,458.17045804,-.00478673)
GATES=(('G05','GymWest',798,352,FRONT),('G06','GymSW',1240,628,OBLIQUE))
BOX=(-37.08128959,24.48468687,59.14766948,24.30134145)
RED=(-59.60614636,102.68868343,1.47753515,11.5031577,42.52334563,
     16.50699768,1.78180728,237.9340702,.44541944)
END=88.5
FLUTE=.694


def radial(n,P=RED):
    """Tip x,y,z and inward-facing normal angle along the south half."""
    x,r,d,z,s,r2,v,r3,dz=P
    u=s*d/r
    t=min(n,s)*d/r
    q=min(max(u+(n-s)*d/r2,u),v)
    o=v-max(0.,(n-s)*d-r2*(v-u))/r3
    X=x+r*(1-cos(t))+r2*(cos(u)-cos(q))-r3*(cos(v)-cos(o))
    Y=-r*sin(t)-r2*(sin(q)-sin(u))+r3*(sin(o)-sin(v))
    return X,Y,z+dz*(t/u)**2,t+q-u+o-v


def point(x,y,z):
    return *mapxy(ORIGIN[0]+x/SCALE,ORIGIN[1]-y/SCALE),z


def views(s):
    for code,key,w,h,(x,y,z,a,e,f,u,v,r) in GATES:
        a,e=radians(a),radians(e)
        s.camera(key,'体育馆 · 竣工影像 '+code,point(x,y,z),
                 point(x+20*cos(a),y+20*sin(a),z+20*tan(e)),36*f/w,
                 offset=(u/w-.5,(v-h/2)/w),roll=r)
    for key,label,p,q,lens in [
            ('GymSouth','体育馆 · 南侧金属板',(-6.5,-157.4,17.16),(-6.5,0,17.16),35.),
            ('GymOblique','体育馆 · 南立面与运动场',(-52.2,-109.4,55.8),(3.1,0.,8.22),24.15),
            ('GymPeak','体育馆 · 折板接角',(-56.8,-74.3,14.65),(-36,-56.,17.634),32.57),
            ('GymRoof','体育馆 · 北端屋顶',(-31.8,116.13,98.87),(2.1,11.,6.),33.1),
            ('GymGlass','体育馆 · 双层玻璃厅',(-50.36,-72.98,1.65),(-27.54,-62.81,4.19),24.26),
            ('GymSteps','体育馆 · 入口与红肋',(-69.,-12.13,1.63),(-50.,-6.96,3.21),17.6),
            ('GymShade','体育馆 · 北侧树下',(-67.,50.,1.61),(-48.6,26.,5.37),24.8),
            ('GymSoffit','体育馆 · 西南折角',(-44.71,-65.77,1.61),(-38.78,-54.17,9.34),17.93),
            ('GymRim','体育馆 · 东北立面',(75.88,85.42,34.72),(-6.,5.9,11.),30.61),
            ('GymNorth','体育馆 · 北侧庭院',(17.4,80.95,1.626),(-24.41,56.6,7.92),21.38),
            ('GymLight','体育馆 · 屋顶采光带',(-10.8,58.9,29.88),(-1.,-42.,18.),26.98)]:
        s.camera(key,label,point(*p),point(*q),lens)
