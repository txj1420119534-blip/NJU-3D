"""Linked landscape assets. Heights in metres; orientation local +X."""
from math import cos, sin, pi, sqrt, atan2
import random
from geometry import rotate,lerp,ring

COLOURS=[
    ('gan','green','flax'), ('box','gan','green'), ('green','linden','leaf'),
    ('green','flax','linden'), ('gan','fir','box'), ('leaf','ginkgo','flax'),
    ('flax','bloom','bloom'), ('gan','maple','ginkgo'),
]


def bulb(m,c,x,y,z,rx,ry,rz,n=7,L=3,rng=None,rag=0):
    """A closed sphere mesh. Each crown has its own perturbed vertices."""
    seed=0
    if rng:seed=rng.random()*pi
    v=[(x,y,z-rz)]
    for j in range(1,L):
        h=sin(pi*(j/L-.5));k=sqrt(1-h*h)
        for i in range(n):
            t=seed+2*pi*(i+.5*(j%2))/n
            q=(1+rng.uniform(-rag,rag)) if rng else 1
            v.append((x+rx*k*q*cos(t),y+ry*k*q*sin(t),z+rz*h*q))
    v.append((x,y,z+rz))
    idx=m.verts(v)
    f=[]
    for i in range(n):
        p=1+i;q=1+(i+1)%n
        f.append((0,q,p))
        for j in range(L-2):
            f.extend([(p,q,p+n),(p+n,q,q+n)])
            p+=n;q+=n
        f.append((p,q,len(v)-1))
    if isinstance(c,tuple):
        shades=[rng.choice(c[:2]) if i%(2*L-2)<2 else rng.choice(c) for i in range(len(f))]
        m.index(idx,f,shades)
    else:m.index(idx,f,c)


def spray(m,q,azimuth,shade,rng,count=8,length=.3):
    """A spray growing towards light, with opposed leaf blades and a drooping tip."""
    x,y,z=q
    a=cos(azimuth);b=sin(azimuth)
    rise=rng.uniform(-.84,.72)
    for j in range(count):
        t=j/count
        base=(x+a*t*length,y+b*t*length,z+length*t*(rise+.42-.58*t))
        size=rng.uniform(.12,.235)*(1-.31*t)
        angle=azimuth+(.54+rng.random()*.97)*(-1 if j%2 else 1)
        u,v=size*cos(angle),size*sin(angle)
        w=size*rng.uniform(-.61,.94);r=rng.uniform(.21,.39)
        X,Y,Z=base
        points=[base,(X+.44*u+r*v,Y+.44*v-r*u,Z+.57*w+.023),
                (X+u,Y+v,Z+w),(X+.44*u-r*v,Y+.44*v+r*u,Z+.45*w+.023)]
        m.poly(rng.choice(shade),points)


# These lower nodes also set the location of the tree collars at the east gate.
STEM=[(0,0,-.36),(.067,-.03,1.42),(.156,.09,2.36),(.03,.035,3.75)]


def specimen(m,conf,rng,spec):
    """Branch skeleton with several levels of twigs, dense cores and open margins."""
    from canopy import bough
    a,b,c=COLOURS[conf]
    compact=conf in (1,4)
    foliage=random.Random(86731+128*conf+int(spec))
    H=rng.uniform(6.4,8.51)
    R=(1.64 if compact else 2.11)+rng.uniform(.0,.6)
    curve=STEM+[(.18,-.17,.72*H)]
    for j,(p,q) in enumerate(zip(curve,curve[1:])):
        m.tube('bark',p,q,.166-j*.024,.142-j*.024,7,False)
    for j in range(6):
        t=j*pi/3
        m.tube("bark",(.03,0,.39),(.52*cos(t),.48*sin(t),-.027),.094,.032,5,False)
    count=13 if compact else 12
    for i in range(count):
        t=(i+.3)/count
        phi=i*2.39996+rng.uniform(-.44,.44)
        width=R*max(.09,(1-t*t))**(.78 if compact else .41)*rng.uniform(.67,1.07)
        p=lerp(curve[2],curve[-1],t)
        z=H*(.492+t*.464)+rng.uniform(-.52,.45)
        cx=width*cos(phi);cy=width*sin(phi)
        bend=(p[0]+cx*.53,p[1]+cy*.51,(p[2]+z)*.5-.13)
        q=(cx,cy,z)
        m.tube("bark",p,bend,.074*(1-.46*t),.036,5,False)
        m.tube("bark",bend,q,.039,.013,4,False)
        d=.84+rng.uniform(-.22,.21)
        shade=(a,a,b) if i<count*.39 else (a,b,c) if i<count*.76 else (b,b,c)
        bough(m,bend,q,phi,d,shade,foliage,2 if spec else 1)


def sapling(m,conf,slender=False):
    """Young street tree with an open, multi-stem crown and visible twig tips."""
    rng=random.Random(8721+149*conf)
    a,b,c=COLOURS[conf]
    h=7.22+rng.uniform(-.31,.59)
    joints=[(0,0,-.197),(.093,.039,1.86),(.164,-.071,2.784)]
    for i,(A,B) in enumerate(zip(joints,joints[1:])):
        m.tube('bark',A,B,.125-i*.031,.093-i*.027,7,False)
    for k in range(4):
        t=k*pi/2+rng.uniform(-.31,.25)
        r=.238 if k==0 else rng.uniform(.773,1.294)
        if slender:r*=.69
        Z=h if k==0 else h*rng.uniform(.707,.952)
        a0=lerp(*joints[1:],rng.uniform(.153,.825))
        a1=(r*.66*cos(t),r*.66*sin(t),.537*Z+.633)
        a2=(r*cos(t),r*sin(t),Z)
        m.tube('bark',a0,a1,.067,.039,6,False)
        m.tube('bark',a1,a2,.039,.009,5,False)
        for j in range(8):
            f=(.2+j)/7.5
            start=lerp(a0,a1,.61+f) if f<.33 else lerp(a1,a2,1.477*(f-.33))
            u=t+j*2.363+rng.uniform(-.48,.37)
            l=rng.uniform(.763,1.56)*(1.23-.42*f)
            if slender:l*=.81
            mid=(start[0]+.62*l*cos(u),start[1]+.62*l*sin(u),start[2]+.315*l)
            end=(start[0]+l*cos(u),start[1]+l*sin(u),start[2]+.691*l)
            m.tube('bark',start,mid,.025,.016,5,False)
            m.tube('bark',mid,end,.016,.006,4,False)
            shade=(a,a,b) if end[2]<h*.62 else (a,b,c)
            for q in range(6):
                B=lerp(mid,end,(q+.5)/6)
                v=u+(-1)**q*rng.uniform(.521,1.36)
                tip=(B[0]+.376*cos(v),B[1]+.376*sin(v),B[2]+rng.uniform(-.013,.48))
                m.tube('bark',B,tip,.009,.003,4,False)
                if q%3==2 and not slender:bulb(m,shade,*tip,.199,.151,.143,5,3,rng,.283)
                for n in (-1,0,1):
                    w=v+n*.747
                    p=lerp(B,tip,.63+.17*n)
                    r=.22+rng.random()*.169
                    branch=(p[0]+r*cos(w),p[1]+r*sin(w),p[2]+r*.21)
                    m.tube('bark',p,branch,.004,.0027,3,False)
                    spray(m,p,w,shade,rng,5 if slender else 9,r)


def trunk(m,conf,mode):
    from canopy import bough
    if mode in ('sapling','shore'):
        sapling(m,conf,mode=='shore')
        return
    if mode==0 or mode=='spec':
        specimen(m,conf,random.Random(7117+conf*81+(mode==0)*151),mode=='spec')
        return
    rng=random.Random(2719+conf*11+mode*3)
    foliage=random.Random(27631+251*conf)
    a,b,c=COLOURS[conf]
    if mode==2:
        m.tube('bark',(0,0,-.17),(.15,.1,3.9),.196,.065,5,False)
        bulb(m,(a,b,b),.11,0,5.01,3,2.64,3.27,6,4,rng,.24)
        return
    height=7.25+rng.uniform(-1.,1.)
    r=2.49+rng.uniform(-.45,.65)
    m.tube('bark',(0,0,-.12),(.139,.027,height*.646),.17,.094,7)
    count=8
    for i in range(count):
        t=(i+.5)/count
        phi=2.39996*i
        width=(.28+.43*(1-t*t)+rng.uniform(-.09,.09))*r
        x=cos(phi)*width;y=sin(phi)*width
        z=height*(.55+.36*t)+rng.uniform(-.52,.35)
        q=(x,y,z)
        branch=(.09,.04,2.19+1.47*t)
        bend=(x*.471+.18*sin(phi),y*.561+.21*cos(phi),z*.492+branch[2]*.508-.157)
        m.tube('bark',branch,bend,.078,.047,5,False)
        m.tube('bark',bend,q,.049,.015,5,False)
        colours=(a,b,b) if i<count*.37 else (a,b,c) if i<count*.8 else (b,c,c)
        bough(m,bend,q,phi,1.061+.213*rng.random(),colours,foliage,0)


def human(m,conf):
    from figures import walking
    walking(m,conf)


def seated(m,conf):
    from figures import seated as pose
    pose(m,conf)


def wheel(m,x):
    # Outside radius 334 mm. Both tyres meet local Z=0 at the
    # six-o'clock sample. The mesh closes on both sides of the rim.
    count,section=28,8
    v=[]
    for i in range(count):
        a=i*2*pi/count
        for j in range(section):
            b=j*2*pi/section
            radius=.313+.021*cos(b)
            v.append((x+radius*cos(a),.021*sin(b),.334+radius*sin(a)))
    start=m.verts(v)
    faces=[];mats=[]
    for i in range(count):
        ix=lambda j:section*i+j%section
        for j in range(section):
            a,b=ix(j),ix(j+1)
            faces.append((a,b,(b+section)%len(v),(a+section)%len(v)))
            mats.append('alum' if j in (3,4) else 'iron')
    m.index(start,faces,mats)
    m.tube('steel',(x,-.062,.334),(x,.062,.334),.033,n=8)
    for i in range(16):
        a=2*pi*i/16;sgn=(-1)**i
        m.beam('alum',(x,.028*sgn,.334),(x+.3*cos(a),0,.334+.3*sin(a)),.005)


def cycle(m):
    # Shared, unbranded campus cycle. Rack and shallow basket use open rails.
    for x in (-.566,.566):wheel(m,x)
    def bar(p,q,r=.017,mat='ochre'):
        m.tube(mat,p,q,r,n=6)
    joint=(-.119,0,.317);saddle=(-.219,0,.888)
    bar(joint,(.433,0,.732),.025)
    bar(joint,saddle,.022)
    bar((-.187,0,.703),(.416,0,.794),.022)
    bar((.455,0,.687),(.379,0,1.026),.02,'steel')
    for side in (-1,1):
        axle=(-.566,.054*side,.334)
        bar(axle,(-.124,.034*side,.32),.014)
        bar(axle,(-.189,.019*side,.718),.013)
        bar((.566,.054*side,.334),(.448,.034*side,.712),.017)
        bar(axle,(-.664,.089*side,.742),.009,'steel')
        bar((-.19,.026*side,.711),(-.802,.096*side,.752),.009,'steel')
        bar((-.369,.084*side,.74),(-.797,.084*side,.74),.015,'iron')
        end=(.319,.293*side,.999)
        bar((.38,0,1.01),end,.014,'steel')
        bar((.342,.186*side,1.003),end,.021,'iron')
        pedal=(-.119+.109*side,.083*side,.317-.115*side)
        bar((-.119,.083*side,.317),pedal,.016,'alum')
        m.box('iron',pedal[0],.139*side,pedal[2],.078,.122,.023)
    for t in (-.751,-.601,-.441):
        m.box('steel',t,0,.742,.027,.179,.019)
    m.box('scarlet',-.806,0,.731,.027,.118,.049)
    m.tube('iron',(-.119,-.085,.317),(-.119,.085,.317),.041,n=8)
    m.tube('steel',(-.119,-.067,.317),(-.119,-.077,.317),.083,n=14)
    for sign in (-1,1):
        m.beam('iron',(-.566,-.064,.334+sign*.035),(-.119,-.071,.317+sign*.083),.011)
    bulb(m,'iron',-.223,0,.907,.142,.093,.043,10,4)
    # Load path through the stem and braces, clear of the front tyre.
    for side in (-1,1):
        bar((.428,0,.82),(.634,.116*side,.734),.011,'steel')
        for x in (.515,.642,.762):
            bar((x,.113*side,.732),(x,.144*side,.933),.006,'charcoal')
    m.box('charcoal',.638,0,.739,.266,.244,.019)
    for h,w in ((.81,.253),(.932,.292)):
        for j in (-1,1):
            m.box('charcoal',.638,j*w*.5,h,.276,.011,.012)
            m.box('charcoal',.638+j*.133,0,h,.011,w,.012)
    m.box('opal',.782,0,.821,.029,.061,.043)
    bar((-.202,.051,.341),(-.057,.174,.009),.011,'steel')
    m.box('iron',-.057,.174,.008,.055,.031,.016)


def bench(m):
    for j in range(5):
        y=.137*j-.274
        m.box('cedar',0,y,.446,2.1,.122,.079)
        for x in (-.83,.83):
            m.cylinder('steel',x,y,.481,.487,.009,6)
    for x in (-.83,.83):
        m.box('iron',x,0,.237,.121,.58,.42)
        m.box('steel',x,0,.052,.217,.609,.104)


def luminaire(m):
    m.cylinder('slate',0,0,-.13,.37,.13,9)
    m.cylinder('steel',0,0,.35,4.12,.085,8)
    m.box('slate',.328,0,4.142,.966,.199,.134)
    m.box('opal',.499,0,4.054,.559,.124,.049)


def shrubs(m,conf,spec=False):
    import canopy
    rng=random.Random(conf*71+1)
    a,b,c=COLOURS[conf]
    for i in range(4):
        x=.45*cos(i*pi/2);y=.45*sin(i*pi/2)
        if not spec:
            canopy.hedge(m,x,y,i*pi/2,(a,b,c),rng)
            continue
        # The path-side shrub keeps a thicker woody hub. All secondary
        # leaders start at the hub or on a visible short stem.
        center=(x,y,.294)
        m.tube('bark',(x*.71,y*.71,-.083),center,.037,.017,4,False)
        canopy.tuft(m,center,(a,a,b),.456,rng,19)
        for j in range(10):
            t=i*pi/2+rng.uniform(-1.541,1.541)
            e=rng.uniform(-.401,1.477)
            X=x+.404*cos(t)*cos(e);Y=y+.41*sin(t)*cos(e);Z=.389+.421*sin(e)
            shade=(a,b,b) if e<.42 else (b,c,a)
            m.tube('bark',center,(X,Y,Z),.012,.005,3,False)
            canopy.tuft(m,(X,Y,Z),shade,.254,rng,11)
            canopy.spray(m,(X,Y,Z),t,rng.uniform(-.61,.708),.28,.158,shade,rng,7)


def reed(m):
    rng=random.Random(7819)
    for j in range(22):
        x,y=rng.uniform(-.46,.46),rng.uniform(-.41,.41)
        d=rng.uniform(.021,.07)
        m.poly('reed' if j%3 else 'flax',[(x-d,y,-.08),(x+d,y+.03,0),
              (x+.09+rng.uniform(-.08,.15),y+.04,rng.uniform(.43,1.24))])


class Park:
    def __init__(self,scene):
        self.s=scene
        self.rng=random.Random(92)
        self.kind={}
        self.count={}
    def proto(self,key,label,level,builder,*a):
        if key not in self.kind:
            m=self.s.part("07_landscape_assets",key,label,proto=True,level=level)
            builder(m,*a)
            self.kind[key]=m
        return self.kind[key]
    def put(self,what,x,y,z=0,a=None,k=1,conf=None,mode=1):
        self.count[what]=self.count.get(what,0)+1
        if a is None:a=self.rng.random()*2*pi
        if what=='tree':
            q=self.rng.choice([0,1,2,3,4]) if conf is None else conf
            p=self.proto(f'leaf_{q}_l{mode}','乔木',0 if mode in ('spec','sapling','shore') else mode,trunk,q,mode)
        elif what=='human':
            q=self.rng.randint(0,7) if conf is None else conf
            p=self.proto(f'person_{q}','行人',1,human,q)
        elif what=='seated':
            q=self.rng.randint(0,5) if conf is None else conf
            p=self.proto(f'sitting_{q}','阅读与交谈',1,seated,q)
        elif what=='shrub':
            q=self.rng.choice([0,1,3,4]) if conf is None else conf
            spec=mode=='spec'
            p=self.proto(f'shrub_{q}'+('_close' if spec else ''),'灌木',int(not spec),shrubs,q,spec)
        else:
            fn,label={'bike':(cycle,'单车'),'light':(luminaire,'庭院灯'),
                    'bench':(bench,'休憩凳'),'reed':(reed,'水岸草')}[what]
            p=self.proto(what,label,1,fn)
        p.add(x,y,z,a,k)
        return p
    def local(self,m,what,u,v,h=0,a=0,**kw):
        x,y,z,t,sc=m.transforms[0]
        X,Y=rotate(u,v,t)
        self.put(what,x+X,y+Y,z+h,t+a,**kw)
    def finish(self):
        self.s.meta['assets_count']=self.count.copy()
