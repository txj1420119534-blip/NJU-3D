"""Academic rings, lecture fan, public research platforms and lab courtyards."""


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
    import dining_frame
    dining_frame.views(s)
    import dining_ribbons,dining_hall,dining_roof,dining_walk
    from dining_frame import AX,point,ENTRY,Y,GROUND,LEVELS
    s.meta['refectory']=dict(anchor=(*point(ENTRY,Y+1.855,GROUND),AX),levels=LEVELS,
                             source='G07 + V125. Access and interiors inferred.')
    dining_ribbons.build(s)
    dining_hall.build(s)
    dining_roof.build(s)
    dining_walk.build(s,park)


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
