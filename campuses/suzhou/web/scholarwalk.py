"""Lawn and reed pond. Traverse both junctions on the existing hill path."""
def cases(track,trail):
    import numpy as np
    from geometry import rotate,AXIS
    from scholar_seat import axis,height,LAST
    out=[]
    q=trail['scholar']
    w,e=q['junction']
    spine=trail['spine']
    a=q['up']+spine[w-1:e:-1]+q['over']
    b=q['down']+q['lip'][1:]
    c=q['centre']
    for key,points in [('lawn',a+c[-2::-1]),('pool',b+c[-2::-1]),('round',a+b[-2::-1]),
                      ('view',q['down']+q['apron'][1:]),
                      ('spur',q['lip'][::-1]+q['apron'][1:]),
                      ('west',spine[w+8:w:-1]+q['up'][::-1]+c[1:]),
                      ('east',spine[e-8:e]+q['over']+b[-2::-1])]:
        for side,trace in [('',points),('_back',points[::-1])]:
            label='grove_'+key+side
            out.append(track(label,trace))
            out.append(dict(track(label+'_roll',trace),stepFree=True))
    def point(t,d):
        x,y=axis(t,d)
        return (*rotate(x,y,-AXIS),height(x,y))
    for i,offset in enumerate([-1.465,-.673]):
        route=[point(t,offset) for t in np.linspace(.14,LAST-.264,73)]
        for j,trace in enumerate((route,route[::-1])):
            k=f'grove_arc_{i}_{j}'
            out.append(track(k,trace))
            out.append(dict(track(k+'_roll',trace),stepFree=True))
    for i,t in enumerate([.2,1.35,2.,3.525,5.,6.57,8.963]):
        route=[point(t,d) for d in (-2.423,-1.,.915)]
        out.append(track(f'grove_stop_{i}',route,True,(*point(t,0.)[:2],.498)))
    return out
