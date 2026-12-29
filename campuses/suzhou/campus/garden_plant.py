"""Waterside planting and perforated limestone. All locations inferred."""
from math import cos,sin,pi,hypot
from random import Random
import shapely as sh
from garden_frame import CENTRES,W_ARCH,E_ARCH,BED,LEVEL,WEST_LINK
from plants import bulb,spray
from terrain import GRADE


def rock(m,rng,x,y,z,w,d,h):
    # Pinched cross-sections with a stagger between successive rings.
    n=8
    q=rng.random()*pi
    rows=[]
    for j,k in enumerate((.817,.936,.686,1.,.417)):
        f=j/4
        dx=.215*w*sin(q+5.16*f)
        dy=.174*d*cos(q+3.94*f)
        for i in range(n):
            a=q+2*pi*i/n+.173*j
            r=k*rng.uniform(.734,1.158)
            rows.append((x+dx+w*r*cos(a),y+dy+d*r*sin(a),z+h*(f+rng.uniform(-.058,.055))))
    fs=[]
    for j in range(4):
        for i in range(n):
            a=j*n+i
            b=j*n+(i+1)%n
            fs.extend(((a,b,a+n),(b,b+n,a+n)))
    for i in range(1,n-1):
        fs.extend(((0,i+1,i),(n*4,n*4+i,n*4+i+1)))
    m.index(m.verts(rows),fs,[rng.choice(['lintel','base','base','stone']) for _ in fs])


def arch(m,x,y,r,a,rng):
    # An actual opening through the rock. Keep an asymmetrical outline.
    n,q=17,7
    faces=[]
    vertices=[]
    for i in range(n):
        t=2*pi*i/n
        s=rng.uniform(.76,1.27)
        w=r*(.48+.056*sin(t*3.44))
        for j in range(q):
            z=2*pi*j/q
            thick=s*r*rng.uniform(.8,1.211)*.245
            u=(w+thick*cos(z))*cos(t)
            v=thick*sin(z)+.041*r*sin(3*t)
            h=r*.742+(w+thick*cos(z))*1.31*sin(t)
            vertices.append((x+u*cos(a)-v*sin(a),y+v*cos(a)+u*sin(a),h))
            a0=i*q+j
            b0=i*q+(j+1)%q
            c0=(i+1)%n*q+j
            d0=(i+1)%n*q+(j+1)%q
            faces.extend(((a0,b0,c0),(b0,d0,c0)))
    m.index(m.verts(vertices),faces,[rng.choice(('base','base','lintel')) for _ in faces])
    for s in (-1,1):
        u=x+r*.534*s*cos(a)
        v=y+r*.534*s*sin(a)
        rock(m,rng,u,v,BED,r*.315,r*.411,(.97+.113*s)*r-.237-BED)


def lotus(m,rng,x,y):
    r=rng.uniform(.119,.257)
    h=LEVEL+rng.uniform(.023,.066)
    # Pad with a narrow opening and veins meeting above the stalk.
    for i in range(10):
        def xy(j):
            a=pi*(1.934*j/10+.034)
            return x+r*cos(a),y+.912*r*sin(a),h+.024*sin(3*a)
        m.poly('green' if i%3 else 'flax',[(x,y,h-.013),xy(i),xy(i+1)])
    m.tube('fir',(x,y,BED),(x,y,h-.011),.014,None,5)
    if rng.random()<.27:
        m.tube('gan',(x,y,h-.016),(x,y,h+.187),.009,None,5)
        for i in range(8):
            a=pi*i/4
            x1,y1=x+.11*cos(a),y+.11*sin(a)
            m.poly('bloom',[(x,y,h+.172),(x1-.045*sin(a),y1+.045*cos(a),h+.213),
                           (x+.122*cos(a),y+.122*sin(a),h+.264),
                           (x1+.045*sin(a),y1-.045*cos(a),h+.213)])
        bulb(m,'ochre',x,y,h+.201,.048,.048,.049,6,3)


def bamboo(m,x,y,rng):
    for j in range(13):
        a=rng.random()*2*pi
        r=rng.uniform(.074,.502)
        u,v=x+r*cos(a),y+r*sin(a)
        h=rng.uniform(2.522,4.871)
        f=rng.uniform(.277,.858)
        X,Y=u+f*cos(a),v+f*sin(a)
        m.tube('box',(u,v,-.178),(X,Y,h),.035,.014,5)
        for k in range(1,9):
            t=k/8
            p=(u+(X-u)*t,v+(Y-v)*t,h*t)
            if k<5:
                m.cylinder('gan',p[0],p[1],p[2],p[2]+.062,.039,5)
                continue
            for j in (-1,1):
                q=a+j*rng.uniform(.424,1.623)
                b=p[0]+.34*cos(q),p[1]+.34*sin(q),p[2]+.142
                m.tube('fir',p,b,.011,.006,4)
                spray(m,b,q,('fir','gan','green'),rng,11,.461)

def build(m,side,park,water,walk):
    east=side=='east'
    rng=Random(60054 if east else 60055)
    # Avoid crossings, supports, sun screens and the canopies at each gate.
    track=sh.LineString(E_ARCH if east else W_ARCH)
    hall=sh.Point(*CENTRES[side]).buffer(7.832)
    if east:
        lo,hi,X,Y=99.81,-121.43,153.,-77.31
        feature=[(110.347,-97.237,1.7,.241),(123.361,-95.609,1.156,1.3),
                 (130.19,-111.426,1.464,2.12),(147.55,-116.519,1.467,.14)]
        group=[(102.039,-112.546),(102.711,-118.833),(107.257,-91.674),
               (111.738,-87.029),(119.069,-79.432),(144.31,-110.712)]
        obstacles=[sh.box(99.,-120.,103.613,-110.286),sh.box(103.6,-112.,112.463,-107.05),
                   sh.LineString([(135.352,-118.736),CENTRES[side]]).buffer(.722),
                   sh.box(130.,-124.024,143.412,-115.031),sh.box(126.,-92.,134.,-84.)]
    else:
        lo,hi,X,Y=21.243,-134.29,70.821,-97.181
        feature=[(27.38,-115.417,1.29,1.738),(36.681,-126.774,1.354,.747),
                 (53.219,-113.381,1.546,2.809),(62.451,-106.923,.941,.984)]
        group=[(69.568,-107.13),(69.868,-114.221),(36.861,-118.443),
               (32.034,-127.936),(62.762,-128.822)]
        obstacles=[sh.LineString(WEST_LINK).buffer(3.381),
                   sh.box(69.,-115.67,73.78,-105.943),sh.box(27.53,-123.82,33.89,-118.955),
                   sh.box(43.413,-134.722,53.045,-127.294),sh.box(38.,-115.114,47.,-111.)]
    exclude=sh.union_all([walk,track.buffer(1.82),hall,*obstacles])
    for x,y,r,z in feature:
        if exclude.distance(sh.Point(x,y))>r*.701:arch(m,x,y,r,z,rng)
    for x,y in group:
        if exclude.distance(sh.Point(x,y))>.613 and not water.contains(sh.Point(x,y)):
            bamboo(m,x,y,rng)
    for i in range(3):
        # Bamboo at each side of the moon gate, outside its round reveal.
        x=(102.04 if east else 70.286)+i*.473
        y=(-115.226 if east else -110.671)+(1 if i==0 else -1)*3.571
        bamboo(m,x,y,rng)
    zone=sh.union_all([exclude,water])
    trees=[]
    limit=23 if east else 15
    for j in range(540):
        x=rng.uniform(lo,X)
        y=rng.uniform(hi,Y)
        q=sh.Point(x,y)
        if east and x>152.971-.326*(y+97.):continue
        if not east and y<-132.4:continue
        if zone.distance(q)<1.893 or any(hypot(x-u,y-v)<4.198 for u,v in trees):continue
        if any(hypot(x-u,y-v)<r+.429 for u,v,r,z in feature):continue
        k=rng.uniform(.681,1.064)
        n=len(trees)
        park.local(m,'tree',x,y,GRADE-.021,rng.random()*2*pi,k=k,
                   mode=('spec' if n%4==1 else 'sapling'),conf=(n*3+(2 if east else 0))%6)
        trees.append((x,y))
        if len(trees)==limit:break
    for j in range(280):
        x,y=rng.uniform(lo,X),rng.uniform(hi,Y)
        if east and x>152.924-.323*(y+97.):continue
        q=sh.Point(x,y)
        if zone.distance(q)<.687:continue
        if any(hypot(x-u,y-v)<.89 for u,v in trees):continue
        k=rng.uniform(.433,.906)
        park.local(m,'shrub',x,y,GRADE-.041,rng.random()*2*pi,k=k,
                   mode='spec' if j%5==0 else 1,conf=rng.choice((1,4,0,2,6)))
    rim=water.exterior
    for j in range(round(rim.length/.663)):
        p=rim.interpolate(j*.663)
        x,y=p.x,p.y
        if p.distance(exclude)<.678:continue
        a=rng.uniform(.304,.539)
        h=rng.uniform(.41,1.04)
        rock(m,rng,x,y,LEVEL-.236,a,rng.uniform(.32,.67),h)
        if j%11<3:
            for i in range(3):
                u=x+rng.uniform(-.627,.527)
                v=y+rng.uniform(-.615,.503)
                if not water.contains(sh.Point(u,v)):continue
                park.local(m,'reed',u,v,LEVEL-.031,a*i,k=.751+.261*sin(j))
        if j%27==0:
            for k in range(21):
                u=x+rng.uniform(-3.306,3.372)
                v=y+rng.uniform(-2.362,2.361)
                q=sh.Point(u,v)
                if water.contains(q) and rim.distance(q)>.504 and q.distance(exclude)>.327:
                    lotus(m,rng,u,v)
    return len(trees)


def forecourt(m,park):
    """Small waiting areas along the oblique path by the east hall doors."""
    from conference_floor import RIGHT,EXITS
    from math import atan2
    rng=Random(3774)
    # The local path tangents follow the two lobby ramps.
    _,y0,x0,k=EXITS[0]
    a=atan2(1.,k)
    def inner(y):
        return x0+k*(y-y0)
    for y in (-149.731,-162.629,-181.138):
        x=inner(y)
        strip=[(x-move+k*dy,y+dy) for move,dy in
               ((4.871,-2.744),(1.239,-2.744),(1.239,2.744),(4.871,2.744))]
        m.prism('step',strip,-.163,.044)
        for j in (-1,1):
            park.local(m,'bench',x-3.918+j*1.174*k,y+j*1.174,.044,a)
    for i,(x,y) in enumerate([(161.558,-142.928),(161.372,-153.949),
                             (165.821,-158.152),(163.913,-165.152),
                             (166.847,-176.315),(162.725,-181.013),
                             (171.643,-187.343),(160.927,-187.627)]):
        park.local(m,'tree',x,y,GRADE-.02,i*1.31,k=.732+.063*(i%3),
                   mode='sapling' if i%2 else 'spec',conf=(3,1,2,0,4)[i%5])
    for i in range(198):
        y=-189.162+i*.246
        x=RIGHT+2.219+.632*sin(i*.113)+rng.uniform(-.41,.41)
        if any(abs(y-v)<3.71 for _,v,_,_ in EXITS):continue
        if inner(y)-x<5.714:continue
        park.local(m,'shrub',x,y,GRADE-.033,rng.random()*2*pi,k=rng.uniform(.522,.949),
                   mode='spec' if i%4==0 else 1,conf=(1,4,0,2)[(i//7)%4])
