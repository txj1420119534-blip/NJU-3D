"""West auditorium. Guide M1 roof planes and G02 south photographic controls.

The north foyer, west bow, stairs, foliage and joinery are estimates. Relief
uses an original undulating copper profile rather than copying the artwork.
"""
from math import cos,pi,sin
from geometry import rect
from facade import glazed
from hall_frame import CENTRE,point,south as facade_point,SX,SY,SZ,DIST,EYE,CY,front_y

PLINTH=1.481*SZ


def south(m):
    # A second skin stands clear of the sealed upper hall. The two side
    # recesses and eight lower lights read as dark at midday.
    m.slab('white',-23.91,-26.33,23.91,11.39,9.13,22.19)
    for k in (-1,1):
        m.box('cloud',22.11*k,-27.34,15.66,3.59,2.34,13.07)
        m.box('ivory',20.05*k,-28.22,14.87,.56,3.71,11.7)
        for q in range(1,9):
            m.box('sand',22.14*k,-28.52,9.31+q*1.424,3.45,.016,.015)
        for q in range(1,4):
            m.box('sand',(20.31+.9*q)*k,-28.522,15.64,.012,.016,12.95)
        m.box('cloud',17.21*k,-26.495,14.67,5.77,.319,11.32)
        for q in range(1,5):
            m.box('sand',(14.31+1.13*q)*k,-26.668,14.67,.014,.018,11.32)
    # Deep, stepped eave liner with a set-back inner soffit.
    m.box('charcoal',0,-28.11,20.51,39.83,4.16,.252)
    m.box('teak',0,-28.34,20.783,40.16,4.32,.334)
    m.box('steel',0,-28.39,20.942,40.33,4.41,.057)
    for i in range(96):
        m.box('teak',-19.78+.416*i,-28.11,20.351,.223,3.99,.079)
    # Eight main upper bays. Set the two inner posts closer to the sides
    # of each bay as seen in the gallery, rather than a uniform curtain.
    m.slab('screen',-14.25,-27.70,14.25,-27.59,11.99,20.48)
    w=28.50/8
    for i in range(8):
        for u in [0.,.241,.754]:
            x=-14.25+(i+u)*w
            m.box('charcoal',x,-27.713,16.235,.112 if not u else .066,.146,8.54)
    m.box('charcoal',14.25,-27.713,16.235,.112,.146,8.54)
    for z in [11.99,13.548,15.05,17.812,20.37]:
        m.box('iron',0,-27.723,z,28.65,.11,.087)
    m.box('steel',0,-27.21,11.923,28.87,1.51,.153)
    m.box('sand',0,-26.54,10.74,29.11,.36,2.23)
    for i in range(8):
        x=-12.19+i*24.38/7
        m.box('shadow',x,-26.805,10.487,1.67,.19,1.94)
        glazed(m,(x-.779,-27.01),(x+.779,-27.01),9.576,11.41,.779,'graphite',
               'charcoal',cross=1,mull=.067)
        m.box('alum',x,-26.927,9.567,1.702,.34,.092)


def place(park,m,kind,x,y,z,*args,**kwargs):
    park.local(m,kind,*facade_point(x,y,z),*args,**kwargs)


def front(m,park):
    m.slab('step',-24.,-45.22,24.,-31.,-.187,.047)
    m.stair('step',0,-43.61,.047,5.55,29.88,1.481-.047,9,pi/2,'stone')
    m.slab('walk',-15.,-38.06,15.,-32.2,-.16,1.481)
    m.slab('base',-25.03,-32.34,25.03,-26.43,.074,9.21)
    for i in range(9):
        m.box('lintel',0,-32.352,.662+i*1.034,50.02,.024,.015)
        for k in range(20):
            m.box('lintel',-24.6+k*2.476+(i%2)*.922,-32.35,1.169+i*1.034,.011,.016,1.02)
    # This decorative insert has no lettering or copied motifs.
    m.slab('tar',-12.29,-33.78,12.29,-32.21,1.32,6.95)
    m.slab('cloud',-11.60,-34.05,11.60,-33.61,1.89,6.51)
    for j in range(91):
        x=-11.249+.25*j
        t=(j+.5)/91
        lo=2.57+.49*cos(t*5*pi-.54)+.147*sin(8*pi*t)
        hi=5.92+.185*sin(4*pi*t+.63)+.109*cos(11*pi*t)
        y=-34.048-.052*sin(t*59.)
        m.box('redwood',x,y,(hi+lo)*.5,.252,.189,hi-lo)
        for q in range(3):
            m.box('teak' if (q+j)%5 else 'clay',x,y-.122,
                  lo+(hi-lo)*(.21+.241*q+.073*sin(j*.34+q)),.247,.073,.062)
    # Side cheek walls frame the broad stair. Keep an open route from
    # the public path to the top landing on the central axis.
    for k in (-1,1):
        m.box('base',k*18.99,-37.68,2.031,8.06,10.85,4.25)
        m.box('stone',k*18.99,-37.68,4.231,8.16,10.94,.191)
        m.box('tar',k*19.27,-33.92,3.517,10.17,3.14,7.31)
        m.box('sand',k*19.27,-33.92,7.204,10.32,3.2,.195)
        for j in range(3):
            place(park,m,'shrub',k*(16.06+2.36*j),-39.44,4.29,.36*j,
                       conf=3 if j==1 else 1,k=2.34,mode='spec')
        for j in range(2):
            m.box('slate',k*(14.99+j*6.87),-43.56,1.817,.139,.143,3.56)
            m.box('steel',k*(14.99+j*6.87),-43.56,3.58,.61,.184,.16)
            m.box('opal',k*(14.99+j*6.87),-43.708,3.571,.51,.113,.074)
        for j in range(36):
            place(park,m,'shrub',k*(14.41+j*.514),-43.73+.28*sin(j*.54),-.074,
                       j*.27,k=.76+.23*sin(j*1.21),conf=(1,4,3)[j%3],mode='spec')
        for i in range(5):
            x=k*(18.95+i*3.18);y=-45.95+1.074*i
            place(park,m,'tree',x,y,-.122,k*.75+i*.323,k=1.49+.29*cos(i),conf=i%4,mode='shore')
            support(m,x,y)
    # A sparse young tree with tripod bracing breaks the symmetry of the bank.
    x,y=.68,-56.93
    place(park,m,'tree',x,y,-.104,.041,k=1.57,conf=4,mode='shore')
    support(m,x,y)
    # Small planted margins, grass and stone apron to meet the promenade.
    m.slab('walk',-18.05,-47.76,18.05,-44.31,-.179,.029)
    m.slab('stone',-14.34,-51.62,14.34,-47.53,-.184,.007)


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
    import numpy as np
    m=s.site('03_central','auditorium','大礼堂 | 南檐、前厅外墙与展墙',*CENTRE,tags=(2,))
    # The G02 construction module uses the original facade grid. Resolve it
    # once into metres, before other parts or scene transforms are attached.
    south(m)
    front(m,park)
    vertices=np.frombuffer(m.xyz,np.float32).reshape(-1,3)
    vertices[:,0]*=SX
    vertices[:,1]=front_y(vertices[:,1])
    vertices[:,2]*=SZ
    del vertices
    s.avoid(m,rect(-2.4,-5.41,69.78,77.12))
    s.avoid(m,rect(0.,-42.,58.17,10.88))
    for key,title,build_part in [
            ('hall_roof','双重檐与方格天窗',roof),
            ('hall_wings','架空柱廊、露台与西弧廊',frame),
            ('hall_foyer','北侧门厅与双侧登台梯',lounge)]:
        p=s.site('03_central',key,'大礼堂 | '+title,*CENTRE,tags=(2,))
        build_part(p,park)
    s.camera('HallShift','移轴 · 大礼堂南檐',point(0,-DIST,EYE),point(0,0,EYE),
             28,offset=(-3/672,(CY-224)/672))
    s.camera('HallPlaza','临湖展墙及台阶',point(-10.81,front_y(-49.27),1.638),
             point(1.81,front_y(-32.48),5.19),21)
    s.camera('HallRamp','台阶侧面',point(10.69,front_y(-38.26),2.946),
             point(-8.2,front_y(-37.23),3.42),21.46)
    s.camera('HallWest','西侧弧廊',point(-40.13,-23.41,1.56),point(-30.13,1.07,6.72),23.7)
    s.camera('HallNorth','北侧前厅',point(-11.,35.81,1.68),point(1.,23.38,5.63),20.)
    s.camera('HallShore','礼堂南岸',point(.13,-73.42,2.25),point(.13,-14.1,10.64),24.)
    hall_frame.cameras(s)
