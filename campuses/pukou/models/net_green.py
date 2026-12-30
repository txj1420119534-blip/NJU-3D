"""Gaps in the painted slab and independently instanced court trees."""
from random import Random
import shapely as sh

import net_site as n
import net_plant as g


def aisle(p,left,right,south,north,tone):
    h=g.HALF
    cuts=sh.union_all([sh.box(x-h,g.Y-h,x+h,g.Y+h) for x in g.PITS])
    shape=sh.box(left,south,right,north).difference(cuts)
    if len(shape.interiors)!=len(g.PITS):raise ValueError("Court planter outside paving")
    p.prism(shape,-.471,0.,tone)


def beds(c):
    p=c.part(n.KEY,"treePits")
    w=g.HALF
    t=w-g.EDGE
    with p.at(n.X,n.Y,0.,n.ANGLE):
        for u in g.PITS:
            a=sh.box(u-w,g.Y-w,u+w,g.Y+w)
            b=sh.box(u-t,g.Y-t,u+t,g.Y+t)
            p.prism(a.difference(b),2.033,n.LEVEL+g.RIM,"stair")
            p.prism(b,1.943,g.BARK,"soil")
            c.obstacle(n.KEY,*n.world(u,g.Y),2*w,2*w,2.033,n.LEVEL+g.RIM-2.033,n.ANGLE)


def high(p,i,short):
    import north_wood
    north_wood.high(p,Random(36261+i),(2,1,4)[i],(.568,.613,.475)[i])
    top=max(z for x,y,z in p.vertices)
    # Separate tapers keep the crown above the top rail in both groups.
    fork=(.495 if short else .366)*top
    width=.865 if short else .614
    def height(z):
        if z<=1.101:return z
        if z<=4.36:return 1.101+(z-1.101)*(fork-1.101)/(4.36-1.101)
        return fork+(z-4.36)*(top-fork)/(top-4.36)
    def radius(z):
        return width*(.891+.109*min(1.,max(0.,z/1.4)))
    p.vertices[:]=[(x*radius(z),y*radius(z),height(z)) for x,y,z in p.vertices]
    return top


def build(c,s):
    c.group(g.KEY,"网排球场 · 行道树与常绿带","veg","VR 3-05 · 3-11 · 3",
            n.world(-11.,g.Y),"Stems and canopy envelopes estimated. Species not surveyed.")
    library={}
    r=Random(364128)
    def tree(label,i,short):
        k=label+str(i)
        if k not in library:
            p=c.part(g.KEY,k)
            library[k]=(p,high(p,i,short))
        return library[k]
    for j,(u,h) in enumerate(zip(g.PITS,g.H,strict=True)):
        short=h<14.5
        p,top=tree("laneLow" if short else "laneHigh",(j*5+j//4)%3,short)
        x,y=n.world(u,g.Y)
        c.instance(p,x,y,g.BARK,r.uniform(-3.14,3.14),h/top)
        c.obstacle(g.KEY,x,y,.575,.575,g.BARK-.12,h+.12)
        s.free(x,y,.84,.84)
