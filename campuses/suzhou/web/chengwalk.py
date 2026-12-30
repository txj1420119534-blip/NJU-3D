"""Field gates, around the volleyball standards, runs past each goal."""
from geometry import rotate,AXIS
from civic import xyz
from cheng_frame import ORIGIN,PAIR,NET,NORTH,TOP,GATES,Y,HALF,GOAL_W,GOAL_E


def cases(track):
    checks=[]
    def place(x,y):
        return *rotate(*xyz(ORIGIN,x,y,0.)[:2],-AXIS),0.
    def both(k,p):
        for name,path in [(k,p),(k+'_back',p[::-1])]:
            case=track('sport25_'+name,[place(x,y) for x,y in path])
            case['stepFree']=True
            checks.append(case)
    def stop(k,p,q,hit):
        checks.append(track('sport25_stop_'+k,[place(*p),place(*q)],True,
                            (*place(*hit)[:2],.785)))
    for i,x in enumerate(PAIR):
        s=str(i)
        both('end_'+s,[(x,-71.29),(x,NORTH-1.7),(x,NET+1.81),
                       (x+6.087,NET+1.9),(x+6.087,NET-1.95),(x,NET-1.77),(x,NET-9.915)])
        stop('net_'+s,(x,NET+3.12),(x,NET-2.366),(x,NET))
        stop('post_'+s,(x-5.34,NET-2.58),(x-5.34,NET+3.3),(x-5.34,NET-.157))
        stop('fence_'+s,(x+3.285,NORTH-2.),(x+3.285,NORTH+2.),(x+3.285,NORTH))
    u=GATES[2]
    both('futsal',[(388.39,-62.59),(388.39,-71.25),(u,-71.25),(u,TOP-2.1),
                   (u,Y+5.8),(HALF,Y),(GOAL_E-2.02,Y+1.522)])
    both('axis',[(GOAL_E+.41,Y),(GOAL_E-1.05,Y),(HALF,Y),(GOAL_W-.381,Y)])
    both('walk',[(PAIR[0],NET+6.3),(PAIR[0],-84.336),(PAIR[1],-84.336),
                 (PAIR[1],-77.209),(393.7,-77.209),(393.7,-81.97),(u,-81.97),(u,Y)])
    for j,x in ((1,GOAL_E),(-1,GOAL_W)):
        stop('mouth_'+str(j),(x-j*2.2,Y),(x+j*1.65,Y),(x+j*1.15,Y))
        stop('post_g_'+str(j),(x-j*1.8,Y+1.54),(x+j*1.6,Y+1.54),(x,Y+1.54))
    stop('box',(397.9,-82.33),(397.9,-76.0),(397.9,-79.86))
    return checks
