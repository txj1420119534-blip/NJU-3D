"""Public level, courtyards, stairs and upper link in laboratory complex one."""
from geometry import AXIS,rotate
from quad_frame import (point,LEVELS,DECK,STAIR_X,START,LAST,RUN,STEP,LAND,
                        PASS,INNER,DOOR)
FLOOR=LEVELS[0]


def cases(track):
    def at(x,y,z=FLOOR):
        return *rotate(*point(x,y,z)[:2],-AXIS),z
    def go(name,points,flat=True):
        line=[at(*p) for p in points]
        for key,path in [('',line),('_back',line[::-1])]:
            test=track('quad_'+name+key,path)
            if flat:test['stepFree']=True
            routes.append(test)
    def stop(name,a,b,hit,r=.84):
        routes.append(track('quad_stop_'+name,[at(*a),at(*b)],True,(*at(*hit)[:2],r)))
    def up(sign):
        row=[(STAIR_X,sign*(START+1.612),FLOOR)]
        for i in range(4):
            y=START-i*(RUN+LAND)
            row.extend([(STAIR_X,sign*y,FLOOR+i*STEP),(STAIR_X,sign*(y-RUN),FLOOR+(i+1)*STEP)])
        return row+[(STAIR_X,sign*(LAST-2.461),DECK)]
    routes=[]
    go('north',[(0.,-89.),(0.,67.)])
    go('cross',[(-63.,5.179),(63.,5.179)])
    go('balcony',[(0.,-58.,DECK),(0.,52.,DECK)])
    go('stairs',[(0.,-78.),(0.,-48.13),(STAIR_X,-48.13),*up(-1),*up(1)[::-1],
                 (STAIR_X,47.54),(0.,47.54),(0.,65.)],False)
    for v,side in [(-1,'s'),(1,'n')]:
        for u,hand in [(-1,'w'),(1,'e')]:
            x=u*PASS
            go(side+hand,[(0.,v*11.832),(x,v*11.832),(x,v*33.356),(u*38.871,v*33.356)])
            stop('jamb_'+side+hand,(x,v*24.),(x+u*3.578,v*24.),(x+u*DOOR/2,v*24.))
        stop('gallery_'+side,(1.217,v*31.486,DECK),(6.864,v*31.486,DECK),
             (STAIR_X-1.664,v*31.486))
        stop('glazing_'+side,(v*15.81,0.,DECK),(v*20.,0.,DECK),(v*17.799,0.))
    return routes
