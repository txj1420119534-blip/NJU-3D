"""Southern low wing, open entrance and the taller planted corner at #12."""
from facade import glazed
from quad_frame import part,LEVELS,CORE,EDGE,OUTER,EAVE
from quadwall import facade,pier

GREEN=28.341
SOUTH=85.241
CAP=20.006
GROVE=(-7.182,7.311)
ROW=-78.225


def south_east(p):
    x,X=GREEN,EDGE
    y,Y=-SOUTH,-OUTER
    p.slab('inside',x,y,X,Y,-.111,LEVELS[4])
    for a,b in [((x,y),(X,y)),((X,y),(X,Y)),((x,Y),(x,y))]:
        facade(p,a,b,levels=4,lab=True)
        p.wall('lab_band',a,b,LEVELS[4]+.112,CAP,.536)
        p.wall('pearl',a,b,CAP-.073,CAP+.107,.639)
    p.slab('stone',x,y,X,Y,LEVELS[4]-.066,19.477)
    p.slab('roof_plant',x+.817,y+.591,X-.832,Y-1.477,19.474,19.771)
    for i in range(8):
        p.box('lab_mull',x+1.844+i*3.336,y-.278,19.372,2.158,.036,.269)
    p.box('wine_seam',X+.697,y+14.11,10.271,.598,11.876,2.21)
    for j in range(7):
        p.box('redwood',X+1.028,y+9.121+1.661*j,10.271,.119,.077,2.226)


def low_wing(p):
    x,X=-54.922,-9.168
    y,Y=-72.964,-OUTER-.207
    p.slab('shell',x+.115,y+1.913,X-.546,Y,-.161,5.619)
    for a,b in [((x,y+1.851),(X,y+1.851)),((x,Y),(x,y+1.851)),
                ((X,y+1.851),(X,Y))]:
        glazed(p,a,b,.18,5.67,1.393,'lab_bay','lab_mull',cross=2)
    p.slab('paper',x-.174,y-.436,X+.11,Y+.289,5.611,6.032)
    p.slab('tar',x-.134,y-.328,X+.06,Y+.239,6.031,6.138)
    for a,b in [((x,y),(X,y)),((x,Y),(x,y))]:
        p.wall('alum',a,b,5.783,6.55,.224)
        p.wall('lab_band',a,b,6.43,6.679,.381)
    p.box('lab_band',-36.,y+4.113,6.357,33.764,1.166,.476)
    p.box('sky',-36.,y+4.113,6.617,33.452,.964,.139)
    for j in range(8):
        a=x+.78+j*5.645
        p.box('steel',a,y+.122,2.821,.382,.417,5.658)
        p.box('steel',a,y+4.113,6.687,.112,1.245,.147)
    # Dark horizontal plinth, and the projecting vertical glass stair bay.
    p.slab('merlot',x+.131,-OUTER-1.067,-CORE,-OUTER-.171,6.125,8.996)
    for j in range(12):
        p.box('wine_seam',x+1.866+j*3.627,-OUTER-1.154,7.562,.079,.219,2.868)
    a,b=(-EDGE,-OUTER-1.311),(-48.173,-OUTER-1.311)
    pier(p,a,b,8.756,EAVE-.484,1.48)
    for u in (a[0],b[0]):
        p.box('lab_band',u,-OUTER-.747,16.424,.458,1.979,15.349)
    p.slab('lab_band',a[0]-.28,a[1]-.375,b[0]+.281,-OUTER+.567,EAVE-.556,EAVE+.087)


def entrance(p):
    p.slab('lab_band',-16.027,-68.884,13.032,-60.016,6.872,7.487)
    p.slab('steel',-14.813,-68.741,12.72,-61.168,7.486,7.549)
    p.box('lab_band',-.764,-68.903,7.354,29.368,.436,.936)
    p.box('lab_rib',-1.441,-69.187,7.22,10.896,.27,.417)
    p.box('lab_mull',-.758,-69.147,7.743,29.771,.229,.171)
    for x in (-7.631,6.904,11.743):
        p.box('pearl',x,-67.04,3.411,.591,.601,6.942)
        p.box('lab_rib',x,-67.04,.472,.672,.715,.928)
    for i in range(17):
        x=-13.341+1.531*i
        p.box('oak',x,-64.39,6.732,.34,7.935,.311)
        if i%4==2:p.box('light',x,-64.39,6.564,.171,6.457,.081)
    for x in GROVE:
        p.box('base',x,ROW,.198,2.644,4.247,.411)
        p.box('lawn',x,ROW,.41,2.344,3.947,.138)


def build(s,park):
    p=part(s,'quad_front','南廊、门篷与东南角绿屋面')
    south_east(p)
    low_wing(p)
    entrance(p)
    for i,x in enumerate(GROVE):
        park.local(p,'tree',x,ROW,.448,.484,k=.892,conf=1+i,mode='sapling')
        for k in (-1,1):
            park.local(p,'shrub',x,ROW+k*1.368,.476,.5*i,k=.861,conf=2)
