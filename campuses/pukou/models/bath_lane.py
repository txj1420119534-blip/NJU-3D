"""Notice case, turn, and tree-lined passage between Yuying Road and n6."""
from math import atan2,hypot,cos,sin,pi
from random import Random
import bath as a


def notice(c,s):
    """All colours and the two abstract posters are new. No copied text."""
    ax,ay,bx,by,foot,dz,low,top,height=a.BOARD
    angle=atan2(by-ay,bx-ax)
    length=hypot(bx-ax,by-ay)
    gap=length/2.
    # The case faces southwest (-Y in this frame).
    key=a.GARDEN
    p=c.part(key,"notice")
    f=c.part(key,"notice_papers",1)
    for i in range(3):
        x=ax+i*(bx-ax)/2
        y=ay+i*(by-ay)/2
        z=foot+i*dz*.5
        with p.at(x,y,z,angle):
            p.box(0.,0.,.5*height-.156,.212,.246,height+.312,"bronze")
            p.box(0.,0.,.023,.259,.267,.048,"car_gray")
            p.box(0.,0.,height+.016,.241,.275,.039,"bronze")
            p.box(0.,-.093,top+.242,.112,1.083,.078,"iron")
        c.obstacle(key,x,y,.227,.299,z-.364,height+.421,angle)
    for i in range(2):
        x=ax+(bx-ax)*(i+.5)/2.
        y=ay+(by-ay)*(i+.5)/2.
        z=foot+dz*(i+.5)*.5
        with p.at(x,y,z,angle),f.at(x,y,z,angle):
            w=gap-.14
            h=top-low
            mid=(low+top)*.5
            p.box(0.,0.,mid,w,.172,h,"bronze")
            p.box(0.,-.089,mid,w-.194,.026,h-.179,"paper")
            p.box(0.,-.073,top+.343,w+.117,.464,.089,"gunmetal")
            for u in (-1.75,-.685,.685,1.75):
                f.box(u,.059,top+.134,.049,.066,.298,"iron")
            p.box(0.,-.227,top+.296,w+.126,.624,.042,"silver")
            for u in (-1.53,0.,1.53):
                f.box(u,-.242,top+.235,.054,.707,.093,"bronze")
            for u in (-1.35,1.35):
                f.box(u,-.355,top+.174,.719,.065,.035,"beam")
            p.box(0.,-.031,height-.371,gap-.15,.221,.805,"bronze")
            f.box(0.,-.149,height-.371,gap-.317,.036,.648,"unlit")
            for j in range(2):
                for k in range(22):
                    x0=(k-10.5)*.1671
                    y0=height-.23-.285*j
                    if (k+7*j+3*i)%13==11:continue
                    for t in range(3):
                        short=.058 if (t+2*k+j)%4==0 else .12
                        f.wall(x0,-.169,y0-.078+.066*t,short,.037,"signal_stop")
            theme="mural_teal" if i else "mural_lime"
            ink="blue" if i else "jasper_red"
            for j in range(19):
                u=(j-9)*.199
                h0=.193+.16*cos(j*.473+i*1.36)
                f.wall(u,-.105,low+.11+h0*.5,.201,h0,theme)
            for j in range(6):
                f.wall((j-2.5)*.218,-.113,top-.548,.16,.185,ink)
            for j in range(4):
                f.wall(-.24*sin(j*2.4),-.114,mid+.062-.14*j,1.19-.082*j,.042,"slate")
            for dx in (-1.466,1.466):
                for j in range(4):
                    f.wall(dx+.13*sin(1.3*j),-.116,mid+.335*j-.488,.274,.279,theme)
        c.obstacle(key,x,y,gap-.175,.227,z+low-.028,h+.071,angle)


def build(c,s):
    c.group(a.GARDEN,"五舍西巷 · 栏杆、花池和宣传栏","prop",
            "VR 3-09 / 2-10",(-391.33,-82.75),"photographic estimate")
    notice(c,s)
    turn(c,s)
    import bath_plant
    bath_plant.build(c,s)


def turn(c,s):
    """Street edge by the case and the last shaded bend under the crowns."""
    from shapely import LineString,Point
    from ribbons import cover
    import verge
    path=verge.axis()
    xy=a.BOARD[:4]
    t0=path.project(Point(*xy[:2]))
    # Piecewise boundary at the T with open ends instead of a step
    # through either the end of TRACE or the continuing avenue.
    edge=LineString([path.interpolate(t0+i*.18) for i in range(-7,57)])
    rim=edge.buffer(3.408,cap_style="flat").difference(edge.buffer(3.06))
    half=edge.offset_curve(3.228).buffer(.314)
    p=c.part(a.GARDEN,"curb")
    cover(s,p,rim.intersection(half),"edge",.229)
    # Low exposed concrete at the three post bases.
    for i in range(3):
        x=xy[0]+i*(xy[2]-xy[0])/2.
        y=xy[1]+i*(xy[3]-xy[1])/2.
        top=a.BOARD[4]+i*a.BOARD[5]*.5
        p.box(x,y,top-.236,.393,.393,.467,"granite",atan2(xy[3]-xy[1],xy[2]-xy[0]))
    # Existing Yuying group supplies the tree east of the sign.
    from rowtree import tree
    from landscape import hedge
    g=c.group("bathShade","五舍西巷 · 树阵与花池","veg","VR 3-09 / 2-10",
              (-392.,-79.713),"estimated planting")
    shade=c.part(g,"laurel")
    tree(shade,Random(490465),1,False)
    shrubs=c.part(g,"under")
    hedge(shrubs,Random(490512),"hedge2")
    r=Random(498247)
    for x,y,scale in [(-397.939,-113.416,1.237),(-394.464,-116.495,1.302),
                      (-392.99,-113.216,1.296),(-394.831,-111.282,1.131),
                      (-395.93,-100.145,1.221),(-389.056,-106.261,1.441),
                      (-402.766,-109.631,1.367),(-406.82,-105.42,1.52)]:
        c.instance(shade,x,y,s.z(x,y)-.038,r.uniform(-pi,pi),scale)
        core=.503*scale
        c.obstacle(g,x,y,core,core,s.z(x,y)-.064,3.87)
    for j in range(9):
        x,y=-397.539+.69*j,-112.85-.712*j
        c.instance(shrubs,x,y,s.z(x,y)-.067,r.uniform(0,6.28),r.uniform(.584,.846))
