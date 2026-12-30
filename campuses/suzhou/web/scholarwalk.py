"""Lawn and reed pond. Traverse both junctions on the existing hill path."""
def cases(track,trail):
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
    return out
