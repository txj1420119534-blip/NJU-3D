"""First western research complex. Four courts, two lobes and a shared hall."""
import shapely as sh
from contour import extrude
from quad_frame import (part,LEVELS,WELL,EDGE,CORE,OUTER,INNER,PASS,DOOR,
                        END_NORTH,END_SOUTH)
from quadwall import facade,fins

FLOOR=LEVELS[0]


def points(u,v):
    x,y,X,Y=WELL
    def loop(a,b,c,d):
        return [(u*i,v*j) for i,j in [(a,b),(c,b),(c,d),(a,d)]]
    return loop(CORE,INNER,EDGE,OUTER),loop(x,y,X,Y)


def order(a,b,u,v,inward=False):
    return (a,b) if (u*v>0)!=inward else (b,a)


def quarter(s,q,u,v):
    """Via the opening in the inner bar, the planted well is reachable."""
    side=('西' if u<0 else '东')+('南' if v<0 else '北')
    p=part(s,'quad_'+('north' if v>0 else 'south')+('_e' if u>0 else '_w'),side+' · 内院和外墙')
    outer,inner=points(u,v)
    x,y,X,Y=WELL
    wall=sh.Polygon(outer,[inner])
    slot=sh.box(u*(PASS-DOOR/2),v*(INNER-1),u*(PASS+DOOR/2),v*(y+.77))
    extrude(p,'shell',wall.difference(slot),-.105,LEVELS[1])
    extrude(p,'inside',wall,LEVELS[1],LEVELS[5]-.193)
    extrude(p,'tar',wall,LEVELS[5]-.201,LEVELS[5]+.021)
    gap=[(u*(PASS-DOOR/2),v*INNER),(u*(PASS+DOOR/2),v*INNER)]
    inside=[(i,v*y) for i,j in gap]
    for loop,doors,inward in [(outer,gap,False),(inner,inside,True)]:
        a,b,c,d=loop
        facade(p,*order(a,b,u,v,inward),first=1,lab=not inward)
        for g,h in [(a,doors[0]),(doors[1],b)]:
            facade(p,*order(g,h,u,v,inward),levels=1,lab=not inward)
        for g,h in [(b,c),(c,d),(d,a)]:
            if not inward and g==d:
                h=(g[0],v*(END_NORTH if v>0 else END_SOUTH))
            facade(p,*order(g,h,u,v,inward),lab=not inward)
        a,b=doors
        p.wall('stone',a,b,3.423,LEVELS[1]-.161,.234)
        p.wall('opal',a,b,3.392,3.44,.39)
        for a in doors:
            p.box('step',a[0],a[1],1.743,.118,.324,3.486)
    for a,b in zip(gap,inside):
        p.wall('mist',a,b,FLOOR,3.437,.174)
        p.wall('lab_rib',a,b,1.977,2.131,.199)
        p.wall('base',a,b,FLOOR,.274,.234)
    p.slab('paper',u*PASS-DOOR/2,v*INNER,u*PASS+DOOR/2,v*y,3.42,4.814)
    for j in range(5):
        h=v*(INNER+1.653+j*3.423)
        p.box('opal',u*PASS,h,3.406,.181,2.774,.069)
        for k in (-1.,1.):
            p.box('oak',u*PASS+k*1.721,h,1.754,.113,.411,3.388)
            p.box('cedar',u*PASS+k*.884,h,3.376,1.528,.313,.132)
    if u>0:
        fins(p,*order(outer[1],outer[2],u,v))
    # A stone garden with one opening from the spine.
    q.slab('step',u*(x-.213),v*(y-.134),u*(X+.201),v*(Y+.091),-.192,FLOOR)
    q.slab('walk',u*(PASS-2.781),v*(INNER-.143),u*(PASS+2.781),v*(y+2.476),-.189,FLOOR+.006)
    for h in (25.326,36.29):
        q.cylinder('stone',u*h,v*37.467,.016,.327,2.671,32)
        q.cylinder('lawn',u*h,v*37.467,.319,.364,2.416,32)
    return u*25.326,v*37.467


def courts(s,park):
    q=part(s,'research_1','院坪与四个通廊')
    # Historical vegetation candidate masks remain in quad_frame.previous.
    s.meta['quad_one']=dict(frame=list(q.transforms[0]),openings=4,door=DOOR)
    for side in (-1,1):
        for sign in (-1,1):
            u,v=quarter(s,q,sign,side)
            park.local(q,'tree',u,v,.346,.154*sign,k=.788)
            park.local(q,'tree',sign*36.29,v,.345,.474,k=.871,conf=2,mode='sapling')
    # Keep the cross-campus path below the main bridge open.
    shape=sh.box(-EDGE-2.12,-86.771,EDGE+2.116,OUTER+2.36)
    body=sh.box(-EDGE-.511,-74.147,EDGE+.512,OUTER+.54)
    body=body.union(sh.box(24.2,-85.611,EDGE+.521,-74.))
    body=body.union(sh.box(-9.611,-83.72,10.11,-73.61))
    s.avoid(q,list(shape.exterior.coords)[:-1])
    extrude(q,'step',body,-.157,.014)
    # Continue to road verges rather than stepping down to GRADE.
    for end,start in [(-90.515,-83.711),(81.981,62.279)]:
        points=[(-4.427,start),(4.427,start),(4.427,end),(-4.427,end)]
        q.inclined('walk',points,[.018,.018,.049,.049],.219)
        s.avoid(q,points)
    for x,end in [(-59.505,-63.74),(59.505,67.224)]:
        points=[(x,2.613),(x,7.31),(end,7.31),(end,2.613)]
        q.inclined('walk',points,[.023,.023,.062,.062],.213)
        s.avoid(q,points)
    for sign in (-1,1):
        # Central planted beds flank the west-east path at y about +5 m.
        x=sign*33.117
        q.slab('base',x-12.884,-6.233,x+12.884,-1.977,-.012,.283)
        q.slab('lawn',x-12.663,-6.,x+12.663,-2.199,.282,.313)
        for i in range(4):
            park.local(q,'tree',x+(i-1.5)*6.871,-4.716,.297,i,k=.843,conf=2)
            for j in range(4):
                park.local(q,'shrub',x+(i-1.5)*6.871+(j-1.5)*1.331,-3.001,.294,j,
                           k=.713,conf=(j+1)%4)
        q.slab('walk',sign*11.86,2.086,sign*(EDGE+4.),7.843,-.018,.018)
        for y in (-1.56,8.122):
            for i in range(13):
                q.box('base',sign*(19.761+2.731*i),y,.016,.375,.617,.013)
    for x in (-13.94,-4.62,4.62,13.94):
        for y in (-7.09,10.89):
            q.box('ivory',x,y,4.49,.61,.704,9.039)
            q.box('steel',x,y,.279,.696,.811,.541)


def build(s,park):
    from quad_roof import build as roof
    from quad_hall import build as hall
    from quad_porch import build as porch
    courts(s,park)
    hall(s)
    roof(s)
    porch(s,park)
