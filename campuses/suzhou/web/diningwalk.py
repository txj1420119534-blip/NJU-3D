"""Walk to and through 19. The rooftop route is a model test only."""
from itertools import pairwise
from geometry import rotate,AXIS
from dining_frame import point,LO,HI,OUT,IN,ENTRY,WEST,CROSS,DECK,LEVELS,GROUND
from dining_roof import ACCESS
from dining_walk import TO_WATER


def cases(track):
    def pos(x,y,h=GROUND):return *rotate(*point(x,y,h)[:2],-AXIS),h
    routes=[]
    def line(key,path,flat=True):
        row=[pos(*p) for p in path]
        for suffix,test in [('',row),('_back',row[::-1])]:
            t=track('meal_'+key+suffix,test)
            if flat:t['stepFree']=True
            routes.append(t)
    def stop(key,a,b,c,d=.735):
        routes.append(track('meal_stop_'+key,[pos(*a),pos(*b)],True,(*pos(*c)[:2],d)))

    line('main',[(ENTRY,117.072),(ENTRY,133.193),(ENTRY,151.183),(ENTRY,188.311),
                 (ENTRY,197.37),(91.314,202.416)])
    line('lake',[(61.641,WEST),(ENTRY,WEST),(ENTRY,CROSS),(105.611,CROSS)])
    line('service',[(61.603,187.996),(62.313,192.913),(69.011,198.12),
                    (82.516,202.94),(91.997,201.91),(93.619,203.759)])
    line('shore',TO_WATER)
    stairs=[(61.651,WEST),(71.331,WEST),(71.331,OUT)]
    for z,h in pairwise(LEVELS):
        mid=(z+h)/2.
        stairs.extend([(LO-.38,OUT,z),(HI+.23,OUT,mid),
                       (HI+1.189,OUT,mid),(HI+1.189,IN,mid),(HI+.31,IN,mid),
                       (LO-.24,IN,h),(LO-1.144,IN,h),(LO-1.144,OUT,h)])
    line('stairs',stairs,False)
    for j,z in enumerate(LEVELS[:3]):
        line('room'+str(j),[(71.618,144.133,z),(71.619,WEST,z),(ENTRY,WEST,z),
                           (ENTRY,CROSS,z),(98.779,CROSS,z)],True)
        line('counter'+str(j),[(ENTRY,CROSS,z),(74.494,CROSS,z),(74.494,176.987,z)])
        stop('bench'+str(j),(ENTRY,171.58,z),(90.414,171.58,z),(88.317,171.58),1.)
        stop('window'+str(j),(91.273,133.268,z),(91.273,129.284,z),(91.273,131.285))
        stop('stair'+str(j),(80.443,IN,z+.5*(LEVELS[j+1]-z)),
             (83.942,IN,z+.5*(LEVELS[j+1]-z)),(81.459,IN))
    line('roof',[(x,y,DECK) for x,y in [(71.667,IN),(71.667,ACCESS),(92.342,ACCESS),
               (92.342,171.381),(ENTRY,171.381),(ENTRY,184.633)]])
    stop('north',(ENTRY,183.41,DECK),(ENTRY,190.842,DECK),(ENTRY,186.794))
    stop('edge',(102.018,162.211,DECK),(109.339,162.211,DECK),(104.19,162.211),1.03)
    stop('front',(88.,126.3),(88.,135.623),(88.,130.797))
    stop('side',(66.431,157.423),(71.12,157.423),(67.42,157.423))
    stop('bed',(62.931,157.633),(67.262,157.633),(63.847,157.633))
    return routes
