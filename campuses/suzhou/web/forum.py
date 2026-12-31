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
        if 'garden' in porch:
            def crossing(key,chain):
                for suffix,path in [('',chain),('_back',chain[::-1])]:
                    name='garden_'+key+suffix
                    out.append(track(name,path))
                    out.append(dict(track(name+'_roll',path),stepFree=True))
            for j,(x,y,z) in enumerate(porch['garden']['trees']):
                sign=(-1.,1.)[j]
                t=57.+sign*3.38
                crossing('lane_'+str(j),[(-72.414,t,-.043),(-66.824,t,-.043),
                    (-66.127,t,.006),(-55.144,t,.006),(-55.144,57.,.006),
                    (-49.717,57.,.006),(-44.31,57.,.034),(-33.25,57.,.018)])
                short=[(-53.941,t,.006),(-53.941,y,.027),
                       (x,57.+sign*11.774,.027),(-47.486,57.+sign*11.774,.027)]
                # The straight chord grazes the flared rim. Retain it as
                # a footprint regression in both directions. The wider
                # route follows the outside of the planter.
                for suffix,path in [('',short),('_back',short[::-1])]:
                    name='garden_chord_'+str(j)+suffix
                    out.append(track(name,path))
                    out.append(dict(track(name+'_roll',path,True),stepFree=True))
                crossing('tree_'+str(j),short[:2]+[(x-2.416,y+2.448*sign,.027)]+short[2:])
                for k,dx in enumerate((-1.,1.)):
                    out.append(track(f'garden_pot_{j}_{k}',
                        [(x+2.941*dx,y,.027),(x,y,.027)],True,(x+dx*2.24,y,.5)))
                out.append(track('garden_pier_'+str(j),
                    [(-56.713,57.+sign*15.19,.021),(-51.11,57.+sign*15.19,.021)],
                    True,(-53.39,57.+sign*15.19,.58)))
            crossing('road',[(-73.096,7.,-.043),(-71.14,24.,-.043),(-70.01,41.,-.043),
                (-69.95,57.,-.043),(-70.46,78.,-.043),(-72.09,96.,-.043),
                (-76.03,111.,-.043),(-79.998,135.,-.043)])
            if porch['garden'].get('connection'):
                from math import cos,pi,sin
                h=porch['garden']['connection']['level_m']
                def mid(side):
                    return [(x,57.+r*side,h) for x,r in [
                        (-32.09,27.28),(-45.72,27.28),(-45.72,14.2),
                        (-45.72,13.355),(-45.72,10.5),(-43.31,7.44),(-43.31,0.)]]
                def climb(side):
                    y=57.+side*28.38
                    cy=y+side*2.85
                    run=[(-35.44,57.,.018),(-35.44,y-1.1*side,.031),
                         (-28.35,y-1.1*side,.031),(-28.35,y,.031)]
                    run+=[(-30.22+1.87*cos(pi*i/32),cy+side*1.87*sin(pi*i/32),
                           .031+(8+i*.5)*(h-.031)/32) for i in range(33)]
                    return run+[(-32.09,y,h)]
                span=mid(-1)+mid(1)[-2::-1]
                crossing('upper',span)
                both('garden_circuit',climb(-1)+span+climb(1)[::-1])
                for j,side in enumerate((-1,1)):
                    sidewall=-42.77
                    out.append(track('garden_sideglass_'+str(j),[
                        (sidewall,57.+side*12.3,h),(sidewall,57.+side*14.9,h)],True))
                for side,x in enumerate((-48.6,-38.7)):
                    out.append(track('garden_parapet_'+str(side),
                               [(-43.31,57.,h),(x,57.,h)],True))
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
