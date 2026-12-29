"""Routes in the northern entrance study, in east-wing metres."""
from yuanhe import GRADE, NROWS, HEIGHT, INNER, OUTER, AISLES, at
from shiliu import LOW, DECK, band, RUN, outer
from wenzheng import CORES, FLOORS
from ren_frame import CANOPY


def cases(track):
    out=[]
    def both(key,chain):
        out.append(track(key,chain))
        out.append(track(key+'_back',chain[::-1]))

    both('forum_north',[(-29.56,104.,.038),(-29.56,158.,GRADE),
                        (-24.09,167.56,GRADE),*[(x,y,.038) for x,y in CANOPY]])
    both('forum_court',[(-38.51,158.,GRADE),(-24.,158.,GRADE)])
    out.append(track('forum_screen',[(-36.,158.,GRADE),(-46.,158.,GRADE)],True))
    out.append(track('forum_sitting',[(-24.,158.,GRADE),(-17.,158.,GRADE)],True))
    for i,angle in enumerate(AISLES):
        both('forum_aisle_'+str(i), [(*at(angle,INNER-2.),GRADE),(*at(angle,INNER),GRADE),
              (*at(angle,OUTER),GRADE+NROWS*HEIGHT),(*at(angle,OUTER+.44),GRADE+NROWS*HEIGHT)])
    for i,v in enumerate((-.84,.84)):
        both('canteen_16_escalator_'+str(i),[(-29.56,120.19,.038),(-44.,120.19,LOW),
                (-47.87,118.71,LOW),(*band(-1.33,v),LOW),(*band(0,v),LOW),
                (*band(RUN,v),DECK),(*band(RUN+1.84,v),DECK),
                (*outer(192.7,71.4),DECK+.023),(*outer(190.4,71.4),DECK+.023)])
    both('canteen_16_window',[(*outer(193.-i*.5,71.4),DECK+.023) for i in range(88)])
    both('canteen_16_counter',[(*outer(193.-i*.5,65.25),DECK) for i in range(88)])
    both('wenzheng_portico',[(-21.33,111.54,.038),(26.7,111.54,.038)])
    both('wenzheng_door',[(2.84,107.,-.13),(2.84,137.21,-.13)])
    out.append(track('wenzheng_door_column',[(.12,107.,-.13),(.12,115.21,-.13)],True))
    both('wenzheng_hall',[(-21.,121.5,.038),(27.8,121.5,.038)])
    out.append(track('wenzheng_pier',[(-23.1,111.76,.038),(-23.1,107.,.038)],True))
    for i,x in enumerate(CORES):
        route=[(.22,121.46,FLOORS[0])]
        for z,h in zip(FLOORS,FLOORS[1:3]):
            mid=(z+h)*.5
            route.extend([(x-.89,121.46,z),(x-.89,125.,z),(x-.89,129.65,mid),(x-.89,130.61,mid),
                          (x+.89,130.61,mid),(x+.89,129.65,mid),(x+.89,125.,h),(x+.89,121.46,h)])
        route.append((.22,121.46,FLOORS[2]))
        both('wenzheng_stair_'+str(i),route)
    return out
