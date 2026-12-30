"""Removable commercial frontage from the 3-06 ground panorama.

The sign is descriptive only. No reproduction of brand graphics,
advertisements, people, number plates or personal information.
"""
from math import cos,sin,pi
from random import Random

import upper as a
from details import sign


def window(p,q):
    mid=(a.OUTER+a.EDGE)*.5
    w=a.EDGE-a.OUTER
    h=a.FLOOR
    p.block(a.OUTER,a.EDGE,.152,3.238,h+2.965,h+3.144,"pearl")
    # Shallow display baffles. No assumed circulation behind the doors.
    p.block(a.OUTER+.032,a.EDGE-.032,3.084,3.233,h+.01,h+2.983,"timber")
    rng=Random(338)
    for side in (-1,1):
        for j in range(4):
            x=mid+side*1.123
            z=h+.46+j*.387
            p.box(x,1.237,z,1.05,.474,.057,"white")
            for i in range(9):
                b=.178+.051*((i+j)%3)
                tone=rng.choice(("ginger","red","timber","lemon","cloth","denim","honey"))
                q.box(x-.459+i*.114,1.11,z+b/2+.039,.105,.166,b,tone)
        p.box(mid+side*1.556,1.274,h+.946,.081,.501,1.879,"timber")
        q.box(mid+side*.815,2.032,h+2.911,.191,1.972,.057,"beam")
    for j in range(4):
        x=mid+(j-1.5)*w/4
        p.wall(x,.123,h+1.173,w/4-.041,2.278,"curtain")
        p.wall(x,.123,h+2.577,w/4-.041,.391,"curtain")
        for z in (.041,2.323,2.852):
            p.box(x,.116,h+z,w/4,.093,.063,"chrome_edge")
        if j in (1,2):q.box(mid+(.09 if j==2 else -.09),.024,h+1.119,.045,.131,.737,"chrome")
    for j in range(5):
        p.box(a.OUTER+j*w/4,.126,h+1.445,.058,.082,2.887,"metal")
    p.box(mid,-.165,6.941,w+.091,.437,.528,"denim")
    for z in (6.71,7.175):q.box(mid,-.396,z,w+.122,.053,.042,"brushed")
    q.box(mid,-.418,6.754,w-.054,.053,.036,"steel_sheet")
    for j in range(5):
        q.box(mid+(j-2)*.221,-.413,6.972,.145,.037,.151,"pale_script" if j!=1 else "yellow")
    # A secondary light panel follows the opening on the north side.
    x=(12.098+a.EDGE)*.5
    p.box(x,-.132,5.298,3.934,.264,2.13,"timber")
    p.box(x,-.269,5.298,3.861,.043,2.032,"gold")
    sign(q,"创业空间",x,-.314,5.762,.321,"pearl",spacing=1.371,thick=.019)
    for j in range(4):
        for side in (-1,1):
            w=.86+.522*rng.random()
            q.box(x-.729*side,-.313,5.132-j*.167,w,.016,.048,"cloth")
    for i in range(3):
        q.box(x+(i-1)*1.47,-.29,6.804,.066,.634,.063,"iron")
        q.box(x+(i-1)*1.47,-.593,6.777,.161,.161,.149,"rail")
        q.box(x+(i-1)*1.47,-.592,6.691,.102,.109,.024,"beam")


def table(q,u,v,h):
    q.cyl(u,v,h+.694,.394,.051,"warm_grain",18)
    q.cyl(u,v,h,.072,.706,"rail",9)
    q.cyl(u,v,h,.302,.056,"iron",12)
    for side in (-1,1):
        x=u+.683*side
        q.box(x,v,h+.416,.392,.439,.044,"timber")
        q.box(x+side*.18,v,h+.748,.057,.465,.196,"warm_grain")
        for y in (v-.194,v+.194):
            for j in (-1,1):
                w=.809 if side==j else .405
                q.box(x+j*.177,y,h+w/2,.032,.031,w,"iron")


def terrace(p,q):
    # Blade 0 faces east-northeast. The low platform continues around
    # the corner and meets the lower part of the splayed steps.
    base=a.BASE+.256
    p.block(7.993,14.101,-2.682,1.872,a.BASE-.171,base-.071,"timber")
    for i in range(32):
        p.box(8.091+i*.191,-.411,base-.042,.186,4.537,.081,"warm_grain")
    with p.at(*a.OUTLINE[6],0.,-pi/4),q.at(*a.OUTLINE[6],0.,-pi/4):
        p.block(-1.091,6.899,-2.186,.141,2.185,base,"timber")
        for j in range(44):
            q.box(-1.018+j*.181,-1.018,base+.005,.149,2.212,.021,"warm_grain")
        # Folding awning over the two glazed bays and three outdoor tables.
        p.box(3.455,-.124,5.034,6.411,.262,3.331,"bronze")
        for i in range(8):
            x=.666+i*.796
            p.box(x,-.271,5.014,.745,.054,3.192,"pane0" if i<3 else "pane1")
            q.box(x,-.336,5.647,.758,.067,.031,"rail")
        for j in (0,1):
            l,r=.067+j*3.372,3.406+j*3.372
            p.panel([(l,-1.076,6.361),(r,-1.076,6.361),(r,-.038,6.794),(l,-.038,6.794)],"slope_soot")
            q.box((l+r)/2,-1.069,6.301,r-l,.094,.121,"slope_dark")
            for i in range(17):
                x=l+(i+.5)*(r-l)/17.
                q.box(x,-1.071,6.244,.171,.086,.118,"slope_soot")
                q.tube((x,-1.045,6.387),(x,-.053,6.807),.022,"slope_sun",5)
        for i in range(3):table(q,1.17+i*2.04,-1.185,base+.017)
        u,v=6.415,-1.621
        q.cyl(u,v,base,.036,2.792,"metal",8)
        q.cyl(u,v,base,.219,.089,"iron",10)
        q.frustum(u,v,base+.816,.247,.049,1.923,"rose",10)
        for i in range(10):
            ang=i*pi/5
            q.tube((u+.247*cos(ang),v+.247*sin(ang),base+.79),(u,v,base+2.788),.011,"cloth",5)
        q.cyl(u,v,base+1.691,.164,.091,"azalea",10)
    for i in range(4):
        p.box(11.173,-2.974-i*.303,base-.264-i*.078,5.763,.306,.351,"wood")


def street(c,p,q):
    window(p,q)
    terrace(p,q)
    c.obstacle(a.KEY,*a.world(11.33,-.581),5.722,5.549,a.BASE,.436)
    u,v=a.OUTLINE[6]
    x,y=u+1.697,v-3.171
    c.obstacle(a.KEY,*a.world(x,y),7.342,2.12,a.BASE,2.834,pi/4)
    for i,m in enumerate(("guide_blue","tray_green")):
        x,y=((3.783,8.517),(4.16,-.45))[i]
        p.box(x,y,a.FLOOR+.316,.39,.426,.632,m)
        p.box(x,y,a.FLOOR+.664,.459,.489,.08,"blue" if not i else "teal")
        q.box(x,y-.237,a.FLOOR+.431,.146,.034,.173,"cloth")
        c.obstacle(a.KEY,*a.world(x,y),.489,.441,a.FLOOR,.772)
