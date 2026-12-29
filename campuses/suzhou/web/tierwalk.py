"""Walk through both classroom doors, approach reserved places and climb aisles."""
from tier_frame import at,bays,RISE,BASE,PITCH,RADIUS


def cases(track):
    tests=[]
    for j,i,z,front,rear,sign,rows in bays():
        name='tier_'+str(j+1)+'_'+str(i+1)
        def both(key,path,flat):
            for suffix,route in [('',path),('_back',path[::-1])]:
                case=track(name+key+suffix,route)
                case['stepFree']=flat
                tests.append(case)
        def stop(key,path,target,flat=False):
            case=track(name+key,path,True,target)
            case['stepFree']=flat
            tests.append(case)
        inner=RADIUS-rows*PITCH
        via=[]
        for side in (-1,1):
            door='_left' if side<0 else '_right'
            def polar(r,a,h=.012):return at(i,r,a*side,z+h)
            def entry(x,v):return (31.811+x*side,-front-sign*v,z+.012)
            approach=[entry(7.259,-.899),entry(7.259,1.131),entry(5.86,1.415)]
            approach+=[polar(inner-.518,t) for t in (.565,.486,.407)]
            lane=approach+[polar(inner+PITCH*(k+.51),.407,BASE+k*RISE) for k in range(rows)]
            both(door+'_steps',lane,False)
            stop(door+'_wheel_stop',lane,at(i,inner+PITCH,side*.407,.544),True)
            stop(door+'_guard',[lane[-1],polar(RADIUS+.498,.407,BASE+(rows-1)*RISE)],
                 at(i,RADIUS,side*.407,.359))
            free=approach+[polar(inner-.538,t) for t in (.327,.274)]
            both(door+'_front',free+[polar(inner+.508,.274,BASE)],True)
            via.append(free+[polar(inner-.556,.126)])
        both('_cross',via[0]+[at(i,inner-.556,0,z+.012)]+via[1][::-1],True)
    for name,points,contact in [
       ('old_gallery',[(22.157,-96.58,5.25),(23.64,-96.58,5.25)],(23.083,-96.58,.463)),
       ('old_north',[(23.73,-67.112,0.),(23.73,-69.94,0.)],(23.73,-68.411,.468)),
       ('old_south',[(21.083,-102.5,5.25),(33.,-102.5,5.25)],(23.084,-102.5,.475))]:
        tests.append(track('tier_'+name,points,True,contact))
    return tests
