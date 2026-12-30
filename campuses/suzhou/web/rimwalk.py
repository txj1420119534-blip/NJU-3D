"""Through tests on the south loop. All positions are on the common grid."""
from civic import xyz
from geometry import AXIS,rotate


def cases(track,trail,lookout):
    out=[]
    q=trail['rim']
    ring=q['s_lake']['centre']
    outlet=q['crest']['centre']
    north=trail['spine']
    w,e=q['north']
    fork,stair=q['fork'],q['stair']
    def both(name,path):
        out.extend([track('rim_'+name,path),track('rim_'+name+'_back',path[::-1])])
    both('walk',ring)
    both('circuit',ring+north[e+1:w+1])
    both('shore',outlet)
    both('west',north[:w-1:-1]+ring[1:47])
    both('north',ring[-41:]+north[e-1::-1])
    both('via_east',outlet[::-1]+ring[fork+1:stair+1])
    both('via_west',ring[fork-47:fork+1]+outlet[1:])
    for side in ['left','right']:
        both(side,q['s_lake'][side][5:-6])
    for j,(a,b) in enumerate(q['s_lake']['guards']):
        both('grade_'+str(j),ring[a-2:b+3])
        for side in ['left','right']:
            i=(a+b)//2
            x,y,z=ring[i]
            u,v,_=q['s_lake'][side][i]
            def at(d):
                return x+(u-x)*d/.713,y+(v-y)*d/.713
            out.append(track('rim_rail_'+side+str(j),[ring[i],(*at(2.116),z)],
                             True,(*at(1.251),.46)))
    if lookout:
        landing=[(*rotate(*xyz((951.,828.),u,v,z)[:2],-AXIS),z) for u,v,z in lookout]
        both('pavilion',ring[stair-26:stair]+landing)
        both('summit',ring[stair+38:stair:-1]+landing)
    return out
