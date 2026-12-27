"""The library envelope, parapets, entrance, bridges and exterior stairs."""
from math import atan2, cos, sin, hypot, pi
from random import Random
from model import Batch
from plan import A, B, C, CS, EAST, LEVEL, NORTH, WEST, WELLS, sw

FACADE = 'Du Xia | Punched stone'
GLASS = 'Du Xia | Veil and court'
ENTRY = 'Du Xia | South stair'


def wall(g,origin,angle,left,right,low,high,doors=(),seed=0,step=2.55,flare=0):
    # In this oriented section positive local Y is in the building.
    x0,y0 = origin
    c,s = cos(angle),sin(angle)
    rng = Random(seed)
    def p(t,d):
        return x0+t*c-d*s,y0+t*s+d*c
    def unit(m,a,b,d,t,u,v):
        if v-u>.0001 and b-a>.0001:
            g.box(m,*p((a+b)/2,d),(u+v)/2,b-a,t,v-u,angle)
    def pier(a,b,d,t,u,v,last=False):
        if not last or not flare:
            unit('ashlar',a,b,d,t,u,v)
            return
        g.curtain('ashlar',p(a,d),p(b+flare*(u-low),d),p(a,d),p(b+flare*(v-low),d),u,v,t)
    sill,head = low+.54,high-.28
    if not flare:
        unit('sill',left,right,0,.52,high-.26,high+.01)
    else:
        g.curtain('sill',p(left,0),p(right+flare*(high-low-.26),0),p(left,0),p(right+flare*(high-low),0),
                  high-.26,high,.52)
    fixed = [(a-w/2,a+w/2,h) for a,w,h in doors if low<h]
    t = left+.99
    windows = []
    while t<right+min(0,flare*(high-low))-1.22:
        width = rng.choice((.54,.59,.65,.76,.98,1.14))
        if all(t+width<a-.61 or t>b+.61 for a,b,h in fixed):
            windows.append((t,t+width,0))
        t += width+step*rng.choice((.405,.56,.8,1.1,1.25))
    last = left
    for a,b,h in sorted(fixed+windows):
        pier(last,a,0,.5,low-.03,high-.26)
        last = b
        if h:
            if low+.1<h<high:
                unit('ashlar',a,b,0,.5,h,high-.26)
            if low==0:
                for u in (a,b):
                    unit('charcoal',u-.057,u+.057,.215,.11,0,h)
                unit('charcoal',a,b,.21,.11,h-.11,h)
                unit('window',a,b,.21,.032,2.72,h-.11)
                unit('silver',a,b,.21,.14,2.61,2.72)
                for u in (a,b):
                    unit('clear',u-.024,u+.024,.825,1.23,.015,2.61)
                    unit('silver',u-.035,u+.035,1.44,.073,.015,2.61)
            continue
        unit('ashlar',a,b,0,.50,low-.03,sill)
        unit('ashlar',a,b,0,.50,head,high-.26)
        unit('slit',a,b,.09,.018,sill,head)
        unit('sill',a,b,-.038,.50,sill,sill+.055)
        for u in (a+.023,b-.023):
            unit('woodframe',u-.023,u+.023,.052,.068,sill,head)
        heights = [sill+i*(head-sill)/4 for i in range(5)]
        for z in heights:
            unit('woodframe',a,b,.028,.088,z-.025,z+.025)
        if rng.random()<.36:
            j = rng.choice((0,1,1,2))
            u,v = heights[j:j+2]
            for q,r,m in [(a,b,'window'),(a,a+.048,'woodframe'),(b-.048,b,'woodframe')]:
                g.curtain(m,p(q,-.37),p(r,-.37),p(q,.014),p(r,.014),u+.07,v,.023)
            unit('woodframe',a,b,-.37,.073,u+.044,u+.101)
    pier(last,right,0,.5,low-.03,high-.26,True)


def stone(film=False):
    for i,(z,w) in enumerate(zip(LEVEL,LEVEL[1:])):
        g = Batch()
        def run(pt,angle,start,end,**kw):
            wall(g,pt,angle,start,end,z,w,seed=421*i+round(3*end),**kw)
        run((-69,-18.9),0,0,sw(z)[0][0]+69,flare=-8.85/23.95)
        run((-69,0),-pi/2,-78.8,-50.3)
        run((-69,0),-pi/2,-34.85,18.9)
        run((0,78.8),pi,-12.85,69)
        run((0,78.8),pi,-62.8,-31.5)
        if film:
            from lakeside import fascia
            fascia(g,i)
        elif i<3:
            run((62.8,0),pi/2,-18.9,78.8,doors=EAST)
        else:
            run((62.8,0),pi/2,-18.9,10.,doors=EAST)
            run((62.8,0),pi/2,34,78.8,doors=EAST)
        g.finish(f'ashlar_f{i+1}',FACADE)


def edge(path,d):
    # Offset left of traversal. Tangents interpolate across the panel boundaries.
    def step(i,p):
        a,b = path[max(i-1,0)],path[min(i+1,len(path)-1)]
        x,y = b[0]-a[0],b[1]-a[1]
        s = d/hypot(x,y)
        return p[0]-y*s,p[1]+x*s
    return [step(i,p) for i,p in enumerate(path)]


def linear(a,b,n):
    return [(a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n) for i in range(n+1)]


def band(g,path,mat,z0,z1,w,offset=0,skip=None):
    line = edge(path,offset)
    for a,b in zip(line,line[1:]):
        if skip and skip((a[0]+b[0])/2,(a[1]+b[1])/2):
            continue
        g.line(mat,(*a,(z0+z1)/2),(*b,(z0+z1)/2),w,z1-z0)


def ribbon(g,path,base,top,d=1,screen=False,glass='window',skip=None,slash=False):
    def curve(z):
        return sw(z) if slash else path
    def sweep(z,w,mat,width,ofs):
        a,b = edge(curve(z),ofs*d),edge(curve(w),ofs*d)
        for i in range(len(a)-1):
            if skip and skip((a[i][0]+a[i+1][0])/2,(a[i][1]+a[i+1][1])/2):
                continue
            g.curtain(mat,a[i],a[i+1],b[i],b[i+1],z,w,width)
    sweep(base,top,glass,.024,.084)
    sweep(base,base+.31,'foil',.19,.012)
    sweep(top-.26,top,'foil',.23,.012)
    for z in (base+1.02,top-.98):
        sweep(z,z+.061,'charcoal',.102,.071)
    low,high = curve(base),curve(top)
    for i,(a,b) in enumerate(zip(low,high)):
        if skip and skip(*a):
            continue
        n = min(i+1,len(low)-1)
        m = max(i-1,0)
        u,v = low[n][0]-low[m][0],low[n][1]-low[m][1]
        angle = atan2(v,u)
        if not screen or i%3==0:
            def sides(p):
                return [(p[0]+k*cos(angle),p[1]+k*sin(angle)) for k in (-.037,.037)]
            g.curtain('charcoal',*sides(a),*sides(b),base,top,.21)
        if screen:
            def wing(q,r):
                return q[0]+r*d*sin(angle),q[1]-r*d*cos(angle)
            # Anodised aluminium sunshade, projecting 0.50 m beyond the slab.
            g.curtain('fin',wing(a,.092),wing(a,.50),wing(b,.092),wing(b,.50),base,top,.079)
            g.curtain('silver',wing(a,.488),wing(a,.504),wing(b,.488),wing(b,.504),base,top,.096)
    if screen:
        sweep(base+.18,base+.245,'silver',.43,-.17)


def walls(visitors=False):
    for i,(z,t) in enumerate(zip(LEVEL,LEVEL[1:])):
        g = Batch()
        skip=(lambda x,y:-22.24<x<-15.65) if not i else None
        if visitors and i in (1,2):
            # The inner bay is enclosed by the freestanding portal. Its
            # sunscreen would otherwise penetrate the new vestibule ceiling.
            skip=lambda x,y: y > -10.43
        ribbon(g,None,z,t,screen=True,slash=True,skip=skip)
        ribbon(g,CS,z,t,screen=True)
        # Bridge faces are intentionally left open in the inward-facing skin.
        def west(x,y):
            return WEST[0]-.1<x<WEST[1]+.1 and i>0
        def north(x,y):
            return NORTH[0]-.1<y<NORTH[1]+.1 and i>0
        ribbon(g,A,z,t,skip=lambda x,y:west(x,y) or north(x,y),glass='clear')
        ribbon(g,B,z,t,-1,skip=west,glass='clear')
        ribbon(g,C,z,t,-1,skip=north,glass='clear')
        if i>=3:
            ribbon(g,linear((62.8,10.),(52.4,10.),9),z,t)
            ribbon(g,linear((52.4,10.),(52.4,34.),19),z,t)
            ribbon(g,linear((52.4,34.),(62.8,34.),21),z,t,screen=True)
        if i:
            for x in WEST:
                ribbon(g,linear((x,35.),(x,45.5 if x==WEST[1] else 47.),8),z,t,glass='clear')
            for y in NORTH:
                lo,hi = (6.8,17.86) if y<60 else (10.4,23.95)
                if not (visitors and i==2 and y==NORTH[1]):
                    ribbon(g,linear((lo,y),(hi,y),8),z,t,glass='clear')
        # Inner glass wall of the southern bridge.
        if visitors and i==4:
            for p,q in (((-11.,0.),(-9.4,10.)),((3.75,10.),(7.85,0.))):
                ribbon(g,linear(p,q,7),z,t,screen=True,glass='window')
                band(g,[p,q],'cap',23.34,23.9,.36)
                band(g,[p,q],'silver',23.895,23.966,.6)
        elif i:
            ribbon(g,linear((-9.4,10.),(3.75,10.),9),z,t,glass='clear')
        else:
            for lo,hi in ((-9.4,-6.35),(-3.15,3.75)):
                ribbon(g,linear((lo,10.),(hi,10.),3),z,t,glass='clear')
            g.box('clear',-4.75,10.,3.76,3.2,.04,2.05)
            g.box('charcoal',-4.75,10.,2.714,3.39,.18,.127)
            for x in (-6.3,-3.2):
                g.box('silver',x,10.61,1.354,.076,1.25,2.72)
                g.box('clear',x,10.71,1.35,.086,1.15,2.53)
        if i==3:
            g.box('ashlar',-2.7,-4,(z+t)*.5,17.,.38,t-z)
            g.box('sill',-2.7,-4,18.57,17.,.44,.54)
        if i==4 and not visitors:
            ribbon(g,linear((-11.,0.),(7.85,0.),12),z,t,glass='window')
        g.finish(f'glass_f{i+1}',GLASS)


def rail(g,a,b):
    n = max(1,round(hypot(a[0]-b[0],a[1]-b[1])/1.5))
    for i in range(n+1):
        x,y,z = (u+(v-u)*i/n for u,v in zip(a,b))
        g.post('silver',x,y,z,.036,1.087,8)
    for dz,t in ((.15,.025),(.36,.025),(.57,.025),(.78,.025),(1.06,.074)):
        g.line('silver',(*a[:2],a[2]+dz),(*b[:2],b[2]+dz),t,t)


def roof():
    g = Batch()
    for p in [A,B,C,CS,sw(23.95),[(-69,50.3),(-69,78.8),(12.85,78.8)],
              [(31.5,78.8),(62.8,78.8),(62.8,34.),(52.4,34.),(52.4,10.),(62.8,10.),(62.8,-18.9)],
              [(-69,34.85),(-69,-18.9),sw(23.95)[0]]]:
        band(g,p,'cap',23.34,23.9,.36)
        band(g,p,'silver',23.895,23.966,.6)
    for x in range(-67,63,4):
        # Keep only the two rectangular runs of roof joints.
        for a,b in ((-18.,-9.),(69.,78.)):
            if x> -35 and x<36:
                continue
            g.line('sill',(x,a,23.36),(x,b,23.36),.045,.025)
    rail(g,(62.65,10.,13.8),(62.65,34.,13.8))
    for m,(x,y,u,v) in enumerate(WELLS):
        # South-west skylight is shallow-pitched. The northern courts are open.
        for a,b in (((x,y),(u,y)),((x,v),(u,v)),((x,y),(x,v)),((u,y),(u,v))):
            g.line('cap',(*a,23.54),(*b,23.54),.31,.46)
            if m<2:
                ribbon(g,linear(a,b,12),18.3,23.35,glass='clear')
        if m==2:
            for direction in (-1,1):
                for i in range(10):
                    xa,xb = x+i*(u-x)/10,x+(i+1)*(u-x)/10
                    p=(y+v)/2
                    q=p+direction*(v-y)/2
                    g.line('window',((xa+xb)/2,p,25.9),((xa+xb)/2,q,23.75),xb-xa,.055)
                    g.line('silver',(xa,p,25.96),(xa,q,23.8),.118,.15)
                    for j in range(4):
                        g.line('foil',(xa,p+(q-p)*j/4,25.95-.5375*j),
                               (xb,p+(q-p)*j/4,25.95-.5375*j),.086,.085)
                g.line('silver',(u,p,25.96),(u,q,23.8),.118,.15)
            for x0 in (x,u):
                # Solid gable folded beneath the slanted glass.
                g.solid('foil',[(x0-.08,y,23.72),(x0-.08,v,23.72),(x0-.08,(v+y)/2,25.89)],
                               [(x0+.08,y,23.72),(x0+.08,v,23.72),(x0+.08,(v+y)/2,25.89)])
    for x,y,w,h in [(-57.,16.,6.,22.),(23.,17.,6.,22.),(30.,17.,4.,15.),
                    (45.,69.,10.,5.),(-46.,72.,11.,4.)]:
        g.box('sill',x,y,23.65,w,h,.6)
        for i in range(5):
            q=y-h*.4+i*h*.2
            g.box('silver',x,q,24.51,w*.91,h*.181,1.16)
            for a in (-.25,.25):
                g.post('charcoal',x+w*a,q,25.07,min(.95,w*.17,h*.066),.084)
                for j in range(4):
                    g.box('foil',x+w*a,q,25.159,min(1.64,w*.3,h*.11),.028,.018,j*pi/4)
        for a in (-.48,.48):
            g.box('silver',x+w*a,y,24.13,.195,h,.186)
    g.finish('plant_and_skylights','Du Xia | Roof')


def portal(film=False, visitors=False):
    g = Batch()
    # Battered metal frame and projecting two-storey glass entrance.
    def cor(z):
        f = (z-4.8)/11.6
        return -16.6-2*f,7.6+f,-10.48-.21*f
    def point(z,f):
        a,b,y = cor(z)
        return a+f*(b-a),y
    for f in (0,1):
        a,b = point(4.75,f),point(16.4,f)
        g.curtain('ashlar',a,(a[0],-3.85),b,(b[0],-3.85),4.75,16.4,.54)
        def sides(p):return ((p[0]-.395,p[1]),(p[0]+.395,p[1]))
        g.curtain('fin',*sides(a),*sides(b),4.75,16.4,.42)
    g.box('fin',-5.,-7.29,16.08,27.91,7.25,.73)
    g.box('ashlar',-4.87,-5.65,16.6,26.52,3.8,.37)
    for f in (0,1):
        x = (-9.4,3.75)[f]
        g.line('foil',(x,-4.,16.83),(x,6.,16.83),.56,.38)
    panels = 18
    for j in range(panels+1):
        f=j/panels
        if 1/3<=f<2/3:
            q=7.55
        else:
            q=4.8
        a,b=point(q,f),point(15.8,f)
        if j!=panels:
            g.curtain('portico_glass' if visitors else 'window',a,point(q,f+1/panels),b,point(15.8,f+1/panels),q,15.8,.035)
        if f==2/3:
            q=7.55
            if film:
                a=point(q,f)
        gauge = (.038 if j%2 else .058) if film else .085
        g.curtain('foil',a,(a[0]+gauge,a[1]),b,(b[0]+gauge,b[1]),q,15.8,.15)
    for z in (7.55,9.78,12.07,14.43,15.21):
        a,b=point(z,0),point(z,1)
        g.line('foil',(*a,z),(*b,z),.17,.089)
    for sign in (-1,1):
        x=-4.52+sign*4.12
        g.box('silver',x,-10.62,6.16,.32,.51,2.84)
        for j in (1.68,3.12):
            x=-4.75+sign*j
            g.box('clear',x,-10.476,6.11,1.42,.018,2.62)
            for dx in (-.68,.68):
                g.box('foil',x+dx,-10.476,6.11,.069,.083,2.62)
            g.box('silver',x-sign*.59,-10.56,5.87,.042,.061,.724)
        x=-4.75+sign*.949
        g.box('clear',x,-9.98,6.11,.018,.976,2.62)
        g.box('foil',x,-9.49,6.11,.062,.06,2.62)
    g.box('fin',-4.52,-10.64,7.5,8.56,.69,.31)
    g.box('charcoal',-4.71,-10.12,4.813,8.6,1.22,.024)
    # Three flights of stairs, offset seating steps on the east edge.
    stair=Batch()
    seg=[(-37.25,-31.70),(-30.15,-24.60),(-23.05,-17.50)]
    def side(y):
        return 11.24-.31*(y+37.25)
    def riser(y,t,z,mat):
        x=-18.35
        u=side(y)
        stair.box(mat,(x+u)/2,y+t/2,z/2-.045,u-x,t,z+.09)
        if visitors:
            stair.box('sill',(x+u)/2,y+.028,z+.004,u-x,.052,.009)
        else:
            stair.box('sill',(x+u)/2,y+.025,z+.004,u-x,.043,.01)
        for j in range(1,6):
            stair.box('sill',x+(u-x)*j/6,y+t/2,z-.005,.018,t,.012)
    for i,(start,end) in enumerate(seg):
        for j in range(10):
            y=start+.555*j
            top=(i*10+j+1)*4.75/30
            riser(y,.555,top,('paving','cap','paving')[j%3])
        if i<2:
            riser(end,1.55,top,'paving')
        if film:
            continue
        rail(stair,(-18.3,start,i*4.75/3),(-18.3,end,(i+1)*4.75/3))
        if i<2:
            rail(stair,(-18.3,end,top),(-18.3,end+1.55,top))
    for j in range(12):
        y=-37.25+j*(19.75/12)
        t=19.75/12
        left=side(y)-.02
        right=32.5-16.28*(1-(1-j/12)**2)
        top=(j+1)*4.75/12
        stair.box('limestone',(left+right)/2,y+t*.5,top*.5-.035,right-left,t,top+.07)
        stair.box('sill',(left+right)/2,y+.045,top-.077,right-left,.092,.048)
    stair.box('limestone',-1.02,-13.96,4.51,34.66,7.08,.48)
    stair.box('limestone',10.,-10.14,4.53,10.48,5.65,.43)
    if not film:
        stair.line('cap',(-18.67,-37.2,.17),(-18.67,-17.5,4.95),.52,.68)
    for sign in (-1,1):
        stair.line('cap',(sign*15.-2.87,-17.5,4.92),(sign*16.-2.87,-10.45,4.92),.48,.38)
    # Gallery below approach, solid rear returns and a recessed lower door.
    for x in (-18.17,15.96):
        stair.box('ashlar',x,-14.02,2.15,.35,6.98,4.35)
    stair.box('ashlar',-1.11,-17.42,2.13,34.3,.25,4.49)
    stair.box('ashlar',9.65,-10.39,2.15,12.65,.24,4.48)
    stair.box('limestone',-20.,-14.29,4.277,4.07,5.91,.912)
    for x in (-21.68,-18.32):
        stair.box('ashlar',x,-14.58,1.914,.344,4.99,3.842)
        stair.box('charcoal',x,-14.72,1.898,.41,.162,3.81)
        stair.box('silver',x,-14.128,1.305,.455,1.234,.046)
        stair.box('clear',x+.229 if x< -20 else x-.229,-14.127,1.305,.034,1.245,2.608)
    stair.box('window',-20.,-14.75,3.201,3.426,.062,1.228)
    stair.box('silver',-20.,-14.77,2.667,3.49,.163,.152)
    for x in (-20.94,-19.06):
        stair.post('light',x,-16.11,3.774,.127,.082,12)
    stair.finish('plaza_steps',ENTRY)
    g.finish('portal',ENTRY)
