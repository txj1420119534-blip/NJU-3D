"""North of Qin. Two west gables, lower south canopy, pond wing, east T.
The upper floor is a shell. Lower halls are drawn as shared space without
a tenant assignment. East end reconstructed from the footprint symbols.
"""
from math import pi,hypot
from geometry import SCALE,rect,ring
from facade import glazed,local
from qin_frame import PEAK,LOW,ORIGIN

W,E,S,N,EAVE,L,V,R,HL,HV,HR=PEAK
A,B,T,H,U,D,START,END,OVER=LOW
PORT=(U+D)/2
X0=233.376
X1=279.216
Y0=164.797
Y1=179.642
SOUTH=155.378
P=245.46
Q=258.142
Z=7.728
HIGH=11.336
DECK=.058
BELT=3.894


def panel(p,a,b,c,d,step=.472):
    points=[a,b,c,d]
    xy=[q[:2] for q in points]
    heights=[q[2] for q in points]
    p.inclined('quay_panel',xy,heights,.179)
    p.inclined('cedar',xy,[z-.177 for z in heights],.089)
    for m,n in [(a,d),(b,c)]:
        p.beam('charcoal',m,n,.141,.181)
        p.beam('alum',(*m[:2],m[2]+.031),(*n[:2],n[2]+.031),.145,.036)
    p.beam('iron',a,b,.159,.152)
    p.beam('slate',c,d,.146,.138)
    n=max(3,round(hypot(b[0]-a[0],b[1]-a[1])/step))
    def along(t,u,v):
        x,y,z=(a*(1-t)+b*t for a,b in zip(u,v))
        return x,y,z+.031
    for j in range(1,n):
        p.beam('slate',along(j/n,a,b),along(j/n,d,c),.029,.046)


def endwall(m,row,r,toward,z):
    for (a,ha),(b,hb) in zip(row,row[1:]):
        n=max(3,round((b-a)/.354))
        for j in range(n):
            x=a+(j+.5)*(b-a)/n
            h=ha+(hb-ha)*(j+.5)/n-.236
            if toward in (-1,1):
                m.box('oak' if j%4 else 'teak',x,r,(z+h)/2,(b-a)/n-.012,.144,h-z)
                m.box('cedar',x,r+toward*.116,(z+h)/2,.052,.089,h-z+.042)
            else:
                m.box('teak',r,x,(z+h)/2,.128,(b-a)/n-.016,h-z)
                m.box('oak',r+(.117 if toward==0 else -.117),x,(z+h)/2,.137,.068,h-z)
        if toward in (-1,1):
            m.beam('charcoal',(a,r+toward*.077,ha-.319),(b,r+toward*.077,hb-.319),.118,.196)


def ridges(p):
    row=[(W,EAVE),(L,HL),(V,HV),(R,HR),(E,EAVE)]
    for (a,i),(b,j) in zip(row,row[1:]):
        panel(p,(a,S,i),(a,N,i),(b,N,j),(b,S,j))
    for y,side in ((S+.872,-1),(N-.863,1)):
        endwall(p,row,y,side,EAVE-.415)
    # Across the east wing a true valley runs diagonally to the tee ridge.
    x=(P+Q)/2
    y=(Y0+Y1)/2
    panel(p,(X0,Y1,Z),(X1,Y1,Z),(X1,y,HIGH),(X0,y,HIGH))
    panel(p,(X0,Y0,Z),(P,Y0,Z),(x,y,HIGH),(X0,y,HIGH))
    panel(p,(Q,Y0,Z),(X1,Y0,Z),(X1,y,HIGH),(x,y,HIGH))
    panel(p,(P,SOUTH,Z),(P,Y0,Z),(x,y,HIGH),(x,SOUTH,HIGH))
    panel(p,(Q,SOUTH,Z),(Q,Y0,Z),(x,y,HIGH),(x,SOUTH,HIGH))
    endwall(p,[(P,Z),(x,HIGH),(Q,Z)],SOUTH+.854,-1,Z-.417)
    endwall(p,[(Y0,Z),(y,HIGH),(Y1,Z)],X1-.85,0,Z-.417)
    # Short low cantilever at the water. South flap has its own ridge.
    mid=T+7.094
    panel(p,(A,T,H),(B,T,H),(B,mid,H+1.707),(A,mid,H+1.707))
    panel(p,(A,mid+7.094,H),(B,mid+7.094,H),(B,mid,H+1.707),(A,mid,H+1.707))
    endwall(p,[(T,H),(mid,H+1.707),(mid+7.094,H)],A+.661,-2,H-.368)
    for i in (U,D):
        panel(p,(i,START,OVER),(i,END,OVER),(PORT,END,OVER+.39),(PORT,START,OVER+.39))
    p.slab('teak',U+.129,START+.046,D-.129,END-.022,3.814,3.911)
    for x in (U+.621,D-.621):
        p.box('charcoal',x,(START+END)*.5,3.629,.252,END-START,.362)
        p.box('alum',x,(START+END)*.5,3.472,.268,END-START,.088)
        for j in range(5):
            y=START+.703+j*3.417
            p.box('teak',x,y,1.806,.216,.243,3.512)
            p.box('stone',x,y,.242,.361,.349,.396)
    for j in range(5):
        y=START+j*3.048+1.61
        p.box('cedar',PORT,y,3.682,D-U-.537,.124,.269)
        p.box('opal',PORT,y,3.53,D-U-1.976,.079,.056)


def facade(m,a,b,h,door=None,trim=False):
    low=BELT-.317
    length=hypot(b[0]-a[0],b[1]-a[1])
    if door is not None:
        spans=[(0.,door-1.68),(door+1.68,length)]
        for i in (-1,1):
            x=door+1.667*i
            m.wall('charcoal',local(a,b,x-.08),local(a,b,x+.08),DECK,3.095,.213)
            u,v=local(a,b,x-i*.08)
            m.wall('clear',(u,v),local(a,b,x-i*.08,-1.254),DECK,3.024,.071)
            m.wall('brass',local(a,b,x-.156*i,-.987),local(a,b,x-.156*i,-1.037),.997,1.682,.056)
        glazed(m,local(a,b,door-1.67),local(a,b,door+1.67),3.,low,1.432,'ink','steel',cross=0)
    else:spans=[(0.,length)]
    for t,u in spans:
        x=local(a,b,t)
        y=local(a,b,u)
        glazed(m,x,y,DECK,low,1.314,'clear' if not trim else 'vision','anodized',cross=0)
        m.wall('stone',x,y,DECK,.193,.159)
        m.wall('iron',x,y,2.68,2.741,.13)
        n=max(1,round((u-t)/3.69))
        for j in range(n+1):
            k=t+(u-t)*j/n
            m.wall('teak',local(a,b,k-.113,.047),local(a,b,k+.113,.047),DECK,low,.369)
    m.wall('cedar',a,b,low,BELT+.228,.391)
    m.wall('charcoal',a,b,low-.058,low+.066,.423)
    m.wall('alum',a,b,BELT-.044,BELT+.057,.419)
    glazed(m,a,b,BELT+.201,h-.364,1.228,('ink','quay_deep','vision'),'iron',cross=1)
    n=max(2,round(length/2.578))
    for j in range(n+1):
        k=length*j/n
        m.wall('oak',local(a,b,k-.097,.107),local(a,b,k+.097,.107),BELT,h-.383,.221)
        if j<n:
            for i in range(4 if trim else 2):
                u=k+.227+i*.121
                m.wall('teak',local(a,b,u-.029,.221),local(a,b,u+.029,.221),BELT+.208,h-.524,.161)
    m.wall('teak',a,b,h-.526,h-.27,.448)
    m.wall('ink',a,b,BELT,BELT+.561,.129)


def hall(s,m,park):
    a,b,c,d=W+.764,E-.83,S+.872,N-.863
    # Recess the south opening on the axis of the covered path.
    outline=[(a,c),(b,c),(b,d),(a,d)]
    s.avoid(m,outline)
    m.slab('step',a-.461,c-.529,b+.45,d+.426,-.17,DECK-.009)
    m.slab('terrazzo',a-.198,c-.362,b+.203,d+.296,-.113,DECK+.002)
    m.slab('oak',a,c,b,d,BELT-.224,BELT)
    m.slab('teak',a,c,b,d,EAVE-.463,EAVE-.33)
    m.slab('inside',a+.172,c+.201,b-.147,d-.238,BELT+.105,EAVE-.427)
    for i,(p,q) in enumerate(zip(outline,outline[1:]+outline[:1])):
        door=[PORT-a,170.311-c,b-PORT,d-164.29][i]
        facade(m,p,q,EAVE,door)
    for x in (215.864,225.731,230.335):
        for y in (163.353,168.279,174.13,178.561):
            m.box('teak',x,y,1.922,.239,.282,3.652)
            m.box('pearl',x,y,.217,.414,.413,.304)
            m.box('oak',x,y,3.451,.274,1.041,.216)
        m.box('oak',x,(c+d)/2,3.552,.264,d-c,.323)
    for j in range(7):
        y=162.925+j*2.49
        m.box('oak',(a+b)/2,y,3.609,b-a,.121,.235)
        for x in (217.816,228.421):
            m.box('opal',x,y,3.456,6.124,.067,.071)
    for x,y in ((214.321,172.146),(228.11,165.057),(227.781,175.391)):
        m.box('teak',x,y,.802,3.62,1.137,.116)
        for sign in (-1,1):
            u=x+sign*1.362
            m.box('charcoal',u,y,.418,.097,1.083,.732)
            m.box('teak',x,y+sign*1.039,.531,3.522,.56,.142)
            for f in (-1,1):
                m.box('stone',x+f*1.42,y+sign*1.039,.293,.238,.495,.447)
    park.local(m,'seated',228.13,164.018,.06,pi/2,k=1.084,conf=6)
    park.local(m,'human',229.03,172.91,.064,-1.338,conf=1)
    # Low room over the pool, open to the shared hall.
    w=A+.661
    m.slab('stone',w-.224,T+.47,a,170.456,-.421,DECK-.013)
    m.slab('cedar',w,T+.61,a+.087,170.32,-.05,DECK+.001)
    m.slab('cedar',w,T+.61,a,170.32,H-.377,H-.239)
    for p,q in [((w,T+.61),(a,T+.61)),((w,170.32),(w,T+.61)),((a,170.32),(w,170.32)),
                ((a,T+.61),(a,c))]:
        glazed(m,p,q,DECK,H-.299,1.027,'clear','iron',cross=0)
        m.wall('ivory',p,q,DECK,.876,.174)
        m.wall('charcoal',p,q,2.479,2.664,.194)
    m.wall('pearl',(w,170.32),(w,T+.61),H-.293,H-.206,.18)
    m.box('teak',w+.716,164.169,.586,.872,10.34,.166)
    for i in range(4):
        y=158.881+i*3.389
        m.box('stone',w+.677,y,.32,.717,.351,.558)
        for x in (w+.191,a-1.613):
            m.cylinder('stone',x,y,-.685,DECK-.084,.195,14)
            m.box('oak',x,y,1.836,.181,.196,3.553)
        m.box('opal',w+3.335,y,3.595,4.967,.085,.076)
    return outline


def east(s,m,park):
    # The unseen eastern tee follows M1. Keep it clear of the Qin C return.
    a,b=X0+.477,X1-.85
    u,v=P+.838,Q-.839
    y,d=Y0+.848,Y1-.839
    c=SOUTH+.854
    axis=(P+Q)/2
    outline=[(a,y),(u,y),(u,c),(v,c),(v,y),(b,y),(b,d),(a,d)]
    s.avoid(m,outline)
    for tone,lo,hi in [('step',-.138,DECK),('oak',BELT-.179,BELT),('ink',BELT+.112,Z-.378)]:
        m.prism(tone,outline,lo,hi)
    for i,(p,q) in enumerate(zip(outline,outline[1:]+outline[:1])):
        door={2:axis-u,6:b-axis,7:d-170.311}.get(i)
        facade(m,p,q,Z,door,i%2==1)
    m.slab('stone',E-.873,168.22,a+.091,172.73,-.139,.065)
    m.slab('cedar',E-1.083,167.75,a+.291,173.02,3.463,3.742)
    for j in range(15):
        x=a+2.12+2.913*j
        m.box('teak',x,(y+d)/2,3.597,.14,d-y,.231)
        m.box('opal',x,(y+d)/2,3.421,.091,d-y-2.964,.074)
        if abs(x-axis)<3.24:continue
        for t in (y+1.334,d-1.284):
            m.box('oak',x,t,1.878,.274,.348,3.637)
    for j in range(4):
        y0=c+1.124+j*2.213
        m.box('teak',axis,y0,3.593,v-u,.307,.211)
        m.box('opal',axis,y0,3.449,5.192,.071,.073)
    for j in range(4):
        x=258.987+j*5.146
        for i in range(2):
            t=y+2.845+i*7.087
            m.box('oak',x,t,.886,3.47,1.35,.129)
            for f in (-1,1):
                m.box('iron',x+f*1.427,t,.49,.181,1.191,.755)
                park.local(m,'bench',x,t+f*1.389,.065,-f*pi/2)
    for x in (238.63,241.619):
        m.box('oak',x,175.06,.593,2.72,1.251,1.069)
        m.box('teak',x,175.06,1.167,2.871,1.36,.127)
    park.local(m,'human',246.185,171.263,.066,2.37,conf=8)
    park.local(m,'human',261.159,171.886,.066,-1.26,conf=4)
    return outline


def yard(s,p,park):
    def paving(x0,y0,x1,y1,z=.049,tone='walk'):
        p.slab(tone,x0,y0,x1,y1,-.141,z)
        s.avoid(p,[(x0,y0),(x1,y0),(x1,y1),(x0,y1)])
    paving(U-.83,143.463,D+.911,S+1.627,.061,'step')
    for j in range(14):
        y=144.36+j*1.281
        p.box('joint',PORT,y,.061,D-U+.83,.018,.009)
    paving(D+.086,146.06,276.451,150.145)
    paving(D-.41,153.21,247.57,158.314)
    paving(E-1.99,154.31,P-.762,165.893,.047)
    paving(210.141,142.147,PORT+2.019,144.295,.051)
    paving(PORT-2.614,179.854,PORT+2.615,187.425)
    mid=(P+Q)/2
    paving(mid-2.926,143.13,mid+2.931,156.891,.05,'step')
    paving(mid-2.726,178.38,mid+2.722,187.967)
    paving(211.417,180.757,279.236,184.88,.038)
    paving(Q-1.134,157.293,280.56,163.497)
    paving(275.15,142.027,283.53,184.497,.042)
    paving(241.355,162.45,245.702,175.852,.041)
    for i,x in enumerate((228.94,236.82,243.33,260.48,267.96,274.056)):
        y=151.71 if i<3 else 153.363
        p.box('stone',x,y,.217,4.133,2.524,.433)
        p.box('grass_dark',x,y,.441,3.83,2.32,.097)
        p.box('cedar',x,y+1.479,.518,3.847,.543,.138)
        for j in (-1,1):
            p.box('stone',x+j*1.49,y+1.475,.276,.277,.611,.432)
        park.local(p,'tree',x,y,.471,.41*i,k=.723+.087*(i%3),conf=(i+1)%5,mode='sapling')
        for j in (-1,1):
            park.local(p,'shrub',x+j*1.288,y,.474,.514*i,k=.566,conf=i%4,mode='spec')
    for j in range(11):
        park.local(p,'bike',263.2+.879*j,161.972,.053,1.31,conf=j%4)
    for j in range(5):
        u=225.91+5.38*j
        park.local(p,'human',u,147.141+.716*(j%3),.063,2.41+j*1.435,conf=j+2)


def build(s,park):
    def part(k,label):
        return s.site('05_housing','dorm_27_a'+k,'勤园北侧 | '+label,*ORIGIN,tags=(27,))
    ridges(part('_ridge','双坡、谷线与连廊'))
    a=hall(s,part('','临水厅'),park)
    b=east(s,part('_east','东翼'),park)
    yard(s,part('_court','南北场地'),park)
    s.meta['qin_annex']={k:[(ORIGIN[0]+x/SCALE,ORIGIN[1]-y/SCALE) for x,y in v]
                         for k,v in [('qin_west',a),('qin_east',b)]}
