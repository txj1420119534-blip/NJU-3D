"""Public foyer, arcade, dogleg stair and roof of the activity centre."""
from geometry import AXIS,rotate
from civic import xyz
from club_frame import ORIGIN,FLOORS,FLOOR,POT,DECK,DRUM
from club_outline import WAY,FOOT,CROSS,WIDTH,landings


def cases(track):
    out=[]
    def v(x,y,z=FLOOR):
        return *rotate(*xyz(ORIGIN,x,y,z)[:2],-AXIS),z
    def both(key,row,flat=True):
        for suffix,pts in (('',row),('_back',row[::-1])):
            data=track('club_'+key+suffix,[v(*p) for p in pts])
            if flat:data['stepFree']=True
            out.append(data)
    def block(key,a,b,stop,r=.732):
        out.append(track('club_stop_'+key,[v(*a),v(*b)],True,(*v(*stop)[:2],r)))
    lo,hi=WAY-WIDTH,WAY+WIDTH
    base=[(10.716,86.253),(9.58,90.59),(8.177,93.533)]
    to_stair=[(17.331,98.941),(25.139,101.582),(36.862,102.337),
              (41.511,103.241),(41.423,128.264),(lo,133.174),(lo,FOOT-.456)]
    west=[(-3.769,94.566),(-16.18,98.741),(-25.308,101.133),(-38.167,101.177),
          (-43.764,104.139),(-48.71,106.341),(-54.278,106.482)]
    both('lobby',base+to_stair)
    both('west',base+west)
    both('north',[(-23.82,174.123),(-23.806,162.686),(31.316,162.711),
                  (32.733,149.431),(39.679,145.726),(40.721,134.19),*to_stair[-2:]])
    both('entry',[(65.016,94.713),(55.632,94.732),(54.275,77.264),(34.921,77.301),
                  (20.946,82.041),(11.705,82.232),*base])
    both('round',[(11.705,82.232),(18.371,86.763),(24.887,90.23),(42.846,90.572),(52.273,90.79),
                  (53.167,100.793),(53.331,130.873),(51.796,150.094),(43.447,156.386),(43.414,168.662),
                  (42.882,173.236),(-37.668,173.051),(-39.164,165.189),(-39.262,131.453),
                  (-48.629,123.493),(-54.408,114.99),(-54.473,98.747),(-51.223,92.065),
                  (-45.281,89.259),(-24.781,89.021),(-12.833,83.81),(-2.071,82.117),
                  (11.705,82.232)])
    for i,z in enumerate(FLOORS[1:-1]):
        both('gallery_'+str(i),[(x,y,z) for x,y in to_stair[::-1]]+
             [(14.667,97.593,z),(8.671,98.692,z),(2.46,97.955,z)])
    stairs=[]
    for i,a,mid,b in landings():
        if i:stairs.append((lo,FOOT-1.272,a))
        stairs.extend([(lo,FOOT-.422,a),(lo,FOOT,a),(lo,CROSS,mid),
                       (lo,CROSS+1.11,mid),(hi,CROSS+1.11,mid),(hi,CROSS,mid),
                       (hi,FOOT,b),(hi,FOOT-1.272,b)])
    both('all96',stairs,False)
    top=[(hi,FOOT-1.272),(hi,130.521),(43.354,125.66),(40.917,130.278),
         (36.166,132.35),(30.717,151.341),(27.442,157.111),(18.416,157.386),
         (5.357,156.384),(-18.1,155.797),(-23.225,144.239)]
    # Bench 85 on the roof. An obstruction anywhere earlier along either
    # approach must still fail the original full-length control.
    old=[v(x,y,DECK) for x,y in top]
    for suffix,row,x in [('',old,-16.37),('_back',old[::-1],-18.47)]:
        item=track('club_seat_contact'+suffix,row,True,(*v(x,155.965,DECK)[:2],.575))
        item['stepFree']=True
        out.append(item)
    path=top[:-2]+[(-12.33,155.6),(-15.18,154.83),(-18.98,154.83),top[-1]]
    both('top',[(x,y,DECK) for x,y in path])
    for key,y in [('inner',154.83+.27),('outer',154.83-.27)]:
        both('seat_'+key,[(-15.18,y,DECK),(-18.98,y,DECK)])
    block('glass',(2.753,82.65),(2.753,91.749),(2.753,88.35))
    block('guard',(48.267,115.686,DECK),(53.43,115.686,DECK),(50.11,115.686))
    block('return',(WAY,CROSS+.788,(FLOORS[0]+FLOORS[1])*.5),
          (WAY,CROSS+3.96,(FLOORS[0]+FLOORS[1])*.5),(WAY,CROSS+2.23))
    block('tree',(42.97,POT[1],DECK),(*POT,DECK),(POT[0]+3.345,POT[1]))
    x,y,_,r=DRUM
    block('drum',(x,78.211),(x,y),(x,y-r))
    block('bench',(-19.155,86.672),(-19.155,89.715),(-19.155,88.352))
    return out
