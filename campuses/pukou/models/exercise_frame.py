"""Instanced exercise equipment on the black-tile court seen in 3_d."""
from math import cos,sin,pi
from random import Random

import banks as b
import exercise as e


def base(p,x,y,h):
    # Four bolts and a wider socket distinguish the anchored uprights.
    p.box(x,y,.013,.201,.201,.026,"rig_dark")
    p.cyl(x,y,.026,.066,.153,"rig_green",12)
    p.cyl(x,y,.179,.046,h-.179,"rig_green",12)
    p.cyl(x,y,.156,.071,.029,"rig_grey",12)
    for i in (-.073,.073):
        for j in (-.073,.073):p.cyl(x+i,y+j,.026,.012,.014,"chrome",6)


def parallel(p,h,free):
    for t in (-1.,1.):
        x=.266*t
        if free:
            p.box(x,0,.076,.081,1.872,.083,"rig_fade")
        for d in (-1.,1.):
            y=.906*d
            if free:
                p.box(.461*t,y,.022,.169,.146,.044,"rig_dark")
                p.box(.291*t,y,.086,.583,.121,.092,"rig_fade")
                p.cyl(x,y,.132,.055,.741,"rig_green",12)
                p.cyl(x,y,.871,.041,h-.87,"rig_fade",10)
                p.cyl(x,y,.828,.065,.078,"rig_dark",12)
                p.tube((x+.088*t,y,.855),(x+.012*t,y,.855),.017,"chrome",8)
                p.tube((x+.081*t,y,.847),(x+.082*t,y,.776),.012,"black",8)
            else:
                base(p,x,y,h-.023)
                p.cyl(x,y,h-.284,.053,.085,"rig_grey",10)
            p.tube((x,y-.068,h-.016),(x,y+.068,h-.016),.046,"rig_green",10)
        p.tube((x,-1.477,h),(x,1.477,h),.024,"rig_yellow",12)
        for sign in (-1.,1.):
            p.tube((x,sign*1.477,h),(x,sign*1.493,h),.025,"rig_dark",10)


def climbing(p):
    # Five posts, four bays. The projecting handholds along the crown
    # give the three bright parallel strokes in the overhead view.
    for k in range(5):
        x=(k-2)*1.052
        base(p,x,0.,e.RUNGS)
        p.tube((x,-.213,e.RUNGS),(x,.213,e.RUNGS),.047,"rig_fade",10)
        for side in (-1,1):
            p.tube((x,0.,e.RUNGS-.21),(x,side*.168,e.RUNGS),.016,"rig_green",7)
    for k in range(9):
        h=e.RUNGS-.207-.238*k
        p.tube((-2.104,0.,h),(2.104,0.,h),.019,"rig_yellow",10)
    for y in (-.165,0.,.165):
        p.tube((-2.104,y,e.RUNGS),(2.104,y,e.RUNGS),.022,"rig_yellow",10)


def ladder(p):
    z=e.LADDER
    for side in (-1.,1.):
        y=.298*side
        p.tube((-1.966,y,z),(1.966,y,z),.047,"rig_yellow",12)
        for sign in (-1.,1.):
            x=sign*1.899
            base(p,x,y,z-.021)
            p.tube((x,y,z-.473),(.763*x,y,z),.028,"rig_green",9)
            p.cyl(x,y,z-.163,.067,.12,"rig_yellow",9)
    for j in range(14):
        x=(j-6.5)*.292
        p.tube((x,-.292,z),(x,.292,z),.021,"rig_yellow",10)


def equipment(c):
    def new(label):return c.part(e.KEY,label)
    high,low=new("bars_fixed"),new("bars_mobile")
    wall,monkey=new("climbing"),new("overhead")
    parallel(high,e.HIGH,False)
    parallel(low,e.FRAME,True)
    climbing(wall)
    ladder(monkey)
    def place(p,u,v,angle=0.):
        c.instance(p,*b.world(u,v),b.TREAD+.004,b.PAD[4]+angle)
    def block(u,v,w,d,h,angle=0.):
        c.obstacle(e.KEY,*b.world(u,v),w,d,b.TREAD+.004,h,b.PAD[4]+angle)
    for p,items,width,depth,h in ((high,e.FIXED,.648,2.978,e.HIGH+.024),
                                  (low,e.PORTABLE,1.164,2.978,e.FRAME+.024),
                                  (wall,e.BAYS,4.338,.214,e.RUNGS+.034)):
        for u,v in items:
            place(p,u,v)
            block(u,v,width,depth,h)
    for u,v,a in e.MONKEY:
        place(monkey,u,v,a)
        for i in (-1,1):
            for j in (-1,1):
                block(u+i*1.899*cos(a)-j*.298*sin(a),v+j*.298*cos(a)+i*1.899*sin(a),
                      .169,.169,e.LADDER,a)
    post=new("pole")
    h=2.281
    base(post,0.,0.,h+.098)
    post.cyl(0.,0.,h-.051,.058,.099,"rig_fade",12)
    post.frustum(0.,0.,h+.098,.046,.023,.03,"rig_yellow",10)
    rod=new("pullup")
    rod.tube((0.,0.,h),(e.PITCH,0.,h),.021,"rig_yellow",10)
    for u,v,n in e.BARS:
        for k in range(n+1):
            x=u+k*e.PITCH
            place(post,x,v)
            block(x,v,.145,.145,h+.098)
            if k<n:place(rod,x,v)


def surface(c):
    # A continuous backing pad, then small square tile joints. Preserve
    # minor colour changes without assigning a mesh object to every tile.
    _,_,w,d,a=b.PAD
    deck=c.part(e.KEY,"pad")
    p=c.part(e.KEY,"joints",1)
    r=Random(304211)
    with deck.at(*b.PAD[:2],b.TREAD,a),p.at(*b.PAD[:2],b.TREAD,a):
        deck.box(0.,0.,-.284,w,d,.568,"tread")
        for i in range(67):
            for j in range(55):
                u,v=(i-33)*w/67,(j-27)*d/55
                mat=r.choices(("mat_a","mat_b","mat_c","mat_d"),(17,7,5,1))[0]
                p.top(u,v,.004,w/67-.006,d/55-.006,mat)
    # Channels outside the pad, wide enough for two concrete side ribs.
    drain=c.part(e.KEY,"channel",1)
    # The long sides own the corners. Inset the short runs to leave a
    # visible joint there instead of overlapping gratings on one plane.
    for width,perp,rot in ((w-.049,d,0.),(d-.546,w,pi/2)):
        n=round(width/.553)
        span=width/n
        for side in (-1.,1.):
            for j in range(n):
                u,v=span*(j+.5)-width/2,side*(perp/2-.146)
                x,y=b.world(u*cos(rot)-v*sin(rot),v*cos(rot)+u*sin(rot))
                c.instance(drain,x,y,b.TREAD+.0038,a+rot,span/.55)
    drain.box(0.,0.,.005,.546,.232,.01,"rig_dark")
    for q in (-.109,.109):drain.box(0.,q,.012,.548,.025,.016,"metal")
    for i in range(6):drain.box((i-2.5)*.0916,0.,.012,.032,.202,.014,"chrome")
