"""Open well behind the return flights. All dimensions are estimates."""
from math import sin,cos,pi,tau,sqrt
from random import Random
import twin as t
import well as w
from arbor import add,direction,spray
from shuang_steps import grid,guard,K


def slender(p,r,h,spread,shade):
    # Aim for an open canopy. The lower limbs are visible between the
    # stair flights from the street. The tops are only seen from above.
    base=(0.,0.,-.185)
    knee=(r.uniform(-.06,.064),.024,1.31)
    fork=(r.uniform(-.092,.109),.078,2.615)
    head=(r.uniform(-.193,.154),.207,h-.274)
    p.tube(base,knee,.093,"bark",9,end=.068)
    p.tube(knee,fork,.072,"bark",8,end=.051)
    p.tube(fork,head,.054,"bark",7,end=.013)
    for i in range(15):
        a=i*2.4+r.uniform(-.23,.057)
        q=i/14
        if i<4:
            start=tuple(x+(y-x)*(.213+.239*i) for x,y in zip(knee,fork))
            reach=spread*r.uniform(.246,.302)
            depth=2
        else:
            start=tuple(x+(y-x)*(.027+.0831*(i-4)) for x,y in zip(fork,head))
            reach=spread*r.uniform(.333,.473)*sqrt(1.-.631*q*q)
            depth=6
        bend=add(start,direction(a+.283,.667),reach*.717)
        tip=add(start,direction(a,r.uniform(.474,.799)),reach*1.249)
        p.tube(start,bend,.036-.009*q,"bark",6,end=.022)
        p.tube(bend,tip,.024,"bark",5,end=.011)
        for j in range(depth):
            b=a-1.003+j*2.4
            tint=max(0,min(4,int(q*3.)+r.choice((0,0,1))))
            twig=add(tip,direction(b,r.uniform(-.198,.951)),r.uniform(.267,.498))
            p.tube(tip,twig,.013,"bark",4,end=.004)
            if i>=5 and j%2==0:
                p.oval(*twig,.287,.306,.337,f"leaf{shade}_{tint}",6,3,r,.726)
            for k in range(11 if i>3 else 6):
                az=b+k*2.4
                pos=add(twig,direction(az,r.uniform(-.866,.924)),r.uniform(.085,.381))
                light=max(0,min(4,tint+r.choice((-1,0,0,1))))
                spray(p,r,pos,az,light,shade,r.uniform(.105,.209))
    # Keep limbs inside the masonry boundaries. Taller and thinner
    # than the stock avenue trees, with several windows between tufts.
    ex=max(abs(x) for x,y,z in p.vertices)
    ey=max(abs(y) for x,y,z in p.vertices)
    vz=max(z for x,y,z in p.vertices)
    p.vertices[:]=[(x*spread*.483/ex,y*spread*.51/ey,z*h/vz) for x,y,z in p.vertices]


def band(p,x,y,l,r,b,h,n,colors,cut):
    for j in range(n):
        start,end=tau*j/n+cut,tau*(j+1)/n-cut
        xy=[(x+u*cos(a),y+u*sin(a)) for u,a in [(l,start),(r,start),(r,end),(l,end)]]
        p.add([(*q,z) for z in (b,h) for q in xy],
              [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],
              colors[j%len(colors)])


def groundcover(p,r):
    # Repeated low bushes around a space with a darker, clear centre.
    for i in range(13):
        a=tau*i/13
        x,y=1.818*cos(a),1.818*sin(a)
        tint=[0,2,1,2,4][i%5]
        z=r.uniform(.354,.512)
        p.oval(x,y,z,.483,.453,.476,f"leaf{tint}_0",8,4,r,.561)
        for j in range(10):
            k=a+2.4*j
            v=add((x,y,z),direction(k,(j+.81)/6.-.654),.356)
            p.oval(*v,.221,.207,.223,f"leaf{tint}_1",6,3,r,.677)
            for s in range(7):
                m=k+s*2.4
                spray(p,r,add(v,direction(m,r.uniform(-.27,.81)),.213),
                      m,r.choice((1,2,2,3)),tint,.116)


def build(c):
    z=t.DECK
    with grid(c,"well_ring") as p:
        p.cyl(w.X,w.Y,z+.002,w.RADIUS,.004,"tar",88)
        band(p,w.X,w.Y,w.CORE,w.RADIUS,z+.004,z+w.TOP,88,
             ("flag1","flag2","flag3","flag2","flag_grey"),.0018)
        band(p,w.X,w.Y,w.CORE-.142,w.CORE,z,w.TOP+z+.177,88,("bluebrick2",),0.)
        band(p,w.X,w.Y,w.CORE-.165,w.CORE+.007,z+.189,z+.248,88,
             ("stone","ash3","ash1"),.0024)
        p.cyl(w.X,w.Y,z+.001,w.CORE-.123,.157,"peat",88)
        # Twelve inscribed squares. Keep every corner inside the wall.
        # A stack of chords extended outside the bed near the two poles.
        side=(w.CORE+.007)*sqrt(2.)
        for j in range(12):
            guard(c,w.X,w.Y,side,side,z-.041,.634,j*pi/24)
        for i,(x,y,r,h,spread) in enumerate(w.STEMS):
            p.cyl(x,y,z-.001,r,.125,"bluebrick0",22)
            p.cyl(x,y,z+.113,r+.022,.048,"stone",22)
            p.cyl(x,y,z+.147,r-.056,.026,"peat",22)
            q=c.part(K,"slender"+str(i))
            slender(q,Random(39471+i),h,spread,[2,0,1,2][i])
            c.instance(q,*t.place(x,y),z+.151,t.ANGLE,1.)
            guard(c,x,y,1.762*r,1.792*r,z-.1,h)
    p=c.part(K,"well_shrubs",1)
    groundcover(p,Random(326102))
    c.instance(p,*t.place(w.X,w.Y),z+.161,t.ANGLE,1.)
    c.camera("TwinWell","双亭园 · 内院低环（推定）",
             t.station(2.324,16.833,z+1.66),t.station(.194,30.62,z+1.98),22.44)
    c.camera("TwinLow","双亭园 · 内院回望（推定）",
             t.station(.574,32.41,z+1.66),t.station(-.24,13.04,z+2.785),19.22)
    c.camera("TwinWalk","双亭园 · 由门洞入院（推定）",
             t.station(w.LANE,10.173,z+1.66),t.station(w.LANE,21.73,z+1.702),22.66)
