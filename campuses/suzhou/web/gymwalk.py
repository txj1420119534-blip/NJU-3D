"""Gym doors in the collision mesh, in both directions."""
from geometry import AXIS,rotate
from gym_frame import point
from gym_shell import curtain


def cases(track,keys):
    out=[]
    def P(x,y,z=.034):
        X,Y,Z=point(x,y,z)
        return *rotate(X,Y,-AXIS),Z
    def go(name,points):
        pts=[P(*pt) for pt in points]
        for suffix,row in [('',pts),('_back',pts[::-1])]:
            case=track('gym_'+name+suffix,row)
            case['stepFree']=True
            out.append(case)
    def barrier(name,start,end,contact,r=.89):
        out.append(track('gym_stop_'+name,[P(*start),P(*end)],True,(*P(*contact)[:2],r)))
    for i,y in enumerate([-8.7,0.,8.7]):
        go('door'+str(i),[(-56.46,y),(-45.16,y)])
    go('glass',[(-41.21,-67.29),(-34.23,-65.17),(-29.52,-63.79),(-29.51,-56.)])
    go('canopy',[(-29.023,-76.),(-29.03,-69.73),(-28.625,-66.71),(-29.59,-63.24),(-29.52,-56.)])
    go('lobby',[(-41.21,-67.29),(-34.23,-65.17),(-29.23,-65.87),(-29.03,-69.73),(-29.19,-76.)])
    for i,y in enumerate([-6.,6.]):
        go('east'+str(i),[(22.017,y),(30.182,y)])
    barrier('pane',(-55.,4.13),(-47.,4.13),(-51.327,4.13))
    barrier('screen',(-25.,-64.46),(-25.,-55.),(-25.,-60.87))
    x,y,_=curtain(24.7,1.12)
    barrier('red',(x-3.,y),(x+3.,y),(x,y),1.23)
    return out
