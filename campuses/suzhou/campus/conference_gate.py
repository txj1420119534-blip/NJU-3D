"""Entry court and revolving door of the exchange centre (F2, F10–12).

The two side doors are kept clear of the fixed three-leaf rotor. All
heights and the planted island are estimates, not surveyed thresholds.
"""
from math import sin,cos,pi,exp
from geometry import arc,rect
from facade import glazed
from conference import FLOOR,piece,BASE,X0,X1,Y0
from conference_floor import AX,DOOR,LOWER,TAIL,LOBBY,CAP
from conference_roof import FRONT,LEFT,RIGHT,SOFFIT

R=1.826
ENTRY=3.242
POOL=-212.584
OUT=-206.79


def rounded(x,y,w,d,r):
    return [p for i,(u,v) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1)))
            for p in arc(x+u*(w*.5-r),y+v*(d*.5-r),r,r,i*pi*.5,(i+1)*pi*.5,6)]


def vestibule(m):
    glazed(m,(LOBBY,DOOR),(AX-4.332,DOOR),FLOOR,SOFFIT,1.831,'graphite','steel',cross=2)
    glazed(m,(AX+4.332,DOOR),(CAP,DOOR),FLOOR,SOFFIT,1.745,'graphite','steel',cross=2)
    m.slab('jade',AX-4.342,DOOR-.062,AX+4.342,DOOR+.067,3.94,SOFFIT)
    for i in range(-3,4):
        m.box('steel',AX+i*1.391,DOOR,(SOFFIT+3.94)*.5,.084,.211,SOFFIT-3.94)
    m.slab('alum',AX-4.582,DOOR-1.044,AX+4.582,DOOR+.312,3.644,4.161)
    m.slab('pearl',AX-4.582,DOOR-1.073,AX+4.582,DOOR-.932,3.712,4.169)
    for j in (-1,1):
        for dx in (2.132,4.352):
            m.box('alum',AX+dx*j,DOOR,1.971,.164,.799,3.861)
        m.box('clear',AX+1.985*j,DOOR,1.93,.377,.059,3.777)
        m.box('steel',AX+j*ENTRY,DOOR,3.58,2.127,.37,.177)
        m.box('opal',AX+j*ENTRY,DOOR-.587,3.635,1.348,.161,.07)
        points=arc(AX,DOOR,R,R,-.731 if j>0 else pi-.731,.731 if j>0 else pi+.731,12)
        for a,b in zip(points,points[1:]):
            m.wall('clear',a,b,FLOOR,3.331,.037)
            m.wall('steel',a,b,FLOOR,.259,.056)
        for x,y in (points[0],points[-1]):m.cylinder('iron',x,y,FLOOR,3.429,.047,8)
    m.cylinder('steel',AX,DOOR,3.321,3.773,R+.108,42)
    m.cylinder('iron',AX,DOOR,FLOOR,3.354,.121,14)
    m.cylinder('gravel',AX,DOOR,FLOOR,.081,R+.072,42)
    for j in range(3):
        a=pi*.31+2*pi*j/3
        v=(AX+(R-.115)*cos(a),DOOR+(R-.115)*sin(a))
        m.wall('clear',(AX,DOOR),v,.082,3.321,.047)
        for z in (.112,1.078,3.237):
            m.wall('steel',(AX,DOOR),v,z,z+.09,.088)
        m.cylinder('iron',*v,.097,3.331,.044,8)


def water(m):
    for mat,z,w,d,r in (('lawn',.106,16.409,9.393,3.471),
                        ('gravel',.129,12.337,7.232,1.896),
                        ('iron',.192,11.746,6.765,1.767),
                        ('pond',.207,11.376,6.431,1.668),
                        ('charcoal',.411,8.172,4.447,1.431),
                        ('pond',.425,7.886,4.174,1.312)):
        m.prism(mat,rounded(AX,POOL,w,d,r),-.12,z)
    for j in range(4):
        for i in (-1,1):
            x=AX+(j-1.5)*1.671
            m.cylinder('steel',x,POOL+i*.813,.417,.477,.078,10)
            m.cylinder('iron',x,POOL+i*.813,.473,.481,.044,8)
    for a,b,y,width in ((22.33,48.822,Y0-1.91,2.217),(51.347,69.727,Y0-1.91,2.217),
                        (102.741,RIGHT-2.173,FRONT-2.654,2.332)):
        m.slab('iron',a,y-width*.5,b,y+width*.5,.026,.209)
        m.slab('pond',a+.087,y-width*.5+.089,b-.087,y+width*.5-.089,.197,.219)


def paving(m):
    # North landing stops before the carriageway on the science-complex ring.
    m.slab('step',AX-3.314,TAIL,AX+3.314,TAIL+1.492,-.155,.045)
    m.slab('walk',X0-2.125,-207.754,RIGHT+.364,DOOR+.03,-.137,.032)
    m.slab('stone',X0-1.217,DOOR-.241,X1+.316,Y0-.876,-.163,.046)
    m.slab('step',LOBBY-3.72,-209.74,CAP+1.926,DOOR+.186,-.146,LOWER)
    m.slab('step',X0-1.821,-203.88,RIGHT,-197.214,.028,.041)
    m.slab('step',LEFT+.156,FRONT-.267,RIGHT,FRONT+2.396,-.158,.048)
    for j in range(12):
        x=27.382+10.992*j
        for i in (-1,1):
            y=-200.518+2.114*i
            if not (66.<x<103.):
                m.box('ivory',x,y,.044,8.928,.422,.012)
    for j in range(7):
        y=-207.291+j*2.467
        x=AX+(-4.867 if j%3 else 3.341)
        m.box('ivory',x,y,.053,4.516,.589,.009)
    for x in (64.918,105.508):
        m.slab('walk',x-6.416,-216.751,x+6.316,-207.377,-.165,.027)
    # Recessed steel fascia and glass connection under the tall curtain.
    for i in range(3):
        x=X1+i*.697
        m.box('titanium',x,DOOR+.195,5.543,.073,.541,11.067)
    glazed(m,(X1-.334,DOOR+.392),(LOBBY,DOOR+.392),FLOOR,11.162,1.658,'graphite','steel')


def garden(m,park):
    for j,x in enumerate((76.785,95.641)):
        y=DOOR-2.393
        m.box('grass_dark',x,y,.102,3.261,3.184,.107)
        park.local(m,'tree',x,y,.139,.317*j,k=.662,mode='sapling',conf=j)
        for i in range(3):
            a=2*pi*i/3
            m.beam('cedar',(x+1.173*cos(a),y+1.143*sin(a),.11),
                   (x+.103*cos(a),y+.103*sin(a),1.893),.067)
    for a,b in ((23.168,54.393),):
        d=(b-a)*.5
        m.slab('stone',a,-214.812,b,-204.885,-.119,.161)
        m.prism('lawn',rounded(a+d,-209.822,b-a-.092,9.794,2.716),.152,.207)
        for j in range(6):
            x=a+2.93+(b-a-5.86)*j/5
            y=-210.528+1.222*(j%2)
            park.local(m,'tree',x,y,.193,.551*j,k=.862 if j%2 else .979,
                       mode='sapling',conf=j%4)
            for i in range(8):
                park.local(m,'shrub',x-2.015+i*.57,y-1.606+.38*sin(j+i),.213,
                           .917*i,conf=(i+j)%4,k=.887)
                park.local(m,'shrub',x-2.171+i*.633,-213.328+.246*sin(j+i),.201,
                           i*2.143,mode='spec',conf=6 if j%3 else 2,k=.381)
    east_island(m,park)
    for i in (1,-1):
        x=AX+i*7.831
        park.local(m,'human',x,-199.616,LOWER,.916*i,k=.904,conf=3 if i==1 else 7)


def build(s,park):
    m=piece(s,'entry','前庭、门头与三扇旋转门')
    vestibule(m)
    paving(m)
    water(m)
    garden(m,park)
    s.meta['forum_entry']=dict(centre=(AX,DOOR,FLOOR),sideways=ENTRY,
                               water=(AX,POOL),moving=False)

def ground(x,y):
    t=(x-113.098)/41.346
    q=(y+214.812)/10.983
    ridge=(1.918+.157*sin(.8*x)) * exp(-.112*(y+207.722)**2)
    return .137+min(1.,max(0.,min(t,1-t)*7))*max(0.,sin(pi*q))**.83*(.342+ridge)


def east_island(m,park):
    # G19 shows a sloping bed with open young crowns, a lower red tier
    # and spot-like flower groups. F10 gives an uninterrupted road edge.
    from plants import bulb,spray
    import random
    rng=random.Random(935)
    n,d=60,19
    outline=rounded(133.771,-209.3205,41.516,11.122,2.137)
    m.prism('ivory',outline,-.12,.102)
    v=[]
    for i in range(n+1):
        for j in range(d+1):
            y=-214.812+10.983*j/d
            a=2.183
            q=min(a,y+214.812,-203.829-y)
            delta=a-max(0.,a*a-(a-q)**2)**.5
            x=113.098+delta+(41.346-2*delta)*i/n
            v.append((x,y,ground(x,y)))
    start=m.verts(v)
    fs=[]
    for i in range(n):
        for j in range(d):
            u=i*(d+1)+j
            fs.extend([(u,u+d+1,u+d+2),(u,u+d+2,u+1)])
    # Join to a low kerb. Shared edge vertices avoid splits in the lawn.
    boundary=[i*(d+1) for i in range(n)]+[n*(d+1)+j for j in range(d)]
    boundary+=[i*(d+1)+d for i in range(n,0,-1)]+list(range(d,0,-1))
    ix=m.verts([(x,y,.084) for x,y,h in (v[j] for j in boundary)])-start
    c=m.verts([(133.771,-209.3205,.084)])-start
    for i,p in enumerate(boundary):
        j=(i+1)%len(boundary)
        fs.append((p,ix+i,ix+j,boundary[j]))
        fs.append((c,ix+j,ix+i))
    m.index(start,fs,'lawn')
    # The contiguous bed and furniture are part of 35. Linked planting
    # belongs to the common landscape collection in the whole scene.
    for j,(x,y,k,q) in enumerate([(116.38,-208.23,.724,4),(122.34,-207.748,.991,3),
            (127.21,-206.49,.864,1),(134.61,-208.31,1.018,4),(138.33,-206.96,1.065,1),
            (143.1,-207.8,1.224,0),(148.21,-209.53,1.179,4),(151.8,-206.646,.815,2)]):
        z=ground(x,y)
        park.local(m,'tree',x,y,z-.061,.772*j,k=k,mode='shore' if j in (3,5) else 'sapling',conf=q)
        for i in range(3):
            t=1.94*j+2*pi*i/3
            u=x+1.52*cos(t)
            w=y+1.52*sin(t)
            m.tube('teak',(u,w,ground(u,w)-.056),
                   (x+.079*cos(t),y+.073*sin(t),z+2.268*k),.052,.044,6)
    for j in range(29):
        x=115.38+j*1.327
        for dy,r in [(0,.81),(1.93,1.139),(-1.34,.319)]:
            y=-207.827+dy+.482*sin(.529*j)+rng.uniform(-.29,.26)
            k=r*rng.uniform(.814,1.427)
            q=rng.choice((0,1,4)) if dy>0 else rng.choice((0,2,3,4,6))
            park.local(m,'shrub',x,y,ground(x,y)-.106,.718*j,
                       mode='spec',conf=q,k=k)
    # Low red-leaved specimens are deliberately separate from the canopy.
    for i,(x,y) in enumerate(((118.886,-207.427),(131.608,-207.918),(141.942,-208.867))):
        z=ground(x,y)
        h=[1.33,1.513,1.267][i]
        m.tube('bark',(x,y,z-.084),(x+.114,y,z+h),.065,.033,7)
        for j in range(11):
            t=2.412*j
            r=rng.uniform(.579,1.249)
            p=x+r*cos(t),y+r*sin(t),z+h+.551*j/8+.479
            m.tube('bark',(x+.069,y,z+h*(.53+.027*j)),p,.037,.012,6)
            for k in range(7):
                u,v,w=p
                a=t+k*2.161
                q=u+.371*cos(a),v+.377*sin(a),w+rng.uniform(-.348,.44)
                m.tube('bark',p,q,.018,.007,5)
                bulb(m,('claret','maple','oxblood'),*q,.231,.203,.212,6,3,rng,.405)
                for az in (a,a+.87,a-.87):
                    spray(m,q,az,('maple','oxblood','claret'),rng,12,.63)
