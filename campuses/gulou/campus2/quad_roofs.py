"""Metric bent roof profiles, tiled caps, ventilators and attic tie beams."""

from math import ceil


def roof(g, x0, y0, half, span, base, high, *, turn=False, dorm=False, vents=(), through=False):
    """Local ridge along X. Lateral wings rotate the same logic 90 degrees."""
    def pt(x,y,z):
        return (x0-y, y0+x,z) if turn else (x0+x,y0+y,z)
    def box(key,x,y,z,w,d,h):
        g.box(key,*pt(x,y,z),d if turn else w,w if turn else d,h)
    def rod(key,a,b,r,n=5):
        g.rod(key,pt(*a),pt(*b),r,n=n)

    over = .5 if dorm else 1.20
    width = span+over
    edge = half+(0 if through else over)
    inset = .27 if dorm else 3.1

    def profile(x, t):
        kick = max(0, (abs(x)-edge+3.3)/3.3)**2 if not through else 0
        rise = high*(.546*t+.454*t*t)
        return base+rise+kick*(.32 if dorm else .85)*(1-t)**2

    for s in (-1,1):
        # Finish each longitudinal rib at the roof ridge. At the short ends of a
        # hipped gable the skirt transitions to a short, vertical tympanum.
        cap = edge-inset
        def corner(x,t):
            limit = edge-inset*min(1,t*3)
            xx = max(-limit,min(limit,x))
            return (xx, s*width*(1-t),profile(xx,t))
        count = ceil(edge/.76)
        for j in range(6):
            t,u = j/6,(j+1)/6
            extent = edge-inset*min(1,t*3)
            extent2 = edge-inset*min(1,u*3)
            for i in range(-count,count):
                p = [corner(i*extent/count,t),corner((i+1)*extent/count,t),
                     corner((i+1)*extent2/count,u),corner(i*extent2/count,u)]
                if s>0:
                    p.reverse()
                g.face('slate',[pt(*v) for v in p])
                g.face('wood',[pt(a,b,c-.109) for a,b,c in reversed(p)])
                if not j:
                    a,b = corner(i*extent/count,t),corner((i+1)*extent/count,t)
                    rod('ridge',a,b,.124,7)
                    rod('wood',(a[0],a[1],a[2]-.21),(b[0],b[1],b[2]-.21),.147)
            for i in range(-int(extent2/.224),int(extent2/.224)+1):
                x = i*.224
                rod('ridge',corner(x,t),corner(x,u),.047,4)
            for i in range(-int(extent2/1.07), int(extent2/1.07)+1):
                x = i*1.07
                rod('floor',(x,s*width*(1-t),profile(x,t)-.204),
                    (x,s*width*(1-u),profile(x,u)-.204),.121,4)
            if through:
                continue
            for side in (-1,1):
                a,b = corner(side*extent,t),corner(side*extent2,u)
                rod('ridge',a,b,.16,8)
                # Draw the short gable face down to the top of the masonry.
                if j>=2 or dorm:
                    q = [a,b,(b[0],b[1],base-.12),(a[0],a[1],base-.12)]
                    g.face('brick' if dorm else 'lime',[pt(*v) for v in q])
                if j<2 and not dorm:
                    a1=(a[0],0,base+high*(.546*t+.454*t*t)+.09)
                    b1=(b[0],0,base+high*(.546*u+.454*u*u)+.09)
                    g.face('slate',[pt(*v) for v in (a,a1,b1,b)])
        if not through:
            if dorm:
                box('carve',s*(cap+.05),0,base+2.51, .14,2.28,.13)
                box('reflection',s*(cap+.04),0,base+1.73,.15,1.93,1.4)
                for k in range(-3,4):
                    box('rail',s*(cap+.13),.312*k,base+1.73,.115,.055,1.44)
            else:
                for k in range(-2,3):
                    box('red',s*(cap+.058),k*1.23,base+2.58,.11,1.065,.85)
                    for j in range(5):
                        box('rail',s*(cap+.139),k*1.23,base+2.24+.17*j,.092,1.083,.05)
    rod('ridge',(-cap-.15,0,base+high),(cap+.15,0,base+high),.184,8)
    for s in (-1,1):
        if not through:
            rod('ridge',(s*(cap-.85),0,base+high),(s*(cap+.17),0,base+high+.38),.146)
    for x in vents:
        box('brick',x,0,base+high-.49,1.49,1.49,2.04)
        box('stone',x,0,base+high+.52,1.71,1.71,.15)
        for i in range(5):
            box('wood',x,0,base+high+.63+i*.122,1.34,1.34,.076)
        for s in (-1,1):
            for j in (-1,1):
                box('stone',x+s*.69,j*.69,base+high+.902,.094,.094,.82)
        for i in range(5):
            box('ridge',x,0,base+high+1.25+.118*i,2.31-.41*i,2.31-.41*i,.121)
        rod('ridge',(x,0,base+high+1.82),(x,0,base+high+2.16),.127)
    for i in range(-int((cap-.7)/3.61),int((cap-.7)/3.61)+1):
        x=i*3.61
        mat='panel' if dorm else 'cream'
        e=span*(.38 if dorm else .48)
        h=profile(x,1-e/width)-.47
        tie=base+high*(.438 if dorm else .364)
        box(mat,x,0,tie,.17,2*e,.17)
        for s in (-1,1):
            # Set the shorter dorm trusses into the wall plate to clear the concave tile skin.
            bearing = base+(-.08 if dorm else .18)
            rod(mat,(x,s*(span-.02),bearing),(x,s*e,h),.128,4)
            rod(mat,(x,s*e,h), (x,0,base+high-.48),.142,4)
            rod(mat,(x,s*e*.51,tie),(x,s*e*.51,profile(x,1-e*.51/width)-.5),.091,4)
