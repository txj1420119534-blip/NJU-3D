"""Entrances, tram canopies and public pavilions. No copied insignia."""
from math import pi,cos,sin
from geometry import lerp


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


def gate(s,park,id,u,v,angle,half):
    if id==48:
        import north_gate
        return north_gate.build(s,park)
    if id==46:
        import south_gate
        return south_gate.build(s,park)
    from flanks import build as side
    side(s,park,id,u,v,angle,half)


def build(s,park):
    from tram_stop import station
    gate(s,park,45,1309,988,-8,13.4)
    gate(s,park,46,424,1036,0,30.8)
    gate(s,park,47,189,577,-90,11.3)
    gate(s,park,48,417,184,180,10.6)
    station(s,park,49,253,1074,-2.)
    station(s,park,50,978,280,30.8)
    from tram_frame import views
    views(s)
    import side_frame
    side_frame.views(s)
