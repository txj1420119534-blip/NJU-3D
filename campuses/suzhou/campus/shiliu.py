"""Yuanhe west fan, canteen no. 16.

Plan radii derive from the ZCC map. The arcades, roof lights and dining
section are estimates from the campus video at 48–50 and 60–68 seconds.
"""
from math import radians
import shapely as sh

from geometry import lerp, rect, rotate, ccw
from facade import glazed
from yuanhe import at, arc

OX, OY, R = 12.876, 148.296, 76.642
NORTH, SOUTH = 143.8, 210.8
LOW, DECK, TOP, ROOF = .044, 5.26, 10.30, 17.07
STEPS, RUN, WIDTH = 32, 9.69, 3.52
MID = (-53.74, 125.11)
AZ = radians(109.1)


def outer(a,r=R):
    return at(a,r,OX,OY)


def outline():
    rim = arc(NORTH,SOUTH,R,72,OX,OY)
    court = arc(237.,124.5,15.34,52)
    inside = [(-39.47,109.05),(-39.47,140.33),*court,(-30.61,183.32)]
    return rim,inside


def band(u, v=0):
    """Paired escalator station. u increases towards the upper restaurant."""
    x,y=rotate(u-RUN/2,v,AZ)
    return x+MID[0],y+MID[1]


def plate(m,mat,plan,lo,hi):
    # A shared indexed shell, including the reveals around an open well. No
    # vertical walls through a hole and no repeated interior triangle faces.
    assert sh.is_valid(plan) and plan.geom_type=='Polygon'
    shape=sh.orient_polygons(plan)
    xy=[]
    sides=[]
    for edge in (shape.exterior,*shape.interiors):
        start=len(xy)
        xy.extend(list(edge.coords)[:-1])
        for i in range(start,len(xy)):
            sides.append((i,i+1 if i+1<len(xy) else start))
    n=len(xy)
    indices={p:i for i,p in enumerate(xy)}
    assert n==len(indices)
    base=m.verts([(x,y,h) for h in (lo,hi) for x,y in xy])
    m.index(base,[(a,b,b+n,a+n) for a,b in sides],mat)
    for t in sh.get_parts(sh.constrained_delaunay_triangles(shape)):
        a,b,c=(indices[v] for v in ccw(list(t.exterior.coords)[:3]))
        m.index(base,[(a,c,b),(a+n,b+n,c+n)],mat)


def escalators(m):
    # Fixed ribbed treads for the walk model. No animated moving surface.
    for i in range(STEPS):
        h=LOW+(DECK-LOW)*(i+1)/STEPS
        for lane in (-.844,.844):
            def xy(t,v=0):
                return band(RUN*t/STEPS,lane+v)
            m.box('steel',*xy(i+.5),h-.213, RUN/STEPS,1.53,.426,AZ)
            m.box('ochre',*xy(i+.056),h+.001,.035,1.491,.004,AZ)
            for j in (-.744,.744):
                m.box('ochre',*xy(i+.546,j),h+.001,RUN*.907/STEPS,.018,.004,AZ)
        for v in (-1.636,0.,1.636):
            z=h-(DECK-LOW)/STEPS
            A,B=band(RUN*i/STEPS,v),band(RUN*(i+1)/STEPS,v)
            m.beam('alum',(*A,z-.228),(*B,h-.228),.192,.714)
            m.beam('clear',(*A,z+.591),(*B,h+.591),.069,.905)
            m.beam('graphite',(*A,z+1.067),(*B,h+1.067),.15,.089)
            if i%4==0:
                m.box('alum',*A,z+.563,.072,.081,.926,AZ)
    for v in (-1.758,1.758):
        A,B=band(0.,v),band(RUN,v)
        m.rail((*A,DECK),(*B,DECK),1.137,1.09,'alum',glass=True)
    m.rail((*band(0.,-1.758),DECK),(*band(0.,1.758),DECK),1.137,1.24,'alum',glass=True)
    for u,z in ((-.51,LOW),(RUN+.51,DECK)):
        m.box('alum',*band(u),z+.006,1.,3.44,.012,AZ)
        for v in (-1.636,0.,1.636):
            m.box('steel',*band(u,v),z+.13,1.,.163,.26,AZ)
            m.box('clear',*band(u,v),z+.655,1.,.043,.829,AZ)
            m.box('charcoal',*band(u,v),z+1.07,1.,.138,.082,AZ)


def floors(s):
    p=s.east('yuanhe_dining','十六食堂 | 三层弧形楼板和扶梯洞口',tags=(11,36))
    m=s.east('yuanhe_escalator','十六食堂 | 双向扶梯和玻璃护栏',tags=(11,36))
    rim,inner=outline()
    plan=sh.Polygon(rim+inner)
    hole=sh.Polygon(rect(*MID,RUN,WIDTH,AZ))
    assert plan.contains(hole)
    plate(p,'terrazzo',plan,-.275,LOW)
    plate(p,'walk',plan.difference(hole),DECK-.364,DECK)
    plate(p,'white',plan,TOP-.38,TOP)
    plate(p,'alloy',plan,ROOF-.267,ROOF)
    s.avoid(p,rim+inner)
    escalators(m)
    return rim,inner


def shell(m,rim,inner):
    for j,(z,top) in enumerate(((LOW,DECK),(DECK,TOP),(TOP,ROOF))):
        pane='clear' if j!=2 else 'jade'
        for i,(p,q) in enumerate(zip(rim,rim[1:])):
            m.wall(pane,p,q,z+.036,top-.412,.054)
            m.wall('anodized',p,q,top-.533,top-.452,.122)
            m.wall('jade',p,q,top-.464,top+.034,.157)
            for y in (z+.082,z+1.007,top-.893):
                m.wall('iron',p,q,y-.027,y+.033,.076)
            m.wall('anodized',p,outer(NORTH+(SOUTH-NORTH)*i/72,R+.282),z,top,.078)
            if i%5==1:
                m.cylinder('cloud',*outer(NORTH+(SOUTH-NORTH)*i/72,R-.682),z,top-.221,.295,14)
        glazed(m,rim[-1],inner[0],z,top-.29,1.4,pane,'anodized',cross=2)
        m.wall('base',rim[0],inner[-1],z,top,.19)
        glazed(m,inner[1],inner[2],z,top-.182,1.52,pane,'iron')
        glazed(m,inner[-2],inner[-1],z,top-.182,1.52,'bronze','iron')
        if not j:
            for a,b in ((109.05,118.15),(122.61,140.33)):
                glazed(m,(-39.47,a),(-39.47,b),z,top-.202,1.18,'clear','anodized',cross=1)
            glazed(m,(-39.47,118.15),(-39.47,122.61),3.18,top-.202,1.18,'jade','iron',cross=0)
            for y in (118.15,122.61):
                m.box('pearl',-39.47,y,1.623,.33,.18,3.236)
        else:
            glazed(m,inner[0],inner[1],z,top-.29,1.39,'jade','anodized',cross=2)
        for i,(p,q) in enumerate(zip(inner[2:-2],inner[3:-1])):
            m.wall('stone' if j<2 else 'jade',p,q,z,top,.148)
            if j==2:
                m.wall('steel',p,q,top-.14,top+.071,.165)
                if i%3==0:
                    m.box('alum',*p,(z+top)/2,.122,.146,top-z)


def roof(m,rim,inner):
    # West roof has a tapering strip of open ribs and two raised curving seams.
    line=sh.LineString(inner)
    # The corridors close with straight ends, which are not radial. Parameterize
    # these short portions along the two end walls, avoiding a crossed mesh.
    profile=[]
    for i,t in enumerate(rim):
        # Map a north-to-south coordinate to the corresponding inner edge.
        s=i/(len(rim)-1)
        pos=line.interpolate((1-s)*line.length)
        p=pos.coords[0]
        profile.append([lerp(t,p,u) for u in (0.,.147,.264,.384,.511,.638,.777,.895,.995)])
    heights=(.011,.038,.379,.638,.957,1.13,.924,.739,.497)
    for i,(P,Q) in enumerate(zip(profile,profile[1:])):
        for j,(a,b) in enumerate(zip(heights,heights[1:])):
            c,d=P[j],P[j+1]
            x,y=Q[j],Q[j+1]
            z,h=ROOF+a,ROOF+b
            if j in (1,2,3):
                m.inclined('smoke',(c,x,y,d),(z,z,h,h),.144)
                m.beam('pearl',(*c,z+.105),(*d,h+.105),.116,.19)
                m.beam('pearl',(*c,z+.159),(*x,z+.159),.131,.162)
                for k in (.34,.67):
                    A,B=lerp(c,d,k),lerp(x,y,k)
                    T=z+k*(h-z)
                    m.beam('steel',(*A,T+.043),(*B,T+.043),.056,.072)
            else:
                m.inclined('alloy',(c,x,y,d),(z,z,h,h),.22)
                if j in (4,5,6):
                    m.beam('alum',(*c,z+.121),(*x,z+.121),.143,.294)
                if i%2==0:
                    m.beam('alum',(*c,z+.009),(*d,h+.009),.024,.021)
        m.wall('steel',P[0],Q[0],ROOF-.32,ROOF+.112,.129)
        m.wall('steel',P[-1],Q[-1],ROOF-.17,ROOF+.533,.178)
    for P in (profile[0],profile[-1]):
        for j,(a,b) in enumerate(zip(heights,heights[1:])):
            m.wall('alloy',P[j],P[j+1],ROOF-.16,ROOF+min(a,b)+.06,.171)
            m.beam('pearl',(*P[j],ROOF+a),(*P[j+1],ROOF+b),.169,.198)


def build(s,park):
    rim,inner=floors(s)
    m=s.east('yuanhe_windows','十六食堂 | 玻璃鳍片和外弧幕墙',tags=(11,36))
    shell(m,rim,inner)
    k=s.east('yuanhe_roof','十六食堂 | 斜肋天窗与弧形屋脊',tags=(11,36))
    roof(k,rim,inner)
    import canteen16
    canteen16.build(s)
    lane=s.east('yuanhe_verge','十六食堂 | 西侧消防通道与绿带',tags=(11,36))
    for j in range(72):
        a,b=[NORTH+i*(SOUTH-NORTH)/72 for i in (j,j+1)]
        for r,end,mat,h in ((R-.01,R+4.62,'grey_tile',.027),
                            (R+4.62,R+4.81,'base',.108),
                            (R+4.81,R+8.96,'lawn',.056)):
            lane.prism(mat,[outer(a,r),outer(b,r),outer(b,end),outer(a,end)],-.158,h)
    for i in range(14):
        a=151.+4.13*i
        park.local(lane,'tree',*outer(a,R+6.76),.033,i*.8,k=1.095+.115*(i%3),
                   mode=0,conf=(4,2,1,0)[i%4])
        park.local(lane,'shrub',*outer(a+1.,R+5.63),.049,i*.692,k=.69,conf=i%5)
    s.avoid(lane,arc(NORTH,SOUTH,R+9.,31,OX,OY)+arc(SOUTH,NORTH,R,31,OX,OY))
