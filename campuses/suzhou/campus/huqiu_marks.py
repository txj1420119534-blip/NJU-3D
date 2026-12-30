"""Avenue furniture, striping and saplings from the hill flyover."""
from math import cos,sin,atan,pi
import shapely as sh

from geometry import rotate,wing,AXIS,lerp
from road_frame import line,T
from signs import relief
from huqiu import GREY,RED,AVE,west,paint,curve,LAMPS
from terrain import fill

Z=AVE+.007


def stripe(p,a,b,t=.105,mat='line',h=Z):
    p.wall(mat,a,b,h-.013,h,t)


def plane(origin,a):
    def at(x,y):
        u,v=rotate(x,y,a)
        return origin[0]+u,origin[1]+v
    return at


def arrow(p,origin,a,*,split=False,span=1.):
    at=plane(origin,a)
    def point(x,y):return at(x*span,y*span)
    def outline(xy):
        fill(p,'line',sh.Polygon([point(*q) for q in xy]),Z)
    outline([(-.092,-1.226),(.092,-1.226),(.092,.441),(.332,.441),
             (0.,1.226),(-.332,.441),(-.092,.441)])
    if split:
        for j in (-1,1):
            outline([(j*x,y) for x,y in ((.034,-.828),(.36,-.493),(.36,-.671),
                 (.747,-.167),(.36,.112),(.36,-.21),(.037,-.527))])


def cycle(p,origin,a):
    at=plane(origin,a)
    for y in (-.357,.357):
        points=[at(.184*cos(j*pi/9),y+.184*sin(j*pi/9)) for j in range(19)]
        paint(p,'line',points,Z,.035)
    for row in [[(0,.357),(.15,.172),(-.133,-.194),(.14,-.223),(0,-.357),
                 (-.133,-.194),(-.132,-.278)],[(.15,.172),(.264,.146),(.276,.262)]]:
        paint(p,'line',[at(x,y) for x,y in row],Z+.001,.042)


def surface(net,nw,sw):
    p=net.s.part('09_roads','huqiu_paint','虎丘大道 | 路口导向和斑马线',theta=AXIS)
    # The early frames also show a north-south strip through the fork.
    up,down=net.trim['east_wood']
    _,hill=net.trim['cross_hill']
    across=curve(up[1],(-102.91,-133.31),(-103.614,-137.22),down[1])
    outside=curve(up[2],(-104.729,-133.31),(-105.381,-137.22),down[2])
    trunk=sh.Polygon(outside+across[::-1])
    red=[trunk]
    paint(p,'line',across,Z,.1)
    for outside,inside in [
            (nw,curve(up[1],(-102.855,-132.743),(-106.26,-133.011),lerp(hill[2],hill[1],.544))),
            (sw,curve(lerp(hill[0],hill[1],.544),(-106.368,-137.19),(-104.39,-139.934),down[1]))]:
        patch=sh.Polygon(outside+inside[::-1])
        assert patch.is_valid
        red.append(patch)
        for seg in sh.get_parts(sh.LineString(inside).difference(trunk)):
            if seg.length>.1:paint(p,'line',list(seg.coords),Z,.097)
    fill(p,'jog',sh.union_all(red),AVE+.003)
    for j in range(8):
        u=(j-3.5)*.705
        stripe(p,line(124.917+.126*u,u),line(127.829+.126*u,u),.365)
    for j in range(4):
        u=.67+.706*j
        stripe(p,west(123.982+.071*u,u),west(126.927+.071*u,u),.348)
    angle=-atan(T)
    for d in (43.5,81.624,122.24):
        arrow(p,line(d,-1.07),angle)
        cycle(p,line(d,1.996),angle)
    for d in (63.14,103.42,121.364):
        cycle(p,west(d,-.5*RED),pi+angle)
    arrow(p,west(121.07,.5*GREY),pi-.084,split=True)
    for d in (58.281,83.752,105.39):
        at=plane(west(d,GREY*.5),-.121)
        paint(p,'line',[at(i,j) for i,j in [(0,1.16),(.493,0),(0,-1.16),(-.493,0),(0,1.16)]],Z,.114)
    # Image F33.4. Keep the border of the painted box. Text is illegible.
    paint(p,'ochre',[(-89.637,-133.316),(-86.876,-133.414),(-86.941,-136.288),
                     (-89.704,-136.19),(-89.637,-133.316)],Z,.098)
    for a,b in ((127.37,129.129),(130.435,132.742),(137.043,139.42),(140.86,143.88)):
        stripe(p,line(a,.817),line(b,.817),.127)
    arrow(p,(-79.199,-134.905),pi/2+.046,split=True,span=.744)
    arrow(p,(-79.797,-138.367),-pi/2+.046,span=.759)
    for j in (0,1,2):
        start=-133.11-j*2.26
        stripe(p,(-77.2+.105*j,start),(-77.112+.105*j,start-1.956),.066)


def pennants(m,mat):
    # The inscriptions on the street are unresolved. Reflow our existing
    # typeset motto into two vertical panels as an editable stand-in.
    for h in (2.615,3.897):
        m.box('alum',0.,0.,h,1.32,.062,.052)
    for side in (-1,1):
        m.box(mat,.371*side,0.,3.255,.481,.036,1.257)
        m.box('pearl',.371*side,-.024,2.757,.282,.014,.013)
    start=len(m.xyz)
    relief(m,'white','motto',0.,-.027,0.,.013,.116,.118,south=True)
    centres=[v*.116 for v in (-6.45,-4.82,-3.19,-1.56,1.56,3.19,4.82,6.45)]
    for i in range(start,len(m.xyz),3):
        x=m.xyz[i]
        j=min(range(8),key=lambda k:abs(x-centres[k]))
        m.xyz[i]=x-centres[j]+(.371 if j<4 else -.371)
        m.xyz[i+2]+=3.637-(j%4)*.237


def parking(s):
    p=s.part('10_places','huqiu_parking','虎丘大道 | 坡口导引和防护设施',theta=AXIS,tags=(8,))
    # Purple panel facing the road. Illustrative sign.
    x,y=-80.329,-129.548
    p.box('steel',x,y,.763,.059,.071,1.781)
    p.box('lilac',x,y,1.674,.055,.564,.631)
    for a,b in [((-.106,-.163),(-.106,.154)),((-.106,.154),(.067,.154)),
                ((.067,.154),(.127,.095)),((.127,.095),(.127,.034)),
                ((.127,.034),(.057,-.019)),((.057,-.019),(-.106,-.019))]:
        p.beam('white',(x-.038,y-a[0],1.674+a[1]),(x-.038,y-b[0],1.674+b[1]),.043,.033)
    x,y=-82.083,-125.574
    # Preserve the panel head. The street here is at -109 mm, lower
    # than the road crown. Extend the foot to -120.5 mm.
    p.box('steel',x,y,.7045,.162,1.232,1.65)
    p.box('lilac',x,y,1.586,.182,1.234,.142)
    p.box('display',x-.083,y,1.069,.042,1.13,.849)
    # Temporary obstacle in F33.4. Keep it off the functioning path.
    X,Y=west(126.249,-RED-.789)
    for side in (-1,1):
        p.box('redwood',X+.383*side,Y,-.025,.197,.291,.179)
    p.box('scarlet',X,Y,.144,1.09,.123,.267)
    for j in (-1,0,1):
        p.box('line',X+.36*j,Y-.066,.156,.207,.017,.058)


def avenue(park):
    from roadside import support,lamp
    s=park.s
    lights=park.proto('mountain_lamp','沿山路 | 单挑灯具',0,lamp)
    ties=park.proto('mountain_ties','沿山路 | 树木三角支撑',1,support)
    banners=[park.proto('huqiu_banner_'+str(i),'虎丘大道 | 双幅灯旗',1,pennants,col)
             for i,col in enumerate(('lilac','vermilion'))]
    for j,d in enumerate(LAMPS):
        x,y=wing(*line(d,3.978))
        banners[(j//2)%2].add(x,y,-.097,AXIS-atan(T),1.)
    for j,d in enumerate((16.953,41.491,66.412,91.355,116.294)):
        x,y=wing(*west(d,GREY+1.017))
        lights.add(x,y,-.097,AXIS-atan(T),1.)
        if j in (2,3):banners[(j+1)%2].add(x,y,-.097,AXIS-atan(T),1.)
    for j in range(20):
        d=13.271+5.994*j
        if 103.<d<111. or abs(d-116.294)<1.58 or abs(d-91.355)<1.33:continue
        x,y=wing(*west(d,GREY+1.587+.167*sin(.647*j)))
        a=AXIS+.716*j
        park.put('tree',x,y,-.109,a,k=.846+.084*cos(.676*j),conf=(2,1,0,4,0)[j%5],mode='sapling')
        ties.add(x,y,-.099,a,.961)
    # Finish after planting to preserve all unrelated random sequences.
    posts=park.kind.get('light')
    moved=0
    if posts:
        for i,(x,y,z,a,k) in enumerate(posts.transforms):
            X,Y=rotate(x,y,-AXIS)
            if -104.<X<-100 and -135.<Y<-131.:
                posts.transforms[i]=(*wing(-105.675,-127.342),-.106,a,.728)
                moved+=1
    s.meta['huqiu']['moved_lights']=moved


def return_lanes(m,n,a,b,c,d,e,f):
    """Take both red edges onto the inclined mesh and narrow over eight stations."""
    if n>=8:return
    w=.544*(1.-n/8.)
    h=.544*(1.-(n+1)/8.)
    for side,(u,v) in enumerate(((a,b),(c,d))):
        p=u+(e-u)*w
        q=v+(f-v)*h
        lift=[0.,0.,.003]
        pts=[u+lift,p+lift,q+lift,v+lift] if h else [u+lift,p+lift,v+lift]
        m.poly('jog',pts[::-1] if side else pts)
        m.beam('line',p+[0.,0.,.005],q+[0.,0.,.005],.092,.004)
