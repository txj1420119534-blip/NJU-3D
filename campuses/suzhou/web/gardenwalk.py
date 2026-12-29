"""Actual paths through the two garden entrances, bridges and pavilions."""
from garden_frame import (
    NORTH,WEST_LINK,E_AXIS,W_AXIS,W_BANK,E_BANK,W_ENTRY,E_ENTRY,
    E_JOIN,E_EXIT,APPROACH,DECK,CENTRES,arch_route)
from techwalk import site


def cases(track,keys):
    rows=[]
    def station(p):
        return site(*p) if len(p)==3 else site(*p,DECK)

    def walk(key,ps):
        a=[station(p) for p in ps]
        for suffix,start in (('',a),('_back',a[::-1])):
            q=track('gard_'+key+suffix,start)
            q['stepFree']=True
            rows.append(q)

    def stop(key,a,b,t,r=.46):
        rows.append(track('gard_'+key,[station(a),station(b)],True,site(*t,r)))

    for name,bank,axis,entry in [('w',W_BANK,W_AXIS,W_ENTRY),('e',E_BANK,E_AXIS,E_ENTRY)]:
        side='east' if name=='e' else 'west'
        walk(name+'bank',bank)
        walk(name+'axis',axis)
        walk(name+'bridge',list(arch_route(side)))
        walk(name+'entry',entry)
        x,y=CENTRES[side]
        z=y-(3.913 if side=='east' else 3.871)+.244
        stop(name+'rail',(x,y),(x,z-1.641),(x,z),.637)
        u,v=(101.372,-115.226) if side=='east' else (70.861,-110.671)
        stop(name+'wall',(u-1.519,v+2.136),(u+1.516,v+2.136),(u,v+2.136),.563)
    walk('north',NORTH)
    walk('south',E_JOIN)
    walk('west',APPROACH)
    walk('link',E_EXIT)
    if 'tech_spine' in keys or 'tech_b' in keys:
        walk('research',[(WEST_LINK[0][0],-69.436,.063),(WEST_LINK[0][0],-72.377,.063),
                         (WEST_LINK[0][0],-72.798,.04),*WEST_LINK])
    if 'forum_link' in keys:
        from conference_floor import AX
        walk('vestibule',[*W_ENTRY[::-1],(AX,W_ENTRY[0][1]),(AX,E_ENTRY[0][1]),*E_ENTRY])
        from conference_floor import EAST_PATH
        walk('east',[(x,y,.046)for x,y in EAST_PATH[:-1]]+E_EXIT[::-1]+
             E_BANK[-2:15:-1]+E_JOIN[::-1]+list(arch_route('east'))[-2::-1])
    return rows
