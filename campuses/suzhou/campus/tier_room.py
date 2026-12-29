"""Editable Nanyong fan classrooms. A29 and A30 locate seven on the east.

One set of circular desks for each of two depths. The chairs can be moved
separately. Furniture, rise, ceiling, equipment and finishes are conjectural.
"""
from math import atan2,cos,pi,sin
from geometry import AXIS,wing
from southwest import chair
from tier_frame import (bays,at,seat_plan,CENTRE,RADIUS,TITLES,BASE,RISE,PITCH,
                        EDGE,GAP,LINE,DOOR,HALF,GROUPS)


def local(r,a):return r*sin(a),-r*cos(a)


def terrace(s,rows):
    """A radial sector centred at local (0,0), facing toward +Y."""
    m=s.east('tier_fan_'+str(rows),'东翼 | '+str(rows)+' 排阶梯与弧形书桌',proto=True)
    def arc(mat,r,R,a,b,h,H):
        m.circlewall(mat,0.,0.,R,R,R-r,h,H,a-pi/2,b-pi/2,max(4,round((b-a)*R/.36)))
    for j in range(rows):
        r=RADIUS-(rows-j)*PITCH
        h=BASE+j*RISE
        for a,b in GROUPS:
            arc('oak',r,r+PITCH,a,b,.006,h)
            if j:
                arc('teak',r-.024,r,a,b,h-RISE,h)
                arc('brass',r-.027,r+.024,a,b,h-.017,h+.003)
        for side in (-1,1):
            a=side*LINE
            arc('grey_tile',r,r+PITCH,a-GAP,a+GAP,.006,h)
            arc('alum',r,r+.048,a-GAP,a+GAP,h-.014,h+.003)
            if j:
                for u in (-1,1):
                    m.box('light',*local(r,u*GAP*.72+a),h-.073,.186,.022,.041,a)
                b=side*EDGE
                p=local(r+.093,b)
                q=local(r+PITCH+.093,b)
                m.cylinder('iron',*p,h,h+.816,.024,n=8)
                m.tube('oak',(*p,h+.816),(*q,h+.816+RISE),.033,n=8)
                if j==rows-1:m.cylinder('iron',*q,h,h+.816+RISE,.024,n=8)
    # The last row is interrupted at the centre. A low guard separates
    # the raised floor from the window circulation on the two end wedges.
    h=BASE+(rows-1)*RISE
    arc('cedar',RADIUS,RADIUS+.067,-EDGE,EDGE,.006,h+.413)
    for i in range(41):
        p=local(RADIUS+.018,EDGE*(i/20-1))
        if i%4==0:m.cylinder('iron',*p,h+.394,h+1.036,.023,n=8)
        if i:
            m.tube('oak',(*prev,h+1.036),(*p,h+1.036),.037,n=8)
            m.beam('steel',(*prev,h+.74),(*p,h+.74),.031,.023)
        prev=p
    for j,g,i,r,a,q in seat_plan(0 if rows==4 else 1):
        h=BASE+j*RISE
        l,b=a-q*.488,a+q*.488
        def corners(d):return local(r-d,l),local(r-d,b)
        m.prism('teak',[*corners(.273),*corners(.577)[::-1]],h+.698,h+.746)
        m.prism('oak',[*corners(.262),*corners(.578)[::-1]],h+.744,h+.766)
        m.wall('anodized',*corners(.569),h+.733,h+.769,.017)
        m.wall('cedar',*corners(.493),h+.43,h+.715,.028)
        m.box('steel',*local(r-.46,a),h+.36,.093,.066,.707,a)
        m.box('iron',*local(r-.472,a),h+.022,.314,.148,.044,a)
        if (i+3*g+j)%11==3:
            m.box('paper',*local(r-.398,a),h+.774,.232,.192,.016,a+.078)
            m.box('denim',*local(r-.399,a),h+.787,.232,.192,.012,a+.078)
    return m


def board(s):
    m=s.east('tier_board','东翼 | 讲台、书写板和投影幕',proto=True)
    # Face the rear seats (-Y). Keep the bottom of the projection plane
    # above the instructor's station and below the suspended head light.
    m.box('oak',0.,-.113,1.573,10.841,.104,3.118)
    for n in range(-8,9):
        m.box('teak',n*.616,-.168,1.565,.014,.019,3.089)
    for side in (-1,1):
        x=side*3.497
        m.box('alum',x,-.224,1.671,2.83,.117,1.573)
        m.box('white',x,-.287,1.671,2.769,.022,1.493)
        m.box('pearl',x,-.338,.914,2.811,.143,.032)
        m.box('oxblood',x+.722,-.364,.951,.118,.023,.025)
        m.box('iron',side*5.751,-.246,2.744,.302,.267,.582)
        m.box('charcoal',side*5.751,-.381,2.744,.27,.01,.523)
        x=side*4.419
        m.cylinder('iron',x,-.624,3.172,3.53,.014,n=6)
    m.box('iron',0.,-.215,2.052,3.861,.106,2.216)
    m.box('display',0.,-.276,2.068,3.762,.018,2.117)
    m.box('white',0.,-.624,3.187,9.396,.163,.108)
    m.box('opal',0.,-.623,3.126,9.296,.135,.023)
    # A stepped graph drawn with real geometry, independent of any reference photo.
    m.box('lcd',-1.554,-.293,2.05,.473,.014,1.823)
    for j in range(8):
        m.box('white',-1.554,-.304,2.816-j*.087,.218+(j%3)*.04,.015,.034)
    for j in range(6):
        m.box('denim',.26,-.291,1.319+.29*j,2.912,.012,.011)
    for j in range(21):
        x=-1.096+.133*j
        z=.501+.231*sin(j*.385)+.213*cos(.606*j)
        m.box('opal' if j%4 else 'ochre',x,-.304,1.322+z*.5,.076,.016,z)
        p=(x,-.327,1.563+z)
        if j:m.beam('white',prev,p,.011,.013)
        prev=p
    for j in range(2):
        x=(-.512,1.011)[j]
        m.box('opal' if j==0 else 'ochre',x-.351,-.297,2.934,.191,.021,.063)
        m.box('paper',x,-.297,2.934,.381,.021,.037)
    return m


def shell(m,k,j,i,z,front,rear,sign,rows):
    from facade import glazed
    x=CENTRE
    end=(22.31,75.681,94.313,147.684)[i]
    width=2*HALF
    high=z+(4.942 if j==0 else 3.962)
    soffit=z+3.512
    mid=-(front+end)*.5
    depth=abs(front-end)
    m.slab('alabaster',x-HALF,-front,x+HALF,-end,z-.008,z+.012)
    for side in (-1,1):
        a=x+side*HALF
        m.slab('ivory',a-.084,-front,a+.084,-end,z,high)
        m.slab('grey_tile',a-.093,-front,a+.093,-end,z,z+.108)
        for n in range(6):
            y=-front-sign*(1.343+n*(depth-1.87)/6)
            k.box('slate' if n%2 else 'greyblue',a-side*.124,y,z+1.991,
                  .078,(depth-2.171)/6,2.157)
            for t in range(5):
                k.box('oak',a-side*.191,y+(t-2)*.149,z+.49,.064,.056,.926)
        a=x+side*DOOR
        for u in (-1,1):
            m.box('teak',a+.829*u,-front,z+1.238,.079,.26,2.447)
        m.box('oak',a,-front,z+2.459,1.735,.253,.107)
        k.box('greyblue',a,-front+sign*.127,z+2.806,.806,.062,.291)
        k.box('paper',a-.12,-front+sign*.166,z+2.809,.432,.04,.044)
        k.box('ochre',a+.271,-front+sign*.166,z+2.808,.083,.04,.155)
        k.box('anodized',a,-front,z+.011,1.579,.248,.016)
        # Sliding leaves are parked at the teaching-wall jamb, away from the approach.
        for dx in (.042,.107):
            u=a-side*1.258
            m.box('cedar',u,-front+sign*(.104+dx),z+1.213,.833,.054,2.41)
            m.box('teak',u,-front+sign*(.14+dx),z+.566,.788,.031,1.059)
        m.box('steel',u+side*.262,-front+sign*.294,z+1.171,.028,.031,.562)
        m.box('ivory',x+side*(DOOR+HALF+.872)/2,-front,z+1.258,
              HALF-DOOR-.872,.196,2.516)
        glazed(m,(a-.816,-front),(a+.816,-front),z+2.51,z+3.281,.84,'clear','iron',cross=0)
    m.slab('ivory',x-HALF,-front-.101,x+HALF,-front+.101,z+3.28,high)
    m.box('ivory',x,-front,z+1.652,2*(DOOR-.862),.184,3.271)
    k.box('slate',x,-front+sign*.106,z+.094,2*(DOOR-.862),.043,.163)
    m.box('cloud',x,mid,soffit+.078,width,depth,.156)
    for n in range(11):
        a=x+(n-5)*1.495
        k.box('joint',a,mid,soffit-.002,.017,depth-.106,.024)
        if n%2:
            k.box('pearl',a,mid-.34*sign,soffit-.084,.228,depth-2.251,.156)
            k.box('opal',a,mid-.34*sign,soffit-.167,.18,depth-2.31,.027)
        else:
            for b in (.259,.742):
                h=front+sign*b*depth
                k.box('grey_tile',a,-h,soffit-.013,.494,.324,.029)
                for t in (-1,0,1):
                    k.box('paper',a,-h+t*.083,soffit-.031,.461,.043,.016)
    # Window bench below the outer arc at either end.
    for side in (-1,1):
        p=x+side*6.573
        k.box('oak',p,-end+sign*.291,z+.501,3.701,.421,.071)
        m.box('ivory',p,-end+sign*.291,z+.235,3.644,.274,.47)
    k.box('steel',x,-end,soffit-.187,width-.113,.151,.384)


def build(s,lectern):
    m=s.east('tier_rooms','东翼 | 阶梯教室与双侧门')
    k=s.east('tier_air','东翼 | 教室吊顶、木饰面与窗凳',level=1)
    fans={n:terrace(s,n) for n in (3,4)}
    screen=board(s)
    seats=chair(s,'tier_seats','东翼阶梯教室翻椅',.551)
    counts=[]
    for j,i,z,front,rear,sign,rows in bays():
        shell(m,k,j,i,z,front,rear,sign,rows)
        angle=AXIS+(0. if sign==1 else pi)
        origin=wing(CENTRE,-rear+sign*RADIUS)
        fans[rows].add(*origin,z,angle)
        screen.add(*wing(CENTRE,-front),z,angle)
        lectern.add(*wing(CENTRE+sign*3.558,-front-sign*1.169),z+.011,AXIS-sign*pi/2)
        n=0
        for h,g,o,r,a,q in seat_plan(i):
            p=at(i,r,a,z+BASE+RISE*h)
            seats.add(*wing(*p[:2]),p[2],AXIS+atan2(sign*cos(a),-sin(a)))
            n+=1
        counts.append(dict(name=TITLES[i],level=j+1,seats=n,rows=rows,front=front,outer=rear))
    s.meta['tier_rooms']=counts
