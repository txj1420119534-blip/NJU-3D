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
    q.circlewall('stone',0,0,94.3,94.3,2.61,-.053,.031,lo=-2.38,hi=2.51,n=86)
    q.circlewall('fern',0,0,88.21,88.21,1.89,-.047,.026,lo=-2.38,hi=2.51,n=86)
    import tech_ab
    from tech_crossing import crossing,southern_garden
    deck(s,park)
    crossing(s,park)
    southern_garden(s,park)
    for k in range(2):tower(s,park,k)
    for key in 'ab':tech_ab.tower(s,park,key)
    import tech_cafe,tech_west
    tech_cafe.build(s,park)
    tech_west.build(s,park)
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
