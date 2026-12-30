"""Probe the timber shelter, landing, east terrace and two steps."""
from geometry import rotate,AXIS
from civic import xyz
from lookout_frame import UV,A,D,F,GAP


def cases(track,walk):
    h=walk[-1][-1]
    def floor(x,y,z=0.):return *rotate(*xyz(UV,x,y,0.)[:2],-AXIS),h+z
    def stop(key,row,where,margin=.583,flat=False):
        path=[floor(*q) for q in row]
        probe=track('pine_'+key,path,True,(*floor(*where)[:2],margin))
        if flat:probe['stepFree']=True
        out.append(probe)
    def both(key,row):
        path=[floor(*q) for q in row]
        for suffix,route in [('',path),('_back',path[::-1])]:
            result=track('pine_'+key+suffix,route)
            result['stepFree']=True
            out.append(result)
    out=[]
    for i in (-1,0,1):
        v=.257*i
        both('threshold_'+str(i),[(-4.427,v),(-2.952,v),(-1.133,v),(1.263,v),(3.508,v)])
    for i in (-1,1):
        both('bench_'+str(i),[(-1.417,.803*i),(1.417,.803*i)])
        for k in (-1,1):
            stop('narrow_'+str(i)+'_'+str(k),[(3.443*k,.32*i),(1.817*k,.32*i)],
                 (2.591*k,GAP*i),flat=True)
        stop('chair_'+str(i),[(.11,.21*i),(.11,2.756*i)],(.11,(F-.51)*i))
        stop('first_'+str(i),[(-5.664,.31*i,-.213),(-3.822,.32*i)],(-5.083,.31*i),flat=True)
        stop('side_'+str(i),[(3.239,0.),(3.238,1.772*i)],(3.239,1.02*i))
        stop('post_'+str(i),[(2.619*i,0.),(2.614*i,1.222)],(2.619*i,GAP))
    stop('wall',[(1.664,0.),(5.167,0.)],(3.954,0.))
    return out
