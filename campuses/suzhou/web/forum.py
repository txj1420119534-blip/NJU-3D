"""Routes in the northern entrance study, in east-wing metres."""
from yuanhe import GRADE, NROWS, HEIGHT, INNER, OUTER, AISLES, at
from shiliu import LOW, DECK, band, RUN, outer
from wenzheng import CORES, FLOORS
from ren_frame import CANOPY


def cases(track,porch=None):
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
    levels=porch['levels_m'][:-1] if porch else FLOORS[:-1]
    for i,x in enumerate(CORES):
        route=[(.22,121.46,levels[0])]
        for z,h in zip(levels,levels[1:]):
            mid=(z+h)*.5
            route.extend([(x-.89,121.46,z),(x-.89,125.,z),(x-.89,129.65,mid),(x-.89,130.61,mid),
                          (x+.89,130.61,mid),(x+.89,129.65,mid),(x+.89,125.,h),(x+.89,121.46,h)])
        route.append((.22,121.46,levels[-1]))
        both('wenzheng_stair_'+str(i),route)
    if porch:
        def level(key,chain):
            both('porch_'+key,chain)
            for name,path in [(key,chain),(key+'_back',chain[::-1])]:
                out.append(dict(track('porch_'+name+'_roll',path),stepFree=True))
        level('turn',[(-19.84,57.,.018),(-19.84,111.54,.038),
                      (2.84,111.54,.038),(2.84,121.46,.038)])
        level('through',[(2.84,101.,-.01),(2.84,109.,.038),
                         (2.84,133.,.038),(2.84,138.,-.13)])
        level('edge',[(15.31,43.,.006),(15.31,76.13,.006),(15.31,80.,.006)])
        level('wing',[(-30.14,100.86,.012),(-19.84,100.86,.012),
                      (-19.84,111.54,.038),(-3.14,111.54,.038)])
        level('upper',[(-20.39,121.46,levels[-1]),(26.7,121.46,levels[-1])])
        for j,y in enumerate(porch['piers_y_m']):
            out.append(track('porch_column_'+str(j+1),[(-19.7,y,.012),(-15.41,y,0.)],
                             True,(-18.39,y,.44)))
        for key,x,y,X,Y in [('window',7.733,111.2,7.733,116.89),
                            ('inside',-19.46,80.28,-26.35,80.28)]:
            out.append(track('porch_glass_'+key,[(x,y,.038),(X,Y,.038)],True))
        west,y,east,Y=porch['pool']
        for k,x,dx in [('west',west,-1),('east',east,1)]:
            out.append(track('porch_bank_'+k,[(x+dx*2.,48.,.006),(x-dx*1.1,48.,.006)],
                             True,(x,48.,.63)))
        for i,x in enumerate(CORES):
            for start,sgn in [(levels[0],-1.),(levels[1],1.)]:
                a,b=x+sgn*.89,125.
                out.append(dict(track('porch_step_'+str(i)+'_'+('up' if sgn<0 else 'down'),
                         [(a,b-2.18,start),(a,b+1.59,start)],True,(a,b,.46)),stepFree=True))
    return out
