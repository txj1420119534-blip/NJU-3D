"""Run through deck, dry perimeter, side access and link to #30 both ways."""
from geometry import AXIS,rotate
from aquatic_frame import deckworld,CX,CY,FLOOR,HATCH,NENTRY


def cases(track):
    def loc(x,y,z=FLOOR):
        return *rotate(*deckworld(x,y),-AXIS),z
    def go(name,points):
        route=[loc(*p) for p in points]
        for suffix,row in [('',route),('_back',route[::-1])]:
            case=track('pool_'+name+suffix,row)
            case['stepFree']=True
            out.append(case)
    def stop(name,a,b,hit,r=.79):
        out.append(track('pool_stop_'+name,[loc(*a),loc(*b)],True,(*loc(*hit)[:2],r)))
    out=[]
    go('loop',[(0.,-15.),(28.,-15.),(28.,15.),(-28.,15.),(-28.,-15.),(0.,-15.)])
    go('lobby',[(0.,-37.409,.026),(0.,-14.81)])
    go('bridge',[(-29.52-CX,-56.-CY),(-29.59-CX,-63.24-CY),
        (-28.625-CX,-66.71-CY),(-29.03-CX,-69.73-CY),(-29.03-CX,-75.12-CY),
        (-32.69,19.811),(-31.16,19.83),(NENTRY,19.772),(NENTRY,14.871),
        (-27.91,13.74),(-27.91,0.)])
    go('ends',[(47.,HATCH),(28.,HATCH),(28.,-16.),(-28.,-16.),(-28.,HATCH),(-47.,HATCH)])
    go('north',[(49.77,20.62),(-29.41,20.62),(-29.41,15.16)])
    go('west',[(-65.,HATCH),(-43.,HATCH),(-28.,HATCH)])
    go('east',[(52.74,HATCH),(41.,HATCH),(28.,HATCH)])
    for i,sign in enumerate([-1.,1.]):
        go('fan'+str(i),[(sign*40.,HATCH),(sign*40.,-17.362),
           (sign*34.453,-17.362),(sign*34.453,-21.553),
           (sign*31.68,-23.56),(sign*24.37,-26.116),(sign*17.175,-26.),
           (sign*10.14,-24.43),(0.,-24.449)])
        stop(f'column_{i}',(sign*40.,-20.293),(sign*35.,-20.293),
             (sign*37.361,-20.293))
    for i,x in enumerate([-15.96,2.178,21.67]):
        for j,sign in enumerate([-1,1]):
            stop(f'side_{i}_{j}',(x,sign*15.),(x,sign*11.),(x,sign*12.5))
    stop('far',(28.83,-7.01),(23.806,-7.01),(25.,-7.01))
    stop('block',(-28.61,1.25),(-23.78,1.25),(-25.87,1.25))
    stop('pane',(5.304,15.),(5.304,20.),(5.304,18.47))
    return out
