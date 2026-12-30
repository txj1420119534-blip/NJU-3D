"""Gym doors in the collision mesh, in both directions."""
from geometry import AXIS,rotate
from gym_frame import point
from gym_shell import curtain


def cases(track,keys):
    out=[]
    def P(x,y,z=.034):
        X,Y,Z=point(x,y,z)
        return *rotate(X,Y,-AXIS),Z
    def go(name,points,level=True):
        pts=[P(*pt) for pt in points]
        for suffix,row in [('',pts),('_back',pts[::-1])]:
            case=track('gym_'+name+suffix,row)
            if level:case['stepFree']=True
            out.append(case)
    def barrier(name,start,end,contact,r=.89):
        out.append(track('gym_stop_'+name,[P(*start),P(*end)],True,(*P(*contact)[:2],r)))
    for i,y in enumerate([-8.7,0.,8.7]):
        go('door'+str(i),[(-56.46,y),(-45.16,y)])
    go('glass',[(-41.21,-67.29),(-34.23,-65.17),(-29.52,-63.79),(-29.51,-56.)])
    go('canopy',[(-29.023,-76.),(-29.03,-69.73),(-28.625,-66.71),(-29.59,-63.24),(-29.52,-56.)])
    go('lobby',[(-41.21,-67.29),(-34.23,-65.17),(-29.23,-65.87),(-29.03,-69.73),(-29.19,-76.)])
    for i,y in enumerate([-6.,6.]):
        go('east'+str(i),[(22.017,y),(30.182,y)])
    barrier('pane',(-55.,4.13),(-47.,4.13),(-51.327,4.13))
    barrier('screen',(-25.,-64.46),(-25.,-55.),(-25.,-60.87))
    x,y,_=curtain(24.7,1.12)
    barrier('red',(x-3.,y),(x+3.,y),(x,y),1.23)
    if 'gym_arena' in keys:
        from arena_play import C,Y,FLOOR,EDGE,DECK,DEPTH,AISLES
        go('courtline',[(C,0.),(C,11.32),(C+4.69,14.192),(C+4.69,47.578),
                        (C+7.4,48.1),(C+10.254,46.92),(C+10.254,12.)])
        go('training',[(C,0.),(C,-30.5),(C+18.652,-30.5),
                       (C+18.652,-49.46),(C,-49.46),(C,-30.5)])
        for sign,k in ((-1,'s'),(1,'n')):
            go('field_'+k,[(-48.,0.),(-29.,0.),(3.,0.),(18.,sign*6.14),
                     (24.,sign*6.128),(31.,sign*6.38),(36.492,sign*6.38),
                     (42.15,sign*6.031),(46.,sign*4.726),(51.,0.),
                     (66.,0.),(86.,0.)])
            for j,y in enumerate(AISLES):
                x=C+sign*EDGE
                go('seats_'+k+str(j),[(C+sign*9.19,y,FLOOR),(x,y,FLOOR),
                     (x+sign*DEPTH,y,DECK),(x+sign*(DEPTH+1.32),y,DECK),
                     (x+sign*(DEPTH+1.32),Y+sign*14.,DECK)],False)
        barrier('basket',(C,Y+13.02),(C,Y+18.61),(C,Y+15.99))
    if 'gym_balcony' in keys:
        from arena_house import STAIR,LAND,START,BASE,RUN
        from arena_play import C,FLOOR,EDGE,DECK,DEPTH,AISLES
        for sign,k in ((-1,'s'),(1,'n')):
            go('deck_'+k,[(-48.,0.),(STAIR,0.),(STAIR,sign*START,BASE),
                         (STAIR,sign*(START+RUN),(BASE+DECK)*.5),
                         (STAIR,sign*(LAND-RUN),(BASE+DECK)*.5),
                         (STAIR,sign*LAND,DECK),(STAIR,sign*14.81,DECK),
                         (-28.33,sign*14.81,DECK),(-28.33,sign*46.,DECK),
                         (STAIR,sign*46.,DECK)],False)
        go('high',[(-33.67,42.39,DECK),(-34.34,13.41,DECK),
                   (-43.61,11.36,DECK),(-46.06,0.,DECK),(-43.61,-11.36,DECK),
                   (-34.34,-13.41,DECK),(-33.67,-42.39,DECK)])
        go('side',[(-29.51,-56.),(-31.63,-49.),(-32.,-13.912),(-31.47,-.31),
                   (-32.,12.736),(-23.06,12.736),(C-3.78,12.76),(C-3.78,23.24)])
        go('glass_training',[(-29.51,-65.03),(-29.51,-56.),(-31.52,-53.83),
                      (-32.117,-48.06),(-24.96,-48.064),
                      (-24.94,-30.5),(C,-30.5),(C,-5.42)])
        go('upper_cross',[(-33.12,14.8,DECK),(-28.33,14.8,DECK),
                (-28.33,AISLES[0],DECK),(C-EDGE-DEPTH,AISLES[0],DECK),
                (C-EDGE,AISLES[0],FLOOR),(C+EDGE,AISLES[0],FLOOR),
                (C+EDGE+DEPTH,AISLES[0],DECK),(15.53,AISLES[0],DECK),
                (15.53,AISLES[1],DECK)],False)
        barrier('rail',(-28.38,-33.26,DECK),(-25.,-33.26,DECK),(C-20.731,-33.26))
        barrier('counter',(-13.416,4.523),(-13.416,9.387),(-13.416,7.538))
        barrier('east_wall',(21.352,0.),(28.97,0.),(24.485,0.))
        barrier('rake',(36.425,4.396),(32.77,4.396),(34.95,4.396))
    if 'gym_lane' in keys:
        from gym_lane import cross,Z,WEST
        def walk(a,b,d):
            n=int(abs(b-a)/.84)+1
            return [(*cross(a+(b-a)*i/n,d),.027) for i in range(n+1)]
        for i,sign in enumerate((-1,1)):
            west=[(-93.,WEST,Z),(-81.7,WEST,Z),(-74.1,sign*6.74,Z),
                  (-68.68,sign*11.16,Z),(-61.21,sign*11.711),(-56.39,sign*8.7),
                  (-45.2,sign*8.7)]
            go('arrival'+str(i),west)
        go('park_s',[(-82.,-55.),(-81.,-75.96),(-73.47,-76.79),
                     (-65.12,-75.29,Z),(-60.75,-74.),(-44.633,-68.72),
                     (-34.23,-65.17),(-29.52,-63.79),(-29.51,-56.)])
        go('park_n',[(-82.,45.),(-80.31,75.71),(-69.06,76.),(-61.83,76.,Z),
                     *walk(76.,11.43,4.43),(-61.32,11.82),(-56.39,8.7),(-45.2,8.7)])
        go('sidewalk',walk(-98.,79.,4.42))
        go('return',walk(-77.,-11.3,4.42)+[(-62.,-11.6),(-56.09,-8.7),(-45.,-8.7)])
        go('lane',walk(-105.,80.,0.))
    return out
