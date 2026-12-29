"""Entrances, tram canopies and public pavilions. No copied insignia."""
from math import pi,cos,sin
from geometry import wing,rect,rotate,mapxy,GRID,lerp
from facade import glazed,hip


def pavilion(p,x,y,z,r,n=6,angle=0,openings=(1,4)):
    """Each opening is one bay between posts. The plinth shares their phase."""
    def ring(R):
        return [(x+R*cos(angle+i*2*pi/n),y+R*sin(angle+i*2*pi/n)) for i in range(n)]
    for mat,R,lo,hi in [('step',r+.6,-.341,.09),('slate',r+.36,.09,.24),
                        ('cedar',r+.27,.24,.31)]:
        p.prism(mat,ring(R),z+lo,z+hi)
    centre=(x,y,z+5.82)
    for j,(ab,cd) in enumerate(zip(ring(r-.18),ring(r-.18)[1:]+ring(r-.18)[:1])):
        a,b=ring(r+.87)[j],ring(r+.87)[(j+1)%n]
        A,B=(*a,z+3.92),(*b,z+3.92)
        p.cylinder('redwood',*ab,z+.25,z+3.84,.144,12)
        for mat,lo,hi,w in [('slate',.31,.44,.26),('base',.44,.56,.211),
                            ('teak',3.23,3.38,.23),('redwood',3.38,3.76,.313)]:
            p.cylinder(mat,*ab,z+lo,z+hi,w,10)
        p.beam('teak',(*ab,z+3.53),(*cd,z+3.53),.28,.275)
        p.beam('teak',(*a,z+3.76),(*b,z+3.76),.27,.206)
        p.beam('redwood',(*a,z+3.88),(*b,z+3.88),.26,.095)
        p.poly('tile',[A,B,centre])
        p.poly('cedar',[(*b,z+3.83),(*a,z+3.83),(x,y,z+5.73)])
        p.beam('roof',A,centre,.19)
        p.beam('teak',(*ab,z+3.52),(x,y,z+5.17),.174)
        # Rafters, ridge caps and diagonal braces, seen from the stair.
        for k in range(1,15):
            U,V=lerp(a,b,k/15)
            X,Y=lerp((U,V),(x,y),.807)
            p.beam('teak',(U,V,z+3.763),(X,Y,z+5.28),.064,.083)
            p.tube('roof',(U,V,z+3.936),(X,Y,z+5.462),.048,.021,5)
        for u,v in [(ab,cd),(cd,ab)]:
            p.beam('redwood',(*u,z+2.67),(*lerp(u,v,.179),z+3.46),.16,.174)
        if j in openings:continue
        for h,w,d in [(.74,.46,.085),(.43,.094,.08),(1.27,.147,.103)]:
            p.beam('teak',(*ab,z+h),(*cd,z+h),w,d)
        for k in range(1,14):
            U,V=lerp(ab,cd,k/14)
            p.box('redwood',U,V,z+.849,.057,.057,.806)
        for k in (.18,.82):
            U,V=lerp(ab,cd,k)
            p.box('teak',U,V,z+.528,.168,.31,.423)
    p.cylinder('charcoal',x,y,z+5.61,z+6.13,.177,9)
    p.cylinder('redwood',x,y,z+4.99,z+5.59,.459,12)
    p.cylinder('light',x,y,z+4.93,z+5.01,.317,12)


def booth(p,x,y,w=5.72,d=6.1,high=3.3,roof='roof'):
    p.box('base',x,y,.38,w,d,.78)
    for a,b in zip(rect(x,y,w,d),rect(x,y,w,d)[1:]+rect(x,y,w,d)[:1]):
        glazed(p,a,b,.77,high-.19,1.21,'jade','charcoal',cross=1)
    p.box('lightbrick',x,y,high-.11,w+.24,d+.24,.29)
    hip(p,x,y,w,d,high+.33,1.11,1.,roof,detail=True)
    for j in (-1,1):
        for i in (-1,1):p.box('bluebrick',x+i*w/2,y+j*d/2,1.65,.31,.31,3.31)


def gate(s,park,id,u,v,angle,half):
    p=s.site('10_places','gate_'+str(id),{45:'东南门',46:'南门',47:'西门',48:'北门'}[id],u,v,deg=angle,tags=(id,))
    p.box('step',0,0,-.054,half*2+15.,12.65,.14)
    p.box('asphalt',0,0,.023,half*2-5.7,14.11,.045)
    for side in (-1,1):
        x=side*half
        booth(p,x,0,w=7.96 if id==46 else 4.2,d=5.98)
        p.box('cloud',x-side*1.5,-.3,3.81,11.3,6.83,.21)
        for j in (-1,1):p.box('steel',x-6.44*side,j*2.45,1.9,.169,.168,3.78)
        for j in range(5):
            p.cylinder('iron',x+side*(3.66+j*.93),-2.88,.01,.79,.107,10)
            p.cylinder('pearl',x+side*(3.66+j*.93),-2.88,.61,.694,.116,10)
        p.box('base',x-side*4.31,-2.47,.573,.48,.38,1.09)
        p.box('scarlet',x-side*4.51,-2.47,.891,.33,.401,.24)
        # Raised traffic barrier with independent hinge support.
        p.beam('line',(x-side*4.31,-2.47,.94),(x-side*4.93,-2.47,3.54),.112,.125)
        park.local(p,'human',x-4.9*side,1.21,.057,-1.3)
    p.box('stone',0,-1.,.131,min(8.,half*.56),5.48,.21)
    p.box('fern',0,-1.,.27,min(7.7,half*.52),5.13,.067)
    p.box('slate',0,-2.61,.767,min(6.53,half*.44),.37,1.22)
    s.avoid(p,rect(0,0,half*2+19,17))


def station(s,park,id,u,v,angle):
    p=s.site('10_places','tram_'+str(id),'有轨电车站台 '+str(id-48),u,v,deg=angle,tags=(id,))
    p.box('step',0,0,.094,42.53,4.43,.334)
    for sign in (-1,1):
        p.box('ochre',0,sign*1.94,.264,41.7,.21,.019)
        p.box('steel',0,sign*1.77,3.31,34.67,.16,.21)
        p.box('alum',0,sign*1.06,3.54,34.48,2.13,.18)
    for j in range(8):
        x=-15.05+4.32*j
        p.box('steel',x,0,1.78,.22,.24,3.11)
        p.box('steel',x,0,3.3,.14,3.45,.17)
        if j in (1,3,6):park.local(p,'bench',x+.41,.61,.262,pi)
    for j in range(4):
        park.local(p,'human',-11.9+j*6.82,1.13,.26,1.82)
    s.avoid(p,rect(0,0,47.,9.))


def build(s,park):
    p=s.east('east_gate','东门 | 门岗与分车岛',tags=(44,))
    for side in (-1,1):
        y=48+side*22
        booth(p,44.83,y,7.1,3.06,3.39)
        for j in range(6):
            p.box('slate',52.61+1.22*j,y,.453,.28,.32,.93)
            p.box('line',52.61+1.22*j,y,.761,.32,.36,.142)
    gate(s,park,45,1309,988,-8,13.4)
    gate(s,park,46,424,1036,0,30.8)
    gate(s,park,47,189,577,-90,11.3)
    gate(s,park,48,417,184,180,10.6)
    station(s,park,49,253,1074,-2.)
    station(s,park,50,978,280,30.8)
