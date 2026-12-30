"""Purple Garden. Include both directions and positive obstacle contacts."""
from violet_frame import (WALK_IN,WALK_OUT,NORTH,FRONT,COURT,BEND,WEST,Z,DOOR,
                          TOWER,STEPS,XW,step,hall)


def patterns():
    def level(path,z=Z):return [(x,y,z) for x,y in path]
    def inside(x):
        lift=min(1.,max(0.,(10.921-abs(x))/4.986))
        return hall(x,0.,Z+.003+lift*(.271-Z-.003))
    x,y,h=TOWER
    lead=[(-70.68,DOOR,-.041),(-69.844,DOOR,-.041)]
    enter=lead+level(WALK_IN)
    both=enter+[inside(q) for q in [-10.921,-5.935,0.,5.935,10.921]]+level(WALK_OUT)
    front=lead+level(WALK_IN[:4]+FRONT+WALK_OUT[3:])
    around=lead+level(WALK_IN[0:1]+COURT+[WALK_IN[-2]]+NORTH[1:]+WALK_OUT[1:])
    stair=level(BEND)+[(x-7.459,y,Z)]
    for i in range(STEPS):
        stair.append((x-7.459+5.31*(i+.5)/STEPS,y,Z+(h-Z)*(i+1)/STEPS))
    stair.extend([(x-2.127,y,h),(x,y,h)])
    house=[hall(0.,u,z) for u,z in [(-8.1,Z),(-5.93,Z),(-5.64,.129),(-5.201,.129),
                                      (-5.098,.271),(0.,.271),(5.068,.271),(5.216,.129),
                                      (5.71,.129),(5.981,Z),(6.668,Z)]]
    from civic import PODIUM
    from office import GROUND
    rear=level(WALK_OUT[3:])+[(0.,41.389,.037)]
    for count,start,go,z,rise in [(24,41.389,8.916,.037,PODIUM),
                                  (8,32.435,2.62,PODIUM+.037,GROUND-.037)]:
        for i in range(count):
            rear.append((0.,start-go*(i+.5)/count,z+rise*(i+1)/count))
        if count==24:rear.append((0.,32.47,PODIUM+.037))
    rear.append((0.,27.851,PODIUM+GROUND))
    return dict(hall=both,front=front,moon=around,lane=level(WEST),bend=level(BEND),
                steps=stair,through=house,rear=rear)


def cases(track):
    tests=[]
    for name,path in patterns().items():
        for tag,route in [('',path),('_back',path[::-1])]:
            key='violet_'+name+tag
            seq=[step(*v) for v in route]
            tests.append(track(key,seq))
            if name not in ('steps','through','rear'):
                tests.append(dict(track(key+'_roll',seq),stepFree=True))
    for i,y in enumerate([DOOR-4.391,DOOR+4.391,24.484,34.17]):
        route=[step(x,y) for x in (-65.26,-61.14)]
        tests.append(track('violet_wall_'+str(i),route,True,(*step(XW,y)[:2],.631)))
    x,y,h=TOWER
    tests.append(track('violet_rail',[step(x,y,h),step(x,y-2.,h)],True,
                       (*step(x,y-1.214)[:2],.57)))
    tests.append(track('violet_steps_block',[step(-5.7,y),step(-1.78,y,h)],True,
                       (*step(x-7.459,y)[:2],.571)))
    tests[-1]['stepFree']=True
    tests.append(dict(track('violet_office_block',[step(0.,42.278),step(0.,39.348,.941)],
                            True,(*step(0.,41.389)[:2],.551)),stepFree=True))
    return tests
