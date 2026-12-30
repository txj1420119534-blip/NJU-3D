"""Side gate contacts in the real viewer. All walks use the native road meshes."""
import numpy as np
from geometry import AXIS,rotate
from side_frame import pos,street,half,waterline,bank,CROSSINGS


def cases(track):
    tests=[]
    def run(key,points):
        for ext,pts in [('',points),('_rev',points[::-1])]:
            tag='entry_'+key+ext
            tests.append(track(tag,pts))
            tests.append(dict(track(tag+'_roll',pts),stepFree=True))
    def point(pair,z=.052):
        return *rotate(*pair,-AXIS),z
    def gate(i,points):
        return [point(pos(i,x,y)) for x,y in points]
    for k in [-1,1]:
        key='47_'+str(k)
        spine=[(-23.2,11.137),(-18.02,11.819),(-14.18,12.87),
               (-9.08,14.24),(-5.152,14.92),(-1.216,15.18),
               (3.264,14.724),(8.037,12.751),(12.417,10.614),
               (15.656,7.593),(19.19,5.455),(25.119,5.186)]
        way=[(x,k*y+max(0.,.044*(x+3.))) for x,y in spine]
        start=point(street(1,575.9-21.4*k,half(575.9-21.4*k)+6.751))
        run(key+'_foot',[start]+gate(47,[(-22.613-.68*k,13.13*k),*way]))
        run(key+'_around',gate(47,[(-23.412,6.1*k),(-18.19,7.437*k),
                    (-12.36,9.624*k),(-4.34,10.148*k),(5.71,9.02*k),
                    (11.46,7.16*k),(16.86,k*3.416+1.),(29.71,k*2.76+1.31)]))
        run(key+'_to_ring',gate(47,way[:6]+[(k*1.23,17.319*k),(k*1.316,25.18*k),
                                      (k*1.292,34.169*k)]))
        southern=[(-42.94-.84*k,k*17.61),(-42.94-.178*k,k*7.429),
                  (-37.891,k*5.428),(-18.5,k*5.437),(-9.674,k*5.84),
                  (-5.66,k*7.53),(-3.91,k*10.412),
                  ((-4.017 if k>0 else -1.551),k*16.143)]
        run('45_end_'+str(k),gate(45,southern))
        run('45_lane_'+str(k),gate(45,[(-45.41,k*2.344),(-11.254,k*2.516),
                                       (-3.19,k*2.473),(1.28,k*4.814),(1.412-k*1.54,k*15.12)]))
    run('47_zebra',[point(street(1,v,half(v)+6.714)) for v in np.linspace(547.,609.,64)])
    from tram_frame import place,outside,ROADS
    run('45_zebra',[point(place(49,x,outside(49,ROADS[49][0],x))) for x in np.linspace(1127.,1164.,38)])
    for j,v in enumerate(CROSSINGS):
        run('west_zebra_'+str(j),[point(street(k,v,(2*k-1)*(half(v)+6.623))) for k in (0,1)])
    run('canal',[point(waterline(v,bank(v)+5.21),-.009) for v in np.arange(548.,666.,.99)])
    from gym_frame import point as field
    from gym_lane import WEST
    from west_street import squeeze,SPORT_CROSS
    run('sport_turn',[point(field(x,WEST,0.)[:2]) for x in (-96.,-92.,-87.,-81.,-74.,-69.)])
    run('sport_margin',[point(street(1,v,half(v)+6.248*squeeze(v)))
                        for v in np.linspace(361.,538.,231)])
    run('sport_cross',[point(street(k,SPORT_CROSS,(2*k-1)*(half(SPORT_CROSS)+d)))
                       for k,d in [(0,6.621),(1,3.93)]])
    from side_frame import ROAD
    for j in (0,1):
        start,end=ROAD[j][-4,1],ROAD[j][-1,1]
        run('rails_'+str(j),[point(street(j,v)) for v in np.linspace(start-15.,end,61)])
    for i,x,y in ((47,-10.69,.18),(45,-19.674,8.497)):
        pts=gate(i,[(x-.486,y+4.618),(x-.463,y+.651)])
        h=3.159 if i==47 else 1.878
        tests.append(track('entry_stop_'+str(i),pts,True,
                           (*point(pos(i,x-.472,y+h))[:2],.55)))
    return tests
