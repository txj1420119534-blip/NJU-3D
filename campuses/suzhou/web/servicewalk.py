"""#5. Public porch and forecourt in relation to the north basketball group."""
from geometry import AXIS,rotate
from civic import xyz
from service_frame import BASE,W,N,FRONT,C
from west_court_frame import SPAN,HOOP_GATE


def cases(track):
    def v(x,y):
        return *rotate(*xyz(BASE,x,y,0.)[:2],-AXIS),-.022
    out=[]
    a,b=W+2.041,N+1.638
    u=HOOP_GATE[2]+SPAN*.5-C
    y=94.588-FRONT
    for key,row in [
            ('entry',[(u,112.463-FRONT),(u,y),(0.,y),(0.,3.888)]),
            ('ring',[(.0,y),(a,y),(a,b),(-a,b),(-a,y),(0.,y)]),
            ('crosstown',[(-a,b),(-a,y),(31.11,y)])]:
        for suffix,p in (('',row),('_back',row[::-1])):
            q=track('store_'+key+suffix,[v(*pt) for pt in p])
            q['stepFree']=True
            out.append(q)
    for key,x,y,X,Y,r in [('glass',.84,1.816,.84,4.871,.60),
                          ('side',W+2.118,16.419,W,16.419,.884),
                          ('west',-W-2.181,42.201,-W,42.201,.896)]:
        q=(2.*X-x,2.*Y-y)
        out.append(track('store_stop_'+key,[v(x,y),v(*q)],True,(*v(X,Y)[:2],r)))
    return out
