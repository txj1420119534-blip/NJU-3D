"""Courts between the running track and science building 21 (M1, M2, G18, F32)."""
from math import pi,cos,sin,acos,hypot
from geometry import rect,rotate,GRID,arc,ring
from tech_frame import HOOPS,CENTER
from civic import xyz

X,Y,A,U,V=HOOPS
RIGHT=U*1.5+.85
LEFT=-44.262
NORTH=V+15.43
SOUTH=-V-.431
ANGLE=GRID+A
CENTER3=xyz(CENTER,X,Y,0.)


def world(x,y,z):
    u,v=rotate(x,y,ANGLE)
    return CENTER3[0]+u,CENTER3[1]+v,z


def stripe(m,x,y,r,lo=0.,hi=2*pi,width=.057,z=-.004,n=52):
    a=arc(x,y,r+width*.5,r+width*.5,lo,hi,n)
    b=arc(x,y,r-width*.5,r-width*.5,lo,hi,n)
    for i in range(n):
        m.poly('line',[(*p,z) for p in (a[i],a[i+1],b[i+1],b[i])])


def board(m,k,x,y,sign):
    # A folded steel support and a transparent board. The centre vertex
    # belongs to the horizontal bracket, used for the resection check.
    Y=y+sign*13.036
    T=y+sign*15.378
    m.slab('post_dark',x-.271,T-.317,x+.271,T+.317,-.024,.141)
    m.beam('post_green',(x,T,.13),(x,T-sign*.536,2.607),.341,.341)
    m.beam('post_green',(x,T-sign*.536,2.515),(x,Y+sign*.192,3.336),.224,.214)
    m.beam('post_dark',(x,T-sign*.827,2.78),(x,Y+sign*.21,3.684),.098,.117)
    for i in (-1,1):
        k.beam('post_green',(x,T-sign*.523,2.539),
               (x+i*.709,Y+sign*.05,3.401),.069,.071)
        m.box('clear',x+.45*i,Y,3.494,.899,.026,1.05)
        k.box('white',x+.888*i,Y,3.494,.029,.061,1.057)
        k.box('white',x,Y,3.494+.509*i,1.794,.061,.028)
        k.box('white',x+.291*i,Y,3.277,.027,.041,.459)
        k.box('white',x,Y,3.277+.216*i,.577,.041,.028)
        m.box('post_green',x+.103*i,Y+.089*sign,3.444,.206,.178,.10)
    yy=Y-sign*.381
    m.box('cherry',x,Y-.084*sign,3.043,.166,.227,.071)
    m.circlewall('scarlet',x,yy,.235,.235,.023,3.029,3.056,n=18)
    for j in range(10):
        a=j*.2*pi
        for sign in (-1,1):
            b=a+sign*.35
            front=(x+.219*cos(a),yy+.219*sin(a),3.036)
            bottom=(x+.132*cos(b),yy+.132*sin(b),2.641)
            k.tube('white',front,bottom,.004,n=4,cap=False)


def basketball(m,k,x,y,paint='court_pale',key='court_mid'):
    # 28 x 15 with rectangular paint and 6.75 m arcs.
    # Four portions share the midpoint of the painted court.
    for i in (-1,1):
        for j in (-1,1):
            m.slab(paint,x,y,x+i*7.66,y+j*14.155,-.078,-.018)
    for sign in (-1,1):
        m.box(key,x,y+sign*11.119,-.021,4.91,5.766,.013)
        k.box('line',x+sign*7.5,y,-.01,.056,28.07,.009)
        k.box('line',x,y+sign*14.,-.01,15.03,.057,.009)
        k.box('line',x,y+sign*8.21,-.01,4.89,.053,.012)
        for j in (-1,1):
            k.box('line',x+j*2.45,y+sign*11.11,-.01,.057,5.836,.008)
        stripe(k,x,y+sign*8.21,1.8,n=32)
        p=acos(6.6/6.75)
        stripe(k,x,y+sign*12.425,6.75,(-pi+p if sign>0 else p),(-p if sign>0 else pi-p))
        for j in (-1,1):
            k.box('line',x+j*6.6,y+sign*12.501,-.01,.049,3.032,.008)
        board(m,k,x,y,sign)
    m.cylinder(key,x,y,-.025,-.013,1.813,30)
    k.box('line',x,y,-.008,15.069,.061,.009)
    stripe(k,x,y,1.8,n=36)


def net(m,k,x,y,width,height,volley):
    # Clear strands leave the real ball court behind the net visible.
    c,s=(0.,1.) if volley else (1.,0.)
    def v(a,z):
        return x+c*a,y+s*a,z
    b=.104 if not volley else height-.957
    for j in (-1,1):
        m.tube('post_dark',v(j*width,-.039),v(j*width,height+.11),.069,n=8)
        m.tube('white',v(j*width,height-.136),v(j*width,height+.117),.073,n=8)
    m.beam('white',v(-width,height),v(width,height),.05,.081)
    m.beam('post_dark',v(-width,b),v(width,b),.018)
    for j in range(1,10):
        z=b+(height-b)*.1*j
        k.beam('iron',v(-width,z),v(width,z),.006)
    n=round(2*width/.18)
    for j in range(1,n):
        a=width*(2.*j/n-1.)
        # A narrow ribbon, normal perpendicular to the net.
        m.poly('iron',[v(a-.003,b),v(a+.003,b),v(a+.003,height),v(a-.003,height)])


def other(m,k):
    for side in (-1,1):
        x,y=side*12.731,39.596
        m.box('court_pale',x,y,-.054,18.4,9.387,.073)
        k.path('line',rect(x,y,18.,9.),.059,.011,-.006,True)
        for i in (-1,0,1):
            k.box('line',x+i*3.,y,-.01,.056,9.,.012)
        net(m,k,x,y,5.316,2.397,True)
        x,y=-35.347,6.89+side*19.333
        m.box('court_pale',x,y,-.051,11.11,23.91,.066)
        k.path('line',rect(x,y,10.97,23.77),.061,.011,-.004,True)
        for i in (-1,1):
            k.box('line',x+4.118*i,y,-.01,.056,23.79,.01)
            k.box('line',x,y+6.401*i,-.01,8.24,.056,.01)
        k.box('line',x,y,-.01,.056,12.8,.011)
        net(m,k,x,y,6.122,1.027,False)


def fence(m,k,a,b):
    x,y=a;u,v=b
    d=hypot(u-x,v-y)
    def at(f,z):return x+f*(u-x),y+f*(v-y),z
    m.beam('post_dark',at(0,3.773),at(1,3.773),.064)
    m.beam('post_dark',at(0,.132),at(1,.132),.051)
    count=max(1,round(d/3.123))
    for j in range(count+1):
        m.tube('post_dark',at(j/count,-.113),at(j/count,3.843),.046,n=8)
    for j in range(1,20):
        z=.133+j*.181
        k.beam('post_dark',at(0,z),at(1,z),.007)
    n=max(1,round(d/.181))
    for j in range(1,n):
        p=(j-.022)/n;q=(j+.022)/n
        m.poly('post_dark',[at(p,.125),at(q,.125),at(q,3.763),at(p,3.763)])


def north_edge(s,park):
    # G18. Only the strips by the two gates are kept clear. Protect the
    # slender young trees from the separately seeded background scatter.
    m=s.part('06_sport','lane_verge','东区运动场 | 南弯道与围网间的树带',CENTER3,ANGLE)
    for a,b in ((-44.82,-14.214),(-5.42,5.32),(9.704,26.72)):
        m.slab('grass_dark',a,48.949,b,50.546,-.15,-.037)
        s.avoid(m,[(a,48.215),(b,48.215),(b,50.88),(a,50.88)])
    s.avoid(m,rect(-39.984,52.631,9.226,2.832))
    for j,x in enumerate((-41.326,-36.742,-32.143,-27.169,-22.091,-17.438,
                          -4.339,.793,4.117,11.947,16.086,20.324,25.113)):
        y=49.737+.123*sin(5.142*j)
        k=(1.131,1.193,.972,.818,.717,.833,.91,.682,.814,.764,.832,.943,.967)[j]
        a=2.388*j+.15
        park.local(m,'tree',x,y,-.041,a,k=k,conf=j%3,mode='shore' if j in (3,4,5,6) else 'sapling')
        m.prism('earth',ring(x,y,.566,.577,14),-.092,-.025)
        dx,dy=rotate(.082*k,.031*k,a)
        for n in range(3):
            phi=a+2*pi*n/3
            m.tube('cedar',(x+.972*cos(phi),y+.941*sin(phi),-.099),
                   (x+dx+.127*cos(phi),y+dy+.127*sin(phi),1.583*k),.044,.032,n=6)
        m.circlewall('steel',x+dx,y+dy,.162,.162,.021,1.474*k,1.593*k,n=12)


def build(s,park):
    south_flags(s)
    north_edge(s,park)
    def part(key,label,level=0):
        return s.part('06_sport',key,'东区球场 | '+label,CENTER3,ANGLE,level,tags=(33,))
    m=part('east_basketball','六片篮球、两片排球与两片网球场')
    k=part('tech_lines','划线、篮网、边网、灯具',1)
    s.avoid(m,[(LEFT-.2,SOUTH-.2),(RIGHT+.2,SOUTH-.2),
               (RIGHT+.2,NORTH+.2),(LEFT-.2,NORTH+.2)])
    m.slab('blue',LEFT,SOUTH,RIGHT,V+.23,-.142,-.022)
    m.slab('blue',LEFT,V+.23,RIGHT,NORTH,-.142,-.022)
    for x in (-U,0.,U):
        for y in (-V*.5,V*.5):
            basketball(m,k,x,y)
    other(m,k)
    for y,u in ((SOUTH,-7.414),(NORTH,7.604)):
        fence(m,k,(LEFT,y),(u-1.332,y))
        fence(m,k,(u+1.332,y),(RIGHT,y))
        m.box('post_dark',u,y,3.096,2.709,.094,.151)
    for x in (LEFT,RIGHT):
        fence(m,k,(x,SOUTH),(x,-1.393))
        fence(m,k,(x,1.393),(x,NORTH))
        m.box('post_dark',x,0.,3.096,.094,2.827,.151)
    for x in (-U*1.5,-U*.5,U*.5):
        for y in (-24.837,-6.928,11.231,29.342):
            m.cylinder('post_dark',x,y,-.06,6.781,.062,8)
            for i in (-1,1):
                k.beam('post_dark',(x,y,6.07),(x+.553*i,y,6.913),.043)
                k.box('iron',x+.535*i,y,6.949,.452,.578,.122)
                k.box('opal',x+.54*i,y,6.884,.406,.541,.021)
    s.meta['tech_courts']=dict(origin=CENTER3,angle_rad=ANGLE,pitch_xy=(U,V),
            limits=(LEFT,SOUTH,RIGHT,NORTH),basketball=6,tennis=2,volleyball=2)
    for key,title,p,t,lens in [
            ('Hoops','从端线看篮板',(4.056,-30.31,1.627),(.37,-29.14,3.324),21.211),
            ('BlueCourt','球场与科创大厦',(-15.778,6.31,1.663),(24.331,-34.618,12.531),21.169),
            ('Net','网球场',(-39.01,-20.238,1.83),(-33.636,-8.977,1.39),22.413),
            ('Volley','排球场',(5.41,42.557,1.721),(18.233,38.741,1.92),22.582)]:
        s.camera(key,'东区球场 · '+title,world(*p),world(*t),lens)


def south_flags(s):
    from math import atan2
    from lane_frame import field
    m=field(s,'flags','南弯道外三杆旗台')
    # Single-view estimate. Leave a gap outside the rim and in front of the fence.
    x,y=-1.307,-90.355
    m.slab('slate',x-3.749,y-.801,x+3.749,y+.801,-.17,.094)
    m.slab('alloy',x-3.257,y-.641,x+3.257,y+.641,.094,.232)
    for j in (-1,0,1):
        X=x+j*1.473
        h=12.044 if j==0 else 11.637
        m.tube('pearl',(X,y,.21),(X,y,h),.097,.047,12)
        m.cylinder('alum',X,y,.224,.675,.129,12)
        m.cylinder('pearl',X,y,h-.026,h+.122,.094,12)
        mat='scarlet' if not j else ('lilac' if j>0 else 'screen')
        # The two secondary flags intentionally have no logos.
        def point(u,v,offset=0.):
            k=.093 if not j else .078
            return (X+.054+v*k*.216+sin(u*.333+v*.053)*.112+offset,
                    y+.047+v*k*.213+u*k*.196,
                    h-.194-u*k*.849-v*k*.461+sin(v*.21)*.072)
        for r in range(30):
            m.poly(mat,[point(r,0),point(r,20),point(r+1,20),point(r+1,0)])
        if j==0:
            for u,v in [(5.,5.),(10.,2.),(12.,4.),(12.,7.),(10.,9.)]:
                radius=3. if u==5. else 1.
                a=-pi/2 if radius==3. else atan2(5.-v,5.-u)
                for side in (-.014,.014):
                    def tip(i):
                        angle=a+i*pi/5
                        d=radius*(.381966 if i%2 else 1.)
                        return point(u+d*cos(angle),v+d*sin(angle),side)
                    for r in range(10):
                        tri=[point(u,v,side),tip(r),tip(r+1)]
                        m.poly('yellow',tri if side>0 else tri[::-1])
    s.meta['south_poles']=dict(field_xy=(x,y),gap_m=1.473,center_m=12.044)
