"""Pu A/B. Projected study of upper bays, service screens and U-profile.
Only ground-floor public lobbies are laid out. See notes/pu-01.md.
"""
from math import pi,atan2,hypot
from geometry import mapxy,SCALE,GRID,rotate
from facade import glazed,local
from pu_frame import W,E,YI,JIA,DEPTH,TOP,STEP,CAP,FIRST,SPOT
from signs import relief

L=E-W
MODULE=L/8.5
OPEN=MODULE*.753
EDGE=MODULE-OPEN
CORE=3.*MODULE
REAR=18.515
END=12.735
GROUP='05_housing'
STONES=('pearl','shell','ivory','shell','cloud','pearl','alabaster')


def bay(m,seed,half=False):
    """Four vertical lights. Shadow grooves stop at the projecting drip."""
    n=2 if half else 4
    w=OPEN*n/4
    t=w/n
    for j in range(n):
        x=t*(j+.5)-w/2
        tone=('graphite','ink','ink','vision','ink','graphite','ink')[(j//2+seed*2)%7]
        m.box(tone,x,-.041,0.,t-.028,.068,1.782)
        for sign in (-1,1):
            m.box(STONES[(seed+j+3*sign)%7],x,-.156,sign*(STEP/2+.916)*.5,
                  t-.047,.313,STEP/2-.927)
            m.box('alum',x-t*.5+.035,-.196,sign*(STEP/2+.916)*.5,
                  .067,.239,STEP/2-.941)
    for j in range(n+1):
        x=(j-n*.5)*t
        m.box('anodized',x,-.101,0.,.144 if j%2==0 else .062,.162,1.821)
        if not j%2:m.box('alum',x,-.139,0.,.057,.167,1.831)
    for i in (-1,1):
        m.box('iron',0,-.109,i*.891,w,.249,.067)
    m.box('gunmetal',0.,-.252,.937,w+.082,.51,.129)
    m.box('steel',0.,-.128,-.928,w+.023,.315,.072)


def grille(m):
    """Shallow louvers on piers, framed by side rails and floor joints."""
    m.box('alabaster',0.,-.068,0.,EDGE-.008,.29,STEP-.012)
    m.box('dust',0.,-.187,0.,EDGE-.325,.134,STEP-.251)
    for j in range(16):
        m.box('cloud',0.,-.263,(j-7.5)*.201,EDGE-.334,.077,.102)
    for k in (-1.,1.):
        m.box('shell',k*(EDGE*.5-.09),-.126,0.,.161,.439,STEP-.006)
        m.box('pearl',0.,-.252,k*(STEP/2-.075),EDGE-.299,.117,.134)
    for j in range(4):
        m.box('pearl',(j-1.5)*(EDGE-.33)*.232,-.287,.0,.036,.052,STEP-.264)


def stairlight(m):
    glazed(m,(-OPEN/2,-.104),(OPEN/2,-.104),-STEP*.5,STEP*.5,1.382,
           ('ink','vision','graphite','vision'),'steel',cross=1,clearance=.092,splits=4)
    m.box('alum',0.,-.173,-STEP*.5+.082,OPEN,.369,.224)
    m.box('ink',0.,-.128,-STEP*.5+.341,OPEN,.116,.23)
    for j in (-1.,1.):
        m.box('cloud',j*(OPEN/2+.052),-.178,0.,.168,.515,STEP)


def kit(s):
    def proto(k,t,build,*args):
        m=s.part(GROUP,'pu_unit_'+k,'朴园甲乙 | '+t,proto=True,tags=(26,))
        build(m,*args)
        return m
    units={'pier':proto('vent','透风板与框架',grille),'stair':proto('stair','竖向采光带',stairlight)}
    for j in range(4):
        units[j]=proto(str(j),'四扇窗组 '+str(j+1),bay,j)
        units[j+4]=proto('end'+str(j),'端间 '+str(j+1),bay,j,True)
    return units


def facade(p,a,b):
    turn=atan2(b[1]-a[1],b[0]-a[0])
    length=hypot(b[0]-a[0],b[1]-a[1])
    def panel(mat,x,z,w,h,t=.16,v=0.):
        p.box(mat,*local(a,b,x,v),z,w,t,h,turn)
    return length,panel


def series(p,a,b,add,openings,piers,seed,letter=None):
    length,panel=facade(p,a,b)
    panel('inside',length*.5,(FIRST+TOP-.11)*.5,length,TOP-FIRST-.11,.255,-.131)
    for i,(x,half,clear,start) in enumerate(openings):
        for j in range(start,9):
            z=FIRST+STEP*(j+.5)
            # Preserve the raised dark bands under the middle bays of A.
            t=(seed*23+i*13+j*17+j//2)%4
            add('stair' if clear else t+4*half,x,a,b,z)
        if start:
            panel('bluecoat',x,FIRST+STEP*start/2,OPEN*(.5 if half else 1),STEP*start,.082,.061)
            for k in range(2 if half else 4):
                panel('steel',x+OPEN*.25*(k-(.5 if half else 1.5)),
                      FIRST+STEP*start/2,.087,STEP*start,.135,.075)
            panel('iron',x,FIRST+STEP*start-.041,OPEN*(.5 if half else 1),.126,.213,.134)
        z=FIRST+STEP*9
        if clear:
            add('stair',x,a,b,z+(TOP-z)*.5)
            panel('alum',x,TOP-.086,OPEN,.172,.328,.146)
        else:
            n=3 if half else 6
            for k in range(n):
                r=x+OPEN*(k-(n-1)/2)/6
                panel('ivory' if k%3 else 'shell',r,(z+TOP)*.5,OPEN/6-.047,TOP-z,.418,.102)
                panel('alum',r+OPEN/12-.016,(z+TOP)*.5,.034,TOP-z,.208,.143)
    for x in piers:
        for j in range(10):
            add('pier',x,a,b,min(FIRST+STEP*(j+.5),TOP-STEP*.5))
    panel('stone',length*.5,TOP-.078,length,.156,.753,.025)
    panel('alum',length*.5,TOP-.012,length,.046,.831,.032)
    if letter:
        for text,x,h,k in [('朴',.98,1.237,1.01),('园',.98,2.228,1.),(letter,2.389,1.72,1.468)]:
            relief(p,'winery',text,x,-.481,TOP-h,.193,k,k,source='residence-signs.json',south=True)


def front(p,add,wing):
    pos=[(OPEN*.25+.06,True,False,1 if wing=='甲' else 0)]
    for i in range(1,9):
        start=(3 if 3<=i<=6 else 1) if wing=='甲' else 0
        pos.append((MODULE*i,False,i==3,start))
    series(p,(0.,0.),(L,0.),add,pos,[MODULE*(j+.5) for j in range(8)],2,wing)
    p.box('shell',L-EDGE/4,-.123,(FIRST+TOP)/2,EDGE/2,.562,TOP-FIRST)
    p.box('pearl',.063,-.094,(FIRST+TOP)/2,.146,.395,TOP-FIRST)


def flank(p,add,sign):
    a,b=((L,0.),(L,DEPTH)) if sign>0 else ((0.,DEPTH),(0.,0.))
    def x(t):return t if sign>0 else DEPTH-t
    left=DEPTH*SPOT
    openings=[(x(left+i*MODULE),False,False,0) for i in range(2)]
    openings.append((x(DEPTH-OPEN*.25-.162),True,False,0))
    series(p,a,b,add,openings,[x(left+(i-.5)*MODULE) for i in range(3)],sign+3)
    _,panel=facade(p,a,b)
    width=left-MODULE+OPEN*.5-1.734
    for j in range(10):
        z=FIRST+j*STEP
        top=TOP if j==9 else z+STEP
        n=6
        for i in range(n):
            q=x((i+.5)*width/n)
            panel(STONES[(i*17+j*11+j//2+sign)%7],q,(z+top)/2,width/n-.014,top-z-.012,.391,.105)
        q=x(width+.867)
        panel('graphite',q,z+.576*STEP,1.713,1.955,.136,.071)
        panel('iron',q,z+.576*STEP,.069,1.955,.114,.186)
        panel('dust',q,z+.141*STEP,1.704,STEP*.287,.231,.091)
        panel('grey_tile',q,z+.881*STEP,1.704,STEP*.215,.245,.081)
        panel('steel',q,z+.282*STEP,1.721,.098,.311,.116)
    for q in (x(width),x(width+1.734)):
        panel('alum',q,(FIRST+TOP)/2,.089,TOP-FIRST,.482,.149)
    panel('pearl',x(DEPTH-.087),(FIRST+TOP)/2,.181,TOP-FIRST,.548,.114)


def rear(p,a,b,add,seed):
    length,panel=facade(p,a,b)
    panel('inside',length/2,(TOP+FIRST)*.5,length,TOP-FIRST,.251,-.126)
    n=max(1,int((length+.43)/MODULE))
    pitch=length/n
    for i in range(n):
        u=pitch*(i+.5)
        for j in range(9):add((i+2*j+seed)%4,u,a,b,FIRST+(j+.5)*STEP)
        for side in (-1,1):
            panel('ivory',u+side*(OPEN+pitch)/4,(FIRST+TOP)*.5,(pitch-OPEN)/2-.036,
                  TOP-FIRST,.447,.117)
        z=FIRST+9*STEP
        for k in range(6):
            panel('pearl' if k%2 else 'shell',u+(k-2.5)*OPEN/6,(z+TOP)*.5,OPEN/6-.04,
                  TOP-z,.392,.136)
    panel('alum',length/2,TOP-.051,length,.114,.825,.056)


def roof(m,outline,*,L=L,TOP=TOP,REAR=REAR,END=END,west=DEPTH,east=DEPTH,inset=0.):
    z=TOP-1.384
    m.prism('tar',outline,z-.387,z)
    m.path('shell',outline,.373,TOP-z+.022,TOP,closed=True)
    for a,b,c,d in [(1.075,L-1.075,1.12+inset,REAR-.93),
                    (1.04,END-1.,REAR-.23,west-.98),
                    (L-END+.79,L-1.03,REAR-.23,east-.99)]:
        m.slab('pearl',a,c,b,d,z-.014,z+.057)
        for i in range(1,int((b-a)/2.1)):
            m.box('base',a+i*2.1,(c+d)*.5,z+.054,.031,d-c,.026)
        for i in range(1,int((d-c)/2.1)):
            m.box('base',(a+b)*.5,c+i*2.1,z+.061,b-a,.031,.021)
    for side in (0,1):
        x=13.167 if side==0 else L-12.736
        y=10.32
        m.box('shell',x,y,z+1.793,6.67,10.318,3.619)
        m.box('stone',x,y,z+3.668,6.994,10.502,.165)
        for i in range(2):
            u=x-1.34+i*2.21
            m.box('iron' if i==1 else 'graphite',u,y-5.185,z+1.58,1.728,.137,2.973)
            for j in range(14):
                m.box('steel',u,y-5.265,z+.379+j*.151,1.714,.104,.059)
        for j in range(4):
            u=x-2.35+j*1.52
            m.box('alabaster',u,y+2.87,z+3.92,1.308,3.361,.473)
            m.box('cloud',u,y+2.87,z+4.151,1.285,3.222,.098)
        for i in range(3):
            v=12.42+i*2.614
            u=6.512 if side==0 else L-5.86
            m.box('cloud',u,v,z+1.128,2.492,1.625,2.167)
            m.box('alum',u,v,z+2.259,2.881,1.948,.162)
            for j in range(4):
                m.box('iron',u,v-1.05,z+.615+j*.298,2.187,.093,.133)
    m.box('cloud',30.82,13.109,z+1.164,19.202,3.871,2.251)
    m.box('pearl',30.82,13.109,z+2.379,19.59,4.041,.196)
    for i in range(5):
        m.box('stone',22.66+i*4.03,13.109,z+2.529,.31,3.981,.158)
    for x in (21.14,41.213):
        for j in range(3):
            m.cylinder('steel',x,3.52+j*1.258,z-.02,z+2.517+(j%2)*.646,.207,12)
    for x,y in ((4.37,min(22.39,west-5.05)),(L-4.77,min(22.81,east-5.05))):
        for i in range(4):
            m.box('cloud',x,y+(i-1.5)*2.517,z+.87,1.649,1.673,1.719)
            m.box('steel',x,y+(i-1.5)*2.517,z+1.771,1.741,1.778,.176)


def lobby(m,park,outline,wing):
    m.prism('step',outline,-.123,.056)
    m.prism('stone',outline,FIRST-.34,FIRST+.018)
    z=FIRST-.282
    m.slab('terrazzo',CORE-5.34,-4.956,CORE+5.34,REAR+.171,-.166,.063)
    for j in range(9):
        u=CORE+(j-4)*1.039
        m.box('stone',u,-2.312,.066,.015,5.291,.008)
    # Slender half-height frames follow the slab, with a real 3.74 m gap.
    for y in (1.024,REAR-1.17):
        for lo,hi in ((.47,CORE-1.87),(CORE+1.87,L-.427)):
            if y>6.:
                lo=max(END-.228,lo)
                hi=min(L-END+.214,hi)
            glazed(m,(lo,y),(hi,y),.061,z,1.535,'vision','iron',cross=0)
        glazed(m,(CORE-1.87,y),(CORE+1.87,y),3.037,z,1.552,'jade','iron',cross=0)
        for i in (-1.,1.):
            m.box('alum',CORE+1.919*i,y,1.652,.172,.283,3.272)
            m.box('clear',CORE+1.841*i,y+.674,1.561,.06,1.375,2.927)
            m.box('steel',CORE+1.741*i,y+1.231,1.404,.048,.051,.818)
            m.box('opal',CORE+2.811*i,y-.289,2.475,.144,.095,.726)
    for i in range(1,len(outline)-1):
        if i==4:continue
        a,b=outline[i],outline[i+1]
        glazed(m,a,b,.056,z,1.531,'graphite','iron',cross=1)
    glazed(m,(0.,DEPTH),(0.,1.01),.056,z,1.538,'graphite','iron')
    for i in (-1.,1.):
        x=CORE+i*5.54
        m.box('shell',x,REAR/2,FIRST/2,.411,REAR-2.23,FIRST)
        for j in range(4):
            y=2.+j*3.706
            m.box('teak',x-.257*i,y+1.27,1.804,.071,3.525,3.486)
            for k in range(9):
                m.box('cedar',x-.34*i,y-.189+k*.371,1.835,.115,.094,3.55)
        for j in range(2):
            m.box('opal',CORE+i*3.061,4.871+7.644*j,z-.131,.161,5.99,.071)
        m.box('shell',0.193 if i<0 else L-.193,.56,FIRST*.5,.561,1.18,FIRST-.072)
    m.box('oak',CORE+3.846,7.44,.612,2.718,1.042,1.124)
    m.box('teak',CORE+3.846,7.44,1.179,2.876,1.193,.141)
    m.box('screen',CORE+3.974,7.68,1.49,.591,.065,.522)
    for j in range(2):
        y=6.921+j*3.123
        m.box('oak',CORE-4.659,y,.493,.814,2.619,.135)
        for k in (-1.,1.):m.box('stone',CORE-4.659,y+k*.925,.241,.77,.437,.403)
    for j in range(9):
        u=(j+.5)*MODULE
        if u>L-.25:continue
        m.box('ivory',u,.467,z/2,.537,.817,z)
    m.box('iron',CORE,-1.646,3.427,9.717,5.274,.221)
    m.box('alum',CORE,-1.646,3.58,9.566,5.128,.118)
    m.box('cedar',CORE,-1.646,3.26,9.584,5.224,.131)
    for j in range(3):m.box('opal',CORE+(j-1)*2.38,-1.752,3.189,.096,4.25,.047)
    for i in (-1.,1.):
        m.box('steel',CORE+4.316*i,-3.773,1.646,.178,.172,3.271)
    park.local(m,'human',CORE+4.07,8.613,.073,-pi/2,conf=6)
    park.local(m,'seated',CORE-4.627,6.614,.063,0.,conf=4)
    # Provisional parking apron, flush with the lobby approach. Keep
    # the two rows of cycles off the soft ground between paths.
    m.slab('walk',CORE+5.338,-3.31,CORE+12.172,-.033,-.159,.046)
    for j in range(5):park.local(m,'bike',CORE+7.628+j*.935,-1.49,.046,1.24)


def court(s,p,north):
    def slab(x0,y0,x1,y1,z=.049):
        p.slab('walk',x0,y0,x1,y1,-.21,z)
        s.avoid(p,[(x0,y0),(x1,y0),(x1,y1),(x0,y1)])
    # Short level approach from the existing central paving. The line
    # between the two lobbies turns east of both planted water courts.
    slab(CORE-3.46,-8.711,CORE+3.461,-3.91)
    slab(CORE+3.371,-8.703,CORE+8.61,-6.144)
    slab(END+.053,REAR-.126,L-END-.053,DEPTH+.294)
    slab(CORE-2.37,DEPTH-.42,CORE+8.63,DEPTH+3.19)
    for j in range(9):
        p.box('stone',L/2,REAR+.773+j*1.289,.05,L-2*END-.209,.013,.009)
    for j in range(28):
        p.box('stone',END+.57+j*1.295,(REAR+DEPTH)/2,.051,.018,DEPTH-REAR-.12,.011)
    if north:
        slab(CORE-2.06,DEPTH+2.981,CORE+2.06,DEPTH+10.47)
        slab(CORE+5.36,-11.114,CORE+8.618,-8.513)
    else:
        slab(CORE+5.36,DEPTH+2.318,CORE+8.618,DEPTH+5.08)
        slab(1.32,-6.913,L-1.374,-3.27)
    for x in (END+3.318,L-END-3.318):
        p.box('stone',x,21.273,.272,4.944,1.125,.456)
        p.box('box',x,21.273,.683,4.693,.963,.407)
        p.box('oak',x,22.054,.529,4.726,.554,.127)
        for k in (-1.,1.):p.box('iron',x+1.981*k,21.926,.302,.193,.653,.518)


def pair(s,park,code,wing,units):
    y=YI if code=='a' else JIA
    u,v=253.+W/SCALE,452.-y/SCALE
    key='dorm_26_'+code
    def make(k,label):
        return s.site(GROUP,key+k,'朴园'+wing+' | '+label,u,v,tags=(26,))
    p=make('','双窗与短边屏风')
    roofpart=make('_roof','设备与挡墙')
    public=make('_foyer','公共门厅')
    boundary=[(0.,0.),(L,0.),(L,DEPTH),(L-END,DEPTH),(L-END,REAR),
              (END,REAR),(END,DEPTH),(0.,DEPTH)]
    s.avoid(p,boundary)
    s.avoid(public,[(CORE+i,-j) for i,j in ((-5.4,0.),(-5.4,5.3),(5.4,5.3),(5.4,0.))])
    sx,sy=mapxy(u,v)
    def add(k,t,a,b,z):
        x0,y0=rotate(*local(a,b,t),GRID)
        units[k].add(sx+x0,sy+y0,z,GRID+atan2(b[1]-a[1],b[0]-a[0]))
    front(p,add,wing)
    for side in (-1,1):flank(p,add,side)
    for i in range(2,7):rear(p,boundary[i],boundary[i+1],add,i)
    roof(roofpart,boundary)
    lobby(public,park,boundary,wing)
    court(s,public,code=='a')
    s.meta.setdefault('pu_pair',{})[code]=dict(
        height=TOP,first=FIRST,row=STEP,roof_margin=CAP,axis=CORE,opening=3.74)
    return dict(key=key,u=u,v=v,w=L,d=REAR,north_add_w=DEPTH-REAR,
                north_add_e=DEPTH-REAR,parapet=TOP,plan=boundary)


def legacy():
    """All M1 envelopes used in the earlier vegetation sampler."""
    from residence import plan_rows
    for place,code,_,u,v,w,d,west,east in plan_rows():
        h,b,r=w/2,d/2,min(13.18,w*.212)
        a,c=mapxy(u,v)
        boundary=[(-h,-b),(h,-b),(h,b+east),(h-r,b+east),(h-r,b),
                  (-h+r,b),(-h+r,b+west),(-h,b+west)]
        yield [(a+x,c+y) for x,y in (rotate(*pt,GRID) for pt in boundary)]


def courtgate(s,p,park):
    """G12 gate, looking west. Local +x south, +y east, like the lobby."""
    from facade import hip
    from pu_frame import GATE
    x,y,w,n,h,e,d,z,extra=GATE
    q=-(493.46-452)*SCALE-y
    front=x-(514.4-253)*SCALE
    middle=front-d/2
    length=2*(w+extra-e)
    hip(p,q,middle,length,d,h,z-h,e)
    # Large metal head, projecting eaves and wooden ceiling.
    p.box('teak',q,middle,h-.357,length+2*e-.25,d+2*e-.25,.147)
    for j in range(21):
        p.box('cedar',q,middle+(j-10)*.413,h-.427,length+2*e-.361,.037,.021)
    for side in (-1.,1.):
        p.box('iron',q,middle+side*(d/2+.238),h-.541,2*w+.972,.587,.246)
        p.box('alum',q,middle+side*(d/2+.108),h-.873,2*w+.577,.236,.514)
        p.box('charcoal',q,middle+side*(d/2+.145),h-1.214,2*w+.714,.468,.212)
    lower=h-1.31
    # A forward stone pier, an inset glass strip and a fixed wheel stop
    # behind the sliding gate. Leave room for the original through path.
    for sign in (-1.,1.):
        t=w-n
        width=t*.562
        X=q+sign*(w-width/2)
        p.box('pearl',X,middle,lower*.5,width,d,lower)
        for i in (-1.,1.):
            p.box('alabaster',X,front+.009*i,lower/2,.012,.034,lower)
            for j in range(1,4):
                p.box('stone',X,middle+i*d/2,j*lower/4,width,.019,.023)
            k=q+sign*(n+(t-width)/2)
            p.box('jade',k,middle+i*(d/2-.154),lower/2,t-width,.061,lower)
            for v0 in (-1.,1.):
                p.box('charcoal',k+v0*((t-width)/2-.039),middle+i*(d/2-.14),
                      lower/2,.088,.277,lower)
            p.box('anodized',k,middle+i*(d/2-.134),.105,t-width,.195,.176)
        X=q+sign*n
        glazed(p,(X,middle-d/2+.167),(X,middle+d/2-.167),.063,lower,1.186,
               'graphite','anodized',cross=0)
        for j in range(11):
            p.box('steel',X+sign*.11,middle+.57,j*.128+.683,.18,.081,.058)
        side=q+sign*(w+2.21)
        p.box('shell',side,middle,1.397,4.42,.211,2.76)
        for j in range(12):
            p.box('teak',q+sign*(w+.19+.36*j),middle+.138,1.433,.327,.211,2.728)
        p.box('charcoal',side,middle,2.809,4.522,.522,.118)
    # Slide north far enough to clear the pedestrian opening.
    X=q-n+.601
    for i in range(16):
        p.box('steel',X+i*.197,middle-.082,1.798,.059,.129,3.454)
    for z0 in (.174,3.424):
        p.box('steel',X+1.478,middle-.076,z0,3.081,.151,.118)
    p.box('alum',q,middle-.047,3.947,2*n,.293,.371)
    p.box('opal',q,middle-.047,3.741,2*n-.185,.165,.062)
    p.slab('step',q-w,middle-d/2-.48,q+w,middle+d/2+.47,-.155,.044)
    p.slab('walk',q-n,front+.12,q+n,front+4.285,-.165,.046)
