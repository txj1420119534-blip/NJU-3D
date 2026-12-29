"""Innovation district and conference hotel. Approximate built elevations."""
from math import pi,sin,cos
from geometry import rect,arc,ring,mapxy,rotate,SCALE,lerp
from facade import block,glazed,red_bays,ribbon,local
from research import link,lab,shade_bank


def institute(s,park):
    from tech import tower
    from tech_green import deck
    u,v=1188,781
    q=s.site('11_innovation','innovation_ring','科创大厦 | 环形园与广场',u,v,tags=(21,))
    q.cylinder('walk',0,0,-.144,-.024,104.6,99)
    q.circlewall('stone',0,0,94.3,94.3,2.61,-.053,.031,n=98)
    q.circlewall('fern',0,0,88.21,88.21,1.89,-.047,.026,n=98)
    q.slab('step',-10.5,-96,10.5,96,-.091,.012)
    q.slab('step',-89.,-11.32,89.,11.32,-.089,.014)
    q.slab('lawn',-7.9,-75.74,7.9,72.44,.012,.038)
    q.cylinder('stone',0,0,.039,.54,7.5,39)
    q.cylinder('pond',0,0,.541,.59,6.7,39)
    q.cylinder('lawn',0,-78,.03,.17,9.45,39)
    deck(s,park)
    for i in range(7):
        for j in (-1,1):
            park.local(q,'tree',j*5.25,-69.58+9.19*i,.042,i*.26,k=.68,conf=i%3)
    for k,(i,j) in enumerate([(-1,1),(1,1),(-1,-1),(1,-1)]):
        if k<2:
            tower(s,park,k)
            continue
        key='innovation_'+str(k+1)
        p=s.site('11_innovation',key,'科创大厦 | 内院 '+str(k+1),u+i*39.76,v-j*40.72,tags=(21,))
        # North bars are eight visible storeys. Sections of the southern
        # courts step down to reveal the roof line in the video looking north.
        w=54.66;d=57.8
        s.avoid(p,rect(0,0,w+1.3,d+1.3))
        h=4.11;top=8 if j>0 else 5 if i<0 else 7
        for sign in (-1,1):
            y=sign*20.11
            floors=top if sign>0 else (top if j>0 else max(4,top-2))
            # Solid return bands separate deep scarlet sun-breakers.
            p.box('inside',0,y,2.6+h*(floors-1)*.5,w-.97,16.8,4.81+(floors-1)*h)
            p.box('stone',0,y,.08,w+.6,17.87,.31)
            for a in (-1,1):
                Y=y+8.8*a
                if a>0:A,B=(-w/2,Y),(w/2,Y)
                else:A,B=(w/2,Y),(-w/2,Y)
                # Keep the positive normal outdoors.
                A,B=B,A
                glazed(p,A,B,.11,5.13,1.93,'jade','charcoal',cross=1)
                red_bays(p,A,B,5.12,floors-1,3.03,h,.665,'bluebrick',seed=k*6)
                for l in range(19):
                    x=-w/2+l*w/18
                    if l%2==k%2:
                        p.box('scarlet',x,Y+a*.37,5.12+h*(floors-1)*.5,.159,.78,h*(floors-1)+.25)
            roof=5.12+(floors-1)*h
            p.box('roof',0,y,roof+.13,w,17.8,.31)
            shade_bank(p,0,y,roof+.17,29.7,6.41,10)
            for side in (-1,1):
                x=side*w/2
                a,b=(x,y-8.8*side),(x,y+8.8*side)
                glazed(p,a,b,.1,5.14,1.94,'jade','charcoal')
                red_bays(p,a,b,5.12,floors-1,2.91,h,.59,'bluebrick',seed=2*k)
            if j<0 and sign<0:
                p.box('iron',0,y-11.2,5.29,w+1.17,5.19,.52)
        for side in (-1,1):
            if k==2 and side>0:
                link(p,18.,0,6.8,22.51,9.23)
                continue
            x=18.51*side
            if j<0:
                block(p,x,0,17.44,22.6,.01,4,4.21,'glass','slate','vision',1.71)
                continue
            p.box('graphite',x,0,16.82,17.41,22.62,33.69)
            for a in (-1,1):
                X=x+a*8.8
                A,B=(X,-11.34*a),(X,11.34*a)
                glazed(p,A,B,0,5.13,1.92,'jade','charcoal',cross=1)
                red_bays(p,A,B,5.12,7,2.83,h,.63,'bluebrick',seed=3)
            p.box('tar',x,0,34.,17.41,22.64,.36)
        p.box('lawn',0,0,.012,16.7,18.64,.086)
        park.local(p,'tree',2.1,2.3,.054,k*.5,k=.89,conf=k%3)
        if j>0:
            if i<0:link(q,0,j*46.08,35.57,6.1,13.34)
            if i>0:link(q,0,j*46.08,35.57,6.1,17.45,False)
        if j<0:
            link(q,44.83*i,0,5.72,34.47,9.23,True,'rouge')
            link(q,44.83*i,0,5.64,34.47,13.34,False,'vermilion')
        for side in (-1,1):
            for hgt in (13.73,18.06):
                if j<0 and hgt>13.73:continue
                # Projecting crimson room frames at the corners.
                p.box('winery',side*23.63,-29.21,hgt,8.07,2.71,.49)
            if j>0:
                p.box('rouge',side*27.46,-29.31,15.91,.51,2.76,4.61)
    p=s.site('11_innovation','innovation_cafe','科创大厦餐厅',1268,782,tags=(40,))
    lab(s,p,0,0,23.2,68.44,3,4.29,'ivory','jade','service',shade=True)
    for j in range(8):
        park.local(p,'human',sin(j)*3.5-13.6,-29.+j*8.16,-.013,j*.44)
    # Outline for automatic roadside planting, separate from the building asset.
    s.avoid(q,ring(0,0,104.9,104.9,60))


def exchange(s,park):
    p=s.site('11_innovation','forum','国际学术交流中心 | 双塔与内望庭',1259,933,tags=(35,))
    w=53.36; d=17.21
    p.slab('step',-33.,-38.,32.,38.,-.145,-.019)
    p.slab('pond',-17.1,-8.8,17.1,8.8,-.016,.016)
    s.avoid(p,rect(0,0,63,78))
    for i in (-1,1):
        y=i*20.2
        for j in range(9):
            x=-24.94+j*6.23
            p.box('bluebrick',x,y,3.85,1.22,1.,7.88)
        p.box('charcoal',0,y,7.66,w+.19,d+.11,.42)
        p.box('inside',0,y,26.46,w-.73,d-.68,37.09)
        p.box('tar',0,y,45.31,w,d,.31)
        p.box('steel',0,y,45.62,w+.44,d+.51,.29)
        for side in (-1,1):
            Y=y+side*d/2
            glazed(p,(-w/2,Y),(w/2,Y),7.83,45.14,1.61,
                   ('jade','sky','jade','vision'),'charcoal',cross=10)
            for j in range(34):
                x=-w/2+w*j/33
                p.box('alum' if j%3 else 'charcoal',x,Y+.29*side,26.39,.133,.862,37.56)
            p.box('slate',0,Y+.22*side,38.37,w+.19,.79,.74)
            X=w/2*side
            glazed(p,(X,y-d/2),(X,y+d/2),7.64,45.,1.79,'screen','iron',cross=10)
            for j in range(6):
                p.box('alum',X+side*.646,y-d/2+j*d/5,25.99,1.57,.42,38.14)
            p.box('redwood',X*.71,Y*.78,3.87,1.23,.948,7.87)
        for j in range(4):
            p.box('base',-15.+10*j,y,46.19,6.38,6.,1.06)
    for sign in (-1,1):
        x=sign*23.68
        link(p,x,0,6.18,24.28,13.63)
        link(p,x,0,6.18,24.28,41.12)
        for y in (-9.2,-4.6,0,4.6,9.2):
            p.box('slate',x+3.12*sign,y,26.41,1.17,.536,38.67)
    # Wide conference podium, ventilated sawtooth roof and low garden gallery.
    p=s.site('11_innovation','forum_wing','国际学术交流中心 | 报告厅与会议裙房',1311,929,tags=(35,))
    lab(s,p,0,0,53.13,61.11,3,5.11,'bluebrick','jade','plain',shade=True)
    for i in range(10):
        x=-26.56+i*5.31
        p.inclined('alum',[(x,-31.2),(x+4.05,-31.2),(x+4.05,31.2),(x,31.2)],
                   [15.84,18.43,18.43,15.84],.27)
        p.inclined('vision',[(x+4.05,-31.2),(x+5.31,-31.2),(x+5.31,31.2),(x+4.05,31.2)],
                   [18.43,15.84,15.84,18.43],.16)
    p=s.site('11_innovation','forum_garden','交流中心花园长廊',1220,932,tags=(35,55))
    block(p,0,0,22.3,14.6,-.01,2,4.11,'glass','charcoal','vision')
    s.avoid(p,rect(0,0,24,16))
    for sign in (-1,1):
        link(p,4.2,sign*14.6,24.44,4.61,4.14,False)
        for j in range(6):
            p.box('steel',-8.1+j*4.61,sign*14.6,2.04,.216,.211,4.1)


def build(s,park):
    import tech_frame
    institute(s,park)
    exchange(s,park)
    tech_frame.views(s)
    for k,title,a,b,lens in [
            ('Science','科创大厦',(1108,680,1.68),(1172,753,21.1),21),
            ('Innovation','科创庭院',(1187,873,4.1),(1187,748,17.67),28),
            ('Forum','国际学术交流中心',(1201,997,1.62),(1251,936,27.67),19),
            ('ForumHigh','交流中心内庭',(1259,934,40.1),(1257,926,0),21),
            ('SouthEast','东南组团',(1000,1120,146),(1191,773,13),34),
            ('EastField','东区运动场',(1027,601,1.62),(928,450,10.61),39),
            ('EastGroup','东区组团',(1277,100,361),(940,466,4),31)]:
        s.camera(k,title,(*mapxy(*a[:2]),a[2]),(*mapxy(*b[:2]),b[2]),lens)
