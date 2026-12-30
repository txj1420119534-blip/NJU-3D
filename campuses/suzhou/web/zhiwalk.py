"""Traverse the public parts of all three dormitory blocks and the deck."""
from techwalk import site
from zhi import (STAIR,END,MID,HALF,LOW,U,PAD,DECK,D,GATE,FRONT,origin)
from terrain import chaikin
from zhi_road import LANE


def cases(track,keys):
    rows=[]
    step_path,flat_path={},{}
    def both(key,points,flat=False):
        for suffix,p in (('',points),('_back',points[::-1])):
            t=track('zhi_'+key+suffix,p)
            if flat:t['stepFree']=True
            rows.append(t)

    def stop(key,a,b,target):
        rows.append(track('zhi_'+key,[a,b],True,target))

    for code in 'abc':
        x,y=origin(code)
        def p(u,v,z=PAD):
            return site(x+u,y+v,z)
        entry=[p(FRONT,-3.974),p(FRONT,1.215),p(FRONT,8.451)]
        inside=entry+[p(GATE,9.725),p(GATE,D-.164)]
        both(code+'_inside',inside,True)
        flat_path[code]=inside
        turn=(END+MID)*.5
        main=entry+[p(LOW,8.451),p(LOW,STAIR),p(LOW,END,PAD+HALF),
                    p(LOW,turn,PAD+HALF),p(U,turn,PAD+HALF),
                    p(U,END,PAD+HALF),p(U,STAIR,DECK),p(U,8.423,DECK),
                    p(12.623,8.423,DECK),p(GATE,12.511,DECK),p(GATE,D-.451,DECK)]
        both(code+'_stair',main)
        step_path[code]=main
        stop(code+'_wall',p(FRONT-4.926,2.532),p(FRONT-4.926,-.427),
             p(FRONT-4.926,.712,.58))
        stop(code+'_rail',p(6.282,11.485,DECK),p(4.24,11.485,DECK),
             p(5.078,11.485,.523))
    if 'link_lower' in keys:
        both('perimeter',[site(x,y,.044)for x,y in chaikin(LANE,2)],True)
    if 'zhi_deck' in keys:
        from zhi_garden import (GROUND_ROUTE,GROUND_BRANCH,AG,A0,BG,B0,CG,C0,
                                PATH,WALK,RAMP,FRONT as RIM)
        def floor(points):return [site(x,y,.047)for x,y in points]
        both('beneath',floor([(AG,A0-2.),*GROUND_ROUTE,(CG,C0-2.)]),True)
        both('branch',floor([(BG,B0-2.),*GROUND_BRANCH]),True)
        west=[(CG,C0-1.214,DECK),(CG,RAMP['c'][1][1],DECK),(*RAMP['c'][1],DECK)]
        east=[(BG,B0-1.214,DECK),(*RAMP['b'][0],DECK),(*RAMP['b'][1],DECK)]
        both('garden',[site(*p) for p in [(AG,A0-1.322,DECK),*PATH,*west[::-1]]])
        both('ramps',[site(*p) for p in [*east,*PATH[10:],*west[::-1]]],True)
        both('approach',[site(*p) for p in [*PATH[:11],*east[::-1]]])
        both('south_to_south',flat_path['a']+floor(GROUND_ROUTE)+flat_path['c'][::-1],True)
        top=[site(*p)for p in [*PATH,*west[:0:-1]]]
        over=step_path['a']+top+step_path['c'][::-1]
        both('over',over)
        # Return through C at ground level and finish at A. End the turn
        # short of the slip at the south pavement edge.
        ring=over[:-2]+flat_path['c'][3:]+floor(GROUND_ROUTE[::-1])+flat_path['a'][::-1]
        both('loop',ring)
        x,y=RIM[8]
        stop('eave',site(x,y-1.391,WALK),site(x,y+.894,WALK),site(x,y,.646))
    return rows
