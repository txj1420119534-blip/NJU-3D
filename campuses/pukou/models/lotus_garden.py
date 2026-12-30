"""Minghu garden. Two lotus ponds, a stone weir and the south teaching wing.

Coordinates are global metres. The raised beds, deck piles, hiding edges and
seasonal vegetation are estimates. See survey/minghu_fit.py for observations.
"""
from collections import Counter
from math import sin,cos,pi,tau,hypot,ceil,atan2
from random import Random

import numpy as np
from stations import ENTRY
from shapely import (box, difference, constrained_delaunay_triangles, get_coordinates,
                     get_parts, orient_polygons, points, distance, contains_xy)
from shapely.geometry import Point, LineString

import minghu as m
from materials import MAT

KEY="minghu"
Z=m.LANDING
L=m.LEVEL
SILL=LineString(m.RIDGE)


def profile(x,y):
    h=m.profile(x,y)
    near=np.asarray(distance(points(x,y),m.DECK))
    level=np.minimum(h,Z-.478)
    h+=m.curve(1.35,.79,near)*(level-h)
    return h


def drain(s):
    # Lower the original raster below the local skin. Keep legacy reserve
    # outlines for the procedural nursery. Its stock is excluded at siting.
    x0,y0,x1,y1=m.LIMITS
    select=((s.xx>=x0-11)&(s.xx<=x1+9)&(s.yy>=y0-26)&(s.yy<=y1+15))
    x,y=s.xx[select],s.yy[select]
    d=np.minimum.reduce([x-x0,x1-x,y-y0,y1-y])
    factor=m.curve(-6.4,.0,d)
    target=m.profile(x,y)-.174*m.curve(-2.,2.,d)-.019
    h=s.zz[select]
    h=h+(target-h)*factor
    # The coarse plateau at the south teaching wing rose through the
    # accessible apron. Bring both centre and edges of Kongzi Road down
    # to the top landing, without lowering the steps by the entrance.
    road=m.curve(-166.,-147.,x)*m.curve(-108.,-125.,x)
    road*=m.curve(-307.,-314.6,y)*m.curve(-324.,-320.,y)
    h+=(-3.91-h)*road
    support=distance(points(x,y),m.DECK)<s.step*1.415+.04
    h[support]=np.minimum(h[support],Z-.52)
    wet=distance(points(x,y),m.SHORE)<s.step*1.415+.19
    h[wet]=np.minimum(h[wet],m.LEVEL-.382)
    s.zz[select]=h
    s.water.extend(m.WATERS)


def support(s):
    # Both the reduced street study and the detailed lake need the
    # same subgrade. In the former, the original basin is still visible.
    # The safety margin around the old ponds can reach the road even
    # though the shoreline is north of y=-376. On both grids the row
    # at y=-376 remains submerged. Restore only rows strictly south.
    select=(s.xx>=-180.)&(s.xx<=m.LIMITS[2]+9.)&(s.yy>=-409.)&(s.yy<=-379.01)
    x,y,h=s.xx[select],s.yy[select],s.zz[select]
    edge=m.curve(-180.,-161.,x)*m.curve(-379.01,-380.,y)*m.curve(-409.,-400.,y)
    h+=(ENTRY-h)*edge
    s.zz[select]=h


def skin(p,land,formula,base_z,mat):
    """Join cut cells into one closed indexed sheet with no internal walls."""
    faces=orient_polygons(get_parts(constrained_delaunay_triangles(land)))
    raw=get_coordinates(faces).reshape(-1,4,2)[:,:3]
    q,indices=np.unique(raw.reshape(-1,2).round(6),axis=0,return_inverse=True)
    tri=indices.reshape(-1,3)
    height=formula(*q.T)
    n=len(q)
    top=np.c_[q,height]
    base=np.c_[q,np.broadcast_to(base_z,(n,))]
    t=tri.tolist()
    edges=Counter((a,b) for f in t for a,b in zip(f,f[1:]+f[:1]))
    if max(edges.values())>1:raise ValueError("Non-manifold lake cells")
    side=[(a+n,b+n,b,a) for a,b in edges if (b,a) not in edges]
    p.add(np.vstack([top,base]).tolist(),t+(tri[:,::-1]+n).tolist()+side,mat)
    return q[tri].mean(axis=1).T


def bank(c,s):
    # Clip each local metre cell against the two surveyed ponds. Adjacent
    # cells share their cut vertices. Close the perimeter and both holes.
    p=c.part(KEY,"bank")
    x0,y0,x1,y1=m.LIMITS
    xx=np.linspace(x0,x1,148)
    yy=np.linspace(y0,y1,64)
    x,y=np.meshgrid(xx[:-1],yy[:-1])
    cells=box(x.ravel(),y.ravel(),(x+xx[1]-xx[0]).ravel(),(y+yy[1]-yy[0]).ravel())
    land=difference(cells,m.SHORE.buffer(-.096,quad_segs=2))
    def formula(x,y):
        height=profile(x,y)
        edge=np.minimum.reduce([x-x0,x1-x,y-y0,y1-y])
        for k in np.flatnonzero(edge<.002):height[k]=s.bed(x[k],y[k])+.012
        return height
    u,v=skin(p,land,formula,L-1.21,"turf1")
    band=np.clip(np.rint(2.+.71*np.sin(u*.16-v*.058)+.57*np.cos(.38*v+.05*u)+
                         .39*np.sin(.205*u+.19*v)+.191*np.cos(.71*u-.639*v)),0,4).astype(int)
    p.materials[:len(u)]=(MAT["turf0"]+band).tolist()
    # A lake surface recessed into the retaining wall, with separate water
    # and stone objects for inspection below the platform.
    water=c.part(KEY,"water")
    curb=c.part(KEY,"wall")
    cop=c.part(KEY,"coping",1)
    rng=Random(378)
    for lake in m.WATERS:
        water.prism(lake.buffer(.019,quad_segs=1),L-.36,L,"lake_green")
        ring=lake.exterior.segmentize(.954)
        mats=("rock","rock","rock","ash3","socle")
        for k,(a,b) in enumerate(zip(ring.coords,ring.coords[1:])):
            if max(SILL.distance(Point(q)) for q in (a,b))<.692:continue
            h0,h1=float(profile(*a)),float(profile(*b))
            if min(m.DECK.distance(Point(q)) for q in (a,b))<.376:
                h0,h1=min(h0,Z-.544),min(h1,Z-.544)
            segment(curb,a,b,L-.316,L-.316,h0+.043,h1+.043,.342,rng.choice(mats),.002)
            segment(cop,a,b,h0+.037,h1+.037,h0+.117,h1+.117,.381,
                    ("stone","granite","granite","ash2")[k%4],-.0048)


def segment(p,a,b,h0,h1,t0,t1,w,mat,lap=0.):
    x,y=a
    u,v=b
    d=hypot(u-x,v-y)
    if d<.0002:return
    tx,ty=(u-x)/d,(v-y)/d
    r,s=-ty*w/2,tx*w/2
    x,y=x-lap*tx,y-lap*ty
    u,v=u+lap*tx,v+lap*ty
    q=[(x-r,y-s),(u-r,v-s),(u+r,v+s),(x+r,y+s)]
    p.add([(*p0,h) for hs in ((h0,h1,h1,h0),(t0,t1,t1,t0)) for p0,h in zip(q,hs)],
          [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)


def grade(p,g,formula,mat,thick=.17,step=.675):
    start=len(p.vertices)
    p.prism(g.segmentize(step),-thick,0.,mat)
    pts=np.asarray(p.vertices[start:])
    pts[:,2]+=formula(pts[:,0],pts[:,1])
    p.vertices[start:]=list(map(tuple,pts))


def path(c):
    p=c.part(KEY,"paths")
    joints=c.part(KEY,"pebbles",1)
    rng=Random(47004)
    for line,width,label in [(m.TRACK,m.TRACK_W,"明湖小径"),(m.BACK,1.505,"明湖西径")]:
        c.lanes.append(dict(name=label,width=width,points=list(line.coords)))
        area=line.buffer(width/2.,cap_style="flat",quad_segs=3)
        # Underlap the deck to avoid a one-frame daylight slit, but keep
        # the curved pavers and the timber apron exposed.
        area=area.difference(m.DECK.buffer(-.082)).difference(m.APRON.buffer(-.065))
        grade(p,area,lambda x,y:m.profile(x,y)+.046,"pebble_path",.273)
        # Fine edge tracery and individual flush stones, not a dotted kerb.
        for j in range(int(line.length/.074)):
            t=rng.uniform(.2,line.length-.1)
            a,b=line.interpolate(t).coords[0]
            u,v=line.interpolate(t+.06).coords[0]
            theta=atan2(v-b,u-a)
            r=rng.uniform(-width*.456,width*.456)
            x,y=a-sin(theta)*r,b+cos(theta)*r
            if not area.contains(Point(x,y)):continue
            z=float(m.profile(x,y))+.047
            w=rng.uniform(.018,.057)
            joints.oval(x,y,z,w,.017,.006,rng.choice(("stone","pale","socle","terrace_tan")),6,2,rng,.12)
    a=c.part(KEY,"entry")
    # The fall is cubic along Y. Break the slab across the slope at
    # intervals below 0.4 m or a long diagonal can miss it by 12 cm.
    from shapely import intersection
    cuts=np.linspace(-334.,-318.,45)
    strips=intersection(m.APRON,box(-150.,cuts[:-1],-125.,cuts[1:]))
    skin(a,strips,lambda x,y:m.plaza(x,y)-.016,Z-.466,"deck_tile")
    # Kerb at the street is flush in the centre.
    edge=c.part(KEY,"borders",1)
    for j in (1,7):
        v=m.APRON.exterior.coords
        i0,i1=(1,2) if j==1 else (7,0)
        seg=LineString([v[i0],v[i1]])
        vals=np.linspace(0.,seg.length,1+ceil(seg.length/.594))
        xy=[seg.interpolate(t).coords[0] for t in vals]
        for a,b in zip(xy,xy[1:]):
            h0,h1=float(m.plaza(*a)),float(m.plaza(*b))
            segment(edge,a,b,h0-.15,h1-.15,h0+.012,h1+.012,.377,"deck_brick",-.004)

def arcs(inset):
    # Outward arcs on two intersecting offsets. Use the lower joint only.
    from math import acos
    (x,y,r),(u,v,t)=m.DECKS
    r-=inset
    t-=inset
    d=hypot(u-x,v-y)
    a=atan2(v-y,u-x)
    alpha=acos((r*r+d*d-t*t)/(2*r*d))
    beta=acos((t*t+d*d-r*r)/(2*t*d))
    return [(x,y,r,-pi-.288,a-alpha),(u,v,t,a-pi+beta,.492)]


def lookout(c):
    p=c.part(KEY,"discs")
    p.prism(m.DECK,Z-.359,Z-.045,"socle")
    p.prism(m.DECK.buffer(-.012),Z-.048,Z-.009,"deck_brick")
    cap=c.part(KEY,"piles")
    rng=Random(4521)
    for i,(cx,cy,r) in enumerate(m.DECKS):
        cap.cyl(cx,cy,L-1.12,.379,Z-L+.865,"wood",16)
        n=12 if not i else 10
        for j in range(n):
            a=tau*(j+.334)/n
            x,y=cx+(r-.681)*cos(a),cy+(r-.681)*sin(a)
            cap.cyl(x,y,L-1.165,.233,Z-L+.847,"timber",14)
            cap.cyl(x,y,L-.157,.246,.283,"socle",14)
            cap.cyl(x,y,Z-.496,.344,.16,"oak",14)
            cap.tube((cx,cy,Z-.377),(x,y,Z-.377),.133,"wood",7)
            c.obstacle(KEY,x,y,.468,.468,L-.61,Z-L+.28)
    tile=c.part(KEY,"paving",1)
    # Dark stretcher bond, exposed fired-clay rim and a band across the
    # join. Preserve continuous geometry directly below all mortar joints.
    from shapely import intersection
    for x,y,r in m.DECKS:
        field=Point(x,y).buffer(r-.516,quad_segs=45)
        field=field.difference(m.DISCS[0 if r<6 else 1].buffer(.14))
        cells=[]
        for j in range(-30,31):
            b=y+.266*j
            for i in range(-15,16):
                a=x+.518*(i+.5*(j%2))
                if hypot(a-x,b-y)>r:continue
                cells.append([a-.253,b-.126,a+.253,b+.126])
        parts=get_parts(intersection(box(*np.array(cells).T),field))
        for shape in parts:
            if shape.area<.00016:continue
            tile.prism(shape,Z-.015,Z,rng.choice(("deck_tile","deck_tile","deck_seam","deck_tile","socle")))
    edge=c.part(KEY,"rim",1)
    rail=c.part(KEY,"rail")
    pins=c.part(KEY,"balusters",1)
    for x,y,r,t0,t1 in arcs(.227):
        length=r*(t1-t0)
        def pt(t,off=0.):return x+cos(t)*(r+off),y+sin(t)*(r+off)
        n=ceil(length/1.637)
        for i in range(n+1):
            t=t0+i*(t1-t0)/n
            x1,y1=pt(t)
            if i<n or (x,y)==m.DECKS[1][:2]:
                rail.cyl(x1,y1,Z-.049,.048,1.16,"lake_rail",10)
                pins.cyl(x1,y1,Z,.077,.093,"bronze",10)
                pins.cyl(x1,y1,Z+1.063,.068,.081,"bronze",10)
            if i==n:continue
            k=(t1-t0)/n
            # Each handrail span follows the curve, owning one support.
            for j in range(4):
                a,b=pt(t+k*j/4),pt(t+k*(j+1)/4)
                dist=hypot(b[0]-a[0],b[1]-a[1])
                for h,d,material in ((.143,.022,"lake_rail"),(.95,.023,"lake_rail"),
                                     (1.092,.041,"wood")):
                    rail.tube((*a,Z+h),(*b,Z+h),d,material,9)
                c.obstacle(KEY,(a[0]+b[0])/2,(a[1]+b[1])/2,dist+.024,.086,Z-.055,1.198,
                           atan2(b[1]-a[1],b[0]-a[0]))
            for j in range(1,12):
                a,b=pt(t+k*j/12)
                pins.cyl(a,b,Z+.133,.013,.826,"lake_rail",6)
            for j in range(7):
                a,b=pt(t+k*j/7,-.015),pt(t+k*(j+1)/7,-.015)
                segment(edge,a,b,Z-.018,Z-.018,Z+.003,Z+.003,.456,
                        "deck_brick" if rng.random()<.69 else "roof_rust",-.005)
    # Break the landing into rectangular cast paving slabs. The two discs
    # sit proud of the paving by 9 mm.
    tile=c.part(KEY,"apron_paving",1)
    apron=m.APRON.buffer(-.19).difference(m.DECK.buffer(.019))
    cells=[]
    for j in range(17):
        for i in range(29):
            x=-150.09+.88*i
            y=-332.918+.91*j
            cells.append((x,y,x+.867,y+.9))
    for q in get_parts(intersection(box(*np.array(cells).T),apron)):
        if q.area<.004:continue
        grade(tile,q,lambda x,y:m.plaza(x,y)+.004,
              rng.choice(("bluebrick1","bluebrick4","bluebrick3","bluebrick1")),thick=.054)


def stone(c):
    rng=Random(7105)
    p=c.part(KEY,"sill")
    sill=SILL
    # Cap the narrow stone weir. No bridge connection to the opposite lawn.
    z=-4.914
    for j in range(4):
        n=18+j
        for i in range(n):
            a=sill.interpolate((i+.06)/n,normalized=True).coords[0]
            b=sill.interpolate((i+.98)/n,normalized=True).coords[0]
            bottom=L-.152+.347*j
            segment(p,a,b,bottom,bottom,bottom+.339,bottom+.339,
                    1.286-.056*j,rng.choice(("soil","rock","ash3","socle","outer")))
    for i in range(161):
        a,b=sill.interpolate(rng.random(),normalized=True).coords[0]
        high=z if m.DECK.distance(Point(a,b))>1.48 else z-.277
        p.oval(a+rng.choice((-1,1))*rng.uniform(.38,.631),b,high+rng.uniform(-.412,.043),
               rng.uniform(.166,.388),rng.uniform(.233,.719),rng.uniform(.116,.348),
               rng.choice(("socle","slate","soil","rock","outer")),8,4,rng,.52)
    for a,b in zip(m.RIDGE,m.RIDGE[1:]):
        c.obstacle(KEY,(a[0]+b[0])*.5,(a[1]+b[1])*.5,hypot(b[0]-a[0],b[1]-a[1]),1.12,
                   L-.28,1.87,atan2(b[1]-a[1],b[0]-a[0]))
    # Upright pale limestone spires, rooted in talus. No inferred text.
    p=c.part(KEY,"rockery")
    for i in range(32):
        t=rng.random()*tau
        d=rng.random()**.692
        x=-140.46+5.13*d*cos(t)
        y=-365.42+2.405*d*sin(t)
        radius=rng.uniform(.574,1.391)
        h=(1.-d*.582)*rng.uniform(4.46,7.289)
        base=-5.663
        ax,ay=rng.uniform(-.61,.61),rng.uniform(-.44,.44)
        v=[]
        for k in range(7):
            r=radius*(1.12-.481*(k/6.)**2)
            for j in range(9):
                a=j*tau/9.+.173*sin(k*1.673)+t
                s=r*rng.uniform(.68,1.18)
                v.append((x+s*cos(a)+ax*k/6.,y+.78*s*sin(a)+ay*k/6.,
                          base+h*k/6.+rng.uniform(-.155,.16)))
        faces=[tuple(range(8,-1,-1)),tuple(range(54,63))]
        for k in range(6):
            for j in range(9):
                a,b=k*9+j,k*9+(j+1)%9
                faces.append((a,b,b+9,a+9))
        p.add(v,faces,rng.choice(("stone","shell","granite","pearl","seam","cap_cold")))
        c.obstacle(KEY,x,y,radius*1.42,radius*1.27,base,h)
        for k in range(7):
            p.oval(x+rng.uniform(-1.32,1.32),y+rng.uniform(-1.48,1.48),base+.46,
                   .785,.62,.777,rng.choice(("rock","shell","seam","outer")),8,4,rng,.68)
    for x,y in [(-88.58,-332.30),(-81.72,-334.172+1.67),(-67.21,-332.19),
                (-147.934,-334.38),(-124.628,-327.283),(-44.834,-330.78),(-79.1,-376.79)]:
        for j in range(3):
            a,b=x+rng.uniform(-.492,.515),y+rng.uniform(-.252,.191)
            z=float(m.profile(a,b))
            if m.TRACK.distance(Point(a,b))<1.106:continue
            p.oval(a,b,z+.243,.529,.294,.433 if not j else .296,
                   rng.choice(("stone","shell","granite")),8,5,rng,.72)
            c.obstacle(KEY,a,b,.86,.597,z-.25,.877)

def petal(p,x,y,z,a,r,h,w,col):
    # Cup-shaped petals. Midrib bows outward, tip comes back up.
    u,v=cos(a),sin(a)
    def pt(t,s):
        radius=r*(.073+.92*t+.211*sin(pi*t))
        a=w*s*sin(pi*(t**.817))**.672
        dz=h*(t**1.783+.19*s*s*sin(pi*t))
        return x+radius*u-a*v,y+radius*v+a*u,z+dz
    # Each petal has a hollow centre rib, two raised edges and a swept tip.
    verts=[pt(0.,0.)]+[pt(k,j) for k in (.171,.435,.711,.889) for j in (-1.,0.,1.)]+[pt(1.,0.)]
    f=[(0,2,1),(0,3,2),(10,11,13),(11,12,13)]
    for k in (1,4,7):
        f.extend(((k,k+1,k+4,k+3),(k+1,k+2,k+5,k+4)))
    p.add(verts,f,col)


def blossom(p,rng,x,y,h):
    p.tube((x-.073,y+.037,-.19),(x,y,h),.009,"lotus_mid",5,end=.0067)
    p.frustum(x,y,h,.015,.035,.057,"lemon",9)
    for j in range(12):
        a=tau*j/12
        p.oval(x+.044*cos(a),y+.044*sin(a),h+.041,.005,.005,.019,"yellow",4,2)
    for j in range(7):
        a=tau*j/7
        p.oval(x+.023*cos(a),y+.023*sin(a),h+.057,.0055,.0055,.004,"honey",4,2)
    for j in range(16):
        a=tau*(j%8)/8+j*.045
        petal(p,x,y,h,a,.136 if j<8 else .089,
              rng.uniform(.046,.097) if j<8 else rng.uniform(.093,.134),
              .049 if j<8 else .034,
              rng.choice(("lotus_rose","lotus_pink")) if j<8 else
              rng.choice(("lotus_pale","lotus_rose")))


def patch(p,rng,n,floating,summer):
    palette=("lotus_deep","lotus_mid","lotus_light","lotus_olive")
    if not floating and not summer:palette+=("lotus_warm","lotus_olive","reed","lotus_deep","lotus_mid","lotus_olive")
    for i in range(n):
        for j in range(n):
            x=(i-(n-1)*.5)*.588+rng.uniform(-.216,.216)
            y=(j-(n-1)*.5)*.588+rng.uniform(-.216,.216)
            t=rng.uniform(0.,tau)
            r=rng.uniform(.227,.415)
            col=rng.choice(palette)
            h=rng.uniform(.018,.069) if floating else rng.uniform(.524,1.561)
            # A thin folded bowl, supported by a leaning cylindrical petiole.
            if not floating:
                p.tube((x-.115*cos(t),y-.115*sin(t),-.175),(x,y,h),.0099,"lily",4,end=.006)
            k=11
            v=[(x,y,h)]
            faces=[]
            tip=rng.uniform(-.47,.47) if not floating else .043
            curve=rng.uniform(.064,.203) if not floating else .041
            for u in range(k):
                a=u*tau/k+t
                fall=tip*cos(a-1.77*t)
                rad=r*rng.uniform(.85,1.09)
                lift=r*(fall+curve+.123*sin(4*a))
                v.append((x+.464*r*cos(a),y+.464*r*sin(a),h+.466*r*(fall+curve*.62)))
                v.append((x+rad*cos(a),y+rad*sin(a),h+lift))
                l,rim=2*u+1,2*((u+1)%k)+1
                faces.extend([(0,l,rim),(l,l+1,rim+1),(l,rim+1,rim)])
            p.add(v,faces,col)
            if not floating and rng.random()<.26:
                p.add([(x-.015,y,h+.004),(x+.017,y,h+.004),
                       (x,y+.021,h+.006),(x,y-.015,h+.004)],[(0,1,2),(0,3,1)],"lotus_vein")
            chance=rng.random()
            if chance<(.062 if summer else .009) and not floating:
                blossom(p,rng,x+.251,y+.089,rng.uniform(1.363,1.817))
            elif .092<chance<.135 and not floating and not summer:
                width=rng.uniform(.95,1.657)
                p.tube((x,y,-.132),(x+.21,y-.17,width),.0072,"reed",4)
                p.frustum(x+.21,y-.17,width,.016,.061,.081,"socle",8)


def leaves(c,summer):
    # Prototypes are local to their clumps. Use the same roots when changing
    # the season, without generating a new garden or moving the cameras.
    rng=Random(18921)
    avoid=m.DECK.buffer(.433)
    for index,lake in enumerate(m.WATERS):
        extent=lake.difference(avoid).buffer(-.316)
        sparse=bool(index)
        x0,y0,x1,y1=extent.bounds
        # Main cover plus a narrow band of much smaller instances.
        centers=[]
        for n,inset,w in [(5,1.64,2.792),(2,.521,1.291)]:
            for j,y in enumerate(np.arange(y0+inset,y1,w)):
                for x in np.arange(x0+inset+(j%2)*w*.31,x1,w):
                    a=x+rng.uniform(-.175,.175)
                    b=y+rng.uniform(-.175,.175)
                    spot=Point(a,b)
                    if not extent.contains(spot):continue
                    d=extent.boundary.distance(spot)
                    if d<inset or (n==2 and d>2.97):continue
                    if sparse and rng.random()<.312:continue
                    if n==2 and any(hypot(u-a,v-b)<1.559 for u,v in centers):continue
                    if n==5:centers.append((a,b))
                    seed=rng.randrange(11 if n==5 else 7)
                    name=("lilypads" if sparse else "lotus")+f"_{n}_{seed}"
                    p=c.part(KEY,name)
                    if not p.vertices:patch(p,Random("garden/"+name),n,sparse,summer)
                    c.instance(p,a,b,L,rng.uniform(0.,tau),rng.uniform(.927,1.063))
    # Smaller groups at the deck let a viewer see below the guardrail.
    for j,(x,y) in enumerate([(-127.85,-342.35),(-129.43,-342.19),(-126.31,-342.25),
                              (-125.28,-341.43),(-122.99,-340.11),(-124.021,-341.1),
                              (-134.3,-341.19),(-132.692,-340.029),(-141.71,-342.667)]):
        p=c.part(KEY,"bud")
        if not p.vertices:blossom(p,Random(843),-.03,.061,1.74)
        if summer or j in (0,3,6):c.instance(p,x,y,L,j*2.38,1.18-j*.027)

def garden(c):
    from avenue_plants import broadleaf,cedar
    from landscape import willow,palm,distant
    rng=Random(42802)
    def use(a,b,family,seed,scale,high=0.):
        p=c.part(KEY,family+str(seed))
        if not p.vertices:
            r=Random(416+seed)
            if family=="willow":
                willow(p,r)
                # Weeping tips and the measured bank path overlap only
                # at the first two trees. Raise drooping branch tips.
                if seed in (0,1):
                    p.vertices[36:]=[(x,y,max(z,2.294+.091*z+.195*sin(3*x)))
                                      for x,y,z in p.vertices[36:]]
            elif family=="palm":
                # Taller ringed bole at the same measured root, leaving
                # the crown clear of the bowed path, including low fans.
                palm(p,r,extension=1.370)
            elif family=="cedar":cedar(p,seed)
            elif family=="tree":broadleaf(p,seed,seed%3)
            elif family=="dense":distant(p,r,seed%3,False)
        z=float(m.profile(a,b))+high
        c.instance(p,a,b,z,rng.uniform(0.,tau),scale)
        size=(.462 if family=="palm" else .566)*scale
        c.obstacle(KEY,a,b,size,size,z-.176,2.558*scale)
    for j,(a,b) in enumerate(m.PALM):
        use(a,b,"palm",j%2,(1.38,1.31,1.34,1.48,.83,1.17,1.56,1.64,1.74)[j])
    for j,(a,b,h) in enumerate([(-120.825,-333.439,1.32),(-118.42,-334.11,1.111),
                                (-130.46,-365.38,.912),(-25.62,-336.829,1.183),
                                (-23.459,-339.629,1.083),(-20.356,-346.762,.97)]):
        use(a,b,"willow",j%3,h)
    for j,(a,b,h) in enumerate([(-92.834,-324.436,.749),(-97.27,-323.893,.776),
                                (-75.49,-323.83,.836),(-75.358,-326.347,.671),
                                (-108.391,-324.241,.782),(-113.884,-324.86,.807),
                                (-37.683,-326.6,.859),(-49.446,-323.739,.76),
                                (-152.433,-324.873,.81),(-152.113,-333.11,.783),
                                (-113.728,-374.633,1.052),(-119.72,-374.92,1.177),
                                (-150.715,-373.027,1.118),(-156.771,-366.61,1.128),
                                (-146.115,-365.47,.906),(-23.934,-371.818,1.04),
                                (-21.82,-357.4,1.118)]):
        use(a,b,"tree",j%3,h)
    for j in range(10):use(-170.79+rng.uniform(-.383,.382),-362.12+3.82*j,"cedar",j%2,
                           rng.uniform(.58,.734))
    for j in range(33):
        x=-155.63+4.13*j+rng.uniform(-1.08,1.08)
        y=-380.5+rng.uniform(-1.26,1.37)
        use(x,y,"dense",j%3,rng.uniform(1.06,1.374))
    for j in range(17):
        a,b=-76.53+3.16*j,-378.81+rng.uniform(-1.1,.98)
        use(a,b,"dense",j%3,rng.uniform(.736,1.122))
    p=c.part(KEY,"south_lawn")
    z=lambda a,b:float(m.profile(a,b))
    for j in range(27):
        x=-123.46+3.45*j+rng.uniform(-.473,.49)
        if min(abs(x-u) for u,_ in m.LAMP)<.991:continue
        y=-322.884+rng.uniform(-.224,.291)
        p.oval(x,y,z(x,y)+.581,.916,.715,.817,
               "hedge" if j%3 else "hedge2",10,5,rng,.14)
        c.obstacle(KEY,x,y,1.378,.995,z(x,y)-.11,1.359)
    for j in range(22):
        a=j*tau/22.
        x,y=-140.887+7.304*cos(a),-365.729+2.953*sin(a)
        p.oval(x,y,z(x,y)+.611,rng.uniform(.754,1.449),.812,.928,
               "hedge" if j%4 else "hedge2",9,5,rng,.356)
    # Two calibrated blue-headed lights and a reproduction of the curbside
    # pair of bins. No licensed markings or invented lettering.
    f=c.part(KEY,"lights")
    for j,(a,b) in enumerate(m.LAMP):
        h=z(a,b)
        with f.at(a,b,h):
            f.cyl(0.,0.,-.23,.181,.431,"granite",12)
            f.frustum(0.,0.,.131,.109,.053,7.187,"porcelain",12)
            f.tube((0.,0.,7.211),(-.169,.231,7.447),.052,"porcelain",8)
            f.oval(-.211,.28,7.454,.201,.34,.132,"blue",10,5)
            f.oval(-.21,.306,7.372,.163,.26,.077,"beam",10,4)
        c.obstacle(KEY,a,b,.344,.344,h-.2,7.61)
    for j in range(2):
        a,b=-75.336+j*.46,-322.26
        h=z(a,b)
        f.box(a,b,h+.512,.433,.457,.966,"metal")
        f.box(a,b,h+.891,.378,.466,.172,"ink")
        f.box(a,b,h+.48,.258,.478,.281,"teal" if j else "blue")
        f.box(a,b,h+1.071,.462,.493,.114,"charcoal")
        c.obstacle(KEY,a,b,.457,.52,h,1.245)


def reading(c):
    from life import bench,reader
    key="lakeside"
    x,y=-98.13,-332.471
    z=float(m.profile(x,y))
    c.group(key,"明湖北岸 · 读者与长椅","life","Illustration",(x,y),"illustration")
    p=c.part(key,"bench")
    f=c.part(key,"reader")
    with p.at(x,y,z,pi-.264),f.at(x,y,z,pi-.264):
        bench(p)
        reader(f,"teal",False)
        for i in (-1,1):
            p.box(i*.702,0.,-.048,.231,.529,.149,"granite")
    c.obstacle(key,x,y,1.922,1.18,z-.064,1.49,pi-.264)


def build(c,s):
    c.group(KEY,"明湖 · 荷塘与临水双圆台","prop",
            "VR 1-10 · 1-11 · 2024 plan · OSM w89782241 / w593198433",(-90.,-355.),"estimate")
    bank(c,s)
    path(c)
    lookout(c)
    stone(c)
    leaves(c,c.ming_season=="june")
    garden(c)
    reading(c)


def cameras(c):
    for key,title,eye,target,lens in (
      ("Air","教学区与两片水面",(-59.49,-442.49,92.15),(-89.851,-338.095,-4.),25),
      ("West","从荷塘上方向西",(-89.773,-350.26,6.313),(-134.61,-342.5,-4.67),37),
      ("Discs","从教学楼看双圆台",(-164.96,-307.57,23.13),(-133.7,-343.53,-4.478),32),
      ("Clovers","由西侧栏杆看主湖",(-143.986,-336.66,-2.65),(-127.5,-339.36,-3.471),21),
      ("Rail","隔水望假山",(-126.9,-338.967,-2.65),(-136.6,-349.06,-3.358),22.6),
      ("Stems","水面回看承台",(-122.19,-350.228,-4.25),(-129.17,-337.35,-4.56),32),
      ("Bloom","近看荷花",(-127.87,-343.23,-3.845),(-127.851,-342.25,-4.121),35),
      ("Slab","从孔子路看平台",(-141.7,-322.6,-2.295),(-136.67,-337.58,-4.035),24),
      ("Weir","西塘看横堰",(-140.5,-349.792,-4.526),(-130.456,-348.826,-4.61),25.7),
      ("Soffit","水线看桩脚与双圆台底",(-140.31,-345.3,-5.468),(-138.697,-338.513,-5.192),26.1),
      ("East","中央大道方向",(-89.773,-350.26,6.313),(-38.16,-352.946,-5.1),29.4),
      ("Teaching","隔荷看教学楼南翼",(-92.11,-365.34,1.374),(-98.69,-302.3,5.06),28.3),
      ("Shade","沿北岸向西",(-55.208,-336.617,-3.273),(-76.225,-335.31,-4.527),24),
      ("Gate","与南一门和大道衔接",(-66.453,-317.583,21.119),(-11.229,-368.115,-5.),31),
      ("Stone","西岸看假山",(-162.61,-356.762,-3.464),(-138.47,-363.61,-2.29),24)):
        c.camera("Minghu"+key,"明湖 · "+title,eye,target,lens)
