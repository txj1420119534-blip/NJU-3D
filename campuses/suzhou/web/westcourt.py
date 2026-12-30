"""Approach every entrance and exercise the actual playing and contact surfaces."""
from geometry import AXIS,rotate
from civic import xyz
from west_court_frame import (ORIGIN,NET,DOORS,SPAN,COLUMN,BASKET,HOOP_EDGE,
                             HOOP_GATE,NORTH,PLAY,SMALL)


def cases(track):
    def pt(x,y,z=-.022):
        return *rotate(*xyz(ORIGIN,x,y,0.)[:2],-AXIS),z
    out=[]
    def both(key,path):
        for suffix,row in (('',path),('_back',path[::-1])):
            v=track('ten_'+key+suffix,[pt(*p) for p in row])
            v['stepFree']=True
            out.append(v)
    def stop(key,x,y,u,v,U,V):
        out.append(track('ten_stop_'+key,[pt(x,y),pt(u,v)],True,(*pt(U,V)[:2],.706)))
    for j,(x,d) in enumerate(zip(COLUMN,DOORS)):
        a=d+SPAN*.5
        left=x-7.711
        both('along_'+str(j),[(a,NORTH+3.53),(a,NORTH-4.862),(x,NET+11.88),
                              (x,NET+3.4),(left,NET+3.4),(left,NET-4.71),(x,NET-11.88)])
        stop('net_'+str(j),x,NET+5.,x,NET-3.6,x,NET)
        u=x+(3.87 if j==1 else 2.1)
        stop('cloth_'+str(j),u,NORTH+2.873,u,NORTH-3.,u,NORTH)
    both('lane',[(64.53,NORTH+3.863),(181.56,NORTH+3.863)])
    from dining import CENTRE
    from geometry import SCALE
    x=(CENTRE[0]-ORIGIN[0])*SCALE
    y=(ORIGIN[1]-CENTRE[1])*SCALE
    both('cafe',[(DOORS[3]+SPAN/2,NORTH-4.72),(DOORS[3]+SPAN/2,NORTH+3.863),
                 (176.367,NORTH+3.863),(176.367,y),(x-56.241,y,-.034),
                 (x-53.259,y,.086),(x-43.921,y,.089),(x-41.892,y,.019),
                 (x+36.201,y,.015)])
    both('blue',[(PLAY[0]-2.05,-107.31),(PLAY[0]+2.28,-107.31),
                 (PLAY[0]+3.96,-104.79),(PLAY[1]-3.616,-104.79),
                 (PLAY[1]-2.212,-107.54),(PLAY[1]+2.03,-107.51)])
    for j,x in enumerate(PLAY):
        stop('cage_'+str(j),x,-101.72,x,-108.14,x,-103.91)
        stop('end_'+str(j),x,-98.812,x,-91.584,x,-93.91)
    for j,(x,g) in enumerate(zip(BASKET,HOOP_GATE)):
        a=g+SPAN*.5
        b,t=HOOP_EDGE[1::2]
        both('hoops_'+str(j),[(a,94.13),(a,106.221),(x,117.07),(a,128.95),
                               (a,141.06),(x,152.507),(a,162.),(a,t+1.21)])
        stop('fence_'+str(j),x+6.04,104.81,x+6.04,99.,x+6.04,b)
        # The sloping support crosses the contact band north of its foot.
        stop('rim_'+str(j),x,105.64,x,99.74,x,102.032)
    both('court_street',[(64.721,134.713),(118.267,134.713)])
    both('little',[(125.361,99.84),(125.336,105.212),(129.094,108.83),
                   (129.094,161.681),(125.172,161.867),(125.371,166.751)])
    for j,y in enumerate(SMALL):
        stop('small_'+str(j),125.136,y-2.91,125.136,y+3.56,125.136,y)
    return out
