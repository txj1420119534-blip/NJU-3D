"""Auditorium. The copper-coloured screen faces the smaller western pool.

Its relief is original. Masonry, door locations, planting, access, railing
profiles and the interiors are estimates. See survey/hallfront.py.
"""
from math import cos,pi,sin
from itertools import pairwise
from geometry import rect
from facade import glazed
from hall_frame import (
    CENTRE,panel as point,DIST,EYE,CY,AW,AY,AZ,GW,GY,GZ,GB,RW,RY,RZ,RB,
    BW,BZ,PLINTH,OUTER,INSET,RUN,DECK,curve)


def west(m):
    m.slab('ivory',-20.326,-24.339,20.326,11.283,8.757,19.358)
    m.slab('stone',-20.729,-25.142,20.729,-23.421,DECK,19.376)
    m.slab('sand',-17.087,GY+.977,17.087,-24.966,DECK,17.056)
    m.slab('ivory',-19.458,-25.608,19.458,-24.998,DECK,18.956)
    for k in (-1,1):
        m.box('limestone',k*17.786,-26.263,11.584,3.487,2.158,13.071)
        m.box('ivory',k*16.348,-27.262,11.012,.578,1.567,11.928)
        for j in range(9):
            m.box('stone',k*17.756,-27.347,DECK+.395+j*1.531,3.53,.036,.016)
        for j in range(4):
            m.box('stone',k*(16.68+j*.778),-27.349,11.721,.019,.019,12.658)
        m.box('porcelain19',k*19.816,-24.978,12.11,.839,1.642,14.499)
        m.box('charcoal',k*20.403,-25.226,12.494,.269,.411,13.293)
        m.box('alum',k*20.429,-25.517,12.731,.154,.199,12.99)
    m.slab('steel',-AW,AY,AW,-25.639,AZ-.13,AZ)
    m.slab('teak',-AW+.189,AY+.071,AW-.189,-25.932,AZ-.277,AZ-.127)
    m.slab('charcoal',-AW+.242,AY+.093,AW-.242,-25.994,AZ-.389,AZ-.271)
    for j in range(11):
        m.box('light',-15.1+j*3.022,-27.836,AZ-.405,.428,.108,.034)
    for j in range(6):
        m.box('graphite',-13.45+j*5.391,-25.641,17.834,1.152,.153,.53)
    # Upper hanging window and eight narrow lights below.
    m.slab('graphite',-GW,GY,GW,GY+.246,GB,GZ)
    m.slab('lab_bay',-GW+.04,GY+.166,GW-.04,GY+1.124,GB+.067,GZ+.16)
    m.slab('anodized',-GW-.09,GY-.109,GW+.09,GY+.788,GZ-.046,AZ-.308)
    for i in range(17):
        x=-GW+2*GW*i/16
        m.box('anodized',x,GY-.047,(GZ+GB)/2,.112,.124,GZ-GB+.193)
        if i%4==1:
            m.box('steel',x+.37,GY-.087,(GZ+GB)/2,.047,.058,GZ-GB)
    for z in (GB,GB+.786,GB+2.589,GZ-2.233,GZ):
        m.box('charcoal',0.,GY-.071,z,2*GW+.089,.112,.068)
    m.box('anodized',0.,GY+.092,GB-.122,2*GW+.389,.781,.205)
    for i in range(8):
        x=(-3.5+i)*2.957
        m.box('inside',x,GY+.847,7.178,1.375,.315,4.211)
        glazed(m,(x-.619,GY+.635),(x+.619,GY+.635),DECK+.064,GB-.482,.67,
               'greyblue','rail19',cross=1,mull=.06)
        m.box('alloy',x,GY+.611,DECK+.123,1.417,.212,.254)
    for x in (-14.403,14.403):
        m.slab('graphite',x-.935,GY+.614,x+.935,GY+1.32,DECK,DECK+2.711)
        m.box('alloy',x,GY+.549,DECK+1.272,.098,.089,2.462)


def memorial(m):
    # The profile of the sloping cheek walls stays behind the inscription
    # field. Build the copper artwork as its own abstract undulation.
    def strip(name,a,b,depth,thickness,lo,hi):
        m.prism(name,[(a,curve(a)+depth),(b,curve(b)+depth),
                     (b,curve(b)+depth+thickness),(a,curve(a)+depth+thickness)],lo,hi)
    guides=[-BW]+[-RW+2*RW*j/64 for j in range(65)]+[BW]
    for i,(a,b) in enumerate(pairwise(guides)):
        if i in (0,65):
            for j in range(18):
                x=a+(b-a)*j/18
                y=a+(b-a)*(j+1)/18
                strip('base',x,y,0.,.892,.261,BZ)
                strip('stone',x,y,-.021,.933,BZ-.099,BZ)
            continue
        strip('base',a,b,.076,.892,.261,BZ)
        strip('stone',a,b,-.021,.992,BZ-.099,BZ)
        strip('cloud',a,b,0.,.125,RB,RZ)
        for z in (RB,RZ):
            strip('alabaster',a,b,-.048,.153,z-.054,z+.054)
        if i in (1,64):
            strip('alabaster',a,b,-.069,.179,RB,RZ)
        if i in (1,2,63,64):continue
        t=(i-.5)/64
        lo=RB+.407+.093*cos(t*5*pi-.54)+.087*sin(8*pi*t)
        hi=RZ-.394+.123*sin(4*pi*t+.63)+.063*cos(11*pi*t)
        strip('redwood',a,b,-.087-.041*sin(59*t),.159,lo,hi)
        for j in range(3):
            h=lo+(hi-lo)*(.21+.241*j+.08*sin(i*.259+j))
            strip('teak' if (i+j)%5 else 'clay',a,b,-.173,.129,h-.039,h+.048)


def front(m,park):
    # Concentric risers, their landing, the independent arc wall and two
    # stairs behind it. Ground faces meet the slightly raised promenade.
    m.slab('walk',-23.24,-50.107,23.24,-26.113,-.184,OUTER)
    r=18.89
    def patch(a,b,y,v,z):
        m.prism('step',[(a,curve(a)+y),(b,curve(b)+y),(b,curve(b)+v),
                        (a,curve(a)+v)],-.111,z)
    for j in range(78):
        x=r*(2*j/78-1)
        u=r*(2*(j+1)/78-1)
        for i in range(8):
            ny=-INSET-RUN+RUN*i/8.
            patch(x,u,ny,ny+RUN/8.,OUTER+(PLINTH-OUTER)*(i+1)/8)
        m.prism('stone',[(x,curve(x)-INSET),(u,curve(u)-INSET),
                         (u,-33.044),(x,-33.044)],-.15,PLINTH)
    memorial(m)
    # 21 risers behind the wall. The two landings adjoin the side galleries.
    for k in (-1.,1.):
        m.stair('step',k*10.146,-34.136,PLINTH,5.242,16.249,DECK-PLINTH,21,pi/2,'stone')
        m.box('stone',k*18.434,-31.572,(DECK+PLINTH)*.5,.375,5.31,DECK-PLINTH+.91)
        m.rail((k*18.23,-34.133,PLINTH+.108),(k*18.23,-28.894,DECK),1.085,1.17,'rail19')
        m.rail((k*2.149,-34.154,PLINTH+.108),(k*2.149,-28.894,DECK),1.085,1.17,'rail19')
        m.slab('walk',k*18.241,-34.071,k*19.214,-28.897,.016,DECK)
        m.box('base',k*20.113,-38.699,1.796,2.549,8.212,3.855)
        m.box('stone',k*20.113,-38.699,3.788,2.678,8.314,.139)
        for x in (19.403,20.721):
            for y in (-35.698,-37.809,-40.136,-41.19):
                park.local(m,'shrub',k*x,y,3.836,x*y,k=.794,conf=1,mode='spec')
        for j in range(4):
            x=k*(20.618+3.023*j)
            y=-46.173+1.497*j
            park.local(m,'tree',x,y,-.061,k*.715+.71*j,k=1.157+.212*cos(j),conf=j%4,mode='shore')
            support(m,x,y)
        for j in range(19):
            park.local(m,'shrub',k*(19.097+j*.753),-43.435+.286*sin(j*.472),.031,
                       j*.91,k=.692+.107*sin(j*1.518),conf=(1,4,3)[j%3],mode='spec')
        for x in (17.178,21.034):
            m.box('slate',k*x,-43.112,1.451,.104,.148,2.991)
            m.box('steel',k*x,-43.112,2.886,.598,.131,.132)
            m.box('opal',k*x,-43.186,2.84,.514,.134,.067)
        # Screened recesses below the returning platform.
        m.slab('base',k*20.411,-32.714,k*29.619,-32.268,.034,DECK+.862)
        m.slab('ivory',k*20.307,-32.805,k*29.682,-32.113,DECK+.801,DECK+.966)
        m.slab('stone',k*19.192,-34.071,k*30.111,-23.116,DECK-.694,DECK-.004)
        m.slab('walk',k*19.132,-32.622,k*32.143,-22.973,-.168,.038)
        m.slab('limestone',k*20.144,-34.378,k*20.606,-29.271,.048,DECK+.716)
        m.rail((k*30.014,-34.014,DECK),(k*30.014,-23.292,DECK),1.079,1.41,'iron',True)
    m.slab('stone',-20.621,-28.933,20.621,-20.363,DECK-.733,DECK)
    m.slab('stone',-1.961,-34.088,1.961,-27.782,PLINTH-.023,DECK)
    m.slab('base',-2.028,-33.349,2.028,-28.161,DECK-.042,DECK+.292)
    m.slab('green',-1.915,-33.233,1.915,-28.269,DECK+.243,DECK+.311)
    x,y=1.226,-55.476
    park.local(m,'tree',x,y,-.087,.041,k=1.525,conf=4,mode='shore')
    support(m,x,y)
    s=m.scene
    s.avoid(m,rect(0.,-47.,68.331,22.531))


def support(m,x,y):
    for k in (0,1,2):
        a=.288+k*2*pi/3
        m.tube('teak',(x+1.159*cos(a),y+1.159*sin(a),-.107),
               (x+.11*cos(a),y+.11*sin(a),2.61),.067,.048,7)
    # Hollow collar around the sapling. A solid cap blocked the trunk.
    m.circlewall('bark',x,y,.216,.216,.067,2.56,2.72,n=12)


def build(s,park):
    import hall_frame
    from hall_body import frame, roof, lounge
    m=s.site('03_central','auditorium','大礼堂 | 西檐、前厅外墙与展墙',*CENTRE,deg=-90,tags=(2,))
    s.meta['west_wall']=dict(yaw=-90,source='Wall in V124, south wing in V125, east wing in G07.')
    west(m)
    front(m,park)
    s.avoid(m,rect(-2.8,-3.131,71.06,81.05))
    s.avoid(m,rect(0.,8.623,71.111,58.873))
    s.avoid(m,rect(-37.462,0.,10.184,48.878))
    for key,title,build_part in [
            ('hall_roof','双重檐与方格天窗',roof),
            ('hall_wings','架空柱廊、露台与北廊',frame),
            ('hall_foyer','东侧门厅与双侧登台梯',lounge)]:
        p=s.site('03_central',key,'大礼堂 | '+title,*CENTRE,deg=0 if key=='hall_roof' else -90,tags=(2,))
        build_part(p,park)
    s.camera('HallShift','移轴 · 大礼堂西檐',point(0,-DIST,EYE),point(0,0,EYE),
             28,offset=(-3/672,(CY-224)/672))
    s.camera('HallPlaza','临湖展墙及台阶',point(-10.81,-51.7,1.638),
             point(1.81,-37.83,5.19),21)
    s.camera('HallRamp','台阶侧面',point(11.191,-41.78,2.926),
             point(-8.2,-39.692,3.42),21.46)
    s.camera('HallWest','西侧弧阶',point(23.86,-47.83,1.76),point(4.127,-27.52,5.32),23.7)
    s.camera('HallNorth','北侧回廊',point(-40.13,-23.41,1.56),point(-30.13,1.07,6.72),23.7)
    s.camera('HallEast','东侧前厅',point(-11.,35.81,1.68),point(1.,23.38,5.63),20.)
    s.camera('HallShore','礼堂西岸',point(.13,-73.42,2.25),point(.13,-14.1,10.64),24.)
    hall_frame.cameras(s)
    import west_wall
    west_wall.views(s)
