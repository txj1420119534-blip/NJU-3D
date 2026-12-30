"""Traverses on modelled turf. No surveyed or signed path is implied."""
from geometry import AXIS,rotate,lerp
from terrain import GRADE


def cases(track,river):
    out=[]
    def local(xy):return *rotate(*xy,-AXIS),GRADE
    north,south,lip=river['paths']
    for label,line in [('track',north),('bend',south)]:
        for direction,route in [('',line),('_back',line[::-1])]:
            for mode in (False,True):
                case=track('jiu_'+label+direction+('_roll' if mode else ''),list(map(local,route)))
                case['stepFree']=mode
                out.append(case)
    a,b=lip
    line=list(map(local,[a,lerp(a,b,1.16)]))
    out.append(track('jiu_edge',line,True,local(b)[:2]+(.94,)))
    for i,(a,b) in enumerate(river['lip_checks']):
        end=lerp(a,b,1.244)
        out.append(track(f'jiu_edge_{i:02d}',list(map(local,[a,end])),True,local(b)[:2]+(.38,)))
    return out
