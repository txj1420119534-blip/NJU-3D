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


def specimen(m,conf,rng,spec):
    """Branch skeleton with several levels of twigs, dense cores and open margins."""
    a,b,c=COLOURS[conf]
    compact=conf in (1,4)
    H=rng.uniform(6.4,8.51)
    R=(1.64 if compact else 2.11)+rng.uniform(.0,.6)
    curve=[(0,0,-.36),(.067,-.03,1.42),(.156,.09,2.36),(.03,.035,3.75),(.18,-.17,.72*H)]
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
        bulb(m,shade,cx,cy,z,d*1.21,d*1.06,d*1.19,6,4,rng,.193)
        for j in range(4 if spec else 3):
            ang=phi+j*1.78-.91
            h=(j%2-.5)*d*.98+rng.uniform(-.52,.34)
            X=cx+.71*d*cos(ang);Y=cy+.74*d*sin(ang);Z=z+h
            tail=(X,Y,Z)
            m.tube("bark",lerp(bend,q,.45),tail,.026,.008,4,False)
            bulb(m,shade,X,Y,Z,d*.68,d*.59,d*.65,5,3,rng,.29)
            for k in range(9 if spec else 2):
                t0=rng.uniform(-1.95,1.95)+ang
                w=rng.uniform(-1.12,.73)
                arm=(X+.62*d*cos(t0)*cos(w),Y+.62*d*sin(t0)*cos(w),Z+d*.64*sin(w))
                if spec and k%3==0:m.tube('bark',tail,arm,.011,.006,3,False)
                spray(m,arm,t0,shade,rng,9 if spec else 5,.45 if spec else .38)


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
    if mode in ('sapling','shore'):
        sapling(m,conf,mode=='shore')
        return
    if mode==0 or mode=='spec':
        specimen(m,conf,random.Random(7117+conf*81+(mode==0)*151),mode=='spec')
        return
    rng=random.Random(2719+conf*11+mode*3)
    a,b,c=COLOURS[conf]
    if mode==2:
        m.tube('bark',(0,0,-.17),(.15,.1,3.9),.196,.065,5,False)
        bulb(m,(a,b,b),.11,0,5.01,3,2.64,3.27,6,4,rng,.24)
        return
    height=7.25+rng.uniform(-1.,1.)
    r=2.49+rng.uniform(-.45,.65)
    m.tube('bark',(0,0,-.12),(.139,.027,height*.54),.17,.118,7)
    count=8
    for i in range(count):
        t=(i+.5)/count
        phi=pi*2.39996*i
        width=(.28+.43*(1-t*t)+rng.uniform(-.09,.09))*r
        x=cos(phi)*width;y=sin(phi)*width
        z=height*(.55+.36*t)+rng.uniform(-.52,.35)
        q=(x,y,z)
        branch=(.09,.04,2.25+.66*t)
        m.tube('bark',branch,q,.068,.024,5,False)
        colours=(a,b,b) if i<count*.37 else (a,b,c) if i<count*.8 else (b,c,c)
        bulb(m,colours,x,y,z,1.04+.39*rng.random(),1.28,1.32,7,4,rng,.207)
        for j in range(2):
            t0=rng.uniform(-1.88,1.88)+phi
            arm=(x+cos(t0)*1.19,y+sin(t0)*1.22,z+rng.uniform(-.68,.66))
            spray(m,arm,t0,colours,rng,3)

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


def seated(m,conf):
    """Study and conversation poses. Seat surface at 0.50 m, facing +X."""
    top=('ivory','denim','shirt','lilac','slate','redwood')[conf%6]
    trousers=('iron','slate','denim')[conf%3]
    read=conf%3!=1
    torso=.136 if read else .043
    for side in (-1,1):
        ankle=(.465+.061*side,side*.123,.115)
        hip=(0,side*.078,.587)
        knee=(.419,side*.108,.541)
        m.tube(trousers,hip,knee,.103,.085,8)
        m.tube(trousers,knee,ankle,.085,.061,7)
        m.tube('white',ankle,(ankle[0]+.139,ankle[1],.064),.067,.058,8)
        m.box('white',ankle[0]+.069,ankle[1],.034,.242,.13,.043)
        shoulder=(torso,side*.17,1.052)
        elbow=(.227+side*.052,side*.215,.792)
        fingers=(.454,side*.132,.769) if read else (.358,side*.124,.643)
        m.tube(top,shoulder,elbow,.074,.058,7)
        m.tube('peach' if conf%2 else top,elbow,fingers,.056,.038,6)
        bulb(m,'peach',*fingers,.059,.042,.045,7,3)
        if read:
            pages=[(.344,0,.754),(.34,side*.174,.807),(.572,side*.17,.847),(.575,0,.803)]
            m.poly('paper',pages)
            m.beam('brass',pages[1],pages[2],.012)
    m.tube(top,(.004,0,.588),(torso,0,1.064),.168,.18,9)
    bulb(m,top,torso,0,1.051,.159,.211,.113)
    m.tube('peach',(torso,0,1.119),(torso+.019,0,1.23),.071,.069,8)
    turn=.044 if read else -.013
    bulb(m,'peach',torso+.053,turn,1.297,.124,.114,.157,8,5)
    bulb(m,'hair',torso+.011,turn,1.387,.144,.115,.112,8,5)
    if conf%2:
        bulb(m,'hair',torso-.075,turn,1.246,.08,.121,.198,8,4)
    if not conf%3:
        m.box('slate',.047,-.432,.715,.219,.331,.39)
        m.box('denim',.16,-.43,.66,.077,.304,.181)
        m.beam('iron',(.037,-.51,.933),(.037,-.368,.933),.028)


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


def shrubs(m,conf,spec=False):
    rng=random.Random(conf*71+1)
    a,b,c=COLOURS[conf]
    for i in range(4):
        x=.45*cos(i*pi/2);y=.45*sin(i*pi/2)
        bulb(m,(a,b,c),x,y,.39,.57,.51,.44+rng.random()*.22,6,3,rng,.13)
        if spec:
            for j in range(13):
                t=i*pi/2+rng.uniform(-1.44,1.44)
                e=rng.uniform(-.45,1.54)
                X=x+.47*cos(t)*cos(e);Y=y+.46*sin(t)*cos(e);Z=.42+.49*sin(e)
                shade=(a,b,b) if e<.42 else (b,c,a)
                bulb(m,shade,X,Y,Z,.22,.21,.16,5,3,rng,.22)
                spray(m,(X,Y,Z+.087),t,shade,rng,8,.31)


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
