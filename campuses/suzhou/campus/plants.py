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


def trunk(m,conf,mode):
    rng=random.Random(2719+conf*11+mode*3)
    a,b,c=COLOURS[conf]
    if mode==2:
        m.tube('bark',(0,0,-.17),(.15,.1,3.9),.196,.065,5,False)
        bulb(m,(a,b,b),.11,0,5.01,3,2.64,3.27,6,4,rng,.24)
        return
    height=7.25+rng.uniform(-1.,1.)
    r=2.49+rng.uniform(-.45,.65)
    m.tube('bark',(0,0,-.12),(.139,.027,height*.54),.17,.118,7)
    if not mode:
        for j in range(5):
            a0=j*2*pi/5
            m.tube('bark',(0,0,.36),(.44*cos(a0),.44*sin(a0),.003),.089,.022,5,False)
    count=8 if mode==1 else 13
    for i in range(count):
        t=(i+.5)/count
        phi=pi*2.39996*i
        width=(.28+.43*(1-t*t)+rng.uniform(-.09,.09))*r
        x=cos(phi)*width;y=sin(phi)*width
        z=height*(.55+.36*t)+rng.uniform(-.52,.35)
        q=(x,y,z)
        branch=(.09,.04,2.25+.66*t)
        m.tube('bark',branch,q,.068,.024,5,False)
        if not mode:
            for j in (1,-1):
                p=(x+j*.45*cos(phi+1.3),y+j*.45*sin(phi+1.3),z-.7)
                m.tube('bark',lerp(branch,q,.46),p,.044,.014,4,False)
        colours=(a,b,b) if i<count*.37 else (a,b,c) if i<count*.8 else (b,c,c)
        bulb(m,colours,x,y,z,1.04+.39*rng.random(),1.28,1.32,7,4,rng,.207)
        if not mode:
            alpha=rng.random()*pi
            bulb(m,colours,x+.52*cos(alpha),y+.52*sin(alpha),
                 z-.51,1.04,.86,.87,5,3,rng,.34)
            # Isolated outer leaf sprays break up the silhouette.
            for j in range(38):
                angle=2*pi*rng.random()
                sigma=1.27+rng.uniform(-.19,.24)
                u=x+cos(angle)*sigma;v=y+sin(angle)*sigma;w=z+rng.uniform(-.92,1.08)
                l=.131+rng.random()*.23
                m.poly(rng.choice(colours),[(u,v,w),(u-l*.5,v-l*.45,w+.17),
                                            (u+l*.59,v-l,w+.25),(u+l,v-l*.2,w+.11)])


def human(m,conf):
    hues=['vermilion','cloud','shirt','denim','lilac','redwood','ivory','charcoal']
    top=hues[conf%len(hues)]
    bottom=('denim','slate','iron')[conf%3]
    for i in (-1,1):
        step=i*(.106+.066*(conf%3))
        knee=(step*.46+.055,i*.081,.497)
        foot=(step,i*.093,.126)
        m.tube(bottom,(0,i*.074,.865),knee,.092,.078,6,False)
        m.tube(bottom,knee,foot,.081,.06,6,False)
        m.box('white',step+.044,i*.093,.063,.235,.129,.112)
        hand=(.128-step,i*.219,.82)
        elbow=(-.039-step*.62,i*.212,1.043)
        m.tube(top,(.01,i*.174,1.338),elbow,.069,.057,6)
        m.tube(top if conf%2 else 'peach',elbow,hand,.06,.043,6)
        bulb(m,'peach',*hand,.055,.045,.069,5,3)
    m.tube(top,(0,0,.84),(.01,0,1.27),.156,.18,8)
    bulb(m,top,.011,0,1.281,.153,.212,.137)
    m.tube('peach',(.014,0,1.39),(.022,0,1.497),.073,.079,6)
    bulb(m,'peach',.023,0,1.571,.122,.109,.158)
    bulb(m,'hair',.006,0,1.659,.133,.116,.106)
    if conf%2:bulb(m,'hair',-.079,0,1.543,.079,.117,.141)
    if conf%3:
        m.box('slate' if conf%3==1 else 'cedar',-.18,0,1.115,.141,.312,.39)
        m.box('charcoal',-.25,0,1.076,.035,.282,.14)
        for side in (-1,1):
            m.tube('iron',(-.176,.105*side,1.27),(.072,.129*side,1.383),.018,n=4)


def cycle(m):
    for j in (-1,1):
        x=.566*j
        count=16
        for i in range(count):
            a,b=2*pi*i/count,2*pi*(i+1)/count
            def at(t):return (x+.327*cos(t),0,.334+.327*sin(t))
            m.beam('iron',at(a),at(b),.042)
            if i%2==0:m.beam('alum',(x,0,.334),at(a),.008)
        m.tube('steel',(x,-.066,.334),(x,.066,.334),.044,n=6)
    for p,q in [((-.566,.334),(-.147,.331)),((-.147,.331),(.46,.72)),
                ((.46,.72),(-.215,.724)),((-.215,.724),(-.566,.334)),
                ((-.147,.331),(-.246,.903)),((.566,.334),(.394,1.014))]:
        m.tube('ochre',(p[0],0,p[1]),(q[0],0,q[1]),.031,n=5)
    m.box('iron',-.233,0,.925,.251,.145,.064)
    m.tube('iron',(.394,-.284,1),(.394,.284,1),.028,n=6)
    m.beam('steel',(0,0,.34),(-.057,.174,.02),.022)


def bench(m):
    for j in range(5):
        m.box('cedar',0,.137*j-.274,.446,2.1,.122,.079)
    for x in (-.83,.83):
        m.box('iron',x,0,.237,.121,.58,.42)
        m.box('steel',x,0,.053,.217,.609,.102)


def luminaire(m):
    m.cylinder('slate',0,0,-.13,.37,.13,9)
    m.cylinder('steel',0,0,.35,4.12,.085,8)
    m.box('slate',.328,0,4.142,.966,.199,.134)
    m.box('opal',.499,0,4.054,.559,.124,.049)


def shrubs(m,conf):
    rng=random.Random(conf*71+1)
    a,b,c=COLOURS[conf]
    for i in range(4):
        x=.45*cos(i*pi/2);y=.45*sin(i*pi/2)
        bulb(m,(a,b,c),x,y,.39,.57,.51,.44+rng.random()*.22,6,3,rng,.13)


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
            p=self.proto(f'leaf_{q}_l{mode}','乔木',mode,trunk,q,mode)
        elif what=='human':
            q=self.rng.randint(0,7) if conf is None else conf
            p=self.proto(f'person_{q}','行人',1,human,q)
        elif what=='shrub':
            q=self.rng.choice([0,1,3,4]) if conf is None else conf
            p=self.proto(f'shrub_{q}','灌木',1,shrubs,q)
        else:
            fn,label={'bike':(cycle,'单车'),'light':(luminaire,'庭院灯'),
                    'bench':(bench,'休憩凳'),'reed':(reed,'水岸草')}[what]
            p=self.proto(what,label,1,fn)
        p.add(x,y,z,a,k)
    def local(self,m,what,u,v,h=0,a=0,**kw):
        x,y,z,t,sc=m.transforms[0]
        X,Y=rotate(u,v,t)
        self.put(what,x+X,y+Y,z+h,t+a,**kw)
    def finish(self):
        self.s.meta['assets_count']=self.count.copy()
