"""Canteen 19, measured in local axes of 14. See survey/diningfit.py."""
from math import degrees
from three_frame import AX,T,BASE,point
from stand_frame import ORIGIN,AIR,frame

PARAM=(66.312663,129.247338,99.358845,194.664254,104.228765,133.242713,
       106.962289,147.634472,102.782391,170.682749,17.245146,
       68.881398,133.207113,88.661539,151.335948,80.409136,167.243733,21.687903,
       78.619477,177.132226,91.624633,188.31305,20.907854)
(X,Y,U,V,M,F,B,R,H,S,Z,W,Q,D,J,K,L,C,A,E,G,N,P)=PARAM
GROUND=.062
DECK=16.764
LEVELS=(GROUND,5.712,11.204,DECK)
ENTRY=85.18
WEST=152.921
CROSS=162.437


def part(s,key,title):
    return s.site('04_science',key,'十九食堂 · '+title,*BASE,deg=degrees(T),tags=(39,))


def bezier(a,b,c,d,n):
    def at(t):
        u=1.-t
        return tuple(u**3*x+3.*t*u*u*y+3.*t*t*u*w+t**3*v for x,y,w,v in zip(a,b,c,d))
    return [at(j/n) for j in range(n)]


def flank():
    # The long, faceted sweep is held to both views at these stations.
    return (bezier((96.544,Y),(100.213,Y),(103.097,130.668),(M,F),8)+
            bezier((M,F),(105.938,137.119),(B,142.224),(B,R),9)+
            bezier((B,R),(B,156.26),(104.645,162.742),(H,S),16)+
            bezier((H,S),(100.822,179.162),(99.579,187.995),(U,V-3),14)+
            [(U,V-3)])


def outline():
    return [(X+1.7,Y)]+flank()+[(U-1.5,V),(X+1.5,V),(X,V-3),(X,Y+3)]


def glass(offset=0.):
    # Smooth the transition into both end walls inside the curved canopy.
    points=[]
    for x,y in flank()[8:]:
        a=min(1.,max(0.,(y-R)/(V-3-R)))
        b=max(0.,(R-y)/(R-F))
        points.append((x-3.12-.12*a-.07*b+offset,y-1.9*a+1.*b))
    return points


def shell(offset=0.):
    curve=glass(offset)
    return ([(X+3.455-offset,Y+1.855-offset),(95.635+offset,Y+1.855-offset)]+curve+
            [(94.452+offset,V-1.933+offset),(X+3.091-offset,V-1.933+offset),
             (X+1.357-offset,V-4.138+offset),(X+1.357-offset,Y+4.187-offset)])


def service():
    return [(W,Q),(D,Q)]+bezier((D,J),(D,158.27),(85.012,165.323),(K,L),9)+[(K,L),(W,L)]


def kiosk():
    return [(A,E),(G,E),(G,N-2.92),(G-3.,N),(A,N)]

LO=73.694
HI=79.289
END=81.737
OUT=141.821
IN=144.073
SOUTH=140.698
NORTH=145.196


def views(s):
    frame(s,ORIGIN,'RefectoryFlight','十九食堂 · V125',AIR,604.,339.75,(2759.,1032.))
    for k,t,a,b,lens in [
        ('Air','西岸总览',(179.341,225.277,69.714),(86.237,159.811,7.931),37.18),
        ('Full','湖对岸正面',(190.19,162.248,11.54),(102.387,162.248,9.59),38.87),
        ('South','汇文路入口',(112.88,117.651,1.674),(86.347,133.212,7.613),24.83),
        ('Curve','湖边看飘檐',(119.194,127.73,1.676),(104.496,155.492,7.841),22.338),
        ('North','北岸看露台',(121.722,211.678,13.77),(90.165,182.85,9.841),26.131),
        ('Rear','公共科研平台侧',(56.391,133.943,1.706),(66.731,152.579,6.327),20.615),
        ('Approach','西侧入口',(62.063,160.84,1.694),(68.831,153.694,3.216),19.26),
        ('Gate','南侧入内',(85.19,125.193,1.663),(85.194,143.771,2.651),19.818),
        ('Room','取餐大厅',(85.18,149.811,1.702),(76.944,162.125,2.549),23.43),
        ('Water','弧窗临湖',(92.847,160.289,1.706),(104.612,148.711,2.068),23.165),
        ('West','餐厅西望',(91.937,169.671,7.431),(75.19,175.423,8.214),24.6),
        ('Lane','沿湖侧廊',(108.914,159.511,1.684),(102.567,180.343,5.471),22.8),
        ('Stair','餐厅内梯',(71.023,141.263,1.706),(79.817,143.076,3.914),20.373),
        ('Return','半层转角',(80.981,144.836,4.611),(73.189,143.606,5.861),22.83),
        ('Garden','屋顶转角',(96.13,141.113,18.424),(91.23,182.891,18.391),24.78),
        ('Kiosk','北端采光亭',(96.25,171.922,18.458),(85.742,183.725,18.987),23.36),
        ('Rail','上层望水亭',(101.939,150.822,12.844),(145.853,135.096,6.107),34.461),
        ('Service','西侧转折屋面',(46.874,161.684,34.116),(84.928,156.691,13.38),23.996),
        ('Inside','从湖岸入座',(99.063,162.413,1.694),(85.329,162.412,2.038),22.818)]:
        s.camera('Refectory'+k,'十九食堂 · '+t,point(*a),point(*b),lens)
