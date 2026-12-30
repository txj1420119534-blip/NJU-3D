"""Traverse the research street and cross high and low between #12 and #13."""
from geometry import rotate,AXIS
from two_frame import (ORIGIN,xyz,FLOORS,OVER,START,GOING,LANDING,LIP,OUT,
                       ENDS,PATH_X,PATH_W,INNER_N,INNER_S)

FLOOR=FLOORS[0]


def cases(track):
    def pos(x,y,h=FLOOR):
        return *rotate(*xyz(ORIGIN,x,y,h)[:2],-AXIS),h
    def line(key,path,flat=True):
        row=[pos(*p) for p in path]
        for suffix,test in [('',row),('_back',row[::-1])]:
            t=track('two_'+key+suffix,test)
            if flat:t['stepFree']=True
            routes.append(t)
    def stop(key,a,b,c,d=.793):
        routes.append(track('two_stop_'+key,[pos(*a),pos(*b)],True,(*pos(*c)[:2],d)))
    def up(x):
        h=(FLOOR+OVER)*.5
        return [(x,-224.318),(x,START+1.32),(x,START),
                (x,START-GOING,h),(x,START-GOING-LANDING,h),
                (x,LIP,OVER),(x,LIP-3.261,OVER)]
    routes=[]
    line('street',[(-58.12,-224.174),(193.164,-224.174)])
    line('courts',[(PATH_X,-192.916),(PATH_X,-261.712)])
    line('bridge',up(ENDS[0])+up(ENDS[1])[::-1],False)
    line('low',[(72.38,-289.814,-.042),(72.38,-316.817,-.042)])
    line('top',[(61.43,-306.81,OVER),(79.235,-306.81,OVER)])
    for key,y in [('n',INNER_N+6.),('s',INNER_S-6.)]:
        for k,sign in enumerate([-1.,1.]):
            stop(key+str(k),(PATH_X,y),(PATH_X+4.*sign,y),(PATH_X+sign*PATH_W/2,y))
    for key,y,d in [('inner',LIP,1.),('outer',OUT,-1.)]:
        stop(key,(72.,y-3.*d,OVER),(72.,y+3.*d,OVER),(72.,y))
    stop('baluster',(ENDS[0],LIP+.413,OVER),(66.842,LIP+.413,OVER),(ENDS[0]+1.041,LIP+.413))
    stop('post',(70.,LIP-1.783),(63.793,LIP-1.783),(65.686,LIP-1.783),1.08)
    return routes
