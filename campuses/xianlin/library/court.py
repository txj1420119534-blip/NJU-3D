"""An inferred sheltered garden. All greenery is generated here from seeded geometry."""
from math import sin, cos, pi, tau
from random import Random
from mathutils import Vector
from model import Batch, place
from surface import finish

SECTION='Du Xia | Garden'
from plan import BEDS


def profile(p,q):
    axis=(q-p).normalized()
    side=axis.orthogonal().normalized()
    return side,axis.cross(side).normalized()


def tree(seed):
    rng=Random(19308+seed)
    g=Batch()
    def twig(p,q,r):
        a,b=profile(p,q)
        n=7 if r>.025 else 4
        ring=[r*(a*cos(tau*i/n)+b*sin(tau*i/n)) for i in range(n)]
        g.solid('bark',[tuple(p+v) for v in ring],[tuple(q+v*.675) for v in ring])
    def leaf(p,v):
        normal=Vector((rng.uniform(-.82,.82),rng.uniform(-.82,.82),1.))
        a=normal.cross(v).normalized()*.041
        b=v.cross(a).normalized()*.008
        m=p+v*.44
        ring=[p,m-a,p+v,m+a,m+b,m-b]
        g.faces(rng.choice(('leaf','canopy','canopy','shoot','leaf2')),
                [tuple(x) for x in ring],
                [(j,(j+1)%4,4) for j in range(4)]+[((j+1)%4,j,5) for j in range(4)])
    def grow(p,heading,depth,length,r):
        v=heading.normalized()*length
        q=p+v
        twig(p,q,r)
        if depth==0:
            for j in range(9):
                t=(j+rng.uniform(.2,.85))/9
                angle=j*2.4+seed
                u=Vector((cos(angle),sin(angle),rng.uniform(-.34,.56)))*rng.uniform(.114,.196)
                leaf(p+v*t,u)
            return
        for i in range(3):
            angle=i*2.09+rng.uniform(-1.45,1.45)+depth
            dv=Vector((cos(angle),sin(angle),rng.uniform(-.24,.64)))
            grow(p+v*rng.uniform(.72,.995),heading*.68+dv,depth-1,length*.69,r*.55)
    trunk=Vector((0,0,0))
    for j in range(7):
        q=trunk+Vector((rng.uniform(-.09,.09),rng.uniform(-.09,.09),.64))
        twig(trunk,q,.14*(1.-.11*j))
        if j>0:
            a=j*2.4+seed
            grow(q,Vector((cos(a),sin(a),.71+(.52 if j>4 else 0))),3,.95,.049)
        if j>3:
            grow(q,Vector((cos(a+pi),sin(a+pi),1.31)),3,.83,.042)
        trunk=q
    g.finish('tree'+str(seed))


def build(court):
    finish('bark','645343',.85,0,.33,6.)
    finish('shoot','9aab60',.63)
    finish('canopy','486d39',.68)
    finish('court','aba696',.67,.025,.186,2.3)
    finish('loam','4c3e2d',.86,.0,.3,14.)
    for k in range(3):
        tree(k)
    g=Batch()
    g.patch('court',court,-.105,-.009)
    rng=Random(314)
    for x,y,r,key in BEDS:
        g.post('cap',x,y,-.012,r+.52,.455,32)
        g.post('limestone',x,y,.415,r+.59,.112,32)
        g.post('loam',x,y,.515,r+.12,.024,32)
        place(SECTION,'tree'+str(key),x,y,.516,key*1.52)
        for i in range(48):
            a=i*2.4
            rr=r*rng.uniform(.45,1.)
            p=(x+rr*cos(a),y+rr*sin(a),.53)
            for j in range(5):
                angle=a+j*1.256
                q=(p[0]+rng.uniform(.1,.21)*cos(angle),p[1]+rng.uniform(.11,.22)*sin(angle),
                   p[2]+rng.uniform(.11,.39))
                g.line(rng.choice(('leaf','leaf2','shoot')),p,q,.043,.018)
        for i in range(6):
            q=(i*1.047)
            g.box('black',x+(r+.537)*cos(q),y+(r+.537)*sin(q),.208,.046,.141,.084,q)
            g.box('light',x+(r+.561)*cos(q),y+(r+.561)*sin(q),.208,.013,.117,.057,q)
    for x,y,a in ((-.96,20.78,pi*.5),(-12.4,32.9,-.52),(-.46,35.,.41),(4.25,47.7,1.09)):
        for u in (-.92,.92):
            g.box('sill',x+cos(a)*u,y+sin(a)*u,.188,.184,.58,.396,a)
        for u in (-.21,-.07,.07,.21):
            g.box('oak',x-sin(a)*u,y+cos(a)*u,.411,2.46,.127,.065,a)
    for y in (11.,12.2,13.4,14.6,15.8,17.,18.2,19.4,20.6,21.8,23.,24.2,25.4,26.6,27.8):
        g.box('paving',-4.75,y,-.001,2.91,1.184,.016)
    for i in range(11):
        x=-43.6+3.44*i
        y=39.4-.006*(x+43.6)**2
        g.box('paving',x,y,-.003,3.39,2.11,.014,-.0111*(x+43.6))
    g.finish('court',SECTION)
