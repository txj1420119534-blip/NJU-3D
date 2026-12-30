"""Cross the five openings in both directions and walk all aisle stairs."""
from stand_frame import (FRONT,BACK,DECK,TUNNELS,REAR_Y,REAR,STAIRS,
                         AISLE,FIELD,MEZZ,STRIP,BRIDGE)


def cases(at):
    tests=[]
    def go(key,poses,level=False):
        for suffix,p in [('',poses),('_back',poses[::-1])]:
            case=at(key+suffix,*FIELD,0,p)
            if level:case['stepFree']=True
            tests.append(case)
    for j,(y,w) in enumerate(TUNNELS):
        key={0:'ss',1:'s',2:'centre',3:'side',4:'nn'}[j]
        go('tunnel_'+key,[(-43.,y,-.04),(-48.728,y,.017),(-56.,y,.017),
                         (-67.49,y,.011),(-75.,y,.011)],j==2)
        for sign in (-1,1):
            v=y+sign*(w*.5+AISLE*.5+.116)
            name='up' if j==2 and sign>0 else f'aisle_{j}_{int(sign>0)}'
            go('tribune_'+name,[(-46.224,v,-.04),(FRONT,v,.011),(BACK,v,DECK),(-60.3,v,DECK)])
    for sign in (-1,1):
        u=sign*REAR_Y
        go('tribune_rear'+('' if sign>0 else '_s'),[(REAR-STAIRS-1.371,u,.011),
            (REAR-STAIRS,u,.011),(REAR,u,DECK),(-60.11,u,DECK),(-60.11,0.,DECK)])
    go('tribune_high',[(-59.761,-60.27,DECK),(-59.761,60.27,DECK)],True)
    for sign in (-1,1):
        y=sign*STRIP
        go('tribune_link_'+('n' if sign>0 else 's'),[(-59.727,y,DECK),(REAR,y,DECK),
            (BRIDGE,y,MEZZ),(-71.39,y,MEZZ),(-76.523,sign*3.019,MEZZ),
            (-81.914,0.,MEZZ),(-99.73,0.,MEZZ)])
    go('tribune_balcony',[(-99.58,0.,MEZZ),(-83.124,0.,MEZZ),(-70.713,0.,MEZZ)],True)
    return tests
