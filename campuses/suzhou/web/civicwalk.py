"""Public west-campus routes checked on the final contact surfaces."""
from civic import OFFICE, xyz
from geometry import AXIS, rotate


def routes(track,center,paths):
    out=[]
    for name,points,stop,free in paths:
        line=[]
        for p in points:
            x,y,z=xyz(center,*p)
            line.append((*rotate(x,y,-AXIS),z))
        for key,way in [(name,line)]+([] if stop else [(name+'_back',line[::-1])]):
            test=track(key,way,stop)
            if free:test['stepFree']=True
            out.append(test)
    return out


def office_paths():
    from office_grade import HIGH, LOW
    lo=.039
    top=1.14
    stair=[(0.,-79.42,lo),(0.,-77.06,lo),(0.,-70.818,top),(0.,3.47,top)]
    paths=[('office_stairs',stair,False,False),
           ('office_risers',stair,True,True),
           ('office_desk',[(0.,-.93,top),(0.,7.,top)],True,False),
           ('office_glass',[(2.17,-16.68,top),(2.17,-7.61,top)],True,False)]
    for j,side in enumerate((-1,1)):
        x=16.271*side
        paths.extend([('office_level_'+str(j),
           [(0.,-79.084,lo),(x,-79.084,lo),(x,-78.131,lo),(x,-67.386,.586),(x,-65.519,.586),(x,-54.753,top),
            (x,-53.438,top),(0.,-53.438,top),(0.,3.5,top)],False,True),
          ('office_arcade_'+str(j),[(0.,-23.19,top),(37.59*side,-23.19,top),
           (37.59*side,-13.15,top),(35.59*side,-13.15,top),(35.59*side,-5.85,top),
           (52.11*side,-5.85,top),(52.11*side,-12.43,top)],False,False),
          ('office_pier_'+str(j),[(37.84*side,-13.15,top),(37.84*side,-5.85,top)],True,False)])
    through=[(-36.76,-80.67,.018),(-16.271,-80.67,.018),
             (-16.271,-79.084,lo),(-16.271,-78.131,lo),(-16.271,-67.386,.586),
             (-16.271,-65.519,.586),(-16.271,-54.753,top),(-16.271,-53.438,top),
             (0.,-53.438,top),(0.,3.5,top)]
    steps=[(-52.,-84.46,LOW),(-49.78,-84.46,LOW),(-45.518,-84.46,(LOW+HIGH)*.5),
           (-43.69,-84.46,(LOW+HIGH)*.5),(-39.43,-84.46,HIGH),(-36.76,-84.46,.018)]
    ramp=[(-51.34,-103.74,LOW)]
    for j in range(2):
        y=(-103.74,-99.84)[j]
        X=[-34.78,-21.982,-20.29,-7.496,-5.804,7.]
        for x,i in zip(X if j==0 else X[::-1],(0,1,1,2,2,3)):
            ramp.append((x,y,LOW+(HIGH-LOW)*(3*j+i)/6))
        if not j:ramp.extend([(8.93,y,(LOW+HIGH)/2),(8.93,-99.84,(LOW+HIGH)/2)])
    ramp.extend([(-36.76,-99.84,HIGH),(-36.76,-96.117,HIGH)])
    paths.extend([('office_terrace',steps+through,False,False),
                  ('office_lower_risers',steps+through,True,True),
                  ('office_switchback',ramp+through,False,True),
                  ('office_retaining_edge',[(-18.,-95.,.018),(-18.,-101.,.018)],True,False),
                  ('office_arm_entry',[(-51.787,-82.02,LOW),(-51.787,-72.,LOW)],True,False)])
    from civic import PODIUM
    drive=[(82.26,-91.72,-PODIUM+.016),(79.61,-91.79,-PODIUM+.174),
           (36.61,-92.34,-.19),(31.22,-92.416,.027),(26.86,-92.416,.018),
           (26.86,-80.62,.018),(16.271,-80.62,.018),(16.271,-79.084,.039)]
    paths.append(('office_grade',drive,False,False))
    return paths


def office(track):
    return routes(track,OFFICE,office_paths())
