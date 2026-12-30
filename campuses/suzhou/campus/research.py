"""Academic rings, lecture fan, public research platforms and lab courtyards."""
from geometry import rect
from facade import block,hip


def shade_bank(p,x,y,z,w,d,n=8,axis=False):
    """Saw-tooth louvres, trusses and plenum. Preserve the roof silhouette."""
    p.box('slate',x,y,z+.186,w,d,.31)
    for i in (-1,1):
        if not axis:
            p.box('cloud',x,y+i*(d/2-.2),z+.824,w,.31,1.57)
        else:p.box('cloud',x+i*(w/2-.2),y,z+.824,.31,d,1.57)
    for j in range(n):
        t=(j+.5)/n-.5
        if axis:
            p.box('alum',x,y+t*d,z+1.057,w-.41,.45,1.94)
            p.box('pearl',x,y+t*d,z+1.996,w-.44,.66,.17)
        else:
            p.box('alum',x+t*w,y,z+1.057,.45,d-.41,1.94)
            p.box('pearl',x+t*w,y,z+1.996,.66,d-.44,.17)
    for i in (-1,0,1):
        if not axis:p.box('steel',x,y+i*d*.431,z+1.94,w+.42,.183,.21)
        else:p.box('steel',x+i*w*.431,y,z+1.94,.183,d+.42,.21)


def public_platforms(s,park):
    import platforms
    platforms.build(s,park)
    # Dining hall overlooks the lake.
    p=s.site('04_science','canteen_19','十九食堂 | 丽泽湖西岸',570,848,tags=(39,))
    s.avoid(p,rect(0,0,33,55))
    block(p,0,0,27.36,47.,0,3,4.57,'glass','stone','bronze',2.3)
    for i in (-1,1):
        p.box('cloud',0,i*23.,13.91,32.2,3.26,.44)
        for j in range(19):
            p.box('teak',14.47*i,-23+j*2.52,6.94,.74,.171,13.69)
    hip(p,0,0,29.37,48.75,14.36,1.31,2.1,'roof',False)


def labs_south(s,park):
    import four_frame
    four_frame.views(s)
    import three_frame
    three_frame.views(s)
    import three
    three.build(s,park)
    import four
    four.build(s)
    import ring_frame,ring_ramps,ring_garden
    ring_frame.views(s)
    ring_ramps.build(s)
    ring_garden.build(s)


def labs_north(s,park):
    import quad_one,two
    quad_one.build(s,park)
    two.build(s,park)


def teaching(s,park):
    import teaching as school
    school.build(s,park)


def build(s,park):
    public_platforms(s,park)
    labs_south(s,park)
    labs_north(s,park)
    teaching(s,park)
