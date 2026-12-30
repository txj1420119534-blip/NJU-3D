"""Traverse the public parts of all three dormitory blocks and the deck."""
from techwalk import site
from zhi import (STAIR,END,MID,HALF,LOW,U,PAD,DECK,D,GATE,FRONT,origin)
from terrain import chaikin
from zhi_road import LANE


def cases(track,keys):
    rows=[]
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
        turn=(END+MID)*.5
        main=entry+[p(LOW,8.451),p(LOW,STAIR),p(LOW,END,PAD+HALF),
                    p(LOW,turn,PAD+HALF),p(U,turn,PAD+HALF),
                    p(U,END,PAD+HALF),p(U,STAIR,DECK),p(U,8.423,DECK),
                    p(12.623,8.423,DECK),p(GATE,12.511,DECK),p(GATE,D-.451,DECK)]
        both(code+'_stair',main)
        stop(code+'_wall',p(FRONT-4.926,2.532),p(FRONT-4.926,-.427),
             p(FRONT-4.926,.712,.58))
        stop(code+'_rail',p(6.282,11.485,DECK),p(4.24,11.485,DECK),
             p(5.078,11.485,.523))
    if 'link_lower' in keys:
        both('perimeter',[site(x,y,.044)for x,y in chaikin(LANE,2)],True)
    return rows
