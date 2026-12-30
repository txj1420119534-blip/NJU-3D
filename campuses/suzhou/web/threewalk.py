"""Two open undercrofts, four changes of level, the cove and bridge."""
from geometry import rotate,AXIS
from three_frame import point,N,K
from three import FLOOR,FLOORS,PASS
from three_steps import LOW,HIGH,OUT,IN


def cases(track):
    def pos(x,y,h=FLOOR):return *rotate(*point(x,y,h)[:2],-AXIS),h
    routes=[]
    def line(key,path,flat=True):
        row=[pos(*p) for p in path]
        for suffix,test in [('',row),('_back',row[::-1])]:
            t=track('third_'+key+suffix,test)
            if flat:t['stepFree']=True
            routes.append(t)
    def stop(key,a,b,c,d=.773):
        routes.append(track('third_stop_'+key,[pos(*a),pos(*b)],True,(*pos(*c)[:2],d)))

    line('north',[(PASS,-9.47),(PASS,13.104),(PASS,39.81),(PASS,74.34),
                  (PASS,96.111),(PASS,N+3.),(PASS,117.036)])
    line('court',[(PASS,-9.12),(PASS,30.81),(11.24,30.81),
                  (11.24,54.039),(PASS,54.039),(PASS,117.036)])
    approach=[(PASS,116.91),(PASS,79.4),(28.41,79.4)]
    departure=[(28.41,31.104),(11.48,31.104),(11.48,53.97)]
    # Bench 118 projects into the old aisle. Keep the entire original line
    # as a negative control from both ends, including its approaches.
    old=[pos(*p) for p in approach+departure]
    for suffix,row,y in [('',old,51.945),('_back',old[::-1],51.275)]:
        item=track('third_seat_contact'+suffix,row,True,(*pos(28.291,y)[:2],.57))
        item['stepFree']=True
        routes.append(item)
    line('west',approach+[(28.41,57.1),(29.302,54.2),(29.302,49.1),(28.41,46.4)]+departure)
    for key,x in [('inner',29.302-.27),('outer',29.302+.27)]:
        line('seat_'+key,[(x,54.2),(x,49.1)])
    line('bridge',[(PASS,-8.),(135.62,-7.3),(136.32,54.142),
                   (136.312,98.08),(133.179,104.81),(132.147,112.635),
                   (130.558,115.422),(125.771,116.993),(119.887,117.08),(PASS,117.054)])
    line('east',[(135.93,-6.01),(135.93,9.77),(157.949,9.77),(179.297,9.767),
                 (180.993,39.92),(181.034,75.419),(180.707,87.177)])
    line('arcade',[(135.62,-7.3),(127.569,-6.76),(127.392,2.93),
                   (127.361,46.04),(127.348,69.61),(127.29,113.181),(127.176,116.83)])
    line('watercourt',[(136.963,18.445),(136.746,53.192),(146.38,53.366),
                       (173.701,52.793),(174.228,56.193),(143.368,55.563),(136.251,56.485)])
    stop('eave',(127.311,20.431),(123.713,20.431),(125.582,20.431))
    stop('eastwall',(173.871,55.011),(178.533,55.011),(176.561,55.011))
    line('lobby',[(32.01,-8.281),(32.128,-.124),(32.128,2.282),(51.123,2.282),
                  (51.123,-8.043),(75.514,-8.087),(PASS,-7.907)])
    stairs=[(39.121,-8.071),(39.032,OUT)]
    for z,h in zip(FLOORS[:4],FLOORS[1:5]):
        mid=(z+h)/2
        stairs.extend([(LOW-.187,OUT,z),(HIGH+.263,OUT,mid),
                       (HIGH+1.019,OUT,mid),(HIGH+1.019,IN,mid),(HIGH+.184,IN,mid),
                       (LOW-.284,IN,h),(LOW-1.007,IN,h),(LOW-1.007,OUT,h)])
    line('stairs',stairs,False)
    line('street',[(-17.189,116.988),(12.1,116.947),(62.41,117.08),(119.88,117.08)])
    from lize_pavilion import X,Y,ANGLE,LEN
    from math import cos,sin
    def pier(x,y=0.):
        return X+x*cos(ANGLE)-y*sin(ANGLE),Y+x*sin(ANGLE)+y*cos(ANGLE),.073
    line('lake',[(119.887,117.08),(127.929,116.721),pier(-LEN),pier(-14.251),pier(-3.8),pier(1.32)])
    line('seats',[pier(-1.71),pier(-.11,1.42),pier(.3,.414),pier(.22,-1.66)])
    stop('board',pier(-11.,0.),pier(-11.,3.21),pier(-11.,1.401))
    stop('bench',pier(.162,-1.17),pier(.162,-3.82),pier(.162,-2.195))
    for j,z in enumerate(FLOORS[1:5],1):
        stop('balcony'+str(j),(38.684,-3.427,z),(38.684,-6.943,z),(38.684,-5.189,z))
    stop('glass',(35.846,-2.382),(35.846,1.962),(35.846,-.141))
    stop('west',(PASS,11.206),(74.172,11.206),(K+.107,11.206))
    stop('cove',(135.737,65.842),(145.629,65.842),(142.946,65.842))
    stop('corner',(74.3,-3.147),(74.3,2.639),(74.3,-.133))
    stop('side',(134.9,75.76),(125.286,75.76),(129.276,75.76))
    return routes
