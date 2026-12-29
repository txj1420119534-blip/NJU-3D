"""Basement walkway checks in the same contact mesh as the auditorium."""
import garage_frame as g
import report as r
from reportwalk import point,lower,ramp


def through():
    a,b=g.START,g.END
    return [point(8.66,86.22,-4.91),point(8.66,g.WALK,-4.91),point(6.,g.WALK,-4.91),
            point(b,g.WALK,-4.91),point(a,g.WALK,g.LEVEL),
            point(a-.935,g.WALK,g.LEVEL),point(a-.935,86.815,g.LEVEL),
            point(g.ROAD,86.815,g.LEVEL),point(g.ROAD,g.TOP,g.LEVEL),
            point(g.ROAD,g.BOTTOM,r.FLOOR),point(g.ROAD,119.656,r.FLOOR)]


def cases(track):
    out=[]
    def both(name,route):
        for suffix,points in [('',route),('_back',route[::-1])]:
            case=track('garage_'+name+suffix,points)
            case['stepFree']=True
            out.append(case)
    def base(x,d):
        return point(x,d,g.LEVEL)
    approach=[point(14.431,82.81,-4.91),point(14.431,84.11,-4.91),point(8.66,84.11,-4.91)]
    both('auditorium',approach+through()+lower()[3:]+ramp()[1:])
    both('vestibule',through()+lower()[:2][::-1])
    both('perimeter',[base(x,d) for x,d in [
        (-18.34,86.815),(-36.21,86.815),(-36.21,8.91),(53.84,8.91),
        (53.84,108.21),(-8.65,108.21),(-8.65,90.221),(-11.24,90.221)]])
    both('north',[base(-8.21,-6.67),base(-8.21,62.312),base(27.051,62.312),base(27.051,-6.59)])
    for i,d in enumerate((27.131,46.551)):
        both('transverse_'+str(i+1),[base(-36.21,d),base(53.93,d)])
    for name,p,q,contact in [
            ('vehicle',base(-29.749,25.372),base(-29.749,20.724),(-29.749,-23.053,.577)),
            ('edge',base(-16.731,91.713),base(-14.33,91.713),(g.ROAD-g.HATCH,-91.713,.65)),
            ('pillar',base(-24.322,67.9),base(-22.44,67.9),(-22.44,-67.9,.923)),
            ('shutter',base(-8.22,-5.51),base(-8.22,-10.117),(-8.22,-g.NORTH,1.067)),
            ('ramp',point(-3.86,g.WALK,-5.39),point(-3.86,g.WALK+1.54,-5.39),
                 (-3.86,-g.WALK-g.OPEN,.619))]:
        case=track('garage_stop_'+name,[p,q],True,contact)
        case['stepFree']=True
        out.append(case)
    return out
