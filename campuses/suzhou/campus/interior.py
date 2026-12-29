"""Entrance and suspended classroom, estimated from the completion sequence.

The floor and roof profiles belong to ridge.py. All parts in this module use
the teaching building's metre frame, north on +Y with the threshold at 0.
"""
from math import pi,cos,sin
from geometry import arc,lerp
from facade import glazed


def studio(s):
    """Projected classroom aligned to E2, NS and EW, with a west gallery bridge."""
    p=s.east('av_room','南雍楼 | 悬挂视听教室与短桥')
    cx,cy=12.99,-49.655

    def perimeter(t):
        curve=arc(cx,cy,15.1-t,16.8-t,pi-.656,pi+.656,32)
        return [(cx-t,-41.93-t),(3.28,-39.19-t),(1.7,-39.23-t)]+curve+[
                (1.7,-60.08+t),(3.28,-60.12+t),(cx-t,-57.38+t)]

    # Layered soffit under the suspended room. The front of the room lies
    # to the east and slightly lower than the gallery and the rear entrance.
    p.prism('paper',perimeter(.23),4.136,4.241)
    p.prism('light',perimeter(.096),4.233,4.313)
    p.prism('cloud',perimeter(0),4.309,4.498)
    p.prism('cloud',perimeter(.015),9.075,9.269)
    p.prism('tar',perimeter(.12),9.262,9.43)
    front=perimeter(.032)
    for j,(a,b) in enumerate(zip(front,front[1:])):
        low=8.15 if abs((a[1]+b[1])*.5-cy)<2.05 else 4.452
        if j==len(front)-2:
            p.wall('white',a,b,low,6.245,.168)
            glazed(p,a,b,6.22,8.84,1.32,'clear','alum',cross=1)
            p.wall('white',a,b,8.806,9.103,.168)
        else:
            p.wall('white',a,b,low,9.114,.135,.008)
        if j%4==2:p.cylinder('steel',*a,low,9.118,.012,6)
    p.slab('ivory',12.91,-57.39,13.071,-41.92,4.446,9.123)
    p.slab('iron',12.743,-54.35,12.921,-44.96,5.21,8.71)
    p.slab('paper',12.68,-54.19,12.78,-45.12,5.329,8.591)
    p.slab('cedar',11.34,-54.41,12.93,-44.94,4.48,4.687)
    for y in (-55.64,-43.67):
        for i in range(13):
            p.box('oak',12.817,y+i*.181-1.1,6.86,.158,.075,4.66,.34)
    # A four-metre passage connects the 2F spine to the back of the fan.
    p.slab('walk',-8.804,-51.55,.23,-47.79,4.898,5.25)
    for y in (-51.48,-47.84):
        p.rail((-8.75,y,5.245),(-2.02,y,5.245),1.097,1.4,glass=True)
        p.beam('light',(-8.73,y,4.875),(-2.07,y,4.875),.038,.043)
    seats=0
    for j in range(8):
        r=2.39+j*1.42
        floor=4.55+.10*j
        p.circlewall('base',cx,cy,r+.71,r+.71,1.42,4.476,floor,pi-.685,pi+.685,28)
        # Preserve the central aisle and aisles along both side walls.
        n=max(1,int((.60*r-.58)/.808))
        for h in (-1,1):
            for i in range(n):
                a=h*(.585+(i+.5)*.808)/r
                x,y=cx-r*cos(a),cy+r*sin(a)
                p.box('charcoal',x,y,floor+.237,.26,.25,.44,-a)
                p.box('lilac',x,y,floor+.465,.45,.59,.104,-a)
                p.box('lilac',x-.219*cos(a),y+.219*sin(a),floor+.73,.095,.593,.565,-a)
                p.box('oak',x+.443*cos(a),y-.443*sin(a),floor+.739,.242,.703,.045,-a)
                p.box('iron',x+.402*cos(a)+.278*sin(a),y-.402*sin(a)+.278*cos(a),
                      floor+.366,.053,.051,.73,-a)
                seats+=1
    for x in (1.14,4.63,8.17,11.30):
        for j in range(6):
            p.cylinder('light',x,-56.03+j*2.54,9.016,9.112,.129,10)
    for d in (43.,49.66,56.3):
        for x in (1.43,10.74):
            h=s.meta['section'][int(d)][1]-.64
            if x>4:h-=1.07
            if h>9.507:p.cylinder('steel',x,-d,9.328,h,.12,12)
            p.cylinder('light',x,-d,4.084,4.148,.143,12)
    for d in (43.07,56.2):
        p.cylinder('white',12.77,-d,.008,4.178,.237,18)
        p.cylinder('alum',12.77,-d,.008,.145,.266,18)
    s.meta['av_classroom']={'gallery':5.25,'front_floor':4.55,'ceiling':9.075,
                            'estimate_seats':seats,'stations':[39.19,60.12],
                            'x_limits':[-2.11,13.071],'door_y':[-51.48,-47.84]}


def portal(s):
    """Timber scrims, changing battens and orange island in front of classroom."""
    p=s.east('entry_fins','南雍楼 | 入口木格屏与折线吊顶')
    for L,R in [(-12.96,-4.526),(4.67,17.86)]:
        n=round((R-L)/.112)
        for j in range(n):
            x=L+(j+.5)*(R-L)/n
            p.box('oak',x,-10.22,2.232,.043,.101,4.465)
        for z in (.142,1.489,2.876,4.368):
            p.box('oak',(L+R)/2,-10.22,z,R-L,.156,.095)
        for j in range(5):
            p.box('cedar',L+j*(R-L)/4,-10.224,2.236,.116,.168,4.468)
    # The threshold stays low, then the timber ceiling opens up to a high,
    # slightly asymmetric centre line. The pitch is a photographic estimate.
    def section(d):
        t=max(0.,min(1.,(d-5.2)/25.9))
        q=t*t*(3.-2.*t)
        a=-6.59-1.8*q
        b=4.213
        z=4.685+4.13*q
        return (a,-d,z),(a*.418+b*.582,-d,z-.15-.241*q),(b,-d,z+.065)
    first,last=.27,39.04
    n=122
    for j in range(n):
        d=first+j*(last-first)/n
        U=section(d)
        V=section(d+(last-first)/n)
        for i,(u,v) in enumerate(zip(U,U[1:])):
            p.beam('oak' if j%4 else 'cedar',u,v,.102,.243)
            p.inclined('ivory',[u[:2],v[:2],V[i+1][:2],V[i][:2]],
                       [q[2]+.221 for q in (u,v,V[i+1],V[i])],.101)
            if j%9==5:
                x,y,z=lerp(u,v,.42)
                p.cylinder('light',x,y,z-.157,z-.106,.081,10)
        if j%9==5:
            x,y,z=U[1]
            p.cylinder('light',x,y,z-.16,z-.101,.084,10)
        if j<105:
            p.beam('light',U[0],V[0],.079,.071)
    p.box('cloud',-9.819,-5.41,4.785,6.5,10.36,.262)
    p.box('cloud',11.09,-5.41,4.79,13.72,10.36,.274)
    for d in (2.13,5.41,8.86):
        for x in (-9.56,7.52,11.41,15.22):
            p.cylinder('light',x,-d,4.604,4.674,.104,10)
    lounge=s.east('entry_seat','南雍楼 | 前厅弧形软座与茶几',level=1)
    x,y=-6.74,-17.05
    for j in range(6):
        a=1.64+j*.467;b=a+.452
        lounge.circlewall('steel',x,y,2.258,2.418,.611,.051,.183,a,b,6)
        lounge.circlewall('amber',x,y,2.412,2.64,.905,.184,.496,a,b,7)
        lounge.circlewall('amber',x,y,2.387,2.593,.278,.463,.787+.147*sin(j*.838),a,b,7)
        lounge.circlewall('cedar',x,y,2.402,2.61,.029,.423,.448,a,b,7)
    for i in range(3):
        lounge.cylinder('iron',x+.69+i*.622,y-.94+i*1.07,.024,.194,.213)
        lounge.cylinder('amber',x+.69+i*.622,y-.94+i*1.07,.192,.45,.377,20)
    lounge.cylinder('iron',x-.546,y,.028,.4,.09,10)
    lounge.cylinder('ivory',x-.546,y,.397,.45,.696,32)
