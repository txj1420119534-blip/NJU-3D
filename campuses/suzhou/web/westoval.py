"""West track. Test the 36.8 m measuring line and outermost lane centre."""
from geometry import AXIS,rotate,arc
from math import pi
from civic import xyz
from west_track_frame import FIELD,GOALS,POLES,SEMI


def cases(track):
    out=[]
    def at(x,y):
        return *rotate(*xyz(FIELD,x,y,0.)[:2],-AXIS),-.038
    def both(key,row):
        for suffix,pts in (('',row),('_back',row[::-1])):
            v=track('lap_'+key+suffix,[at(*p) for p in pts])
            v['stepFree']=True
            out.append(v)
    for key,r in [('inner',36.8),('outer',45.65)]:
        row=arc(0.,SEMI,r,r,0,pi,256)+arc(0.,-SEMI,r,r,pi,2*pi,256)
        both(key,row+row[:1])
    for i in (0,7):
        x=-(37.135+i*1.22)
        both('straight_'+str(i),[(x,-41.708),(x,68.292),(x,72.11)])
    both('east',[(52.436,-41.833),(52.436,42.042)])
    both('street',[(60.011,-76.532),(60.011,78.34)])
    from dining import CENTRE
    from geometry import SCALE
    from west_court_frame import HOOP_GATE,DOORS,SPAN,NET
    from stand_frame import DX
    u=DOORS[3]+SPAN/2-DX
    v=HOOP_GATE[2]+SPAN/2-DX
    d=(FIELD[1]-CENTRE[1])*SCALE
    both('all',[(u,NET+13.072),(u,-90.285),(48.61,-90.285),(48.61,d),
                (60.011,d),(60.011,94.521),(v,94.521),(v,118.67)])
    for j,(x,y) in enumerate(GOALS):
        sign=1. if x>0 else -1.
        out.append(track('lap_stop_goal_'+str(j),[at(x-1.724*sign,y),at(x+2.719*sign,y)],
                         True,(*at(x+.835*sign,y)[:2],.781)))
    for j,(x,y) in enumerate(POLES):
        out.append(track('lap_stop_mast_'+str(j),[at(x,y-2.141),at(x,y+2.165)],
                         True,(*at(x,y)[:2],.713)))
    return out
