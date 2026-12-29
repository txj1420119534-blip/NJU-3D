"""Free-standing furniture and loose props. Local front = -Y, floor = 0.

These are interpretations, not labels for artefacts known to be in the rooms.
Each can be moved to a separate collection without altering a shell or a portal.
"""
from math import sin,cos,tau,pi
from random import Random
from mathutils import Vector
from kit import Batch,COLOURS

COLOURS.update(horn='e8e0c6',board='354842',cork='986948',silver='b6b4a7',
    oxblood='633020',ebony='30231f',batiste='e7dec3',lamp_shade='f2e6c8',tea='477574',
    jade_rim='4a5f51',pages='c6b693',buckram='7e5538',endpaper='9c8062',leather='682d22',
    vellum='cbb17c',indigo='26374e',ruled='998a6f',spine='382e27',leaflet='847968',
    pencil='c6933d',reedbed='6b7343',notebook='2f5152',blueprint='3a5664',mercury='afa599',
    pewter='817963',dial='e6dbbb',pocket='77352e',edison='ffe5a4',sprig='486138',
    ceramic='7d4a34',pine_leaf='33482a',fern_leaf='5b713c',bottle='345743',russet='8c4837')

COVERS='oxblood buckram leather indigo jade_rim coffee book endpaper notebook slate ebony'.split()


def shelving(seed=1,w=1.028,rows=5,stories=1,full=.82,lower=True):
    r=Random(seed)
    g=Batch()
    start=.641 if lower else .124
    h=start+rows*.331+.058
    g.box('walnut',0,.144,h/2,w-.026,.034,h)
    for side in (-1,1):
        g.box('oak',side*(w/2-.023),.009,h/2,.046,.308,h)
        g.box('walnut',side*(w/2-.034),-.157,h/2,.063,.052,h)
        g.box('chestnut',side*(w/2-.037),-.183,h/2,.024,.011,h-.129)
    for u,len_y,z,tint in [(.086,.391,h+.011,'chestnut'),(.016,.37,h-.025,'walnut'),
                            (.024,.358,.046,'walnut'),(.056,.371,.1,'oak')]:
        g.box(tint,0,-.008,z,w+u,len_y,.041)
    if lower:
        for j in (-1,1):
            g.box('mahogany',j*(w-.137)/4,-.137,.364,(w-.14)/2,.039,.512)
            for s in (-1,1):
                g.box('oak',j*(w-.137)/4,-.161,.368+s*.228,(w-.142)/2,.036,.044)
                g.box('walnut',j*(w-.137)/4+s*(w-.228)/4,-.155,.368,.041,.045,.438)
            g.box('satin',j*(w-.137)/4,-.161,.369,(w-.389)/2,.024,.324)
            g.ball('brass',j*.042,-.201,.483,.017,.021,.017,8,4)
    for j in range(rows+1):
        z=start+j*.331
        g.box('oak',0,-.002,z-.018,w-.064,.323,.036)
        g.box('chestnut',0,-.164,z-.028,w-.114,.023,.017)
        if j==rows:break
        for i in range(stories):
            x0=-w*.5+.064
            ww=w-.128
            u=x0+ww*i/stories
            if i:g.box('walnut',u,-.012,z+.152,.027,.312,.306)
            x=u+.017
            end=u+ww/stories-.021
            room=(end-x)*min(1.,max(.21,r.gauss(full,.154)))
            stop=x+room
            # Vary groups of books independently on every shelf.
            while x<stop-.025:
                thickness=r.uniform(.027,.058)
                hh=r.uniform(.177,.274)
                colour=r.choice(COVERS)
                d=r.uniform(.137,.206)
                for k in range(r.randint(1,6)):
                    if x+thickness>stop:break
                    v=x+.5*thickness
                    t=thickness-.002
                    y=r.uniform(-.143,-.098)
                    a=hh*r.uniform(.943,1.048)
                    g.box(colour,v,y+.5*d,z+.5*a,t,d,a)
                    g.box('pages',v,y+.5*d+.007,z+a-.001,t*.827,d-.023,.004)
                    for off in (.018,a-.021):
                        g.box('gold' if k%4 else 'endpaper',v,y-.001,z+off,t*.796,.003,.004)
                    if (j+k)%3:
                        g.box('paper',v,y-.0012,z+.048,t*.73,.003,.025)
                    x+=thickness
                if x+thickness>stop:break
            if end-x>.277:
                n=r.randrange(2,6)
                for m in range(n):
                    y=r.uniform(-.061,-.021)
                    a=r.uniform(-.058,.076)
                    g.box(r.choice(COVERS),x+.143,y,z+.019+m*.038,.241,.165,.037,a)
                    g.box('pages',x+.143,y-.006,z+.019+m*.038,.233,.164,.03,a)
    return g


def folio(seed,opened=True,k='notebook'):
    """A faint ruled-paper spread on a stitched binding."""
    rng=Random(seed)
    g=Batch()
    if not opened:
        g.box(k,0,0,.014,.182,.244,.028)
        g.box('paper',.004,0,.014,.181,.241,.021)
        g.box('gold',0,.043,.0285,.063,.006,.0011)
        return g
    g.box(k,0,0,.0017,.368,.253,.0034)
    g.rod('spine',(0,-.126,.009),(0,.126,.009),.009,1.,8)
    for s in (-1,1):
        # Each sheet lifts slightly at the binding and falls toward the edge.
        cols=[(.001,.011),(.012,.022),(.034,.026),(.101,.021),(.173,.015)]
        pts=[(s*x,v,height) for x,height in cols for v in (-.122,.122)]
        faces=[(j,j+2,j+3,j+1) for j in range(0,8,2)]
        if s==-1:faces=[q[::-1] for q in faces]
        g.add('paper',pts,faces)
        g.box('pages',s*.094,0,.009,.16,.244,.011)
        for j in range(14):
            y=.088-j*.013
            if (j+seed)%7==0:continue
            end=.102+rng.random()*.048
            for x0,x1,a,b in [(.034,.101,.0264,.0214),(.101,end,.0214,.0214-.006*(end-.101)/.072)]:
                g.face('ruled',[(s*x0,y,a),(s*x1,y,b),(s*x1,y+.0009,b),(s*x0,y+.0009,a)])
    x=.074*(-1 if seed%3 else 1)
    g.rod('pencil',(x,-.075,.031),(x-.042,.066,.031),.0043,1.,6)
    g.rod('birch',(x-.042,.066,.031),(x-.046,.079,.031),.0043,.16,6)
    return g


def mug(k='porcelain'):
    g=Batch()
    g.rod(k,(0,0,.002),(0,0,.104),.036,1.21,18)
    g.rod('coffee',(0,0,.103),(0,0,.105),.04,1.,18)
    g.ring(k,(0,0,.105),.041,.0036,18)
    g.ring(k,(.047,0,.055),.027,.005,16,(0,1,0))
    for z in (.018,.024,.093):
        g.ring('teal',(0,0,z),.036+.007*z/.104,.0014,18)
    return g


def tasklight(k='jade'):
    g=Batch()
    g.rod('brass',(0,0,0),(0,0,.026),.091,.914,20)
    g.rod('bronze',(0,0,.026),(0,0,.053),.056,.54,16)
    g.rod('brass',(0,0,.045),(0,0,.302),.013,.69,10)
    for z in (.053,.072,.244,.271):
        g.ring('bronze',(0,0,z),.015,.004,16)
    for s in (-1,1):
        points=[(0,0,.267),(s*.083,0,.268),(s*.138,0,.305),(s*.138,-.017,.368)]
        for a,b in zip(points,points[1:]):g.rod('brass',a,b,.0066,1,8)
        g.ball('bronze',*points[-1],.012,.014,.014,8,4)
        g.rod('bronze',(s*.088,-.024,.364),points[-1],.0061,1.,8)
        g.rod('lampglass' if s==1 else 'porcelain',(0,-.024,.363),(s*.089,-.024,.363),.022,.88,12)
    # Bent glass reflector and pale lining with distinct inner and outer faces.
    for r,m in [(.079,k),(.075,'horn')]:
        pts=[(x,-.02+r*sin(j*.209-.0001-1.78),.361+r*cos(j*.209-1.78))
            for j in range(17) for x in (-.118,.118)]
        g.add(m,pts,[(j,j+1,j+3,j+2) for j in range(0,32,2)])
    for s in (-1,1):
        g.rod('brass',(-.12,-.02+s*.077,.349),(.12,-.02+s*.077,.349),.0036,1.,8)
    return g


def clock(radius=.248):
    g=Batch()
    g.rod('oak',(0,0,0),(0,-.05,0),radius,1.,48)
    g.rod('dial',(0,-.05,0),(0,-.053,0),radius*.91,1.,48)
    g.ring('brass',(0,-.051,0),radius*.92,.008,48,(0,1,0))
    for j in range(60):
        a=j*tau/60
        g.rod('ebony',(radius*.797*sin(a),-.054,radius*.797*cos(a)),
              (radius*(.653 if j%5==0 else .751)*sin(a),-.054,radius*(.653 if j%5==0 else .751)*cos(a)),
              radius*(.017 if j%5==0 else .006),1.,5)
    for a,r,d in [(9.85*tau/12,.485,.059),(51*tau/60,.751,.065)]:
        g.rod('ink',(0,-d,0),(r*radius*sin(a),-d,r*radius*cos(a)),.008,.55,6)
    g.ball('bronze',0,-.067,0,.018,.013,.018,8,5)
    return g


def aspidistra(seed,size=.82):
    g=Batch()
    r=Random(seed)
    for a,b,s,t,k in [(0,.044,.193,.207,'ceramic'),(.044,.34,.178,.251,'ceramic'),
                       (.306,.365,.264,.263,'terracotta'),(.362,.366,.246,.246,'coffee')]:
        g.rod(k,(0,0,a*size),(0,0,b*size),s*size,t/s,20)
    for j in range(27):
        a=j*2.39996
        u=Vector((cos(a),sin(a),0))
        v=Vector((-sin(a),cos(a),0))
        h=Vector((0,0,1))
        b=r.uniform(.14,.41)
        x0=r.uniform(.0,.111)
        half=r.uniform(.042,.084)
        tall=.751+.506*(1.-b/.413)
        def F(t):return size*(u*(x0+b*t**1.36)+v*.085*sin(2.64*t+j)+h*(.363+t*tall-.41*t**3))
        g.rod('sprig',F(0),F(.296),.006,.79,4)
        vs=[]
        for l in range(7):
            t=.296+l*(1.-.296)/6
            w=size*(.074+sin(l*pi/6)**.73)*half
            for s in (-1,0,1):
                vs.append(tuple(F(t)+v*(w*s)+h*(.38*w*abs(s))))
        g.add(r.choice(('sprig','pine_leaf','fern_leaf')),vs,
              [(3*i+j,3*i+j+1,3*i+j+4,3*i+j+3) for i in range(6) for j in (0,1)])
    return g
