"""Nelumbo flowers for the summer lake, in metres, from swept surfaces.

Circular peltate leaves, raised centre, radial channels, bent petioles, a
seed capsule, stamens and independently curled petals. No image cards.
"""
from math import sin, cos, pi, tau
import numpy as np
from mesh import vector


def polar(r, a, z=0.):
    return np.array((r*cos(a),r*sin(a),z))


def stalk(m,cp,rng,flower=False):
    base = cp+polar(rng.uniform(.073,.177),rng.uniform(0,tau),-1.472-cp[2])
    shift = polar(rng.uniform(.058,.143),rng.uniform(0,tau),0.)
    r = .009 if flower else .007
    p = base
    for t in (.4,.7,.81,.91,.958,1.):
        q = base*(1.-t)+cp*t+shift*sin(pi*t)
        m.tube('leaf_677733' if t>.81 else 'leaf_495328',p,q,
               r*(1.36-t*.54),r*(1.27-t*.54),n=6,caps=False)
        p = q


def pad(m,rng,cp,raised,near):
    # The central shallow dimple catches a drop after a shower. The wavy
    # edge can reach, but does not stop exactly above, the mean water line.
    stalk(m,cp,rng)
    r = rng.uniform(.138,.259) if raised else rng.uniform(.147,.219)
    branches = int(rng.integers(13,18))
    n = branches*(4 if near else 2)
    a0,phase = rng.uniform(-pi,pi,2)
    incline = rng.uniform(.03,.29) if raised else .027
    frill = rng.uniform(.069,.133) if raised else .056
    tone = int(rng.integers(4))
    tint = ['leaf_355326','leaf_436b38','leaf_597d36','leaf_638b4a'][tone]
    rim = ['leaf_557931','leaf_87a14b','leaf_688e45','leaf_83a34b'][tone]
    vein = ['leaf_72924a','leaf_83a85a','leaf_859b54','leaf_86a859'][tone]
    phase2 = rng.random()*tau
    profile = (.061,.203,.443,.708,.913,1.) if near else (.134,.63,.938,1.)
    vertices = [cp]
    faces,ids = [],[]
    for row,u in enumerate(profile):
        for i in range(n):
            a = tau*i/n
            phase1 = phase+a
            rad = r*u*(1+u*(.046*cos(6*a+phase2)+.031*sin(3*a-a0)+.021*cos(a*branches)))
            vertical = u*incline*sin(a-a0)
            wave = .53*cos(6*a+phase2)+.43*sin(5*a+phase)+.21*sin(9*a)
            up = u**.632*(.307 if raised else .051)
            up += frill*u**2.23*wave+.009*sin(4*a+phase1)*u
            up -= .016*(cos(branches*a)-.26)*u
            up += .027*cos(a-1.8)*u
            vertices.append(cp+polar(rad,a+phase,r*(vertical+up)))
            k = 1+row*n+i
            j = 1+row*n+(i+1)%n
            if row:
                faces.extend([(k-n,k,j),(j,j-n,k-n)])
                label = rim if row==len(profile)-1 and cos(a+phase2)>.21 else tint
                ids.extend([m.id(label)]*2)
            else:
                faces.append((0,k,j))
                ids.append(m.id(vein))
    m.batch(ids,vertices,faces,True)
    if near:
        # Ribs follow the leaf bowl instead of crossing it on straight chords.
        for i in range(0,n,n//branches):
            for row in range(len(profile)-1):
                p = vertices[1+n*row+i]
                q = vertices[1+n*(row+1)+i]
                vec = vector(np.cross(q-p,[0.,0.,1.]))
                r1,r2 = .00143*(1.-.86*profile[row]),.00143*(1.-.86*profile[row+1])
                m.poly(vein,[p+vec*r1+[0,0,.00082],q+vec*r2+[0,0,.00066],
                            q-vec*r2+[0,0,.00066],p-vec*r1+[0,0,.00082]])
        if rng.random()<.42:
            m.sphere('crystal',cp+[0.,0.,.004],(.006,.0057,.0044),10,5)


def petal(m,rng,cp,a,scale,tilt,curl,tone,closed=False):
    # u is length along the midrib, v follows the cup across the petal.
    length = scale*rng.uniform(.879,1.153)
    width = length*rng.uniform(.246,.341)
    twist = rng.uniform(-.168,.168)
    palette = [('fff1ec','fcd8de','f6a5b7','e76089'),
               ('fbd3d9','f6bdce','f294b3','df557e'),
               ('fdd5d0','fcb6bd','f390a7','d84373'),
               ('f8eee4','fff0ee','ffe4e5','f2a9b8')][tone]
    sheet = []
    ids = []
    faces = []
    n = 6 if not closed else 4
    for i,u in enumerate((0.,.116,.268,.429,.61,.771,.865,.943,.987,1.)):
        # Twist and outward sweep; inner petals retain a narrower envelope.
        ang = tilt+curl*(1-u)
        r = .135+.83*u*cos(ang)
        if closed:
            r = .031+.308*sin(pi*u)**.84+.018*u
        z = u*sin(ang)+.079*u
        side = (.071+.931*sin(pi*(.024+.971*u))**.71)*width
        if closed:
            side *= .18+.89*sin(pi*u)**.48
        ca,sa = cos(a+twist*u),sin(a+twist*u)
        for j in range(n+1):
            v = j*2/n-1.
            relief = v*v*(.923-.396*u)*side*.564+.001*sin(3*pi*v)*u
            x = length*r-relief*sin(ang)
            y = v*side+length*twist*u*.29
            zz = length*z+relief*cos(ang)+twist*v*side+.0021*cos(pi*v)*u
            sheet.append(cp+[ca*x-sa*y,sa*x+ca*y,zz])
            if j and i:
                k = i*(n+1)+j
                faces.extend([(k-n-2,k-1,k),(k-n-2,k,k-n-1)])
                d = u+.143*abs(v-1/n)+.041*cos(j*a)
                idx = int(d>.48)+int(d>.79)+int(d>.965)
                ids.extend([m.id('petal_'+palette[idx])]*2)
    m.batch(ids,sheet,faces,True)


def blossom(m,rng,cp,young=False):
    stalk(m,cp,rng,True)
    a0 = rng.uniform(-pi,pi)
    m.sphere('leaf_9a9039',cp+[0,0,.003],(.022,.022,.011),13,5)
    if young:
        for i in range(7):
            petal(m,rng,cp,a0+i*2.4,.094,1.409,.26,2,True)
        return
    # An inverted conical receptacle surrounded by a golden fringe.
    m.tube('petal_f3b432',cp,cp+[0,0,.041],.008,.023,n=23)
    m.tube('petal_f5c652',cp+[0,0,.04],cp+[0,0,.042],.023,.022,n=23)
    for k in range(15):
        q = cp+polar(.0167*(k/14)**.5,k*2.399963,.042)
        m.sphere('petal_c68e2d',q,(.00239,.00239,.00151),6,4)
    for k in range(57):
        t = k*2.399963
        p = cp+polar(.011,t,.006)
        q = cp+polar(rng.uniform(.024,.033),t,rng.uniform(.031,.043))
        m.tube('petal_f8c64e',p,q,.00083,.0005,n=3,caps=False)
        m.sphere('petal_ffdc58',q,(.00112,.00112,.00374),5,3)
    openness = rng.uniform(-.136,.178)
    for ring,(length,count,angle) in enumerate([(.112,10,.17),(.103,9,.51),(.091,8,.87),(.076,6,1.243)]):
        for j in range(count):
            t = a0+tau*j/count+ring*2.399963+rng.uniform(-.112,.112)
            pitch = angle+openness+rng.uniform(-.127,.111)
            petal(m,rng,cp+polar(.006,t,.003*ring),t,length,pitch,
                  rng.uniform(.374,.811),rng.choice([0,0,1,2,3]) if ring<2 else rng.choice([0,1,3]))


def lotus(m,rng,tag):
    flower = tag.startswith('lotus_bloom')
    near = flower or tag=='lotus_bud'
    a = rng.uniform(-pi,pi)
    for k in range(8):
        raised = k%3==0
        z = rng.uniform(.085,.274) if raised else rng.uniform(-.002,.014)
        cp = polar(.067+.211*k**.52,a+k*2.399963,z)
        pad(m,rng,cp,raised,near)
    if near:
        blossom(m,rng,polar(.231,a+.47,rng.uniform(.321,.474)),not flower)
        if tag=='lotus_bloom2':
            blossom(m,rng,polar(.383,a+3.14,rng.uniform(.436,.611)),True)
