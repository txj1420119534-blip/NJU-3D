"""Western residences and village, rectified from two campus maps.

Input crop M starts at pixel (813,599) on the original 3308x3544 sheet.
For the detached north building it starts at (813,344). Use 1.13058856
m per normalized pixel. Details and heights are inferred from photos.
"""
from math import pi,cos,sin,hypot,atan2
import random

from geometry import SCALE,rect,ring
from facade import local,glazed,block,hip
from plants import bulb,spray
from borders import curve,strip


# id, stable code, label, x_min, x_max, two north ends, court edge, south edge
READINGS=[
    (28,'a','甲',159,281,129,129,150,187),
    (27,'b','丙',290,416,49,37,68,102),
    (27,'c','乙',177,299,128,126,151,185),
    (27,'d','甲',322,437,201,186,214,251),
    (26,'a','乙',177,300,266,266,290,326),
    (26,'b','甲',179,300,404,404,427,464),
    (26,'c','丙',383,498,350,335,366,402),
    (25,'a','乙',446,559,475,459,488,524),
    (25,'b','甲',298,424,533,534,557,592),
]
NAMES={28:'真园',27:'勤园',26:'朴园',25:'诚园'}
PIXEL=1500/3308
TOP=34.73
BASE=4.08
PITCH=3.36
CENTER=(555.0,493.54)
GABLES=((545.3,482.94),(546.,504.09))
FRONT=547.61
VILLAGE=(520.37,493.46,1.62)
TARGET=(555.,493.40,7.63)
LENS=25.57


def plan_rows():
    for place,code,wing,l,r,a,b,n,j in READINGS:
        u=(813+(l+r)/2)*PIXEL
        v=((344 if place==28 else 599)+(n+j)/2)*PIXEL
        w,d,west,east=[x*PIXEL*SCALE for x in (r-l,j-n,n-a,n-b)]
        yield place,code,wing,u,v,w,d,west,east


def face(p,A,B):
    angle=atan2(B[1]-A[1],B[0]-A[0])
    length=hypot(B[0]-A[0],B[1]-A[1])
    def panel(mat,x,z,w,h,t=.17,gap=.0):
        p.box(mat,*local(A,B,x,gap),z,w,t,h,angle)
    return panel,length


def flank(p,sign,x,south,north,seed):
    """G photographs. Broad opaque riser, narrow slot and two paired bays.

    Read in the same north-to-south order on both ends. The tower above
    the student centre should present its west short elevation.
    """
    a,b=(x,north),(x,south)
    panel,L=face(p,a,b)
    glass=.555*L
    jamb=.068*L
    band=glass+jamb
    def box(mat,q,z,w,h,t=.135,offset=.02):
        panel(mat,q,z,w,h,t,-sign*offset)
    box('inside',L/2,TOP/2,L,TOP-.22,.415,-.172)
    # Riser cladding is a rectangular tile field. Narrow tone changes are
    # offset between floors while the vertical shadow gap remains fixed.
    n=max(5,round((L-band)/1.42))
    w=(L-band)/n
    for i in range(n):
        q=band+w*(i+.5)
        for j in range(10):
            z=0 if j==0 else BASE+(j-1)*PITCH
            h=BASE if j==0 else (PITCH if j<9 else TOP-z)
            tone=('cloud','ivory','shell','pearl','alabaster','shell')[(i*23+j*2+j//3+seed)%6]
            box(tone,q,z+h/2,w-.011,h-.012,.183,.142)
    for j in range(10):
        z=0 if j==0 else BASE+(j-1)*PITCH
        h=BASE if j==0 else PITCH
        box('graphite',glass+.5*jamb,z+.572*h,jamb,.613*h,.124,.062)
        box('iron',glass+.5*jamb,z+.572*h,.067,.613*h,.118,.137)
        box('steel',glass+.5*jamb,z+.238*h,jamb,.141,.154,.159)
        box('dust',glass+.5*jamb,z+.139*h,jamb,.25*h,.104,.102)
    for x in (glass+.026,band-.044):
        box('alum',x,TOP*.493,.097,TOP*.986,.474,.107)
    # Recess the two window strips into a continuous shadow backup.
    for i in range(2):
        q=glass*(.25+.5*i)
        w=glass*.349
        for j in range(10):
            h=BASE if j==0 else PITCH
            z=0. if not j else BASE+(j-1)*PITCH
            zh=z+.523*h
            if j==9:
                for k in range(5):
                    box('shell',q+(k-2)*w/5,(TOP+z)/2,w/5-.043,TOP-z,.33,.184)
                continue
            box('ink' if j%4 else 'bluecoat',q,zh,w,1.844,.086,.089)
            for k in (-1,0,1):
                box('iron',q+w*k*.249,zh,.074,1.865,.127,.167)
            box('iron',q,zh-.919,w,.097,.178,.163)
            box('iron',q,zh+.920,w,.097,.173,.162)
            for k in range(5):
                t=w/5
                box('cloud' if k%2 else 'ivory',q+t*(k-2),z+.404,t-.047,.808,.21,.179)
                box('shell' if k%3 else 'ivory',q+t*(k-2),z+h-.341,t-.047,.682,.22,.168)
    for x,w in [(glass*.039,glass*.078),(glass*.5,glass*.151),(glass*.963,glass*.074)]:
        box('cloud',x,TOP/2,w,TOP,.35,.14)
        for i in range(4):
            box('alum',x+(i-1.5)*.243*w,TOP/2,.056,TOP,.117,.366)
    box('cloud',glass/2,TOP-.24,glass,.472,.425,.121)


def long_face(p,A,B,seed,entrance=False):
    panel,L=face(p,A,B)
    floor=BASE
    upper=TOP-floor
    panel('shell',L/2,floor+upper/2,L,upper,.31,-.109)
    n=max(2,round((L-1.8)/4.53))
    d=(L-1.8)/n
    for i in range(n):
        q=.9+(i+.5)*d
        for j in range(8):
            z=BASE+PITCH*(j+.518)
            tone=('vision','ink','ink','graphite','ink','bluecoat')[(seed*5+i*13+j*7+j//2)%6]
            panel('iron',q,z,d-.152,1.91,.14,.12)
            panel(tone,q,z,d-.278,1.78,.086,.224)
            for k in (-1,0,1):
                panel('charcoal',q+k*(d-.26)*.246,z,.066,1.79,.132,.264)
        for j in range(5):
            panel('pearl' if j in (0,4) else 'shell',q+d*(j-2)/5,TOP-1.859,
                  d/5-.037,3.718,.215,.177)
        if not i%3:panel('cloud',q-d/2,(TOP+floor)/2,.187,upper,.45,.18)
    groups=[(0,L)]
    if entrance:
        groups=[(0,L*.5-1.745),(L*.5+1.745,L)]
        panel('iron',L/2,3.61,3.53,.939,.398)
        panel('alum',L*.5,3.67,9.32,.152,4.51,2.09)
        panel('charcoal',L*.5,3.51,9.54,.184,4.61,2.12)
        panel('opal',L/2,3.4,7.8,.048,.09,3.5)
        for i in (-1,1):
            panel('steel',L/2+4.18*i,1.8,.15,3.56,.15,4.18)
            panel('stone',L/2+2.03*i,1.75,.63,3.5,.82,.195)
    for a,b in groups:
        glazed(p,local(A,B,a),local(A,B,b),.031,floor,1.68,'vision','charcoal')
    for i in range(n+1):
        q=.9+i*d
        if entrance and abs(q-L/2)<1.84:continue
        panel('ivory',q,floor/2,.408,floor,.84)
    panel('ivory',L/2,3.867,L,.442,.46,.116)


def tower(s,park,place,code,wing,u,v,w,d,west,east):
    key=f'dorm_{place}_{code}'
    p=s.site('05_housing',key,NAMES[place]+' | '+wing,u,v,tags=(place,))
    h=w/2
    b=d/2
    ribbon=min(13.18,w*.212)
    y1=b+west
    y2=b+east
    boundary=[(-h,-b),(h,-b),(h,y2),(h-ribbon,y2),(h-ribbon,b),
              (-h+ribbon,b),(-h+ribbon,y1),(-h,y1)]
    s.avoid(p,boundary)
    for x,y,w0,d0 in [(0,0,w,d),(-h+ribbon/2,b+west/2,ribbon,west),
                       (h-ribbon/2,b+east/2,ribbon,east)]:
        p.box('inside',x,y,(TOP+BASE)/2,w0-.627,d0-.621,TOP-BASE-.688)
        p.box('base',x,y,-.071,w0+.389,d0+.384,.189)
        p.box('tar',x,y,TOP-.416,w0,d0,.214)
    p.path('pearl',boundary,.35,.428,TOP,closed=True)
    long_face(p,*boundary[0:2],place,True)
    for j in (2,3,4,5,6):
        long_face(p,boundary[j],boundary[j+1],j+place)
    flank(p,-1,-h,-b,y1,place)
    flank(p,1,h,-b,y2,place+1)
    p.box('cloud',w*.28,b-.43,TOP+.58,8.93,7.15,1.97)
    p.box('roof',w*.28,b-.43,TOP+1.607,9.21,7.38,.21)
    for j in range(4):
        p.box('alum',-.29*w+2.09*j,b-4.34,TOP+.144,1.63,3.74,1.048)
    # One accessible ground-level foyer, the rest of each wing is a shell.
    p.box('step',0,-b-2.23,-.07,10.08,4.742,.187)
    p.box('oak',0,2.22,.662,6.25,.885,1.262)
    p.box('teak',0,2.22,1.336,6.36,.988,.116)
    for i in (-1,1):
        p.box('stone',13.6*i,0,2.,.449,d-.21,4.)
        p.box('pearl',5.06*i,-4.58,1.96,.53,.512,3.9)
    p.box('slate',.0,0,3.941,w-.64,d-.35,.28)
    for j in range(4):
        park.local(p,'bike',-8.+j*.82,-b-2.27,.021,pi*.51)
    park.local(p,'human',2.55,-b-1.51,.025,1.28,conf=place%8)
    return dict(key=key,u=u,v=v,w=w,d=d,north_add_w=west,north_add_e=east,
                parapet=TOP,plan=boundary)


def xy(u,v):
    """Community coordinates. +X towards the south, -Y out to the west."""
    return ((v-CENTER[1])*SCALE,(u-CENTER[0])*SCALE)


def envelope(s,p,key,x,y,w,d):
    corners=rect(x,y,w,d)
    s.avoid(p,corners)
    s.meta.setdefault('student_envelopes',{})[key]=[
        (CENTER[0]+Y/SCALE,CENTER[1]+X/SCALE) for X,Y in corners]


def gable(s,p,park,i):
    x,F=xy(*GABLES[i])
    Y=xy(565.1 if i==0 else 567.84,CENTER[1])[1]
    # The two transverse axes come from M2. The west eaves line, a small
    # stagger and both ridge heights are estimates from the same frontal G13.
    W=5.92
    end=F+1.29
    rear=Y+.82
    depth=Y-end
    mid=(end+Y)/2
    envelope(s,p,f'student_gable_{i}',x,mid,2*W,depth)
    for z,tone in ((.042,'terrazzo'),(4.32,'stone'),(8.14,'oak')):
        p.slab(tone,x-W,end,x+W,Y,z-.264,z)
    for side in (-1,1):
        # Three steel dark edges and a continuous warm soffit.
        seq=[(0.,12.54),(5.27,8.91),(6.63,7.19)]
        for (s0,h0),(s1,h1) in zip(seq,seq[1:]):
            a=x+s0*side
            b=x+s1*side
            p.inclined('roof',[(a,F),(b,F),(b,rear),(a,rear)],[h0,h1,h1,h0],.27)
            for y in (F,rear):
                p.beam('charcoal',(a,y,h0-.08),(b,y,h1-.08),.295,.234)
                p.beam('iron',(a,y,h0-.263),(b,y,h1-.263),.163,.105)
                p.beam('teak',(a,y+.113,h0-.431),(b,y+.113,h1-.431),.233,.209)
                p.beam('cedar',(a,y+.59,h0-.302),(b,y+.59,h1-.302),.867,.069)
            for j in range(8):
                u=j/8
                x0=a+u*(b-a)
                z0=h0+u*(h1-h0)
                p.box('iron',x0,(F+rear)/2,z0+.024,.051,rear-F,.069)
        p.box('iron',x+side*6.614,(F+rear)/2,7.013,.177,rear-F,.341)
        # Deep frame and reveal. End walls return behind the canopy.
        for y in (end,Y):
            p.poly('smoke',[(x,y,8.055),(x+W*side,y,8.055),(x,y,12.23)])
            for n in range(1,5):
                z=12.241-4.18*n/5
                p.box('iron',x+side*n*W/5,y,(z+8.04)/2,.124,.275,z-8.04)
            p.box('cloud',x+side*5.13,y,4.033,1.591,.623,8.05)
            p.box('limestone',x+side*5.14,y-.292,4.12,.17,.159,8.23)
            p.box('charcoal',x+side*2.107,y-.166,8.594,.27,.388,4.63)
            p.box('iron',x+side*.812,y-.116,8.821,.169,.329,5.389)
        a=x+side*W
        for j in range(2):
            z=.04+4.153*j
            spans=[(end,Y)]
            if j==0 and abs(a)<7:
                # Both gables are reached via the glass hall. The same 3.27 m
                # opening is cut into the lobby lining and gable side.
                h0=xy(FRONT,CENTER[1])[1]+5.12
                h1=h0+3.27
                spans=[(end,h0),(h1,Y)]
                glazed(p,(a,h0),(a,h1),3.08,4.163,1.416,'vision','iron')
            for start,stop in spans:
                glazed(p,(a,start),(a,stop),z,z+4.123,1.419,
                       ('jade','vision','bronze','graphite'),'charcoal',cross=1)
            for k in range(8):
                yy=end+.435+k*(depth-.87)/7
                if not j and abs(a)<7 and h0<yy<h1:continue
                p.box('alum',a+side*.111,yy,z+2.04,.251,.161,4.073)
        # The side strip below the canopy is opaque only at the ends.
        p.box('charcoal',a+side*.18,mid,4.728,.496,depth+.48,1.098)
        p.box('teak',a+side*.407,mid,4.753,.09,depth+.48,.073)
    p.box('charcoal',x,(F+rear)/2,12.563,.269,rear-F+.118,.128)
    for y,g in [(end,-1),(Y,1)]:
        panes=('graphite','smoke','clear','clear','smoke','graphite')
        glazed(p,(x-4.4,y),(x+4.4,y),.04,4.214,1.511,panes,'charcoal')
        glazed(p,(x-4.4,y),(x+4.4,y),4.52,8.064,1.463,'anodized','charcoal')
        p.box('charcoal',x,y+g*.691,4.74,12.31,1.603,1.142)
        p.box('iron',x,y+g*1.601,5.39,12.61,.191,.15)
        for k in range(3):
            p.box('brass',x,y+g*1.5,4.386+.258*k,12.194,.101,.059)
        p.box('teak',x,y+g*.754,4.171,12.19,1.621,.118)
    # Wood screen, long tables and paired reading desks beyond the dark glass.
    p.box('paper',x,Y-2.01,2.072,11.17,.285,4.19)
    for k in range(21):
        p.box('teak',x+(k-10)*.461,Y-2.25,2.11,.087,.226,4.073)
    for k in range(4):
        y=end+3.11+3.52*k
        p.box('oak',x,y,.803,6.28,.996,.127)
        p.box('teak',x,y,.372,4.833,.462,.751)
        p.box('opal',x,y,3.91,6.83,.086,.105)
        for side in (-1,1):
            p.box('cedar',x,y+side*.912,.476,5.913,.396,.139)
            for j in (-1,1):
                p.box('iron',x+j*2.25,y+side*.912,.269,.09,.361,.536)
    p.box('inside',x,mid,6.13,W*1.74,1.72,3.689)
    park.local(p,'seated',x+1.237,end+2.179,.052,pi/2,conf=i+2)


def lobby(s,p,park):
    _,F=xy(FRONT,CENTER[1])
    Y=xy(562.9,CENTER[1])[1]
    W=6.72
    envelope(s,p,'student_lobby',0,(F+Y)/2,W*2,Y-F)
    p.slab('terrazzo',-W,F-3.824,W,Y,-.216,.041)
    p.slab('step',-W,F-4.915,W,F-3.55,-.194,.029)
    p.slab('roof',-W-.071,F-.124,W+.071,Y,8.335,8.60)
    # Frontal portal is open at ground, six curtain-wall bays above.
    for sign in (-1,1):
        glazed(p,(sign*1.671,F),(sign*W,F),.045,3.169,1.198,'clear','charcoal')
        p.box('iron',sign*1.696,F,1.519,.139,.229,3.034)
        p.box('iron',sign*.97,F+.736,1.534,.128,1.416,2.99)
        p.box('clear',sign*1.032,F+.781,1.51,.057,1.412,2.97)
        p.box('alum',sign*.942,F+1.31,1.38,.048,.041,.59)
        p.box('stone',sign*5.53,F+2.19,3.94,.468,.541,7.86)
        for start,end in [(F,F+5.12),(F+8.39,Y)]:
            p.box('limestone',sign*W,(start+end)/2,3.971,.233,end-start,7.913)
        p.box('iron',sign*W,F+6.753,5.446,.232,3.378,5.118)
    glazed(p,(-W,F),(W,F),3.163,8.489,2.111,'bluecoat','charcoal',mull=.079,cross=3,splits=8)
    p.box('iron',0,F-.196,3.124,13.42,.639,.356)
    p.box('charcoal',0,F-.219,2.938,4.433,1.219,.122)
    p.box('teak',0,F-.34,2.866,4.092,.856,.053)
    p.box('paper',0,Y,4.11,13.35,.284,8.22)
    for j in range(36):
        p.box('cedar',(j-17.5)*.299,Y-.16,3.973,.104,.231,7.946)
    for j in range(7):
        y=F+1.28+2.34*j
        p.box('teak',0,y,7.924,12.94,.251,.299)
        p.box('opal',0,y+.22,7.84,11.42,.101,.092)
    p.box('teak',0,Y-3.04,.533,6.41,.927,1.036)
    p.box('ivory',0,Y-3.04,1.11,6.712,1.141,.15)
    p.box('vision',0,Y-.333,3.927,6.43,.185,3.462)
    for k in (-1,0,1):
        p.box('iron',2.15*k,Y-3.08,1.321,.073,.134,.361)
        p.box('screen',2.15*k,Y-3.08,1.555,.621,.072,.382)
    for side in (-1,1):
        p.box('oak',4.67*side,F+3.22,.496,2.081,.62,.168)
        p.box('base',4.67*side,F+3.22,.246,1.842,.493,.482)
    park.local(p,'human',-2.02,Y-2.041,.051,-pi/2,conf=4)
    park.local(p,'human',2.52,Y-4.104,.051,1.48,conf=7)
    park.local(p,'seated',4.98,F+3.181,.043,-pi/2,conf=3)


def planting(s,p,park):
    rng=random.Random(5749)
    # Blue-grey paving, two brownish bands, sedges and low shrubs in curved beds.
    p.slab('step',-24.39,-42.1,24.39,-11.48,-.237,.015)
    p.slab('grey_tile',-22.69,-34.07,22.69,-12.88,-.087,.024)
    for j in range(23):
        p.box('stone',-.09,-33.84+j*.923,.026,45.18,.019,.007)
    for j in range(27):
        p.box('joint',-22.37+j*1.712,-23.54,.028,.014,20.82,.009)
    for j in range(5):
        p.box('base' if j%2 else 'step',0,-34.13-j*.76,.021,46.12,.741,.014)
    s.avoid(p,rect(0,-24.,43.11,31.24))
    beds=[(.0,-18.64,7.59,5.12),(-14.8,-15.734,5.382,2.428),
          (14.1,-15.87,5.186,2.118),(-18.2,-23.82,4.383,3.81),
          (19.32,-22.83,3.42,5.19),(-7.2,-33.07,6.35,.392)]
    for i,(x,y,a,b) in enumerate(beds):
        poly=ring(x,y,a,b,44)
        p.prism('stone',poly,.021,.105)
        p.prism('earth',ring(x,y,a-.126,b-.13,44),.096,.167)
        if i==5:
            for j in range(116):
                X=x+rng.uniform(-1.,1.)*(a-.13)
                Y=y+rng.uniform(-.93,.93)*(b-.09)
                tone=('claret','claret','winery') if j%13 else ('fir','box','grass_dark')
                bulb(p,tone,X,Y,.195,.138,.126,.136,7,3,rng,.17)
                spray(p,(X,Y,.278),j*.516,tone,rng,12,.117)
            continue
        for j in range(round(3.1*(a+b))):
            t=j*2.3999563
            r=.87*rng.random()**.5
            X=x+(a-.16)*r*cos(t)
            Y=y+(b-.16)*r*sin(t)
            k=.328+.237*rng.random()
            tone=3 if j%3 else 1
            park.local(p,'shrub',X,Y,.157,t,k=k,conf=tone,mode='spec' if j%3==0 else 1)
        # Fill between samples with small broadleaf and grass clumps.
        for j in range(int(a*b*6)):
            t=j*2.3999563
            r=.925*rng.random()**.5
            X=x+(a-.079)*r*cos(t)
            Y=y+(b-.082)*r*sin(t)
            tones=('claret','winery','box') if i==0 and Y>y+1.3 else ('young','leaf','linden')
            bulb(p,tones,X,Y,.257,.523,.426,.162,5,3,rng,.199)
            spray(p,(X,Y,.369),t,tones,rng,6,.227)
    curve(p,.0,-18.64,7.226,4.912,0,2*pi,1.179,.486,334,0,.165,False,56)
    curve(p,.0,-18.64,5.849,3.59,pi*1.154,pi*1.832,1.065,.561,229,4,.163,False)
    for sign in (-1,1):
        curve(p,sign*16.74,-20.61,4.77,5.72,pi,pi*2,1.415,.523,
              168+sign,3,.156)
        curve(p,sign*16.74,-20.61,4.51,4.19,pi,pi*2,1.049,.572,
              191+sign,2,.151,False)
    for j,(X,Y,k) in enumerate([(-15.74,-21.4,1.02),(-14.58,-15.71,.867),(-4.83,-17.11,.766),
                                 (4.93,-16.41,.591),(-5.34,-25.5,.713),
                                 (15.41,-21.63,1.15),(14.13,-16.01,.893),(19.97,-30.7,1.2),
                                 (-8.734,-26.18,1.173),(-12.442,-27.93,1.196)]):
        p.cylinder('earth',X,Y,.031,.173,1.12,18)
        if j==4:
            for k0 in range(16):
                t=k0*pi/8
                park.local(p,'shrub',X+.834*cos(t),Y+.677*sin(t),.156,
                           t,k=.325,conf=k0%4,mode='spec')
        park.local(p,'tree',X,Y,.131,.314*j,k=k,conf=4 if j%3 else 2,mode='sapling')
        # Three angled stakes, cord and a horizontal three-sided brace.
        brace=[]
        for n in range(3):
            t=2*pi*n/3+j*.811
            p.tube('teak',(X+1.24*cos(t),Y+1.15*sin(t),.096),
                   (X+.143*cos(t),Y+.123*sin(t),2.14*k+.17),.046,.028,6)
            brace.append((X+.55*cos(t),Y+.55*sin(t)))
        p.path('cedar',brace,.06,.064,1.64*k+.159,True)
    for j,(x,y) in enumerate([(9.1,-18.4),(9.64,-19.6),(-10.4,-19.3),(-12.3,-20.03)]):
        park.local(p,'human',x,y,.03,1.23 if j%2 else -2.,conf=j+3)
    for sign in (-1,1):
        park.local(p,'bench',sign*21.46,-16.92,.042,sign*1.48)
        park.local(p,'bike',sign*21.62,-14.45,.042,sign*1.38)


def community(s,park):
    p=s.site('05_housing','community','一站式学生社区 | 双山墙与玻璃前厅',
             *CENTER,deg=-90,tags=(34,))
    for i in range(2):gable(s,p,park,i)
    lobby(s,p,park)
    garden=s.site('05_housing','community_garden','一站式学生社区 | 树阵、支架和曲线花境',
                  *CENTER,deg=-90,tags=(34,))
    planting(s,garden,park)
    # Gate canopy at the west edge of the court. Estimated from G12.
    gate=s.site('05_housing','community_gate','一站式学生社区 | 庭院门亭',514.4,493.46,
                deg=-90,tags=(34,))
    from pu_tower import courtgate
    courtgate(s,gate,park)
    gate.box('step',0,0,-.047,18.78,8.86,.191)
    gate.slab('walk',-3.77,-20.84,3.77,-4.22,-.164,.047)
    gate.slab('walk',-3.14,4.31,3.14,8.92,-.164,.046)
    for j in range(14):
        gate.box('stone',0.,-20.33+1.178*j,.047,7.47,.023,.008)
    s.avoid(gate,rect(0,0,19.03,6.93))
    for sign in (-1,1):
        lines=[]
        for i in range(28):
            x=sign*(4.69+.634*i)
            y=-6.02-2.17*cos(3.7*i/27+1.5*sign)
            lines.append(((x,y),(x,y-1.339-.371*sin(i/7))))
        strip(gate,lines,273+sign,.081,0,.411)
        lines=[(b,(b[0],b[1]-1.21)) for a,b in lines]
        strip(gate,lines,584+sign,.081,2,.363,seams=False)
        for j in range(3):
            x=sign*(6.86+j*5.3)
            y=-5.81-2.17*cos(3.7*(j*8+4)/27+1.5*sign)
            park.local(gate,'tree',x,y,.097,.512*j+sign,k=.744+j*.119,
                       conf=1+j%2,mode='sapling')
            for i in range(3):
                t=i*2*pi/3+j*.781
                gate.tube('teak',(x+1.21*cos(t),y+1.11*sin(t),.069),
                          (x+.135*cos(t),y+.121*sin(t),2.12),.046,.029,6)


def build(s,park):
    import pu_tower
    units=pu_tower.kit(s)
    s.meta['residences']=[
        pu_tower.pair(s,park,spec[1],spec[2],units)
        if spec[0]==26 and spec[1] in ('a','b') else tower(s,park,*spec)
        for spec in plan_rows()]
    # The asymmetric north-west base at Qin has no unambiguous independent
    # tower label. Keep the podium editable and low pending survey evidence.
    q=s.site('05_housing','dorm_27_a','勤园 | 北裙房',466,304,tags=(27,))
    for x,y,w,d in [(-19.,-.92,18.47,17.97),(4.04,1.16,27.54,14.032)]:
        block(q,x,y,w,d,0,3,3.41,'glass','cloud','graphite',1.31)
        hip(q,x,y,w,d,10.91,2.42,.74,detail=False)
        s.avoid(q,rect(x,y,w,d))
    community(s,park)
    import puyuan
    puyuan.build(s,park)
    from pu_frame import cameras
    cameras(s)
