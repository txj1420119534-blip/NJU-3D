"""Measured roof profiles of the material centre and the long shop behind it.

Names follow the September 2024 campus guide. Only the red building is
labelled. The back walls, internal depths and the loading yard are estimates.
"""
from contextlib import ExitStack
from math import pi
from shapely.geometry import Polygon

import poly_site as a

RED="northCourt"
SHOP="northWorks"
# Distances of the unobserved northern eaves, in the front building's axes.
N=a.K+4.884
Q=a.E+a.W-a.T
BASE=2.949
HALL_BASE=2.422
GUTTER=.653


def solids(c,key,p,location,angle):
    def make(l,r,s,n,b,h,tone="stone"):
        p.block(l,r,s,n,b,h,tone)
        c.obstacle(key,*location((l+r)*.5,(s+n)*.5),r-l,n-s,b,h-b,angle)
    return make


def tile(p,d,tri):
    # Split along lines of equal height. The course shadows and red caps
    # follow the actual inclined roof when viewed from any direction.
    x,y,z=tri
    if (y[0]-x[0])*(z[1]-x[1])<=(z[0]-x[0])*(y[1]-x[1]):
        raise ValueError(("folded roof",tri))
    p.panel(tri,"slope_red")
    lo,hi=sorted((min(q[2] for q in tri),max(q[2] for q in tri)))
    for j in range(1,18):
        line=lo+(hi-lo)*j/18
        parts=[]
        for i,u in enumerate(tri):
            v=tri[i-1]
            if (u[2]-line)*(v[2]-line)>=0.:continue
            t=(line-u[2])/(v[2]-u[2])
            parts.append((u[0]+(v[0]-u[0])*t,u[1]+(v[1]-u[1])*t,line))
        if len(parts)==2:d.tube(*parts,.016,"slope_scarlet",5)


def roof(p,d):
    w,i,t=a.W,a.I,a.T
    low=a.eave()+[(w,Q),(i,Q),(i,N),(-i,N),(-i,Q),(-w,Q)]
    outer=Polygon(low)
    p.prism(outer,a.H-.495,a.H,"pearl")
    p.prism(outer.buffer(.022,join_style="mitre"),a.H-.052,a.H+.047,"tile_dark")
    top=a.curb()
    lip=Polygon(top)
    # Recessed flat centre with parapet, pale coping and a dark membrane.
    p.prism(lip,a.R-.57,a.R-.414,"membrane")
    p.prism(lip.difference(lip.buffer(-.203,join_style="mitre")),a.R-.43,a.R,"clad")
    cap=lip.buffer(.026,join_style="mitre")
    d.prism(cap.difference(lip.buffer(-.238,join_style="mitre")),a.R-.047,a.R+.014,"white")
    for k in (-1,1):d.tube((k*t,a.K,a.R-.361),(k*t,a.E,a.R),.114,"terra",8)
    low=[(*b,a.H+.047) for b in low]
    high=[(*b,a.R-.361) for b in top]+[(-t,a.E,a.R),(t,a.E,a.R)]
    links=[0,0,0,1,2,3,4,5,5,5,9,9,6,7,8,8]
    for j,y in enumerate(low):
        x=low[j-1]
        u,v=high[links[j-1]],high[links[j]]
        tile(p,d,(x,y,v))
        if u!=v:tile(p,d,(x,v,u))
        d.tube(x,y,.078,"tile_dark",7)
        valley=j in (2,3,6,7,12,13)
        d.tube(y,v,.073 if valley else .106,"tile" if valley else "terra",7)


def body(c,p):
    # Recessed entrance, two paired flanking bays and projecting wings.
    make=solids(c,RED,p,a.world,a.ANGLE)
    i=a.I+GUTTER
    x=a.W-GUTTER
    front=a.D+GUTTER
    up=a.H-.495
    for k in (-1,1):
        l,r=sorted((i*k,x*k))
        make(l,r,GUTTER,Q-GUTTER,1.32,up,"clad")
    make(-i,i,front,N-GUTTER,1.33,up,"clad")
    u=a.C-GUTTER
    for k in (-1,1):
        l,r=sorted((2.929*k,u*k))
        make(l,r,a.F+GUTTER,front,1.34,up,"clad")
    p.block(-2.929,2.929,a.F+GUTTER,front,6.63,up,"clad")
    make(-2.929,2.929,1.476,front,1.42,6.63,"shadowline")
    for k in (-1,1):
        l,r=sorted((i*k,x*k))
        p.block(l-.066,r+.066,GUTTER-.079,Q-GUTTER+.069,6.434,6.892,"porcelain")
        p.block(l-.046,r+.046,GUTTER-.051,Q-GUTTER+.055,1.68,3.165,"slate")
    p.block(-i,i,front-.079,N-GUTTER+.069,6.434,6.892,"porcelain")
    p.block(-i,i,front-.064,N-GUTTER+.063,1.68,3.165,"slate")
    p.block(-u-.053,u+.053,a.F+GUTTER-.079,front-.076,6.63,6.892,"porcelain")


def ridge(p,d,width,depth,h,r,tone,weather=False):
    # A folded edge and vertical gable return close the two sloping sheets.
    x=width*.5
    y=depth*.5
    z=h+r
    p.box(0.,y,h-.112,width,depth,.188,"clad")
    for k in (-1,1):
        b=y*(1+k)
        row=[(-x,b,h),(x,b,h),(x,y,z),(-x,y,z)]
        p.panel(row if k==-1 else row[::-1],tone)
        p.box(0,b,h-.09,width,.123,.186,"clad" if weather else tone)
        g=[(k*x,0.,h-.019),(k*x,depth,h-.019),(k*x,y,z)]
        p.panel(g if k==1 else g[::-1],"clad")
        for end in (0.,depth):
            p.tube((k*x,end,h),(k*x,y,z),.115,tone,6)
        count=round(width/.401)
        for j in range(1,count):
            u=(j/count-.5)*width
            d.tube((u,b,h),(u,y,z),.027,"silver" if weather else "slope_rose",5)
            if weather and (j*41+13)%11<6:
                left=u-.182
                l=1.-.1*((j+1)*7%6)
                pts=[(left,b,h+.009),(u+.184,b,h+.009),
                     (u+.184,b-k*l*y,h+l*r+.009),(left,b-k*l*y,h+l*r+.009)]
                d.panel(pts if k==-1 else pts[::-1],"canopy_oxide" if j%2 else "roof_rust")
    p.tube((-x,y,z),(x,y,z),.101,"porcelain" if weather else "rose_eave",8)


def stores(c,p,h,d):
    x=a.WIDTH*.5-.538
    z=a.M-.201
    make=solids(c,SHOP,p,a.rear,a.HALL)
    make(-x,x,1.481,a.LENGTH-.545,1.608,z,"porcelain")
    make(-x,-16.088,.545,1.481,1.622,z,"porcelain")
    make(16.088,x,.545,1.481,1.622,z,"porcelain")
    for j in range(5):
        u=7.145*(j-2.)
        l,r=u-1.843,u+1.843
        make(l,r,.545,1.481,1.629,z,"porcelain")
        p.block(l-.074,r+.074,.478,.577,HALL_BASE-.255,2.846,"slate")
        if j==4:continue
        p.block(r,r+3.459,.545,1.481,7.772,z,"porcelain")
        p.block(r,r+3.459,.545,1.481,1.709,HALL_BASE,"service")
        p.block(r,r+3.459,1.425,1.492,HALL_BASE,7.772,"iron")
    ridge(h,d,a.WIDTH,a.LENGTH,a.M,.694,"rose")
    u=x+5.339
    make(u-3.742,u+3.742,.394,17.824,1.537,7.21,"clad")
    with h.at(u,-.216),d.at(u,-.216):
        ridge(h,d,8.211,18.616,7.405,1.228,"canopy_tin",True)


def cameras(c):
    for name,title,eye,goal,lens in (
        ("Aerial","北侧双坡屋面和南侧红顶",(-43.,-41.,57.),(0.,19.,5.),33.2),
        ("Approach","金陵大道北望",(2.859,-19.91,4.181),(1.713,2.,6.489),20.27),
        ("Entry","研究中心门廊",(-6.716,-9.17,4.041),(.517,.128,5.251),21.67),
        ("West","西侧翼部与窗列",(-32.337,-6.661,4.228),(-21.481,7.237,6.293),25.),
        ("East","东侧看退进",(32.544,-11.22,8.36),(12.531,4.361,7.812),24.),
        ("Rear","从后院看北立面",(6.33,32.85,4.127),(3.829,14.615,7.14),19.6),
        ("Deck","从东北看平顶与翼部",(25.423,24.627,27.277),(7.64,8.489,11.25),26.74),
        ("Yard","双坡长屋与侧棚",(-24.145,23.513,4.088),(-.824,35.441,6.671),22.84),
        ("Shed","锈迹与折面",(34.223,24.571,5.462),(24.611,35.185,6.998),23.28)):
        c.camera("Poly"+name,"高分子楼一带 · "+title,a.world(*eye),a.world(*goal),lens)
    for label,title,eye,target,width in (
        ("Front","南立面",(0.,-64.,8.354),(0.,0.,8.354),51.55),
        ("Back","北立面",(0.,75.,8.354),(0.,9.,8.354),51.55),
        ("Side","东立面",(81.,8.424,8.354),(0.,8.424,8.354),26.92),
        ("Left","西立面",(-81.,8.424,8.354),(0.,8.424,8.354),26.92)):
        c.camera("Poly"+label,"高分子工程材料研究中心 · "+title,
                 a.world(*eye),a.world(*target),51.,ortho=width)
    for k,title,v in (("Front","南",-74.),("Back","北",85.)):
        c.camera("PolyStore"+k,"双坡长屋 · "+title+"立面",
                 a.rear(4.7,v,6.57),a.rear(4.7,13.,6.57),51.,ortho=58.2)


def build(c,s):
    c.group(RED,"高分子工程材料研究中心 · 红顶楼",ref="2024-09 guide · VR 3-05, 3",
            xy=a.world(0.,8.75))
    with ExitStack() as stack:
        parts=[c.part(RED,k,n) for k,n in (("body",0),("tiles",0),("ridges",1))]
        for p in parts:stack.enter_context(p.at(a.X,a.Y,0.,a.ANGLE))
        body(c,parts[0])
        roof(*parts[1:3])
    s.free(*a.world(0.,8.77),a.W*2.,Q-a.F,a.ANGLE)
    c.group(SHOP,"网球场东侧 · 双坡长屋及侧棚（用途待核）",
            ref="VR 3-05, 3 · guide outline only",xy=a.rear(0.,12.5),confidence="provisional")
    with ExitStack() as stack:
        parts=[c.part(SHOP,k,n) for k,n in (("body",0),("roof",0),("seams",1))]
        for p in parts:stack.enter_context(p.at(*a.rear(0.,0.),0.,a.HALL))
        stores(c,*parts)
    s.free(*a.rear(4.64,12.5),54.2,a.LENGTH+.87,a.HALL)
    cameras(c)
