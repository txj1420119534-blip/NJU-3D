"""15, outside, inside, and both levels of the eastern passage."""
from geometry import rotate,AXIS
from four_frame import point,ST,W
from four import FLOORS,LAND
from four_walk import DOOR,X,LEFT,RIGHT,OUT,IN


def cases(track):
    def pos(x,y,h=FLOORS[0]):return *rotate(*point(x,y,h)[:2],-AXIS),h
    routes=[]
    def line(key,path,flat=True):
        row=[pos(*p) for p in path]
        for suffix,test in [('',row),('_back',row[::-1])]:
            r=track('four_'+key+suffix,test)
            if flat:r['stepFree']=True
            routes.append(r)
    def stop(key,a,b,c,d=.832):
        routes.append(track('four_stop_'+key,[pos(*a),pos(*b)],True,(*pos(*c)[:2],d)))
    low=[(43.889,-7.15),(43.844,4.286),(43.872,29.281)]
    line('gate',low+[(18.621,29.281),(18.679,81.98),(-20.067,81.97)])
    line('east',low+[(62.416,29.28),(62.415,114.821),(64.98,116.943),(65.774,149.324)])
    line('west',[(-2.274,-3.29),(-2.229,29.338),(-19.325,29.29),
                 (-19.612,79.04),(-1.95,79.118),(17.424,79.118)])
    line('court',[(-18.218,79.19),(-19.761,32.193),(17.596,32.225),(17.656,79.016),(-18.318,79.148)])
    line('inner',[(-46.022,119.578),(18.324,119.153),(18.312,133.022),(17.824,172.318),
                  (-20.886,172.296),(-20.686,134.172),(18.116,134.121)])
    line('street',[(-69.244,119.821),(-29.812,119.669),(29.441,118.397),(65.582,116.902),
                   (85.724,116.473),(115.974,115.987),(124.251,114.712),(136.922,108.751)])
    line('under',[(43.344,-3.647),(120.202,-3.635),(X,7.721),(X,39.174),(X,94.974),(X,114.936)])
    line('lawn',[(118.839,43.461),(126.221,43.422),(140.282,43.426),(146.634,43.42)])
    line('north',[(64.31,114.32),(65.922,155.319),(66.264,186.343),(66.61,209.518)])
    line('cross',[(-22.41,121.477),(-21.39,134.417),(-21.12,172.667),(18.,172.33)])
    landing=ST+1.078
    stairs=[(landing,-5.127),(landing,OUT)]
    for i,(z,h) in enumerate(zip(FLOORS[:4],FLOORS[1:5])):
        mid=(z+h)/2
        stairs.extend([(LEFT-.176,OUT,z),(RIGHT+.216,OUT,mid),(RIGHT+1.085,OUT,mid),
                       (RIGHT+1.085,IN,mid),(RIGHT+.179,IN,mid),
                       (LEFT-.216,IN,h),(landing,IN,h)])
        if i==0:
            gallery=[(landing,IN,LAND),(landing,10.432,LAND),(landing,DOOR,LAND),
                     (55.421,DOOR,LAND),(W-.2,DOOR,LAND),(X,DOOR,LAND),(X,94.132,LAND)]
            line('gallery',gallery)
            line('span',stairs+gallery[1:],False)
        stairs.append((landing,OUT,h))
    line('stairs',stairs,False)
    stop('red',(60.002,-3.106),(60.002,1.736),(60.002,-.172))
    stop('garden',(17.548,57.11),(25.861,57.11),(21.687,57.11))
    stop('glass',(X,55.866,LAND),(126.677,55.866,LAND),(123.889,55.866,LAND))
    stop('guard',(X,17.53,LAND),(X,14.01,LAND),(X,16.521,LAND))
    stop('door',(30.38,-3.319),(30.38,2.934),(30.38,-.128))
    return routes
