"""Nineteen-storey facade study. University notice confirms storeys, not window pattern."""
from math import pi
from kit import Batch, distance, rings, edges
from facade import bay, rail, glazing, entrance, plant_unit

FLOORS=[0]+[4.25+3.15*i for i in range(19)]


def stack(g,seed,spine):
    for k,(z,t) in enumerate(zip(FLOORS,FLOORS[1:])):
        h=t-z
        if spine:
            if k%3==0:
                glazing(g,0,.28,z,3.64,h,'glass_silver',4)
                g.box('shadow',0,.41,z,3.66,.16,h)
            else:
                g.box('limestone',0,.23,z,3.66,.42,h)
                g.box('ashlar',0,-.06,z+.19,3.66,.12,.17)
        else:
            bay(g,0,z,3.66,h,(k*3+seed)%11,'ashlar' if k<2 else 'limestone',
                .71,.21,.11,.39,glass='glass_blue' if k%4 else 'glass_sage',count=3)
            if k>0:
                g.box('porcelain',0,-.31,z-.11,3.68,.97,.28)
                rail(g,0,-.71,z+.13,3.6,'steel',.94,2)
                g.box('clay' if seed==3 else 'ashlar',-1.67,-.12,z,.29,.99,h)
            if k in (0,1,6,12,18):
                g.box('ashlar',0,-.24,t-.22,3.66,.83,.29)
    g.box('limestone',0,.12,FLOORS[-1],3.66,.26,1.16)
    g.box('steel',0,.12,FLOORS[-1]+1.14,3.67,.38,.13)


def residence(kit,row,number):
    g=Batch(kit)
    for k,z in enumerate(FLOORS):
        g.slab('ash' if k else 'basalt',row,z-.19 if k else -2.1,z)
    for a,b in edges(next(rings(row))):
        f=g.side(a,b)
        w=distance(a,b)
        n=round(w/3.57)
        module=w/n
        for i in range(n):
            j=(i+number)%4
            spine=bool(w<13 or (w>36 and i in (4,5,6)))
            f.repeat(f'sci_res_{j}_{int(spine)}',lambda u:stack(u,j,spine),
                     (i+.5)*module,0,scale=module/3.66)
    local=g.turn(*row['anchor'],row['yaw'])
    local.box('ashlar',0,1.,FLOORS[-1],10.1,9.4,3.17)
    local.box('steel',0,1.,FLOORS[-1]+3.1,10.77,9.66,.24)
    for x in (-9.,9.):
        for i in range(-2,4):
            local.repeat('sci_roofplant',plant_unit,x,i*2.03,FLOORS[-1])
    f=local.turn(0,-21.14)
    entrance(f,0,.035,8.98,4.12,'slate')
    f.box('ashlar',-8.11,.49,4.24,2.76,.79,3.11)
    f.letters(str(number),-8.11,-.02,5.66,1.24,'oxide')
    local.box('ashlar',0,-21.76,-1.42,11.6,3.94,1.47)
    obj=g.emit(row['id'])
    obj['estimated_dorm']=number
    obj['above_ground_storeys']=19
