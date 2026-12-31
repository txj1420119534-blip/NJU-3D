"""Two curved runs, fan landing, kiosks and canopies of the former canteen.

Angles increase westwards from south. Split the stair wall at landings
to keep its sloped metal rail independent of individual treads.
"""
from math import ceil,cos,hypot,pi,radians,sin
import numpy as np
from details import sign
from masonry import condenser
from seven_shell import (b,w,room,slab,facade,axis,barrier,obstacle,cut,
                         DRAW,LINE,STEEL,STEP,LEVEL,PAD,KEY,END_C)

I,O,T=w.IN,w.OUT,w.TRACE
SECTIONS=((w.START,w.FIRST,STEP,w.MID),
          (w.FIRST,w.SECOND,w.MID,w.MID),
          (w.SECOND,w.FINISH,w.MID,LEVEL),
          (w.FINISH,w.END,LEVEL,LEVEL))


def node(t,r,z):
    u,v=w.circle(t,r)
    return -u,v,z


def line(u,v,z):
    return -u,v,z


def chain(a,d,interval=.975):
    return np.linspace(a,d,1+max(1,ceil(abs(a-d)/interval)))


def strip(p,a,d,lo,hi,base,end,top,last,mat):
    """One sloping course with square ends, specified by four levels."""
    if not (a<d and lo<hi and base<top and end<last):
        raise ValueError(("Tapered stone",a,d,lo,hi,base,end,top,last))
    verts=[node(a,lo,base),node(d,lo,end),node(d,hi,end),node(a,hi,base),
           node(a,lo,top),node(d,lo,last),node(d,hi,last),node(a,hi,top)]
    p.add(verts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)


def level(p,a,d,lo,hi,z,h,mat,interval=.975):
    steps=chain(a,d,interval)
    for x,y in zip(steps,steps[1:]):
        strip(p,x,y,lo,hi,z,z,h,h,mat)


def treads(c):
    with room(c,"fan_stairs","terracotta",("grout",1),"fan_floor") as (p,t,f,k):
        # Keep each leading edge present on both cheeks. Facets on long
        # landings are much shorter than the width of a single riser.
        for i,a,z in T:
            d=w.END if i==len(T)-1 else T[i+1][1]
            level(p,a,d,I,O,z-.259,z,"seven_step1")
            level(t,a,d,I+.027,O-.027,z-.052,z-.003,"seven_step3")
            n=max(1,round(radians(d-a)*w.CENTER/.328))
            split=np.linspace(a,d,n+1)
            for j,(x,y) in enumerate(zip(split,split[1:])):
                for q in range(11):
                    u=I+(O-I)*q/11.
                    v=I+(O-I)*(q+1)/11.
                    h=z+.0017
                    level(t,x+.009,y-.009,u+.003,v-.003,z-.012,h,
                          f"seven_step{1+(q+j+i)%3}",1.36)
            for x in (a+.054,a+.105):
                level(f,x,x+.018,I+.211,O-.211,z-.004,z+.0031,"seven_reveal")
        # Close the strip between the inner stair rail and the shop
        # elevation, then continue seamlessly across the upper doorway.
        level(k,w.FINISH,w.END,w.WALL-.086,I+.048,LEVEL-.31,LEVEL-.001,"seven_floor")
        level(k,w.FINISH,w.END,w.WALL-.108,O,LEVEL-.562,LEVEL-.296,DRAW)
        level(k,w.START,w.FINISH,I-.931,I+.045,PAD,STEP-.031,"seven_return")
        level(k,w.START,w.FIRST,I,O,PAD,STEP-.011,"seven_reveal")


def ramp(c):
    with room(c,"sweep","terrace_tile","round_rail") as (p,k,r):
        for i,(lo,hi,z,f) in enumerate(SECTIONS):
            end=chain(lo,hi)
            heights=np.linspace(z,f,len(end))
            for outside,s in [(False,I),(True,O)]:
                if not outside and i==3:continue
                foot=(s-.167,s+.049) if outside else (s-.04,s+.176)
                for j,(a,d) in enumerate(zip(end,end[1:])):
                    h,y=heights[j:j+2]
                    # The support below the shop sign remains open in front
                    # of the counter. Elsewhere the lower run reaches grade.
                    bottom=PAD if i==0 else h-.239
                    other=PAD if i==0 else y-.239
                    strip(p,a,d,*foot,bottom,other,h+.667,y+.667,DRAW)
                    strip(k,a,d,foot[0]-.009,foot[1]+.009,h+.628,y+.628,h+w.CHEEK,y+w.CHEEK,
                          "seven_step2" if i<3 else LINE)
                    r.tube(node(a,s,h+w.RAIL),node(d,s,y+w.RAIL),.031,"brushed",9)
                    if j%3==0:
                        r.tube(node(a,s,h+w.CHEEK-.033),node(a,s,h+w.RAIL),.021,"chrome",7)
                    barrier(c,w.circle(a,s),w.circle(d,s),min(h,y)-.197,max(h,y)+w.RAIL,.191)
                r.tube(node(hi,s,f+w.CHEEK-.027),node(hi,s,f+w.RAIL),.024,"chrome",7)
        # Guard on the open end of the landing. Join to the entrance jambs.
        a,d=w.circle(w.END,O),w.circle(w.END,w.WALL)
        with facade(a,d,p,k) as n:
            p.block(0.,n,-.092,.123,LEVEL-.201,LEVEL+.418,DRAW)
            k.block(0.,n,-.096,.127,LEVEL+.404,LEVEL+.517,"seven_return")
        r.tube(line(*a,LEVEL+w.RAIL),line(*d,LEVEL+w.RAIL),.033,"brushed",9)
        for radius in np.linspace(w.WALL,O,15):
            r.tube(node(w.END,radius,LEVEL+.403),node(w.END,radius,LEVEL+w.RAIL),.021,"chrome",6)
        barrier(c,a,d,LEVEL-.127,LEVEL+w.RAIL,.192)
        # Fascia on the outside edge of the projecting balcony.
        level(p,w.FINISH,w.END,O-.089,O+.038,LEVEL-.499,LEVEL+.274,"seven_return")
        level(k,w.FINISH,w.END,O+.025,O+.07,LEVEL+.275,LEVEL+.656,LINE)

def kiosk(c):
    # The rose sign and drop awning were seen in 2-18. The business,
    # logos, actual menu and prices are not part of the reconstruction.
    a=w.circle(w.RIGHT,O)
    d=w.circle(w.LEFT,O)
    z0=b.FOOT+.119
    low=w.MID-.123
    top=w.MID+.722
    with room(c,"serving_hatch","kiosk_glass","kiosk_awning",("hatch_trim",1)) as (p,g,k,f):
        with facade(a,d,p,g,k,f) as n:
            p.block(.0,n,-.039,3.05,PAD,z0,DRAW)
            p.block(.0,n,-.054,.108,z0-.119,z0+.014,"sandstone")
            p.block(.0,.114,-.071,3.05,z0,low,DRAW)
            p.block(n-.094,n,-.069,3.05,z0,low,DRAW)
            p.block(.1,n-.093,1.719,1.807,z0,low,"interior")
            for x in (.239,1.328,2.478,3.206):
                f.box(x,1.06,z0+.966,.46,.566,1.882,"pane1")
                f.box(x, .748,z0+1.238,.343,.071,.901,"glass")
            # Low and tall sections differ on the two sides of the counter.
            for i,y in enumerate(np.linspace(.127,n-.117,9)):
                p.box(y,-.043,(z0+low)*.5,.044,.092,low-z0,STEEL)
                if i==8:continue
                span=(n-.244)/8
                x=y+span*.5
                g.wall(x,-.031,(z0+low)*.5,span-.029,low-z0-.041,"curtain")
                if i not in (1,2):
                    f.box(x,-.076,z0+.43,span-.011,.044,.753,"glass" if i%2 else "canopy_bay")
                    f.box(x,-.107,z0+.972,span+.025,.223,.061,"brushed")
                if i in (0,4):
                    f.wall(x,-.09,z0+1.533,span*.794,.695,"poppy")
                    for j in range(4):f.wall(x,-.096,z0+1.721-j*.091,span*.561,.025,"bright_gold")
            p.block(.0,n,-.11,.025,low,top,"seven_menu")
            k.box(n*.5,-.189,(low+top)*.5,n+.019,.19,top-low-.083,"seven_menu")
            for z in (low+.018,top-.043):
                k.box(n*.5,-.289,z,n+.038,.034,.035,"seven_ledge")
            # Generic characters use the same licensed type as other signs.
            sign(f,"小吃窗口",n*.5,-.289,(low+top)*.5,.353,"chalk",spacing=1.426,thick=.014)
            for x in (.408,n-.408):
                f.tube((x,-.317,low+.411),(x,-.293,low+.411),.204,"paper",18)
                f.tube((x,-.323,low+.411),(x,-.318,low+.411),.174,"seven_menu",18)
                f.box(x,-.332,low+.411,.24,.018,.027,"paper")
            for i in range(27):
                x=(n+.658)*i/27.-.329
                u=(n+.658)*(i+1)/27.-.329
                mat="seven_menu" if i%2==0 else "blush"
                k.panel([(x,-1.238,low-.206),(u,-1.238,low-.206),(u,-.047,low-.057),
                         (x,-.047,low-.057)],mat)
                k.block(x,u,-1.247,-1.205,low-.289,low-.206,"red" if i%2==0 else mat)
            for x in (.025,n-.031):
                k.tube((x,-1.23,low-.218),(x,-.149,low+.083),.026,"metal",6)
            k.tube((-.305,-1.207,low-.205),(n+.31,-1.207,low-.205),.035,"chrome",6)
            f.box(.344,-.172,z0+.441,.574,.211,.797,"poppy")
            f.box(.344,-.298,z0+.786,.588,.326,.113,"ginger")
            with f.at(n+.283,.018,z0+.352):condenser(f)
        barrier(c,a,d,PAD,low,.193,.083)
        # The upper stair is solid behind the fascia. Feed the secondary
        # hatch from the curved section instead of hiding a rectangular box.
        level(p,w.FIRST,w.FINISH,I-.855,I+.047,STEP-.062,w.MID-.024,"seven_face")
        for j,(alpha,beta) in enumerate([(w.LEFT,w.SECOND),(w.SECOND,w.FINISH)]):
            seg=chain(alpha,beta,1.27)
            z=np.linspace(w.MID,w.MID if not j else LEVEL,len(seg))
            for h,(t,u) in enumerate(zip(seg,seg[1:])):
                reach=O-.112 if t>=w.RIGHT else O-1.959
                strip(p,t,u,I+.083,reach,PAD+.07,PAD+.07,z[h]-.093,z[h+1]-.079,DRAW)
                barrier(c,w.circle(t,reach),w.circle(u,reach),PAD+.07,z[h]-.099,.151)
        # End wall of the kiosk, bearing against the upper landing.
        aperture=w.circle(w.RIGHT,O-.136)
        inner=w.circle(w.RIGHT,O-2.017)
        with facade(aperture,inner,p) as n:
            p.block(0.,n,-.083,.157,PAD+.07,low+.316,DRAW)
        barrier(c,aperture,inner,PAD,low+.315)
        # A beam transfers load back to the wall beneath the balcony.
        for angle in (22.588,29.937,37.18,42.367):
            start=node(angle,w.WALL-.072,LEVEL-1.152)
            end=node(angle,O-.298,LEVEL-.477)
            p.tube(start,end,.137,"seven_return",6)
            level(p,angle-.53,angle+.53,w.WALL-.193,O-.128,LEVEL-.798,LEVEL-.459,"seven_return")
        # Curb and housing underneath the first flight.
        for (i,t,z),(_,u,h) in zip(T[:11],T[1:12]):
            strip(p,t,u,I+.008,O-.007,STEP-.063,STEP-.063,z-.126,h-.175,DRAW)


def canopy(c):
    # Barrel profile of the smaller canopy above the landing.
    with room(c,"door_shade","ribs","upper_hood") as (p,f,q):
        ribs=np.linspace(w.DOOR,w.LAST,5)
        def sweep(p,a,d,r,s,h,k,mat,skin=.039):
            # Top slopes radially. Use a closed prismatic sector.
            face=[node(a,r,h),node(d,r,h),node(d,s,k),node(a,s,k)]
            if s<r:face.reverse()
            p.add([(x,y,z-skin) for x,y,z in face]+face,
                  [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)
        def skin(a,d,cross,turn):
            steps=chain(a,d,1.437)
            for i,((r,h),(s,k)) in enumerate(zip(cross,cross[1:])):
                for x,y in zip(steps,steps[1:]):
                    sweep(turn,x,y,r,s,h,k,"seven_tint" if i!=2 else "seven_fold")
                    f.tube(node(x,s,k-.076),node(y,s,k-.076),.033,"chrome",6)
                for theta in (a,d):f.tube(node(theta,r,h),node(theta,s,k),.041,"brushed",7)
        h=w.ROOF
        cross=[(w.WALL,h),(w.WALL+.78,h+.065),(w.AWNING-.223,h-.027),
               (w.AWNING,h-.244),(w.AWNING-.043,h-.483),(w.AWNING-.198,h-.576)]
        for a,d in zip(ribs,ribs[1:]):
            skin(a,d,cross,p)
        for angle in ribs:
            f.tube(node(angle,w.WALL,11.262),node(angle,w.AWNING-.149,h-.517),.026,"chrome",7)
            f.tube(node(angle,w.WALL,10.819),node(angle,w.WALL+.669,h-.561),.023,"chrome",7)
        # Blue roof beyond the balcony. Trace the curve seen in 2-17
        # into the straight return below the high, western stack.
        arc=np.linspace(w.END+.644,90.,11)
        section=[(w.WALL-.055,8.347),(w.WALL+1.252,8.423),
                 (19.761,8.253),(20.087,7.87)]
        for a,d in zip(arc,arc[1:]):
            skin(a,d,section,q)
        x,y=END_C
        for a,d in zip(np.linspace(y,34.472,7),np.linspace(y,34.472,7)[1:]):
            for i,((u,h),(v,k)) in enumerate(zip(section,section[1:])):
                p.panel([(-w.X-v,a,k),(-w.X-u,a,h),(-w.X-u,d,h),(-w.X-v,d,k)],
                        "seven_tint" if i!=1 else "seven_fold")
                f.tube((-w.X-u,a,h),(-w.X-v,a,k),.052,"metal",7)
                f.tube((-w.X-u,a,h-.062),(-w.X-u,d,h-.062),.038,"chrome",7)
            f.tube((-w.X-v,a,k),(-w.X-v,d,k),.049,"brushed",7)
            f.tube((-x,a,7.262),(-w.X-v+.276,a,k-.089),.041,"chrome",6)


def build(c):
    treads(c)
    ramp(c)
    kiosk(c)
    canopy(c)
