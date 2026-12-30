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
        return width*(.891+.109*min(1.,max(0.,z/1.4))+.351*min(1.,max(0.,z/4.-1.)))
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
    margin(c,s)


def whorls(p,r):
    """Layered evergreen with drooping leaders and folded side shoots."""
    from court_tree import stem,blend
    from arbor import add,spray
    from math import cos,sin,tau
    branch=(r.uniform(-.16,.12),r.uniform(-.13,.13),1.827)
    stem(p,r,False,.189,branch)
    prev=branch
    for j in range(13):
        k=j/13.
        tip=add(prev,(r.uniform(-.08,.11),r.uniform(-.09,.083),r.uniform(.468,.709)))
        p.tube(prev,tip,.138*(1-k)+.009,"trunk_brown",8,end=.138*(1.-k-1/13.)+.009)
        length=(2.441+r.uniform(-.25,.204))*(1-k**1.43)
        for i in range(6):
            a=tau*i/6.+j*1.912+r.uniform(-.39,.32)
            axis=(cos(a),sin(a),r.uniform(-.23,.11)+.765*k**2)
            across=(-sin(a),cos(a),.0)
            start=blend(prev,tip,r.uniform(.01,.574))
            w=length*r.uniform(.699,1.147)
            knuckle=add(add(start,axis,.55*w),(0,0,.21))
            end=add(start,axis,w)
            radius=.041*(1.-.74*k)
            p.tube(start,knuckle,radius,"trunk_olive",5,end=radius*.756)
            p.tube(knuckle,end,radius*.76,"trunk_grey",5,end=.006)
            s=.51+r.uniform(.002,.131)-.242*k
            level=r.choice((0,1,1,2))
            p.oval(*knuckle,s*1.235,s*1.244,s*.512,"pine",6,3,r,.702)
            p.oval(*blend(knuckle,end,.683),s*1.119,s*1.11,s*.488,f"leaf2_{level}",6,3,r,.77)
            for h in range(5):
                b=blend(knuckle,end,.195*h)
                side=1 if h%2 else -1
                d=add(add(b,across,s*side),axis,s*.32)
                aa=add(d,axis,-.394*s)
                bb=add(d,axis,.728*s)
                peak=add(add(b,(0.,0.,1.),.22*s),across,s*.34*side)
                p.panel([b,aa,peak,bb],f"leaf2_{level}")
                spray(p,r,peak,a+side*.58,level if h!=3 else 2,2,s*.613)
        prev=tip
    p.oval(*tip,.269,.266,.542,"leaf2_2",6,4,r,.66)


def edges(c):
    # The cream return in the east strip. Neither the real height nor
    # the hidden part of the inside face can be inferred from the trees.
    p=c.part(n.KEY,"eastBeds")
    l,r,a,b=g.BOX
    wall=.187
    base=1.903
    with p.at(n.X,n.Y,0.,n.ANGLE):
        p.block(l+wall,r-wall,a+wall,b-wall,base,2.34,"soil")
        for x,y,u,v in [(l,a,r,a+wall),(l,b-wall,r,b),(l,a+wall,l+wall,b-wall),(r-wall,a+wall,r,b-wall)]:
            p.block(x,u,y,v,base,2.674,"sandstone")
            p.block(x-.019,u+.019,y-.019,v+.019,2.674,2.723,"porcelain")
    c.obstacle(n.KEY,*n.world((l+r)/2,(a+b)/2),r-l+.038,b-a+.038,base,2.723-base,n.ANGLE)


def outside():
    r=Random(364713)
    for j,(u,h) in enumerate(g.POINTS):
        yield "dark",u,g.NORTH_ROW+r.uniform(-.363,.413),h
    for u,h in g.CROWNS:
        yield "fir",u,g.SOUTH_ROW+r.uniform(-.149,.233),h
    for x,y,h in g.EAST:
        yield "east",x,y,h
    for u in (-80.,-74.98,-70.66,-65.11,-33.2,-29.37):
        yield "dark",u,-31.91+r.uniform(-.847,.339),r.uniform(7.55,9.33)
    # Extension outside the calibrated crop. Leave the basketball court
    # return unobstructed and follow the measured cast of the near lane.
    for u in (-85.,-79.,-72.8,-67.,-62.76,-56.8,-50.3,-46.19,-41.,-35.,-31.2,
              -24.71,-19.44,-14.83,-10.77,29.33,34.1,38.81,44.48):
        yield "fir",u,-51.774+r.uniform(-.27,.237),r.uniform(7.727,10.287)
    for u in (-34.44,-30.608):
        yield "screen",u,-30.163,r.uniform(13.09,17.977)
    # Glimpses of a higher deciduous rear row and a hedge against the
    # outside of the practice wall. Do not extend through the boundary.
    for j in range(8):
        yield "screen",-90.391+r.uniform(-1.19,2.23),-15.088+j*7.564,r.uniform(16.24,23.)
    for j in range(21):
        yield "hedge",-79.11+5.813*j,40.969+r.uniform(-.226,.211),r.uniform(1.434,2.984)


def margin(c,s):
    import numpy as np
    import north_wood
    import court_tree
    from monument_check import profile
    # Mount on the triangles used by this mesh resolution, not a second
    # interpolation on the DEM (the two disagree near the basketball pad).
    shape=c.parts["land_terrain"][0]
    pts=list(outside())
    xy=np.asarray([n.world(u,v) for _,u,v,h in pts])
    ground=np.asarray(shape.vertices)[np.asarray(shape.faces)]
    near=(ground[:,:,:2].min(1)<xy.max(0)+.1).all(1)&(ground[:,:,:2].max(1)>xy.min(0)-.1).all(1)
    grade=profile(ground[near],xy,False)
    if not np.isfinite(grade).all():raise ValueError("Missed verge")
    r=Random(364711)
    l,right,a,b=g.BOX
    edges(c)
    library={}
    def template(label,i):
        tag=label+str(i)
        if tag not in library:
            p=c.part(g.KEY,tag)
            rand=Random(363711+len(label)*100+i)
            if label=="fir":
                whorls(p,rand)
                p.vertices[:]=[(x,.591*y if z>1.3 else .879*y,z) for x,y,z in p.vertices]
            elif label=="dark":
                court_tree.crown(p,364942+i,False,(2,2,0,2)[i])
                p.vertices[:]=[(x*.535,y*.535,z) for x,y,z in p.vertices]
            elif label=="hedge":
                north_wood.low(p,rand,(2,0,2,1)[i])
                p.vertices[:]=[(x*1.338,y*.456,z) for x,y,z in p.vertices]
            else:
                north_wood.high(p,rand,(4,2,0,1)[i],(.59,.51,.42,.617)[i])
                # Clear both the fence and the height of vehicles below.
                p.vertices[:]=[(x*.877,y*.877,z*1.353 if z<5. else z+1.765)
                               for x,y,z in p.vertices]
            library[tag]=(p,max(z for x,y,z in p.vertices))
        return library[tag]
    for (name,u,v,h),(x,y),z in zip(pts,xy,grade,strict=True):
        p,H=template("border" if name in ("screen","east") else name,r.randrange(4))
        if l<u<right and a<v<b:z=2.34
        yaw=r.uniform(-3.14,3.14)
        if name in ("fir","hedge"):
            # Long axis nearly parallel to the kerb, alternate sides.
            yaw=n.ANGLE+yaw*.0185+(0. if yaw<0. else 3.14159265)
        c.instance(p,x,y,float(z),yaw,h/H)
        side={"hedge":1.337,"fir":.495,"dark":.496}.get(name,.62)
        width=5.244*h/H if name=="hedge" else side
        c.obstacle(g.KEY,x,y,width,side,float(z)-.19,h+.19,n.ANGLE)
        s.free(x,y,side,side,margin=1.12)
