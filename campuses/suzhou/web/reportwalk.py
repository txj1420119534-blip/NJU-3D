"""Nanyong auditorium routes and landings shared with the full step-free circuit."""
import report as r


def point(x,d,z=0.):
    return x,-d,z


def rear(sign):
    x=r.CX+sign*r.AISLE
    return [point(x,125.128,r.REAR),point(r.CX+sign*3.445,125.128,r.REAR),
            point(r.CX+sign*3.445,126.018,r.REAR)]


def lift_trip():
    """Enter from the ground-floor spine. Continue to both rear spaces, the
    front space and stage via the lower gallery. Lift commands change height."""
    a,b=rear(-1),rear(1)
    xy=lambda row:[p[:2] for p in row]
    enter=(-7.006,-r.LIFT_D)
    return [(1.31,-97.86),(1.31,-112.12),(8.16,-112.12),(8.16,-124.43),(-7.006,-124.43),enter,'report/B1',
            (-4.506,-r.LIFT_D),*xy(a),*xy(a[-2::-1]),*xy(b),*xy(b[-2::-1]),a[0][:2],
            (-4.506,-r.LIFT_D),enter,'report/B2',*xy(lower()[1:]),
            *xy(front()[1:]),*xy(front()[-2::-1]),*xy(ramp()[1:]),
            *xy(ramp()[-2::-1]),*xy(lower()[-2::-1]),'report/1',
            (-7.006,-124.43),(8.16,-124.43),(8.16,-112.12),(1.31,-112.12),(1.31,-97.86)]


def lower():
    return [point(x,d,r.FLOOR) for x,d in [
        (-7.006,r.LIFT_D),(-7.006,119.656),(-14.233,119.656),(-14.233,144.911),(-11.172,144.911)]]


def front():
    return [point(x,d,r.FLOOR) for x,d in [
        (-11.172,144.911),(-10.862,143.477),(-5.912,143.477),(-5.912,141.345)]]


def ramp():
    return [point(-11.172,144.911,r.FLOOR),point(-11.172,157.72,r.FLOOR),
            point(-6.54,157.72,r.FLOOR),point(6.54,157.72,r.STAGE),point(11.249,157.72,r.STAGE),
            point(11.249,150.739,r.STAGE),point(7.465,150.739,r.STAGE),
            point(7.096,149.318,r.STAGE),point(3.919,148.733,r.STAGE),point(.09,148.733,r.STAGE)]


def cases(track):
    out=[]
    def both(name,route,free=True):
        for suffix,points in [('',route),('_back',route[::-1])]:
            c=track('report_'+name+suffix,points)
            c['stepFree']=free
            out.append(c)
    def stop(name,route,contact,free=True):
        c=track('report_'+name,route,True,contact)
        c['stepFree']=free
        out.append(c)
    for side,label in [(-1,'west'),(1,'east')]:
        for key,w in [('inner',r.AISLE),('outer',r.SIDE)]:
            xx=r.CX+w*side
            path=[point(xx,125.118,r.REAR)]
            for a,b,z in r.treads():
                path.append(point(xx,(a+b)*.5,z))
            path.append(point(xx,143.283,r.FLOOR))
            both(label+'_'+key,path,False)
            stop(label+'_'+key+'_no_stairs',path,(xx,-r.FIRST-r.PITCH*.25,.467))
        both(label+'_door',[point(-6.971,r.LIFT_D,r.REAR),
                            point(-4.478,r.LIFT_D,r.REAR),*rear(-1)[:1],*rear(side)])
        xx=r.CX+side*8.439
        both(label+'_stage',[point(xx,143.187,r.FLOOR),point(xx,r.STAGE_D-1.522,r.FLOOR),
                             point(xx,r.STAGE_D,r.STAGE),point(xx,148.981,r.STAGE)],False)
    for k,d,z in [('back',125.07,r.REAR),('cross',r.CROSS,r.MID_Z),('front',143.234,r.FLOOR)]:
        both(k,[point(r.CX+side*r.SIDE,d,z) for side in (-1,1)])
    both('lower',lower()+front()[1:])
    both('ramp',lower()+ramp()[1:])
    a=r.STAIR_A
    b=r.STAIR_B
    run=r.STAIR_RUN
    flights=[point(8.16,112.12),point(8.16,r.LIFT_D),point(b+.018,r.LIFT_D),
             point(b-run,r.LIFT_D,r.REAR/2),point(a+run,r.LIFT_D,r.REAR/2),
             point(a,r.LIFT_D,r.REAR),point(-4.49,r.LIFT_D,r.REAR),*rear(-1)]
    both('foyer',flights,False)
    stop('landing',flights,(b-run/13,-r.LIFT_D,.487))
    stop('railing',[point(-5.12,r.LIFT_D),point(a+.321,r.LIFT_D)],(a,-r.LIFT_D,.542))
    stop('view_panel',[point(0,124.43),point(0,129.14)],(0.,-r.GALLERY,.627))
    stop('stage_face',[point(0,143.89,r.FLOOR),point(0,146.86,r.STAGE)],(0.,-r.STAGE_D,.362),False)
    stop('curtain',[point(8.789,151.558,r.STAGE),point(8.789,154.421,r.STAGE)],
         (8.789,-153.782,.463),False)
    return out
