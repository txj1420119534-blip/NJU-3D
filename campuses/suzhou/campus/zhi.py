"""Three L-shaped residences above a stepped public base at #22.

The A/B/C roofs use the two maps and the poses in survey/zhifit.py.
Window returns, equipment, internal section and finishes are interpretations.
"""
from math import atan2,cos,sin,pi,hypot
from civic import uv
from facade import local,glazed
from zhi_frame import (CENTER,origin,W,D,A,L,DECK,TOP,PAD,GLASS,H,BLANK,RED)

TITLES={'a':'甲','b':'乙','c':'丙'}
R=1.358
B=W-BLANK
GATE=B-1.587
FRONT=W*.5


def outline():
    return [(0.,0.),(W,0.),(W,D),(A,D),(A,L),(0.,L)]


def part(s,code,suffix,label,level=0):
    key=f'dorm_22_{code}'+('_'+suffix if suffix else '')
    return s.site('05_housing',key,'知园'+TITLES[code]+'栋 | '+label,
                  *uv(CENTER,*origin(code)),tags=(22,),level=level)


def wings(m,mat,x,y,z,Z):
    m.slab(mat,x,y,W-x,D-y,z,Z)
    m.slab(mat,x,D-y,A-x,L-y,z,Z)


def skew(m,p,q):
    angle=atan2(q[1]-p[1],q[0]-p[0])
    def box(mat,u,v,z,h,depth=.17,offset=0.):
        if v-u>.012:m.box(mat,*local(p,q,(u+v)*.5,offset),(z+h)*.5,v-u,depth,h-z,angle)
    return box


def panels(m,p,q,n,east=False):
    """FPV F30, F31 and F32. Alternate the two offsets of the deep screen.
    Divisions project beyond the glazing plane. Louvres stop at the sill.
    """
    box=skew(m,p,q)
    length=hypot(q[0]-p[0],q[1]-p[1])
    u,t0,drop,pitch,phase,recess=RED
    if not east:
        u=length/n
        t0=u*.55
    for level in range(6):
        z=DECK+level*H
        row=5-level
        mid=TOP-drop-row*pitch
        first,h=mid-.753,mid+.753
        box('steel',0.,length,z,first,.246,-.198)
        box('screen',0.,length,h,z+H+.013,.27,-.183)
        box('gunmetal',0.,length,first,h,.094,-.263)
        # Dark window runs are interrupted by single scarlet reveals.
        step=row%2
        start=t0+step*u*phase
        for i in range(-1,n+2):
            t=start+i*u
            centre=t-u*.048
            left=max(.07,centre-.381*u)
            right=min(length-.07,centre+.381*u)
            if right-left<.157:continue
            box('graphite' if (level+i)%3 else 'greyblue',left,right,first,h,.044,-.166)
            for j in (-1,0,1):
                b=centre+j*u*.178
                if left<b<right:box('anodized',b-.028,b+.028,first,h,.107,-.111)
            if left+.221<t<right-.221:
                box('scarlet' if east else 'gunmetal',t-.196,t+.196,first,h,.168,recess)
            box('alum',left,right,first-.057,first+.01,.276,-.026)
        for j in range(-1,n+2):
            centre=start+(j+.452)*u
            left=max(0,centre-u*.123)
            right=min(length,centre+u*.123)
            box('base',left,right,z-.079,z+H-.082,.314,-.006)
            box('dust',left+.037,right-.037,z+.05,z+H-.127,.023,.155)
            for delta in (-.156,.076):
                if left+.062<centre+delta<right-.107:
                    box('lintel',centre+delta,centre+delta+.04,h-.162,h-.123,.023,.176)
            count=3
            for side in (-1,1):
                for k in range(count):
                    t=centre+side*(.123+(k+.5)*.092)*u
                    a,b=max(.0,t-.039*u),min(length,t+.039*u)
                    if b-a<.047:continue
                    high=h+(1.611 if (step==1 and k<1) else 1.422)
                    # First and last storey use the same spacing, different ends.
                    box('alabaster',a,b,h+.016,high,.184,.094)
                    box('lightbrick',a,a+.022,h+.038,high,.129,.212)
                    box('ivory',a+.018,b,h+.018,h+.071,.154,.184)
        if not level:box('stone',0.,length,z,z+.156,.183,.042)
    number=round(length/.814)
    k=length/number
    for i in range(number):
        x=(i+.5)*k
        bar=(x-t0)/u-.452
        bar-=round(bar)
        mat='base' if abs(bar)<.128 else 'alabaster'
        t=TOP-.043
        box(mat,x-k*.447,x+k*.447,DECK+5*H+GLASS+.931,t,.163,.047)
        box('steel',x-k*.5,x-k*.455,DECK+5*H+GLASS+.93,t+.012,.206,-.012)
    box('stone',.0,length,TOP-.139,TOP,.212,-.106)


def screen(m,p,q,cells):
    """Unequal clusters of mineral tiles around the two inward-window returns."""
    box=skew(m,p,q)
    length=hypot(q[0]-p[0],q[1]-p[1])
    box('mist',.0,length,DECK,TOP,.283,-.151)
    for j in range(18):
        for i in range(cells):
            u=length*i/cells
            v=length*(i+1)/cells
            z=DECK+(TOP-DECK)/18*j
            h=(TOP-DECK)/18
            gray=((i==1 and j in (3,4,5,9,10,11)) or
                  (i==2 and j in (4,5,6,7,10)) or (i==3 and j in (7,8,10,11,12)) or
                  (i==0 and j<2) or (i==cells-1 and j==4))
            box('dust' if gray else 'terrazzo',u+.009,v-.009,z+.012,z+h-.011,.084,.022)


def cove(m):
    """Quarter-circle fillet in the inside corner of the L.
    The two short stair walls and the glass between them are distinct.
    """
    screen(m,(W,D),(B,D),6)
    screen(m,(A,L),(0.,L),7)
    e=L-1.327
    arc=[(A+R-R*sin(i*pi/20),D+R-R*cos(i*pi/20)) for i in range(11)]
    curve=[(B,D),*arc,(A,e)]
    # Upper ribbon, rounded edge and opaque skirt at each level.
    for k in range(6):
        z=DECK+H*k
        h=z+GLASS
        for j,(p,q) in enumerate(zip(curve,curve[1:])):
            if k or j:
                if j in (0,len(curve)-2):
                    glazed(m,p,q,z,h,bay=1.571,mat='graphite',metal='steel',cross=0,mull=.049)
                else:m.wall('graphite',p,q,z,h,.079,.012)
            else:
                glazed(m,(GATE-1.491,D),q,z,h,1.381,'clear','steel',cross=0)
                m.wall('steel',p,(GATE-1.491,D),h,h+.101,.198)
            m.wall('mist',p,q,h,z+H,.291,.013)
            m.wall('stone',p,q,h,h+.059,.342,.013)
        if k:m.wall('steel',(B,D),(B-.061,D),z,h,.244)
        m.slab('gunmetal',A-.345,e-.019,A+.036,L,z,z+H)
        m.slab('alabaster',A+.034,e+.298,A+.085,L-.148,z+.849,z+1.74)
    for p,q in zip(curve,curve[1:]):
        m.wall('ivory',p,q,DECK+6*H,TOP-.09,.286,.036)
    m.slab('ivory',A-.31,e,A,L,DECK+6*H,TOP)
    for t in (.21,.526,1.131):
        m.slab('iron',A-.011,L-t,A+.413,L-t+.138,DECK,TOP-2.593)
    for u in (B-.158,B+.297,A+1.782,A+2.293):
        base=DECK+GLASS if abs(u-B)<.6 else DECK
        m.slab('steel',u,D-.072,u+.094,D+.203,base,TOP-2.136)
    for u in (B+.153,A+2.656):
        m.slab('base',u,D-.056,u+.432,D+.096,TOP-3.492,TOP-.036)
    # The fillet is carried by a tapered infill at each slab edge.
    for i in range(1,7):
        z=DECK+i*H
        for p,q in zip(arc,arc[1:]):
            m.prism('slate',[(A-.114,D-.114),p,q],z-.163,z)


def roofing(m,details):
    # Set back the plant room and ventilators below the parapet sightline.
    z=DECK+6*H
    wings(m,'tar',.026,.031,z-.137,z+.016)
    loop=outline()
    for p,q in zip(loop,loop[1:]+loop[:1]):
        box=skew(m,p,q)
        u=hypot(q[0]-p[0],q[1]-p[1])
        box('stone',0,u,z-.015,TOP-.083,.088,-.232)
        box('alabaster',0,u,TOP-.153,TOP,.397,-.1985)
    m.slab('white',1.123,2.071,7.412,8.438,z,TOP+.271)
    m.slab('roof',.95,1.902,7.54,8.593,TOP+.244,TOP+.434)
    m.slab('steel',1.275,2.181,7.153,8.331,TOP+.421,TOP+.503)
    m.slab('mist',8.275,11.137,13.792,13.512,z,z+.523)
    for i in range(4):
        x=8.948+i*1.361
        details.box('ivory',x,12.265,z+.963,1.128,1.976,.882)
        for c in (-1,1):
            details.cylinder('slate',x,12.265+.459*c,z+1.389,z+1.456,.434,14)
            for j in range(8):
                t=.387*(j-3.5)/3.5
                details.box('steel',x+t,12.265+.459*c,z+1.47,.027,
                            2*(.424**2-t*t)**.5,.032)
    for i in range(3):
        y=20.718+i*3.657
        details.box('iron',1.474,y,z+.426,.29,.334,.836)
        details.box('alum',2.117,y,z+.841,1.526,.272,.236)
    for x,y in ((4.21,24.783),(9.421,15.762),(17.891,5.486)):
        m.cylinder('base',x,y,z,TOP+.116,.28,10)
        m.cylinder('steel',x,y,TOP+.104,TOP+.213,.391,10)


# Link between public ground lobby and the elevated garden.
LOW,U=4.013,2.061
STAIR=9.738
STAIRS=13
RUN=STAIRS*.32
END=STAIR+RUN
MID=END+2.033
HALF=(DECK-PAD)*.5
EDGES=(.998,5.078)


def circulation(m):
    wings(m,'walk',.078,.041,PAD-.256,PAD)
    l,r=EDGES
    for x,y,X,Y in ((.042,.025,W-.042,STAIR),
                    (.042,STAIR,l,MID),(r,STAIR,W-.042,MID),
                    (.042,MID,W-.042,D),(.042,D,A-.051,L-.05)):
        m.slab('walk',x,y,X,Y,DECK-.227,DECK)
    m.slab('alum',GATE-1.44,D-.088,GATE+1.44,D+.086,DECK-.04,DECK+.003)
    m.stair('step',LOW,STAIR,PAD,RUN,1.863,HALF,STAIRS,pi/2,'mist',.226)
    m.slab('walk',l,END,r,MID,PAD+HALF-.209,PAD+HALF)
    m.stair('step',U,END,PAD+HALF,RUN,1.863,HALF,STAIRS,-pi/2,'mist',.226)
    for x,start,end in ((LOW,PAD,PAD+HALF),(U,DECK,PAD+HALF)):
        for s in (-1,1):
            u=x+s*.91
            m.rail((u,STAIR,start+.064),(u,END,end+.064),1.014,1.063,'iron')
        m.beam('limestone',(x,STAIR,start-.24),(x,END,end-.24),1.81,.162)
    for side in (l,r):
        m.rail((side,STAIR,DECK),(side,MID,DECK),1.161,1.03)
        m.rail((side,END,PAD+HALF),(side,MID,PAD+HALF),1.041,.825)
    m.rail((l,MID,PAD+HALF),(r,MID,PAD+HALF),1.041,1.026)
    m.rail((r,STAIR,DECK),((l+r)*.5,STAIR,DECK),1.159,1.018)
    m.rail((l,MID,DECK),(r,MID,DECK),1.159,1.01)
    for x in (l+.12,r-.133):
        for y in (END+.208,MID-.178):
            m.box('alabaster',x,y,PAD+HALF*.5,.24,.27,HALF)
    for level in range(1,6):
        z=DECK+H*level
        wings(m,'slate',.097,.179,z-.179,z)
        # Private storeys are closed placeholders behind the return walls.
        m.slab('inside',1.081,1.201,W-1.08,D-1.541,z-.03,z+H-.062)
        m.slab('inside',1.081,D-1.841,A-1.025,L-.914,z-.013,z+H-.062)
    # Alternating light and acoustic ceiling panels over the common rooms.
    for z0,z1 in [(PAD,DECK-.23),(DECK,DECK+H-.184)]:
        for x in (7.091,16.124):
            for y in (4.182,11.631,17.654):
                m.box('alabaster',x,y,(z0+z1)*.5,.447,.529,z1-z0+.04)
                m.box('base',x,y,z0+.098,.498,.581,.189)
        for x in (6.11,10.807,14.75,19.475):
            for j in range(5):
                y=2.137+j*4.124
                m.box('stone',x,y,z1-.087,.622,2.358,.172)
                m.box('opal',x,y,z1-.18,.147,2.167,.044)
        for j in range(11):
            m.box('oak',8.923+j*.138,6.378,z0+.498,.107,.882,.984)
        m.box('white',9.612,6.378,z0+1.018,1.734,.956,.09)
        # A run of lockers against the west wall, out of the stair traffic.
        m.slab('slate',.603,2.114,1.426,7.972,z0,z0+2.284)
        for k in range(8):
            for i in range(4):
                y,z=2.481+.729*k,z0+.341+i*.535
                m.box('grey_tile' if (i+k)%4 else 'ochre',1.45,y,z,.044,.705,.506)
                m.box('alum',1.481,y-.254,z,.043,.042,.151)


def lobby(m):
    top=DECK-.211
    # Offset the entrance walls under the bright facade of the upper storeys.
    for y,u in ((.712,FRONT),(D-.687,GATE)):
        x0=.54 if y<1 else A-.256
        for x,X in [(x0,u-1.665),(u+1.665,W-.492)]:
            glazed(m,(x,y),(X,y),PAD,top,bay=1.378,mat='clear',metal='steel',cross=1)
        glazed(m,(u-1.662,y),(u+1.662,y),PAD+2.841,top,bay=1.194,mat='jade',metal='steel')
        m.box('slate',u,y,PAD+2.811,3.523,.517,.218)
        for j in (-1,1):
            a=u+j*1.641
            m.box('charcoal',a,y,PAD+1.493,.195,.378,2.986)
            m.box('steel',a,y,PAD+.25,.26,.448,.478)
        if y<1:
            m.slab('anodized',u-4.473,-2.431,u+4.473,y+.212,3.175,3.401)
            for j in range(24):
                m.box('cedar',u-4.218+j*.365,-.825,3.115,.327,3.191,.118)
            for j in (-1,1):
                m.box('steel',u+j*3.883,-1.989,1.649,.143,.142,3.192)
                m.box('opal',u+j*2.584,-1.081,3.043,.071,1.841,.047)
            m.slab('step',u-4.806,-4.314,u+4.806,y+.343,-.147,PAD-.003)
        else:
            m.slab('step',u-2.557,y-.235,u+2.557,D+2.338,-.147,PAD-.006)
    for x,y,Z in ((W-.492,.709,D-.687),(.54,.709,L-.549),(A-.256,D-.687,L-.549)):
        glazed(m,(x,y),(x,Z),PAD,top,bay=1.721,mat='jade',metal='steel')
    glazed(m,(.54,L-.549),(A-.256,L-.549),PAD,top,1.661,'graphite','steel')
    for i in range(5):
        x=1.027+i*(W-2.06)/4
        for y in (.461,D-.444):
            if abs(x-(FRONT if y<1 else GATE))<2.473:continue
            m.box('alabaster',x,y,.5*(PAD+top),.685,.698,top-PAD+.038)
    for j in range(3):
        m.box('mist',W-.264,6.141+4.656*j,.5*(PAD+top),.497,.682,top-PAD+.017)


def build(s,park):
    from residence_sets import record
    for code,letter in TITLES.items():
        with record(s,22,code,letter):
            m=part(s,code,'','外墙与转角窗')
            a,b,c,d,e,f=outline()
            panels(m,a,b,3)
            panels(m,b,c,3,True)
            panels(m,f,a,4)
            cove(m)
            roofing(m,part(s,code,'plant','屋面设备',1))
            lobby(m)
            circulation(part(s,code,'inside','两层公共门厅与折梯'))
            s.avoid(m,outline())
    s.meta['zhi']=dict(origins={c:origin(c) for c in TITLES},profile=outline(),
                       deck=DECK,top=TOP,datum=PAD)
    import zhi_garden
    zhi_garden.build(s,park)
