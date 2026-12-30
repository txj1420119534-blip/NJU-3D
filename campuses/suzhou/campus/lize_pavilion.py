"""Double eaves of the pavilion on Lize. Silhouette estimated in V125."""
from math import cos,sin,pi,hypot,atan2,degrees
from geometry import GRID,rotate,ring,rect
from three_frame import T,BASE,point
from civic import uv

X,Y,FINIAL,PEAK,LOW,RIM,HIGH,UPPER=PAVILION=(
    150.939916,135.088752,9.250355,8.502526,4.13525,5.284418,3.216983,7.02652)
ANGLE=atan2(Y-116.85,X-130.)
LEN=hypot(Y-116.85,X-130.)
LEVEL=.079
AX=T+ANGLE


def deck(x,y,z):
    u,v=rotate(x,y,ANGLE)
    return point(X+u,Y+v,z)


def ring6(r):
    return [(r*cos((i+.5)*pi/3.),r*sin((i+.5)*pi/3.)) for i in range(6)]


def roof(p,r,z,inner,rise,tip,up):
    # Quadratic eave curvature and bent hips. A small opening leaves a
    # seat for the finial, without collapsed triangles at the peak.
    def curve(j,t,k):
        a=(j+.5)*pi/3
        b=a+pi/3
        x=cos(a)*(1.-t)+cos(b)*t
        y=sin(a)*(1.-t)+sin(b)*t
        e=(2.*t-1.)**4
        h=z-tip+tip*e*(1.-k)**2+(rise+tip)*k**1.67
        rad=(r-.237*(1.-e))*(1.-k)+inner*k
        return x*rad,y*rad,h
    def down(a,d):return *a[:2],a[2]-d
    for j in range(6):
        for i in range(16):
            a,b=i/16.,(i+1)/16.
            last,right=curve(j,a,0.),curve(j,b,0.)
            p.beam('teak',down(last,.175),down(right,.175),.178,.194)
            p.beam('roof',down(last,.072),down(right,.072),.173,.105)
            for k in range(1,9):
                u,v=curve(j,a,k/8),curve(j,b,k/8)
                p.poly('tile',[last,right,v,u])
                p.poly('redwood',[down(right,.144),down(last,.144),down(u,.144),down(v,.144)])
                if not i:
                    p.tube('roof',last,u,.113,.106,7)
                    p.tube('base',(*last[:2],last[2]+.109),(*u[:2],u[2]+.109),.053,.051,7)
                else:p.tube('roof',last,u,.03,.023,5)
                if not i%2:
                    p.beam('teak',down(last,.189),down(u,.189),.094,.137)
                last,right=u,v
        x,y,h=curve(j,0.,0.)
        p.tube('tile',(x,y,h),(1.047*x,1.047*y,h+.327),.107,.042,9)
    if up:p.prism('roof',ring6(inner+.075),z+rise-.235,z+rise)


def axes(p):
    a=ring6(3.016)
    for j,(q,r) in enumerate(zip(a,a[1:]+a[:1])):
        x,y=q
        p.cylinder('base',x,y,-1.482,.107,.281,12)
        p.cylinder('stone',x,y,.074,.334,.227,12)
        p.cylinder('redwood',x,y,.276,4.217,.132,14)
        p.cylinder('teak',x,y,3.387,3.664,.177,10)
        for k in range(4):
            p.box('teak',x,y,3.656+.116*k,.413+.119*k,.302+.085*k,.158,(j+k)*pi/2)
        p.beam('redwood',(*q,3.492),(*r,3.492),.187,.263)
        p.beam('teak',(*q,3.823),(*r,3.823),.288,.161)
        for u,v in [(q,r),(r,q)]:
            p.beam('teak',(*u,2.984),(.74*u[0]+.26*v[0],.74*u[1]+.26*v[1],3.508),.139,.132)
        if j==2:continue
        for h,d in [(1.229,.146),(.388,.111),(.935,.074)]:
            p.beam('redwood',(*q,h),(*r,h),.182,d)
        for k in range(13):
            t=(k+1)/14
            u,v=x*(1.-t)+r[0]*t,y*(1.-t)+r[1]*t
            p.box('teak',u,v,.688,.072,.065,.579)
        if j in (0,1,3,4):
            p.beam('teak',(x*.884,y*.884,.499),(r[0]*.884,r[1]*.884,.499),.474,.102)
            for m in (.214,.796):
                p.box('redwood',.884*((1-m)*x+m*r[0]),.884*((1-m)*y+m*r[1]),.267,.277,.256,.415)


def build(s,boards):
    place=uv(BASE,*rotate(X,Y,T))
    p=s.site('10_places','lakeside','丽泽湖 · 双檐六角水亭及栈桥',*place,deg=degrees(AX),tags=(52,))
    p.prism('slate',ring6(3.528),-.421,-.049)
    p.prism('stone',ring6(3.511),-.051,.013)
    p.prism('teak',ring6(3.484),.012,LEVEL)
    axes(p)
    roof(p,LOW,RIM,1.766,.631,.997,False)
    roof(p,HIGH,UPPER,.221,PEAK-UPPER,.678,True)
    p.prism('teak',ring6(1.966),5.013,6.458)
    a=ring6(1.977)
    for j,(q,r) in enumerate(zip(a,a[1:]+a[:1])):
        p.wall('redwood',q,r,5.289,6.457,.139)
        p.box('teak',*q,5.876,.241,.233,1.328)
        p.beam('redwood',(q[0]*1.519,q[1]*1.519,3.68),(*q,5.52),.166,.156)
        for k in range(9):
            t=(k+.5)/9
            p.box('tile',q[0]*(1-t)+r[0]*t,q[1]*(1-t)+r[1]*t,6.043,.099,.103,.523)
    p.cylinder('tile',0.,0.,PEAK-.129,PEAK+.186,.287,12)
    p.tube('stone',(0.,0.,PEAK+.12),(0.,0.,FINIAL),.223,.086,14)
    p.cylinder('stone',0.,0.,FINIAL-.028,FINIAL,.113,14)
    # Keep the bridge rails back from the corner, not across the turn.
    boards(p,-LEN+2.341,-2.983,3.113,z=.073,closed=False)
    # A continuous rebated bearer leaves a 7 mm groove, including at
    # transverse board joints. Keep a level support under the heel.
    p.slab('darkwood',-LEN+2.318,-1.513,-2.935,1.513,-.041,.066)
    p.box('step',-LEN+.522,0.,-.023,4.134,3.184,.161)
    p.cylinder('walk',-LEN,0.,-.175,.055,2.614,28)
    s.avoid(p,rect(-LEN*.5,0.,LEN+2.156,4.146))
    s.avoid(p,ring(0.,0.,4.769,4.769,20))
    s.meta['lize_lodge']={'anchor':(*deck(-3.,0.,LEVEL),GRID+AX-pi/2),'pose':PAVILION,
                          'bridge':LEN-2.983-2.341}
    for key,t,a,b,f in [
            ('LodgeBank','上桥',(-LEN+1.,.254,1.738),(0.,0.,3.308),35.65),
            ('LodgePurlin','亭中仰望',(-1.988,-.56,1.703),(.612,.468,5.311),18.42),
            ('LodgeSeat','从桥边入亭',(-7.294,.272,1.723),(0.,0.,2.73),21.27),
            ('LodgePass','回望湖岸',(1.861,1.24,1.66),(-16.,-1.5,2.03),21.391)]:
        s.camera(key,'丽泽湖 · '+t,deck(*a),deck(*b),f)
