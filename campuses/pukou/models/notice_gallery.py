"""Raised notice gallery opposite the stone. Original graphic abstractions only."""
from math import asin,atan,cos,pi,sin,tau
from random import Random
import numpy as np
import shapely as sh
import gallery_site as g
from details import sign


def base(c,s,p,d):
    p.block(g.EAST,g.WEST,g.EDGE,1.164,-1.354,-.089,"granite_wet")
    p.block(g.EAST-.016,g.WEST+.019,g.EDGE-.021,1.183,-.106,0.,"clay")
    # Red paving with long header rows. Stagger the shorter joints and
    # leave a smooth margin above the face of the retaining wall.
    r=Random(1201)
    for i in range(11):
        y=g.EDGE+.113+.354*i
        a=g.EAST+.041
        for j in range(51):
            b=min(a+(.353 if i%2 and j==0 else .706),g.WEST-.02)
            if b-a<.036:break
            d.top((a+b)/2,y+.174,.003,b-a-.009,.346,r.choice(("clay","tile","clay","clay","brick")))
            a=b
    for i in range(10):
        d.box(g.EAST+.41+3.518*i,g.EDGE-.004,-.543,.013,.012,.896,"socle")
    # The stair nosings fall very slightly across the width. Derive the
    # first and second nosings by interpolation between the modelled landings
    # and both actual low corners of the asphalt. No buried bottom step.
    flights=[]
    s.notice=dict(origin=[g.X,g.Y,g.Z,g.C,g.S,g.SLOPE],limits=[g.EAST,g.WEST,g.EDGE,1.183],
                  flights=flights)
    for a,b,n,t,h in g.FLIGHTS:
        def delta(x):
            return g.deck(x)-s.z(*g.xy(x,g.EDGE-(n-1)*t))-.097
        left,right=delta(a),delta(b)
        flights.append([a,b,n,t,left,right])
        if max(abs(left/n-h),abs(right/n-h))>.043:
            raise ValueError(("notice flight rise",a,left/n,right/n))
        for j in range(1,n):
            y=g.EDGE-j*t
            i=len(p.vertices)
            p.block(a,b,y,y+t,-.867,0.,"clay")
            p.block(a-.009,b+.009,y-.015,y+t-.003,-.035,.005,"brown_granite")
            for k in range(2):
                p.box((a+b)/2,y+.034+.033*k,.006,b-a-.052,.014,.003,"cinder")
            def interpolate(x):
                return (left+(right-left)*(x-a)/(b-a))*j/n
            p.vertices[i:]=[(x,y0,z-interpolate(x)) for x,y0,z in p.vertices[i:]]
    # Raised returns under the planter, long wall alongside the bicycle bay.
    p.block(g.EAST+.043,g.EAST+.424,1.164,20.17,-1.994,-.065,"granite_wet")
    p.block(g.EAST+.021,g.EAST+.445,1.186,20.19,-.071,.012,"stone")
    p.block(g.EAST+.424,.368,1.19,7.34,-1.299,-.201,"soil")
    p.block(g.EAST+.424,g.EAST+1.291,7.34,20.18,-1.541,-.137,"soil")
    p.block(g.EAST+.137,.824,-1.411,1.098,-.015,.454,"cool_tile")
    p.block(g.EAST+.108,.849,-1.423,1.118,.453,.498,"white_tile")
    p.block(g.EAST+.205,.747,-1.339,1.011,.495,.51,"soil")


def printed(p,i,x,w):
    # Generic paper and ink rhythm, independent of any photographed artwork.
    # The empty back stays matte. All paper edges have a reveal and clamps.
    r=Random(8139+i)
    with p.at(x,-.266,1.667):
        p.box(0.,.008,0.,w,.039,1.381,"oxblood" if i==0 else "tile")
        if i==0:
            for j in range(4):
                p.wall(0.,-.014,.303-.171*j,r.uniform(.67,1.252),.046,"gold")
            return
        p.wall(0.,-.013,.014,w-.076,1.173,"cloth")
        p.wall(0.,-.015,-.537,w-.076,.043,"base")
        p.wall(-.227,-.015,.531,w*.516,.037,"dining_ceramic")
        p.wall(.38*w,-.015,.511,w*.137,.059,"oxblood")
        # Two-column announcement with a different diagram in each column.
        for k in (-1,1):
            cx=.218*w*k
            cy=.286-r.random()*.151
            dx=.357*w
            p.wall(cx,-.015,.403,dx*.846,.021,"copper")
            for j in range(13):
                z=.343-j*.063
                short=cy-.234<z<cy+.074
                left=cx-dx*.5
                d=dx*r.uniform(.68,.995)*(.403 if short else 1.)
                p.wall(left+d*.5,-.015,z,d,.016 if j!=7 else .031,"smoke" if j!=7 else "brick")
            p.wall(cx+dx*.236,-.016,cy-.084,dx*.43,.247,r.choice(("car_blue","timber","slate","teal")))
            for j in range(3):
                h=r.uniform(.047,.176)
                p.wall(cx+dx*(.107+j*.118),-.018,cy-.173+h/2,dx*.076,h,
                       r.choice(("sand","cool","interior","paper")))
        for side in (-1,1):
            p.box(side*(w/2-.018),-.012,.02,.027,.028,1.328,"copper")
            p.box(side*(w/2-.132),-.025,.61,.082,.034,.038,"brass")


def rail(p,d):
    # First opening is half of the seven full bays seen in the long view.
    axes=[0.,*((i+.5)*g.PITCH for i in range(8))]
    for x in axes:
        p.box(x,0.,1.29,.306,.501,2.597,"cool_tile")
        p.box(x,0.,.047,.321,.52,.083,"stone")
        d.box(x,-.255,2.456,.35,.048,.177,"white_tile")
    for a,b in zip(axes,axes[1:]):
        p.block(a+.14,b-.14,-.143,.127,.588,2.538,"cool_tile")
    p.block(-.15,g.END+.151,-.278,.168,.954,1.005,"stone")
    p.block(-.15,g.END+.151,-.279,.165,2.354,2.379,"white_tile")
    p.block(-.024,g.END+.023,-.231,-.141,.974,2.354,"tile")
    p.block(-.151,g.END+.152,-.179,.162,2.469,2.663,"cool_tile")
    p.block(-.422,g.END+.447,-g.LIP,.47,2.638,g.HEIGHT,"white_tile")
    d.block(-.419,g.END+.441,-g.LIP-.012,-g.LIP+.011,2.638,g.HEIGHT,"porcelain")
    d.block(-.41,g.END+.436,-g.LIP+.014,.447,g.HEIGHT,g.HEIGHT+.018,"clad")
    # Narrow grout seams are modelled so that they survive a GLB export.
    for j in range(14):
        h=.104*j
        for x in axes:
            if h<.595:d.box(x,-.251,h+.085,.302,.004,.006,"seam")
        d.box(g.END*.5,-.145,h+.626,g.END-.09,.006,.008,"seam")
    for i in range(302):
        u=-.331+i*.104
        d.wall(u,-g.LIP-.013,2.694,.006,.094,"seam")
        if .175<u<g.END-.167 and min(abs(u-x) for x in axes)>.156:
            d.wall(u,-.146,.782,.006,.37,"seam")
            d.wall(u,-.146,2.417,.006,.103,"seam")
    for i in range(15):
        printed(d,i,(i+.5)*g.PITCH/2,g.PITCH/2-.024)


def fixed(c,s):
    p=c.part(g.KEY,"structure")
    floor=c.part(g.KEY,"paving",1)
    posts=c.part(g.KEY,"rail")
    d=c.part(g.KEY,"paper",1)
    base(c,s,p,floor)
    rail(posts,d)
    for m in (p,floor,posts,d):
        m.vertices[:]=[g.world(u,v,z) for u,v,z in m.vertices]
    angle=pi+asin(g.S)
    c.obstacle(g.KEY,*g.xy(g.END/2,.003),g.END+.354,.529,g.deck(g.END)-.032,3.016,angle)
    c.obstacle(g.KEY,*g.xy(-1.561,-.157),4.642,2.592,g.deck(-1.56),.596,angle)
    c.obstacle(g.KEY,*g.xy(g.EAST+.228,10.621),.412,19.045,-4.22,2.27,angle)
    # Leave breaks where the two flights attach to the retaining wall.
    a=g.EAST
    for b,t in [(q[0],q[1]) for q in g.FLIGHTS]+[(22.187,22.187)]:
        c.obstacle(g.KEY,*g.xy((a+b)/2,g.EDGE+.032),b-a,.087,-3.146,1.08,angle)
        a=t
    reserve=sh.Polygon([g.xy(u,v) for u,v in [(g.EAST,g.EDGE-.971),
                (g.WEST,g.EDGE-.971),(g.WEST,1.64),(g.EAST,1.64)]])
    s.reserve.append(reserve.buffer(.43))


def build(c,s):
    c.group(g.KEY,"育英路 · 架空宣传栏和两处台阶","prop","VR 2-01 / 2-07",g.xy(g.END/2,0.),
            "estimated spacing, graphic stand-ins, inferred return")
    fixed(c,s)
    fixtures(c,s)
    garden(c,s)
    c.camera("NoticeFront","育英路 · 栏柱正立面",(-194.863,-156.718,-.732),
             (*g.xy(g.END/2,0.),-.732),ortho=33.94)
    c.camera("NoticeReverse","育英路 · 栏柱背立面（推定）",(*g.xy(g.END/2,14.),-.732),
             (*g.xy(g.END/2,0.),-.732),ortho=33.94)
    c.camera("NoticeLane","行知路 · 自行车和植坛",(-169.558,-186.957,-1.881),
             (-174.581,-170.851,-1.852),24.)
    c.camera("NoticeRow","育英路 · 两梯和栏前平台",(-193.164,-154.456,-.657),
             (-194.716,-169.113,-.746),14.)


def fixtures(c,s):
    from bike_street import bicycle
    p=c.part(g.KEY,"parking",1)
    x,y=-174.12,-172.324
    z=s.z(x,y)+.112
    with p.at(x,y,z,2.664):
        p.cyl(0.,0.,-.126,.043,2.733,"rail",10)
        for i in range(7):
            p.cyl(0.,0.,.326+.244*i,.047,.244,"white" if i%2==0 else "red",10)
        p.box(0.,-.046,2.24,.617,.05,.805,"metal")
        p.box(0.,-.076,2.24,.586,.024,.777,"guide_blue")
        for st,h,size in [("P",2.408,.302),("非机动车",2.092,.119),("停放点",1.933,.117)]:
            sign(p,st,0.,-.093,h,size,"white",spacing=1.073,thick=.007)
    c.obstacle(g.KEY,x,y,.169,.173,z-.107,2.736)
    x,y=-174.644,-167.905
    z=s.z(x,y)+.112
    with p.at(x,y,z,2.941):
        p.box(0.,0.,.12,.97,.397,.227,"chrome_edge")
        p.box(0.,0.,.045,1.106,.492,.123,"rail")
        p.box(0.,0.,.464,1.192,.535,.645,"chrome")
        p.box(0.,0.,.884,1.245,.566,.069,"brushed")
        for u,clr in [(-.286,"guide_blue"),(.286,"slate")]:
            p.box(u,-.268,.684,.409,.019,.143,"iron")
            p.box(u,-.275,.423,.37,.019,.288,clr)
            for i in range(2):
                p.box(u,-.287,.425-.061*i,.213-.072*i,.008,.017,"metal")
        for u in [-.561,0.,.561]:
            p.box(u,0.,.745,.052,.572,.265,"chrome")
    c.obstacle(g.KEY,x,y,1.223,.553,z,.927,2.941)
    # Match each front and rear road contact instead of tilting all bikes
    # by the same angle. No brand decals or frame numbers.
    for i in range(6):
        x,y=-174.192+.066*cos(i*1.633),-179.022-.686*i
        a=-1.274+.073*sin(3.77*i)
        z1,z2=(s.z(x-sin(a)*j,y+cos(a)*j)+.112 for j in (-.539,.539))
        m=c.part(g.KEY,"cycle"+str(i),1)
        bicycle(m,["canopy_weathered","chrome","canopy_cyan"][i%3],
                atan((z2-z1)/1.078))
        c.instance(m,x,y,(z1+z2)/2-.002,a)
        c.obstacle(g.KEY,x,y,.515,1.817,min(z1,z2)-.014,1.159,a)


def garden(c,s):
    import lion_garden
    import landscape
    r=Random(8956)
    k=c.group("noticeGarden","育英路 · 沿坡树下植坛","veg","VR 2-01 / 2-07",
              g.xy(7.,2.871),"illustrative foliage")
    f=c.part(k,"frond",1)
    lion_garden.blades(f,r,2,False)
    for j in range(4):
        for i in range(8):
            u,v=g.EAST+.513+i*.488+r.uniform(-.124,.086),-.964+.548*j+r.uniform(-.09,.141)
            c.instance(f,*g.world(u,v,.519),r.uniform(0,tau),r.uniform(.984,2.38))
    for i in range(32):
        u=r.uniform(g.EAST+.63,g.EAST+1.12)
        v=r.uniform(1.461,19.593)
        c.instance(f,*g.world(u,v,-.217 if v<7.34 else -.141),r.uniform(0,tau),r.uniform(1.1,2.652))
    # Two rows mask the hillside behind the posts. Clear the inspection
    # camera and the open zone at the base. Foliage remains instanced.
    trees=[]
    for j in range(3):
        p=c.part(k,"canopy"+str(j))
        landscape.broadleaf(p,Random(1282+j),(2,0,2)[j],j==0,True)
        trees.append(p)
    for j in range(3):
        for i in range(10):
            u=1.835+i*3.891+1.862*(j%2)+r.uniform(-.689,.675)
            v=4.228+j*4.717+r.uniform(-.89,.881)
            if 8.03<u<17.98 and v<9.93:continue
            x,y=g.xy(u,v)
            z=s.z(x,y)
            scale=r.uniform(1.093,1.894)
            c.instance(r.choice(trees),x,y,z-.044,r.uniform(0,tau),scale)
            c.obstacle(k,x,y,.55*scale,.55*scale,z-.148,3.637*scale)
    hedge=c.part(k,"brush")
    landscape.hedge(hedge,r,"hedge")
    for j in range(56):
        u,v=r.uniform(-.349,39.2),r.uniform(3.249,9.358)
        if 6.431<u<17.442 and v<9.057:continue
        x,y=g.xy(u,v)
        c.instance(hedge,x,y,s.z(x,y)-.077,r.uniform(0,tau),r.uniform(1.08,1.837))
    s.reserve.append(sh.Polygon([g.xy(u,v) for u,v in
              [(-2.15,2.31),(37.08,2.31),(37.08,14.987),(-2.15,14.987)]]))
