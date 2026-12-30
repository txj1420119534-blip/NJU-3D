"""Eastern edge of Zhuangli Hill. Authored natural stone and planted swale."""
from math import sin,cos,pi,atan
import random
import numpy as np
from scipy.interpolate import CubicSpline
from geometry import rotate,AXIS,wing
from glen_frame import STONES,BEDS
from plants import bulb
from woodland import tuft
from huqiu import west,RED


def rock(m,rng,x,y,z,s,t,h,yaw,mat):
    """Asymmetric crest over a buried shoulder. First ring is the reference."""
    n=18
    vertices=[]
    phase=rng.random()*pi
    for j,(f,r) in enumerate(((-.75,.73),(.021,1.),(.438,.954),(.774,.732),(.91,.48))):
        for i in range(n):
            a=i*2*pi/n+phase+.068*j
            k=r if not j else r*(rng.uniform(.948,1.041)+.062*sin(3*a+phase))
            u,v=rotate(s*(k*cos(a)-.168*f*(j>0)),t*k*sin(a),yaw)
            w=f+(rng.uniform(-.066,.063)+.024*cos(a) if j else 0.)
            vertices.append((x+u,y+v,z+w*h))
    vertices.append((x,y,z+h))
    faces=[(0,i+1,i) for i in range(1,n-1)]
    for j in range(4):
        for i in range(n):
            a=j*n+i
            b=j*n+(i+1)%n
            faces.extend(((a,b,b+n),(a,b+n,a+n)))
    faces.extend((4*n+i,4*n+(i+1)%n,5*n) for i in range(n))
    m.index(m.verts(vertices),faces,mat)


def fringe(curve,d,k):
    x=float(curve(d))
    a=atan(float(curve(d,1)))
    return x+k*cos(a),-d+k*sin(a)


def align(i):
    return CubicSpline(*BEDS[i],bc_type='natural')


def paving(s,t):
    p=s.part('08_land','glen_stones','东麓 | 草地景石',theta=AXIS,tags=(58,))
    rng=random.Random(6429)
    for j,(x,d,sx,sy,h,u) in enumerate(STONES):
        z=t.ground(*wing(x,-d))
        rock(p,rng,x,-d,z,sx,sy,h,u,('limestone','stone','limestone','sand')[j%4])
    bed=s.part('08_land','glen_beds','东麓 | 弧形碎石带与草沟',theta=AXIS,tags=(58,))
    for i,(dd,xx) in enumerate(BEDS):
        curve=align(i)
        shape=([(-.537,.041),(0.,.047),(.537,.041)] if not i else
               [(-1.04,.007),(-.527,.119),(-.38,.079),(-.19,.019),
                (.19,.019),(.38,.079),(.527,.119),(1.04,.007)])
        mats=['gravel','gravel'] if not i else ['moss','fern','hill','earth','hill','fern','moss']
        previous=[]
        for d in np.linspace(dd[0],dd[-1],162):
            line=[]
            for k,h in shape:
                x,y=fringe(curve,d,k)
                line.append((x,y,t.ground(*wing(x,y))+h))
            if previous:
                for j,mat in enumerate(mats):
                    bed.poly(mat,[previous[j],line[j],line[j+1],previous[j+1]])
            previous=line
    for d in np.arange(47.08,124.,.155):
        for j in range(6):
            x,y=fringe(PALE,d+rng.uniform(-.068,.066),-.437+.173*j+rng.uniform(-.038,.042))
            z=t.ground(*wing(x,y))
            r=rng.uniform(.078,.146)
            bulb(bed,rng.choice(('stone','limestone','sand','ivory','base')),
                 x,y,z+.026,r*.86,r,r*.719,5,3,rng,.312)
    for x,d in ((-114.37,126.466),(-105.26,119.27),(-104.869,114.581)):
        h=t.ground(*wing(x,-d))
        bed.box('stone',x,-d,h+.016,.836,.814,.068,-.128)
        bed.box('base',x,-d,h+.051,.722,.704,.015,-.128)
    for i in range(4):
        d=127.8+i*.325
        x,y=fringe(WET,d,0)
        bed.box('slate',x,y,-.032,.749,.335,.072,-.296)
        for j in range(3):
            u,v=rotate(0,j*.089-.093,-.296)
            bed.box('shadow',x+u,y+v,.007,.691,.046,.009,-.296)
    s.meta['glen']=dict(stones=len(STONES),gravel=6*len(np.arange(47.08,124.,.155)))


PALE=align(0)
WET=align(1)


def verge(s,t,park):
    """Close the woodland edge where both frames show open turf."""
    rng=random.Random(32624)
    reserved=[]
    move=[]
    for key,m in list(park.kind.items()):
        if not key.startswith('leaf_'):continue
        for j,(x,y,z,a,k) in enumerate(m.transforms):
            X,Y=rotate(x,y,-AXIS)
            d=-Y
            if not (-154.<X<-90. and 23.<d<135.):continue
            if 44.<d<126.41 and float(PALE(d))-4.79<X<west(d,-RED)[0]-.6:
                move.append((m,j,a,k,d))
            else:reserved.append((X,d))
    for m,j,a,k,prior in move:
        for q in range(128):
            d=min(123.8,max(47.,prior+rng.uniform(-1.-.28*q,1.+.28*q)))
            x=float(PALE(d))-rng.uniform(5.11,15.98)
            if min(((x-X)**2+(d-D)**2 for X,D in reserved),default=50)<7.2:continue
            X,Y=wing(x,-d)
            m.transforms[j]=(X,Y,t.ground(X,Y)-.11,a,k)
            reserved.append((x,d))
            break
        else:raise ValueError('insufficient reserve in woodland')
    s.meta['glen']['moved']=len(move)
    plants=[park.proto('shrub_sedge_'+str(c),'林下 | 草丛',1,tuft,c) for c in (0,1)]
    for d in np.arange(51.1,127.38,.294):
        for sign in (-1,1):
            x,y=wing(*fringe(WET,d+rng.uniform(-.082,.069),sign*rng.uniform(.138,.368)))
            plants[int(rng.random()>.896)].add(x,y,t.ground(x,y)+.047,rng.random()*6.28,
                                               rng.uniform(.724,1.277))
    # A few shrubs and young trees beside the line of stone, sparse to
    # the south. Do not treat the dark cover in the 2023 imagery as a building.
    for d in (52.,59.43,69.97,76.77,83.34,88.3):
        for j in range(5):
            x,y=wing(*fringe(PALE,d+rng.uniform(-1.88,2.07),rng.uniform(1.28,2.671)))
            park.put('shrub',x,y,t.ground(x,y)-.032,rng.random()*pi,k=rng.uniform(.47,.949),
                     conf=(1,0,4,3)[j%4],mode='spec' if j==0 else 1)
    for j,d in enumerate((47.87,52.3,57.4,68.26,76.379,81.08,87.661,96.092,104.1,112.3,119.7)):
        x,y=wing(*fringe(PALE,d,rng.uniform(-4.4,-3.28)))
        park.put('tree',x,y,t.ground(x,y)-.052,rng.random()*pi,
                 k=rng.uniform(.494,.768),conf=(1,2,4,0)[j%4],mode='shore')
    for d in (47.8,59.6,60.6,65.3,90.1,100.2,117.9):
        for j in range(4):
            x,y=wing(*fringe(PALE,d+rng.uniform(-1.17,1.28),rng.uniform(-4.62,-2.36)))
            plants[j%2].add(x,y,t.ground(x,y)-.023,rng.random()*pi,rng.uniform(.753,1.57))

    # Broken clumps over the lower hill, not an evenly clipped hedge.
    for d in np.arange(46.,124.,1.77):
        if sin(.327*d)<-.53:continue
        for j in range(9):
            u=rng.uniform(-1.73,1.73)
            v=rng.uniform(-11.62,-4.71)
            x,y=wing(*fringe(PALE,d+u,v))
            z=t.ground(x,y)
            if j in (3,7):
                park.put('tree',x,y,z-.07,rng.random()*pi,k=rng.uniform(.46,.683),
                         conf=rng.choice([0,1,2,2,4]),mode=0)
            else:
                park.put('shrub',x,y,z-.092,rng.random()*pi,k=rng.uniform(.79,1.744),
                         conf=rng.choice([0,0,1,1,3,4]),mode='spec' if j%3==0 else 1)
