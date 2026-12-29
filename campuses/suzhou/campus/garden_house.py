"""Provisional timber pavilions, turned eaves and pierced screens at #54–55.

M2 gives roof footprints and a few hipped ridge lines only. None of the
sections, lattice patterns, bay spacings or lanterns is a surveyed detail.
"""
from math import cos,sin,pi,ceil,hypot
from geometry import lerp,rect
from garden_frame import CENTRES,DECK


def hip(m,x,y,w,d,z,rise,coarse=False):
    # Four swept eave profiles carried to one ridge. A positive corner
    # lift dies away twice, towards the mid-bay and towards the ridge.
    half=(w-d)*.5
    r0=(x-half,y)
    r1=(x+half,y)
    path=rect(x,y,w,d)
    lift=rise*.241
    for j,ends in enumerate([(r0,r1),(r1,r1),(r1,r0),(r0,r0)]):
        a,b=path[j],path[(j+1)%4]
        side=ends[0]==ends[1]
        def point(t,v,bias=0.):
            u,w0=lerp(lerp(a,b,t),lerp(*ends,t),v)
            h=z+rise*(.296*v+.704*v*v)+lift*(2*t-1)**6*(1-v)**2
            return u,w0,h+bias
        # A broad, dark underside closes the field to the rafters.
        n=ceil((d if side else w)/(.462 if coarse else .261))
        run=6 if not coarse else 4
        for i in range(n):
            t,T=i/n,(i+1)/n
            for k in range(run):
                v,V=k/run,(k+1)/run
                tri=side and k==run-1
                q=[point(t,v),point(T,v),point(T,V)]
                if not tri:q.append(point(t,V))
                m.poly('tile',q)
                m.poly('walnut',[(X,Y,Z-.175) for X,Y,Z in q[::-1]])
                if not side or k<run-1:
                    m.beam('roof',point(t,v,.021),point(t,V,.021),.069,.06)
                if i%2==1 and k<run-1:
                    m.beam('teak',point(t,v,-.184),point(t,V,-.184),.073,.127)
            m.beam('slate',point(t,0,-.048),point(T,0,-.048),.125,.122)
            m.beam('redwood',point(t,0,-.16),point(T,0,-.16),.152,.146)
            m.beam('walnut',point(t,0,-.273),point(T,0,-.273),.094,.088)
            if not coarse:m.tube('grey_tile',point(t,0,.028),point(t,.078,.033),.058,.049,6)
        # Hip rolls follow the same vertical section as the tiles.
        for k in range(8):
            m.beam('roof',point(0,k/8,.085),point(0,(k+1)/8,.085),.209,.171)
        u,v,h=point(0,0,.1)
        p=(u+(u-x)*.03,v+(v-y)*.03,h+.193)
        m.beam('roof',(u,v,h),p,.183)
        m.beam('slate',p,(p[0]+(u-x)*.014,p[1]+(v-y)*.014,p[2]+.206),.146,.122)
    Z=z+rise
    if half>.001:
        m.beam('roof',(*r0,Z+.098),(*r1,Z+.098),.318,.197)
        m.beam('slate',(*r0,Z+.213),(*r1,Z+.213),.209,.097)
        for s in (-1,1):
            v=x+half*s
            m.beam('roof',(v,y,Z+.124),(v+s*.231,y,Z+.436),.175,.191)
            m.beam('slate',(v,y,Z+.233),(v+s*.109,y,Z+.513),.126,.115)
    else:
        m.cylinder('slate',x,y,Z-.02,Z+.319,.186,8)
        m.cylinder('brass',x,y,Z+.299,Z+.591,.087,8)


def post(m,x,y,h,small=False):
    r=.153 if small else .192
    m.cylinder('walnut',x,y,DECK,h,r,10)
    for mat,lo,hi,R in [('stone',.028,.19,r+.097),('lintel',.19,.396,r+.059),
                       ('walnut',h-.557,h-.262,r+.056),('teak',h-.268,h+.017,r+.139)]:
        m.cylinder(mat,x,y,lo,hi,R,8)
    for i in (-1,1):
        for dx,dy in ((i,0),(0,i)):
            m.beam('redwood',(x+dx*.09,y+dy*.09,h-.721),
                   (x+dx*.831,y+dy*.831,h-.167),.121,.147)


def lantern(m,x,y,h):
    m.cylinder('iron',x,y,h-.278,h,.026,6)
    m.cylinder('walnut',x,y,h-.352,h-.256,.197,8)
    m.cylinder('light',x,y,h-.851,h-.352,.172,8)
    for j in range(8):
        a=j*pi*.25
        m.cylinder('walnut',x+.174*cos(a),y+.174*sin(a),h-.851,h-.341,.014,5)
    m.cylinder('redwood',x,y,h-.918,h-.848,.193,8)
    m.cylinder('brass',x,y,h-1.031,h-.913,.059,7)


def bench(m,a,b):
    x,y=a
    u,v=b
    for z,h,w,mat in ((.447,.142,.471,'teak'),(1.038,.106,.207,'walnut'),
                      (.715,.071,.115,'walnut')):
        m.wall(mat,a,b,z,z+h,w)
    for i in range(11):
        t=lerp(a,b,(i+.5)/11)
        m.box('teak',*t,.814,.047,.047,.487)
        if i in (0,5,10):m.box('redwood',*t,.269,.187,.187,.435)


def pavilion(m,side):
    x,y=CENTRES[side]
    e=side=='east'
    w,d=(5.129,3.913) if e else (5.557,3.871)
    h=3.866
    m.slab('stone',x-w-.483,y-d-.513,x+w+.493,y+d+.512,-.418,DECK-.072)
    m.slab('grey_tile',x-w-.435,y-d-.471,x+w+.444,y+d+.483,DECK-.112,DECK)
    for i in (-1,1):
        for j in (-3,-1,1,3):
            u=x+(w-.227)*j/3
            v=y+(d-.287)*i
            post(m,u,v,h)
            m.beam('walnut',(u,v,h-.091),(u,y,h-.091),.228,.287)
            if abs(j)==1:lantern(m,u-.312*j,v-i*.328,h-.057)
            m.beam('teak',(u,v,h+.123),(u,y,h+1.872),.143,.224)
        for j in (-1,1):
            post(m,x+(w-.227)*i,y+j*1.379,h)
            bench(m,(x+(w-.204)*i,y+1.487*j),(x+(w-.204)*i,y+(d-.449)*j))
            bench(m,(x+j*w*.347,y+(d-.283)*i),(x+j*(w-.333),y+(d-.283)*i))
        m.beam('walnut',(x-w-.959,v,h-.12),(x+w+.959,v,h-.12),.247,.341)
        u=x+i*(w-.233)
        m.beam('walnut',(u,y-d-1.,h-.12),(u,y+d+1.,h-.12),.249,.339)
    # An open view from the centre over the water, with a low balustrade.
    bench(m,(x-w*.289,y-d+.244),(x+w*.289,y-d+.244))
    hip(m,x,y,2*w+2.186,2*d+2.136,h+.183,2.338)


def wall_gate(m,x,y):
    # Axis along X. The pointed top of the wall clears the round opening.
    z,r=1.511,1.742
    h=3.879
    for sign in (-1,1):
        for i in range(24):
            a=pi*i/24
            b=pi*(i+1)/24
            p=y+sign*r*sin(a),z-r*cos(a)
            q=y+sign*r*sin(b),z-r*cos(b)
            f,g=p
            F,G=q
            u=y+sign*(r+.42)
            # Constant-height rows; the circular reveal is a true hole.
            def row(v,Y,Z):
                return [(x-.162,v,Z),(x+.162,v,Z),(x+.162,Y,Z),(x-.162,Y,Z)]
            t=row(f,u,g)
            v=row(F,u,G)
            m.solid('white',(t+v) if sign>0 else (t[::-1]+v[::-1]))
            m.beam('grey_tile',(x,f,g),(x,F,G),.424,.123)
        a=y+sign*(r+.42)
        b=y+sign*4.416
        m.slab('white',x-.162,a,x+.162,b,-.23,h)
        m.slab('slate',x-.181,a,x+.181,b,-.212,.376)
        for dx in (-1,1):
            m.slab('mist',x+.164*dx,a,x+.187*dx,b,1.113,2.739)
            for j in range(8):
                u=a+sign*(j+.5)*abs(b-a)/8
                m.box('grey_tile',x+.193*dx,u,1.919,.057,.046,1.664)
            for j in range(3):
                m.box('grey_tile',x+.185*dx,(a+b)*.5,1.156+j*.744,.061,abs(b-a),.044)
    m.box('white',x,y,(h+z+r)*.5,.324,(r+.42)*2,h-z-r)
    m.box('slate',x,y,h,.446,9.11,.212)
    for sign in (-1,1):
        m.beam('roof',(x+sign*.191,y-4.647,h+.118),
               (x+sign*.191,y+4.647,h+.118),.484,.183)
        for j in range(46):
            v=y-4.596+j*.204
            m.tube('tile',(x,v,h+.391),(x+sign*.479,v,h+.139),.067,None,6)
