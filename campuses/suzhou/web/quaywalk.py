"""West promenade, bank crossings, shaded deck, through-shops and stops."""
from geometry import AXIS,rotate
from civic import xyz
from water_frame import ORIGIN,PONDS,QUAY,WEST,COVER,DECK


def cases(track):
    tests=[]
    def pos(x,y):
        return (*rotate(*xyz(ORIGIN,x,y,0.)[:2],-AXIS),DECK)
    def both(name,points):
        for k,row in ((name,points),(name+'_back',points[::-1])):
            a=track('quay_'+k,[pos(*p) for p in row])
            a['stepFree']=True
            tests.append(a)
    def stop(k,p,q,r):
        tests.append(track('quay_stop_'+k,[pos(*p),pos(*q)],True,(*pos(*r)[:2],.921)))
    x0,x1,x2=(q[0] for q in WEST)
    u=COVER[0]
    both('shore',[(199.051,-38.064),(199.051,181.979)])
    both('pu',[(187.769,-8.137),(187.769,14.237),(199.051,14.237),
               (239.91,14.237),(267.6,14.237),(307.92,14.237)])
    both('bend',[(199.051,14.271),(x0,14.271),(x0,-26.474),(211.4,-26.474)])
    both('shade',[(x1,14.277),(x1,36.26),(u,50.691),(u,81.401),(199.051,81.401)])
    both('north',[(199.051,142.452),(x2,142.452),(x2,117.445)])
    for i,(a,b) in enumerate(PONDS):
        y=.627*a+.373*b
        stop('rail'+str(i),(199.,y),(203.4,y),(QUAY-.106,y))
        # No fence on the landward end. The water itself must stop walking.
        stop('pool'+str(i),(203.18,b+.963),(203.18,b-1.132),(203.18,b))
    for i,(x,y,w,d,h,t) in enumerate(WEST):
        stop('desk'+str(i),(x,y),(x-w/2,y),(x-w/2+2.18,y))
    return tests
