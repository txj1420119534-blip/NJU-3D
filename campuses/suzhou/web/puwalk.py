"""Public paths only. Walk both lobbies, their courts and the links to #34."""
from geometry import AXIS,rotate
from civic import xyz
from pu_frame import W,YI,JIA,ORIGIN,GROUND
from pu_tower import CORE,REAR,DEPTH


def cases(track):
    routes=[]
    def v(x,y,z=0.):
        return *rotate(*xyz(ORIGIN,x,y,z)[:2],-AXIS),z
    def both(k,p):
        for key,path in ((k,p),(k+'_back',p[::-1])):
            case=track('pu_'+key,[v(*q) for q in path])
            case['stepFree']=True
            routes.append(case)
    def stop(key,p,q,end,tol=.75):
        routes.append(track('pu_stop_'+key,[v(*p),v(*q)],True,(*v(*end)[:2],tol)))
    x=W+CORE
    for name,y in [('A',JIA),('B',YI)]:
        entrance=[(x,y-5.271),(x,y+1.745),(x,y+REAR-.874),(x,y+DEPTH+1.36)]
        both(name+'_foyer',entrance)
        both(name+'_courtyard',[(x,y+14.81),(x,y+24.726),(x+20.36,y+24.726)])
        both(name+'_bench',[(x,y+4.39),(x-2.181,y+5.977),(x-2.326,y+11.916),(x,y+13.426)])
        stop(name+'_desk',(x,y+7.466),(x+5.1,y+7.466),(x+2.382,y+7.466))
        stop(name+'_pier',(x+4.322,y-5.15),(x+4.322,y-.83),(x+4.322,y-3.86))
        stop(name+'_glass',(x-2.917,y-1.02),(x-2.917,y+2.91),(x-2.917,y+1.024))
    both('from_gate',[(301.,-46.87),(294.12,-46.87),(285.17,-45.10),(276.95,-41.12),
                      (258.66,-39.63),(x,-39.23),(x,JIA+3.74)])
    both('link',[(x,JIA+12.758),(x,JIA+DEPTH+1.31),(x+6.76,JIA+DEPTH+1.31),
                 (x+6.76,1.379),(x+8.964,4.738),(x+8.964,25.431),
                 (x+6.76,YI-7.481),(x,YI-7.481),(x,YI+6.04)])
    both('photographer',[(340.,-46.98),(331.05,-46.98),GROUND[:2]])
    return routes
