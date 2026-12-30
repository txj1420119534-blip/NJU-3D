"""Splayed retaining wall, folded lawn, pale stone ribbons and radial lights."""
from math import sin,cos,sqrt,tau,pi

from crest import CONTROLS,BACK,ROWS,RISER,HUB,HUB_RADIUS,anchors,local,level
from track_rim import edge
from fields import RIM

START,END=.648,1.279
RIDGE=80.16
HEEL=88.785
C=CONTROLS[0]
WALL=BACK+.141
SILL=ROWS*RISER
SECTIONS=129
GRADE=sqrt(1.+CONTROLS[-1]**2)


def smooth(x):
    u=max(0.,min(1.,x))
    return u*u*(3.-2.*u)


def crest(a,r):
    # The inner face is a ruled cone across the inscriptions. Round
    # just the crest and the two shoulders. The rear dies into the DEM.
    body=smooth((.316-abs(a-C))/.139)
    base=SILL+.053
    h=level(min(r,RIDGE))
    h-=.236*smooth((r-RIDGE+1.17)/1.17)
    h=base+(h-base)*body
    if r>RIDGE:h-=(h+.83)*smooth((r-RIDGE)/(HEEL-RIDGE))
    # Pull the two ends back against the retaining wall. Leave the
    # measured stone bed intact and bury the thin tail in the ground.
    tail=smooth((abs(a-C)-.196)/.116)
    return h-(h+.83)*tail*smooth((r-WALL)/2.37)


def bed(c,key,p):
    # Each ring uses the same vertices as its neighbour, with the
    # right-hand side of the inscription at lower theta.
    radial=[BACK,BACK,WALL,WALL,*[WALL+(RIDGE-WALL)*j/14 for j in range(1,15)],
            *[RIDGE+(HEEL-RIDGE)*j/10 for j in range(1,11)],BACK]
    n=len(radial)
    vertices=[]
    for i in range(SECTIONS+1):
        a=START+(END-START)*i/SECTIONS
        z=crest(a,WALL)
        h=[SILL-.47,z+.048,z+.048,z,*[crest(a,r) for r in radial[4:-1]],-.83]
        vertices.extend(local(a,r,w) for r,w in zip(radial,h))
    faces_by_tone={}
    for j in range(n):
        faces=[]
        for i in range(SECTIONS):
            a,b=i*n+j,i*n+(j+1)%n
            faces.append((a,b,b+n,a+n))
        tone={0:"cinder",1:"concrete",2:"seam",n-2:"soil",n-1:"soil"}.get(j,"grass")
        faces_by_tone.setdefault(tone,[]).extend(faces)
    for tone,faces in faces_by_tone.items():
        used=sorted(set(k for row in faces for k in row))
        remap={k:j for j,k in enumerate(used)}
        p.add([vertices[k] for k in used],[[remap[k] for k in f] for f in faces],tone)
    # Close the two ends above the surrounding ground.
    for end in (0,n*SECTIONS):
        side=vertices[end:end+n]
        for j in [1,*range(3,n-2)]:
            a,b=side[j:j+2]
            poly=[(*a[:2],-.83),(*b[:2],-.83),b,a]
            if a[2]<=-.83+1.e-6:continue
            if b[2]<=-.83+1.e-6:poly.pop(1)
            if end:poly.reverse()
            p.panel(poly,"cinder")
    edge(c,key,START,END,HEEL-BACK,level(RIDGE)+.2,inside=BACK-RIM)


def point(a,r,u,v):
    return a-u/(r+v/GRADE),r+v/GRADE


def ribbon(p,coords,w=.142,h=.138,cycle=False):
    # Low, square-edged stone strips inset in the inclined surface.
    verts=[]
    for j,(a,r) in enumerate(coords):
        am,rm=coords[(j-1)%len(coords) if cycle else max(0,j-1)]
        ap,rp=coords[(j+1)%len(coords) if cycle else min(j+1,len(coords)-1)]
        x,y=(am-ap)*r,(rp-rm)*GRADE
        k=.5*w/sqrt(x*x+y*y)
        for sign in (1,-1):
            angle,radius=point(a,r,-sign*k*y,sign*k*x)
            z=level(radius)
            verts.extend([local(angle,radius,z-.047),local(angle,radius,z+h)])
    sides=[]
    for j in range(len(coords) if cycle else len(coords)-1):
        a,b=4*j,4*((j+1)%len(coords))
        sides.extend(((a+1,b+1,b,a),(a+2,b+2,b+3,a+3),
                      (a+1,a+3,b+3,b+1),(a,b,b+2,a+2)))
    if not cycle:
        n=len(verts)-4
        sides.extend(((0,2,3,1),(n,n+1,n+3,n+2)))
    p.add(verts,sides,"porcelain")


def stones(p,d):
    pts=anchors()
    for j,(a,r) in enumerate(pts[:10]):
        rad=1.084
        ribbon(p,[point(a,r,rad*cos(i*tau/40),rad*sin(i*tau/40))
                  for i in range(40)],h=.119 if j%5<3 else .159,cycle=True)
    (a,r),(b,_),(_,t),(v,_),(e,f)=pts[10:]
    # Heraldic contour only. The marks inside are very faint. Render
    # broad strokes, with no seal facsimile or unverified lettering.
    outer=[(a-(a-b)*i/12,r) for i in range(12)]
    outer.extend((b,r-(r-t)*i/8) for i in range(8))
    outer.extend((e-(e-v)*cos(i*pi/32),t-(t-f)*sin(i*pi/32)) for i in range(33))
    outer.extend((a,t+(r-t)*i/8) for i in range(1,8))
    ribbon(p,outer,.161,.154,True)
    def line(chain):
        ribbon(d,[point(e,75.532,x,y) for x,y in chain],.109,.104)
    for k in (-1,1):
        line([(k*1.92,1.18),(k*1.69,1.72),(k*.72,1.72)])
        line([(k*1.45,1.56),(k*1.45,1.04),(k*.59,.91),(k*.21,1.35)])
        line([(k*.18,-1.19),(k*.35,-.33),(k*1.24,-.28)])
    line([(-.33,.71),(0.,1.96),(.33,.71)])
    line([(-.82,-.09),(.82,-.09)])
    line([(-.49,-1.65),(0.,-1.87),(.49,-1.65)])


def lights(p):
    # A tapered mast on a collar and a radiating, foreshortened ring.
    p.box(0,0,.024,.646,.646,.151,"concrete")
    p.cyl(0,0,.094,.243,.096,"pale",12)
    p.frustum(0,0,.185,.165,.113,1.33,"porcelain",12)
    p.frustum(0,0,1.509,.114,.065,HUB-1.53,"chalk",12)
    for z in (1.46,HUB-.23,HUB-.11):p.cyl(0,0,z,.127,.06,"metal",10)
    p.cyl(0,0,HUB-.035,.112,.19,"white",10)
    p.cyl(0,0,HUB+.133,.023,.514,"metal",6)
    def hoop(i):
        t=i*tau/36
        return HUB_RADIUS*cos(t),.618*sin(t),HUB
    for i in range(36):
        p.tube(hoop(i),hoop(i+1),.032,"white",6)
        if i%6:continue
        u,v,z=hoop(i)
        p.tube((0,0,HUB),(u,v,z),.032,"chalk",6)
        with p.at(u,v,z,i*tau/36):
            p.box(0,0,-.043,.143,.242,.112,"chrome")
            p.box(.018,0,-.11,.12,.215,.026,"ivory")
