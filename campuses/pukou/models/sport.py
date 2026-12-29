"""Athletics, court markings, stand seating and ribbed arch sports hall."""
from math import cos,sin,pi,tau,radians,atan2,hypot
from random import Random
from blocks import wing
from details import sign, glass_wall, handrail, stairs, canopy

def arc(p,x,y,z,r,m="paint",a=0,b=tau,width=.091,n=48):
    pairs=[];faces=[]
    for i in range(n+1):
        t=a+(b-a)*i/n
        for k in (-1,1):pairs.append((x+cos(t)*(r+k*width/2),y+sin(t)*(r+k*width/2),z))
        if i:faces.append((2*i-2,2*i-1,2*i+1,2*i))
    p.add(pairs,faces,m)


def line(p,a,b,z,w=.091,m="paint"):
    x=b[0]-a[0];y=b[1]-a[1]
    with p.at(a[0],a[1],0,atan2(y,x)):
        length=hypot(x,y)
        p.top(length/2,0,z,length,w,m)


def athletics(c,s):
    key=c.group("track","田径场 · 看台",ref="w89782131 · VR 3-05 / 3-12",xy=(-291,215))
    p=c.part(key,"track");d=c.part(key,"lines",1);g=c.part(key,"stands")
    z=-.649
    with p.at(-291,215,z),d.at(-291,215,z),g.at(-291,215,z):
        span=42.195
        p.box(0,0,-.49,119,210,.89,"service")
        for a in (-1,1):
            p.cyl(0,a*span,-.25,47.2,.259,"track",96)
            p.cyl(0,a*span,-.25,36.48,.283,"service",96)
            p.box(0,a*60,-.16,54,16,.37,"clay")
        p.box(0,0,-.2,94.41,span*2,.427,"track")
        p.box(0,0,-.18,72.99,span*2,.232,"service")
        for j in range(9):
            r=36.5+j*1.22
            arc(d,0,span,.07,r,a=0,b=pi,n=62)
            arc(d,0,-span,.07,r,a=pi,b=tau,n=62)
            for a in (-1,1):d.top(r*a,0,.07,.086,84.4,"paint")
        for j in range(8):
            d.top(-37.11-1.22*j,span,.075,1.2,.14,"paint")
            d.top(37.11+1.22*j,-span,.075,1.2,.14,"paint")
            for i in (-1,1):d.top(i*(33-j),0,.078,.109,70,"paint")
        p.box(0,0,-.03,70.8,109.15,.222,"turf")
        for j in range(13):p.top(0,-50.4+j*8.4,.084,70.7,4.2,"stripe")
        for i in (-1,1):
            p.top(34*i,0,.091,.146,105,"paint")
            p.top(0,52.5*i,.091,68,.147,"paint")
            for side in (-1,1):
                p.top(side*20.16,44.25*i,.09,.14,16.5,"paint")
                p.top(side*9.16,49.75*i,.09,.14,5.5,"paint")
                g.cyl(side*3.66,52.5*i,.08,.093,2.44,"white",8)
                g.tube((side*3.66,54.2*i,.13),(side*3.66,52.5*i,2.48),.063,"paint",5)
            p.top(0,36*i,.09,40.32,.14,"paint")
            p.top(0,47*i,.09,18.32,.14,"paint")
            arc(p,0,41.5*i,.093,9.15,a=-2.495 if i==1 else .646,b=-.646 if i==1 else 2.495,n=26)
            g.tube((-3.66,52.5*i,2.5),(3.66,52.5*i,2.5),.093,"white",8)
            for j in range(25):d.tube((j*.305-3.66,54.2*i,.12),(j*.305-3.66,52.5*i,2.48),.009,"paint",3)
            for j in range(1,9):
                y=(52.5+j*.186)*i
                d.tube((-3.66,y,2.5-.261*j),(3.66,y,2.5-.261*j),.009,"paint",3)
            for j in range(9):
                x=i*(48.67+j*.86)
                g.box(x,0,.2+j*.267,.891,104,.4+j*.534,"stone")
                for k in range(5):
                    g.box(x,(k-2)*20.8,.46+.534*j,.54,18.04,.15,"clay" if j%2 else "sandstone")
                for k in (-1,1):
                    g.box(x,52.81*k,.2+j*.26,.891,1.54,.5+j*.54,"concrete")
            # Open terraces on both sides as visible in the school VR down face 3-05.
            handrail(d,(i*56.32,-51.62),(i*56.32,51.62),5.03)
            for j in (-1,1):
                g.cyl(i*50,j*64,0,.21,22,"iron",8)
                g.box(i*50,j*64,21.51,4.9,.56,2.23,"rail")
                for a in range(-2,3):g.box(i*50+a*.91,j*63.66,21.5,.79,.21,1.98,"beam")
        arc(p,0,0,.09,9.15,width=.136)
        p.top(0,0,.09,68,.14,"paint")
        g.box(0,87,3,12,.8,5.8,"dark")
        g.box(0,86.47,3.58,10,.29,3.85,"ink")
        for j in (-1,1):g.cyl(5*j,87,0,.2,7,"metal",8)
    s.free(-291,215,123,214)
    for i in (-1,1):c.obstacle(key,-291+i*52.47,215,8.1,103,z,5.56)
    s.road("体育场东侧",[(-226,125),(-226,244),(-237,302),(-279,339)],5,"walk")
    s.road("体育场南门",[(-364,129),(-347,100),(-322,88),(-277,88),(-227,118)],4.3,"walk")


def gym(c,s):
    key=c.group("gym","左涤江体育馆",ref="w89782162 · VR 3-03 / 3-05",xy=(-394,250))
    p=c.part(key,"vault");f=c.part(key,"forecourt");d=c.part(key,"ribs",1)
    z=-.64
    with p.at(-394,249,z),f.at(-394,214,z),d.at(-394,249,z):
        p.box(0,0,5.17,44.51,68.23,13.08,"sand")
        p.box(0,0,4.25,46.81,70,8.8,"wall")
        def section(i,y,h=0):
            t=(i/40-.5)*1.93
            return (32.1*sin(t),y,20.02-32.1*(1-cos(t))+h)
        for i in range(40):
            a,b=section(i,-38.1),section(i+1,-38.1)
            A,B=section(i,38.1),section(i+1,38.1)
            p.panel([a,b,B,A],"brick" if i%6 else "terra")
            p.panel([section(i+1,-38.1,-.45),section(i,-38.1,-.45),section(i,38.1,-.45),section(i+1,38.1,-.45)],"sand")
            d.tube(a,A,.064,"copper",5)
            for k in (-1,1):
                y=k*38.1
                p.panel([section(i,y,-1.21),section(i+1,y,-1.21),section(i+1,y),section(i,y)],"sand")
                d.tube(section(i,y),section(i+1,y),.081,"stone",5)
                y=k*34.2
                if 4<=i<36:
                    p.panel([(a[0],y,8),(b[0],y,8),section(i+1,y,-.4),section(i,y,-.4)],"sand")
        for j in range(9):
            for i in range(40):
                y=-36+j*9
                d.tube(section(i,y,.07),section(i+1,y,.07),.059,"copper",4)
        for a in (-1,1):
            with p.at(a*23.51,0,0,a*pi/2):
                for j in range(16):p.wall(-31.38+j*4.18,-.09,5.29,3.02,3.24,"pane2")
                p.box(0,.05,3.13,68.3,.52,.63,"stone")
            with f.at(0,35-35*a,0,0 if a==1 else pi):
                f.box(0,.16,8.3,34.55,1.05,15.75,"sand")
                for t in (-1,1):
                    glass_wall(f,8.95*t,-.43,9.27,10.83,3.89,2,6,"reflect")
                    for j in range(9):f.wall((5.56+j*.98)*t,-.48,5.9,.57,3.87,"pane3")
                    f.box(t*3.05,-1.36,8.17,.64,2.3,16.48,"stone")
                    f.box(t*10.05,-.78,8.65,12.41,.86,.41,"stone")
                    f.box(t*10.05,-.74,12.69,12.41,.84,.34,"pale")
                    for j in range(5):
                        f.box(t*(4.79+2.38*j),-.65,5.99,.27,.41,5.14,"wall")
                    f.box(t*7.38,-1.98,3.13,4.03,2.56,3.33,"sand")
                glass_wall(f,0,-.54,.32,5.62,15.93,6,3,"frost")
                for xx in (-4.92,-2.07,2.07,4.92):f.cyl(xx,-4.42,.11,.244,4.61,"wall",9)
                f.box(0,-2.8,4.71,11.53,6.11,.62,"stone")
                f.box(0,-2.78,5.1,11.82,6.38,.28,"metal")
                f.block(-5.98,5.98,-8.097,-7.063,-.238,.016,"sandstone")
                stairs(f,0,-7.1,.016,11.9,3,.45,.15,base=-.21)
                f.block(-5.96,5.96,-5.785,-.254,-.21,.4655,"plaza")
                # The covered entrance is visible in 3-03. Its hardware and
                # underside are estimates for the pedestrian arrival.
                for j in range(7):
                    f.box(0,-.32-j*.824,4.381,11.32,.036,.067,"rail")
                for j in (-1,1):
                    for k in (1.49,3.46):
                        f.cyl(j*3.72,-k,4.293,.236,.078,"metal",10)
                        f.cyl(j*3.72,-k,4.26,.167,.055,"beam",10)
                    for x in (1.39,4.78):
                        u=x*j
                        f.box(u,-.693,1.68,2.41,.125,2.39,"green_glass")
                        for k in (-1,0,1):
                            f.box(u+k*1.14,-.773,1.65,.079,.146,2.45,"rail")
                        for h in (.571,1.436,2.733):f.box(u,-.777,h,2.39,.128,.101,"metal")
                        for k in (-1,1):
                            f.cyl(u+k*.14,-.926,1.27,.037,.79,"chrome",7)
                            for h in (1.28,2.04):
                                f.tube((u+k*.14,-.93,h),(u+k*.14,-.777,h),.031,"chrome",7)
                    f.box(j*4.68,-3.74,.469,1.94,1.17,.016,"tread")
        sign(f,"左涤江", -8.97,-.54,14.58,.93,"brass",spacing=2.07,serif=True)
        sign(f,"体育馆", 8.97,-.54,14.58,.93,"brass",spacing=2.07,serif=True)
        f.box(18.31,-2.08,2.11,9.47,5.57,4.78,"wall")
        f.box(18.31,-2.08,4.54,9.72,5.89,.42,"rust")
        for j in range(5):f.wall(14.78+j*1.76,-4.9,2.19,1.16,1.83,"pane1")
    c.obstacle(key,-394,249,48,71.86,z,15.08)
    for sign_ in (-1,1):
        for dx in (-4.92,-2.07,2.07,4.92):
            c.obstacle(key,-394+dx,249+sign_*39.42,.489,.489,z,4.72)
    c.obstacle(key,-384,195.52,1.42,16.36,-.82,.91)
    s.free(-394,249,55,80)
    s.hard(-394,205,54,22)
    s.road("体育馆南广场",[(-418,207),(-418,183),(-411,171),(-378,171),(-361,143)],6.3)
    s.road("体育馆右侧道",[(-375,208),(-375,177),(-378,171)],5.26)
    s.road("体育馆引道",[(-409,207),(-409,183),(-406,171)],2.88,"walk",False)
    s.road("体育馆门前",[(-409,187),(-376,187)],2.37,"walk",False)
    s.free(-396,183,34,26)
    for i in (-1,1):
        for j in range(20):
            # raised curb rounding the green projecting into the road
            a=(j-1)*pi/38
            x=-395.3+i*(14.2+1.48*cos(a));y=177.8-1.59*sin(a)
            f.box(x,y,-.694,.135,.258,.24,"stone",-a*i)
        f.box(-395.3+i*15.67,185,-.69,.196,14.61,.26,"stone")
    f.box(-395,176.2,-.7,29.2,.185,.26,"stone")
    # 3-03_f. The projected island has a continuous round curb, a low
    # L-shaped box hedge, two garden stones and an offset lawn. Individual
    # clumps vary in height and shade; keep the east crossing unobstructed.
    r=Random(303)
    b=c.part(key,"island",1)
    for q in (-1,1):
        x=-395.3+q*14.2
        for j in range(12):
            a=pi*j/24.;u=pi*(j+1)/24.
            v=(x+1.48*cos(a)*q,177.8-1.59*sin(a),-.593)
            t=(x+1.48*cos(u)*q,177.8-1.59*sin(u),-.593)
            b.tube(v,t,.071,"stone",7)
    f.box(-397.4,178.8,-.531,22.4,1.123,.538,"hedge")
    f.box(-386.4,181.4,-.531,1.113,5.75,.547,"hedge")
    f.box(-398.3,181.23,-.76,5.64,4.01,.217,"soil")
    for x,y,dx,dy,n in ((-408.46,178.83,.376,0,60),(-386.4,179.22,0,.379,14),
                         (-407.63,184.39,.392,0,53),(-400.4,181.29,.343,0,15)):
        for i in range(n):
            h=r.uniform(.233,.331)
            u=x+i*dx;v=y+i*dy
            b.oval(u+r.uniform(-.089,.089),v+r.uniform(-.089,.089),-.247,
                   .663 if not dx else .488,.679 if not dy else .491,h,
                   r.choice(("hedge","leaf0_2","leaf0_3","leaf1_2","leaf1_3")),7,4,r,.16)
    b.oval(-399.82,181.14,-.145,1.132,.876,.862,"rock",11,5,r,.22)
    b.oval(-398.534,180.557,-.32,.596,.682,.526,"granite",9,4,r,.17)
    for i in range(57):
        x=r.uniform(-407.73,-388.02);y=r.uniform(177.54,184.57)
        j=i%5
        b.frustum(x,y,-.823,.091,.019,.162,"grass",4)
        if j==0:b.oval(x,y,-.67,.074,.056,.046,"honey",5,3)
    s.road("体育馆东",[(-366,128),(-365,210),(-365,283),(-382,310)],6.8)
    key=c.group("lixing","力行馆",ref="2024 guide",xy=(-407,72))
    wing(c,key,-414,72,4.94,23.7,35.2,2,"school",h=3.91,roof="flat",mat="sand")
    f=c.part(key,"porch")
    stairs(f,-414,48.62,3.42,9.42,10,.36,.152,base=2.84)
    f.box(-414,54,4.41,9.89,4,.98,"sandstone")
    for i in (-1,1):
        f.box(-414+4.41*i,52.54,6.61,.63,.72,4.47,"pale")
    f.box(-414,53.32,8.86,11.53,4.91,.51,"clad")
    f.box(-414,54.14,12.87,6.95,1.27,2.36,"stone")
    sign(f,"力行馆",-414,53.44,12.82,1.13,"brass",spacing=1.4,serif=True)
    s.free(-414,50,20,9)
    key=c.group("sportAnnex","健身房 · 运动服务楼",ref="2024 guide",xy=(-406,158),confidence="provisional")
    wing(c,key,-406,154,-.73,31,22,2,"neutral",mat="sand",h=4.24,roof="tile")
    key=c.group("northCourt","北区 · 风雨体育馆及高分子工程材料研究中心",ref="2024 guide",xy=(-384,361),confidence="provisional")
    wing(c,key,-394,356,2.3,40,19,4,"office",mat="pale",angle=.339,roof="tile")
    wing(c,key,-404,386,2.3,49,13,3,"school",mat="sand",angle=.339)


def courts(c,s):
    key=c.group("ball","篮、网、排球与垒球场",ref="VR 3-11 / 3-12 · guide",xy=(-454,196))
    p=c.part(key,"surfaces");d=c.part(key,"fences",1)
    def basketball(x,y,z,rot=0):
        with p.at(x,y,z,rot),d.at(x,y,z,rot):
            p.box(0,0,-.6,17.19,30.7,1.14,"rubber")
            p.top(0,0,-.049,15,28,"turf")
            for i in (-1,1):
                p.top(0,i*11.07,-.048,4.9,5.8,"track")
                p.top(0,i*14,-.031,15.12,.073,"paint")
                p.top(i*7.5,0,-.031,.067,28,"paint")
                arc(p,0,i*8.2,-.039,1.8)
                arc(p,0,i*12.5,-.035,6.75,a=0 if i<0 else pi,b=pi if i<0 else tau,n=29)
                p.box(0,i*14.32,1.56,.27,.29,3.35,"iron")
                p.box(0,i*13.56,3.25,.21,1.89,.22,"iron")
                p.box(0,i*12.53,3.24,1.78,.1,1.3,"pale")
                p.box(0,i*12.461,3.24,.72,.11,.57,"track")
                arc(d,0,i*12.23,2.99,.24,"red",width=.045,n=14)
                d.top(i*2.45,11,-.023,.075,5.61,"paint")
                d.top(i*2.45,-11,-.023,.075,5.61,"paint")
            arc(p,0,0,-.031,1.81)
            p.top(0,0,-.031,15,.061,"paint")
        s.free(x,y,17.17,30.69,rot)
    for i in range(3):
        for j in range(4):basketball(-471.4+i*17.37,157.3+j*31.1,1.49)
    for i in range(5):basketball(-277+17.33*i,84,-.59)
    for a in (-1,1):
        for x,y,w,h,z in ((-454,204,53,126,1.36),(-242,84,87,32,-.72)):
            xx=x+a*w*.5
            for i in range(round(h/4)+1):d.box(xx,y-h/2+h*i/round(h/4),z+1.51,.07,.08,3.2,"iron")
            for j in range(7):d.box(xx,y,z+.25+j*.49,.032,h,.035,"rail")
    for i in range(3):
        for j in range(2):
            with p.at(-488,325,2.32,.34),p.at(21*i-31.5,35.5*j-17.75):
                p.box(0,0,-1.2,20.53,34.84,2.37,"clay")
                p.top(0,0,0,10.97,23.77,"rubber")
                for a in (-1,1):
                    p.top(5.485*a,0,.02,.1,23.77,"paint")
                    p.top(4.115*a,0,.02,.08,23.77,"paint")
                    p.top(0,a*11.885,.02,11,.1,"paint")
                    p.top(0,a*6.4,.02,8.23,.1,"paint")
                    p.box(a*6,0,.55,.12,.1,1.1,"iron")
                p.top(0,0,.02,.09,12.8,"paint")
                for k in range(4):p.box(0,0,.28*k+.08,12,.06,.06,"white" if k==3 else "iron")
    s.free(-498,322,64,74,.34)
    for i in range(4):
        with p.at(-445,341,2.32,.34),p.at(0,-29+i*18):
            p.box(0,0,-1.12,28.57,17.79,2.21,"clay")
            p.top(0,0,0,18,9,"rubber")
            for t in (-1,1):
                p.top(9*t,0,.02,.1,9,"paint")
                p.top(0,4.5*t,.02,18,.1,"paint")
                p.box(0,5*t,1.18,.08,.125,2.36,"iron")
            p.box(0,0,2.33,.071,10,.11,"paint")
            p.box(0,0,1.59,.065,10,.073,"iron")
    s.free(-445,341,31,74,.34)
    with p.at(-681,-344,2.08):
        p.box(-30,-29,-.65,75,68,1.28,"turf")
        v=[(5,5,0)]+[(5+66*cos(pi+j*pi/56),5+66*sin(pi+j*pi/56),0) for j in range(29)]
        p.panel(v,"dirt")
        p.top(-10,-10,.013,20,20,"turf")
        for i in (0,1):
            for j in (0,1):p.top(-20*i,-20*j,.026,1.3,1.3,"paint")
        arc(p,0,0,.039,27,a=pi,b=1.5*pi)
        p.top(-30,0,.024,60,.15,"paint")
        p.top(0,-30,.024,.15,60,"paint")
    s.free(-711,-373,78,71)


def stadium(c,s):
    athletics(c,s)
    gym(c,s)
    courts(c,s)
