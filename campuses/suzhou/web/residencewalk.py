"""Walk the frontage of Yong A/C and the two commercial galleries at Ren."""
from math import radians
from geometry import rotate
from ren import YONG
from ren_frame import east
from ren_service import COUNTERS,SHOPS,shop_at


def door(idx,x,y):
    _,a,b,w,d,angle,*_=YONG[idx]
    u,v=rotate(COUNTERS[idx][0]+x,-d/2-.272+y,radians(angle))
    return a+u,b+v


def cases(track,link=False):
    out=[]
    def pair(key,line,z=.048):
        for suffix,points in [('',line),('_back',line[::-1])]:
            for roll in (False,True):
                k='ren_store_'+key+suffix+('_roll' if roll else '')
                case=track(k,[(*east(x,y),z) for x,y in points])
                case['stepFree']=roll
                out.append(case)
    def stop(key,point,start,end,z=.06):
        for roll in (False,True):
            case=track('ren_store_block_'+key+('_roll' if roll else ''),
                    [(*east(*p),z) for p in (start,end)],True,(*east(*point),.776))
            case['stepFree']=roll
            out.append(case)
    for idx,tag in ((2,'clinic'),(0,'post')):
        def pt(x,y):return door(idx,x,y)
        pair(tag,[pt(0.,-9.34),pt(0.,-3.87),pt(0.,.97),pt(0.,2.49)])
        stop(tag,pt(0.,3.25),pt(0.,.883),pt(0.,5.216))
        stop(tag+'_pane',pt(-3.681,-.191),pt(-3.681,-2.54),pt(-3.681,1.568))
    pair('locker',[door(0,0.,-2.8),door(0,4.414,-2.8),door(0,4.414,-1.49)])
    stop('locker',door(0,4.414,-.79),door(0,4.414,-3.046),door(0,4.414,.36))
    for row in SHOPS:
        tag=row[0]
        x,y=shop_at(row)
        pair(tag,[(x+6.46,y),(x+3.61,y),(x+.78,y),(x-2.19,y)])
        stop(tag,(x-3.04,y),(x-1.73,y),(x-4.33,y))
        stop(tag+'_pane',(x,y+1.426),(x+2.41,y+1.426),(x-2.48,y+1.426))
    a,u=shop_at(SHOPS[0])
    b,v=shop_at(SHOPS[1])
    shopping=[(a-2.19,u),(-10.65,u),(-10.65,26.86),(8.46,26.86),
              (8.46,42.36),(15.1,45.73),(15.1,53.23),(9.5,v),
              (-14.16,v),(b-2.19,v)]
    pair('shopping',shopping)
    if link:
        way=[(-20.21,116.62),(-36.26,116.62),(-48.91,114.435),
             (-75.705,104.515),(-91.7,95.86),(-101.62,88.622)]
        between=[door(2,0.,2.49),door(2,0.,-8.9),*way,
                 door(0,0.,-11.13),door(0,0.,-4.87),door(0,0.,2.49)]
        north=[(b-2.19,v),(-14.16,v),(-14.16,96.8),
               (-10.71,105.08),(-10.71,116.52),way[0],
               door(2,0.,-7.62),door(2,0.,2.49)]
        pair('between',between,.083)
        pair('north_link',north)
        pair('through',shopping+north[1:]+between[1:],.059)
        pair('hill',[(-96.147,59.461),(-95.55,62.19),(-92.66,73.69),
                     (-91.7,82.303),(-91.7,95.86),*between[-4:]],-.043)
        pair('west',[(-132.33,64.31),(-130.75,66.408),(-124.25,69.623),
                     (-114.54,77.028),*between[-3:]],-.043)
    return out
