"""Small generic vehicle library for the basement scale study.

Local +X faces the front. No brands, credentials, scanned surfaces or text.
Widths include the mirrors. No campus registration details are represented.
"""
from math import pi,cos,sin,sqrt
from geometry import wing,AXIS

TRACK=.821
RADIUS=.311
AXLES=(-1.34,1.328)
PATTERNS=(('pearl',False),('bluecoat',True),('anodized',False),('rouge',False),('white',True))


def wheel(m,x,sign):
    def end(r,y):return x,sign*y,RADIUS+r
    m.tube('shadow',end(0,TRACK-.115),end(0,TRACK+.114),RADIUS,n=16)
    m.tube('alum',end(0,TRACK+.113),end(0,TRACK+.121),.207,n=12)
    m.tube('iron',end(0,TRACK+.12),end(0,TRACK+.124),.173,n=12)
    m.tube('steel',end(0,TRACK+.124),end(0,TRACK+.131),.064,n=8)
    for j in range(5):
        a=j*2*pi/5+.38
        m.tube('pearl',end(0,TRACK+.129),
               (x+.176*cos(a),sign*(TRACK+.13),RADIUS+.176*sin(a)),.036,.02,5)


def hull(m,coat,raised):
    # Chamfered shoulders. The wheel wells are part of the rocker profile.
    sections=[(-2.29,.746,.712),(-2.21,.845,.824),(-1.863,.913,.954),
              (1.85,.91,.856),(2.219,.819,.735),(2.296,.708,.614)]
    for x in AXLES:
        for i in range(-4,5):
            sections.append((x+.099*i,.907,.939 if x<0 else .877))
    ring=[]
    for x,w,h in sorted(sections):
        gap=min(abs(x-x0) for x0 in AXLES)
        bottom=.182 if gap>=.382 else RADIUS+sqrt(max(0.,.367**2-gap**2))
        h+=.06*raised
        corners=[(.894*w,bottom), (w,bottom+.055), (w,h-.108),
                 (.935*w,h-.039),(.78*w,h)]
        ring.append([(x,y,z) for y,z in corners]+[(x,-y,z) for y,z in reversed(corners)])
    base=m.verts([p for r in ring for p in r])
    n=len(ring[0])
    for i in range(len(ring)-1):
        for j in range(n):
            k=(j+1)%n
            m.index(base+i*n,[(j,k,k+n,j+n)],'shadow' if j==n-1 else coat)
    for i in (0,len(ring)-1):
        for j in range(1,n-1):
            m.index(base+i*n,[(0,j,j+1) if i else (0,j+1,j)],coat)
    m.box('shadow',0,0,.259,3.587,1.397,.192)
    for x in AXLES:
        for side in (-1,1):wheel(m,x,side)


def make(s,i,*,outdoor=False):
    coat,high=PATTERNS[i]
    key,title,tags=('yanxi_car_','砚溪路',(30,)) if outdoor else ('garage_vehicle_','南雍楼',(8,))
    m=s.part('10_places',key+str(i+1),title+' | 示意停放车辆 '+str(i+1),
             tags=tags,proto=True)
    hull(m,coat,high)
    # A swept glasshouse with a separate roof and real pillars at the returns.
    A=-1.846 if high else -1.693
    B=-1.34 if high else -.904
    C=.568 if high else .517
    D=1.487
    Z=1.611 if high else 1.446
    rear=.909+.058*high
    front=.83+.058*high
    m.solid('graphite',[(A,-.83,rear),(D,-.829,front),(D,.829,front),(A,.83,rear),
                        (B,-.676,Z),(C,-.678,Z),(C,.678,Z),(B,.676,Z)])
    m.solid(coat,[(B-.05,-.675,Z-.036),(C+.061,-.676,Z-.036),
                  (C+.061,.676,Z-.036),(B-.05,.675,Z-.036),
                  (B+.108,-.644,Z+.049),(C-.098,-.642,Z+.049),
                  (C-.098,.642,Z+.049),(B+.108,.644,Z+.049)])
    for side in (-1,1):
        p=(A,side*.829,rear)
        q=(B,side*.682,Z)
        r=(C,side*.683,Z)
        a=(D,side*.83,front)
        m.beam(coat,p,q,.094,.121)
        m.beam(coat,q,r,.084,.076)
        m.beam(coat,a,r,.069,.084)
        m.beam('alum',p,a,.023,.043)
        m.beam('anodized',(-.19,side*.827,.889+.052*high),(-.24,side*.701,Z-.016),.097,.085)
        m.beam('gunmetal',(-.19,side*.911,.32),(-.19,side*.911,.788),.013,.014)
        m.box('iron',1.024,side*.902,.963+.052*high,.098,.261,.056)
        m.box(coat,1.005,side*.996,1.018+.052*high,.178,.204,.092)
        for x in (-1.077,-.084):m.box('alum',x,side*.91,.744+.062*high,.16,.026,.036)
        m.box('vermilion',-2.271,side*.555,.657+.054*high,.08,.392,.107)
        m.box('opal',2.277,side*.555,.566+.054*high,.099,.351,.105)
        m.box('charcoal',.001,side*.857,.24,1.926,.067,.076)
    for side in (-1,1):
        m.box('iron',side*2.289,0,.372, .045,1.338,.14)
        m.box('greyblue',side*2.319,0,.417,.02,.449,.127)
    m.box('charcoal',2.309,0,.561,.041,.729,.089)
    m.box('iron',2.311,0,.654,.025,.641,.025)
    for j in range(6):m.box('alum',2.333,(j-2.5)*.104,.568,.014,.016,.07)
    return m


def fleet(scene,placements):
    ids=[]
    for i in range(len(PATTERNS)):
        group=[v for v in placements if v[0]==i]
        if not group:continue
        m=make(scene,i)
        ids.append(m.key)
        for _,x,d,z,side in group:
            m.add(*wing(x,-d),z,AXIS-side*pi/2)
    return ids
