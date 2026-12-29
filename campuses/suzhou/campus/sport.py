"""Two 400 m reference tracks, playing fields and sporting buildings.

Track curve and lane geometry are standard-size construction assumptions.
The guide and the satellite scenes constrain heading and approximate extent.
"""
from math import pi,sin,cos,hypot
from geometry import rect,arc,ring,rotate,lerp,mapxy,AXIS,GRID,wing
from facade import glazed,block
from research import lab,shade_bank


def capsule(r):
    return arc(0,42.195,r,r,0,pi,64)+arc(0,-42.195,r,r,pi,2*pi,64)


def line_loop(m,pts,inner,level,mat='line'):
    for i,b in enumerate(pts):
        m.poly(mat,[(*a,level) for a in [pts[i-1],b,inner[i],inner[i-1]]])


def track(s,park,east=False):
    level=-.04
    if east:
        p=s.part('06_sport','east_field','东区运动场 | 足球场、跑道与看台',
                 (*wing(-4.5,-261.45),0),AXIS,tags=(33,))
        lane='blue'
    else:
        p=s.site('06_sport','west_field','西区运动场 | 足球场和八道环跑',366,452,tags=(32,))
        lane='track'
    p.prism('step',capsule(47.51),-.158,-.061)
    p.prism(lane,capsule(46.71),-.059,level)
    s.avoid(p,capsule(49.63))
    # Regulated 36.5 m curb radius, 0.30 m measuring line and 1.22 m lane.
    for i in range(9):
        radius=36.5+1.22*i
        line_loop(p,capsule(radius+.05),capsule(radius),level+.008)
    for side in (-1,1):
        for i in range(8):
            x=side*(37.11+1.22*i)
            p.box('line',x,-side*(42.195-i*1.41),level+.01,1.2,.087,.01)
        p.box('grass',0,side*53.5,-.046,68.,1.85,.029)
    for i in range(14):
        p.box('grass' if i%2 else 'turf',0,-52.5+(i+.5)*7.5,-.043,68.01,7.49,.036)
    p.path('line',rect(0,0,67.89,104.87),.113,.009,-.014,True)
    p.box('line',0,0,-.019,68,.119,.009)
    line_loop(p,ring(0,0,9.21,9.21,48),ring(0,0,9.09,9.09,48),-.012)
    p.cylinder('line',0,0,-.024,-.008,.183,12)
    for i in (-1,1):
        for x,y in ((20.16,16.5),(9.16,5.5)):
            p.path('line',[(-x,52.4*i),(-x,(52.4-y)*i),(x,(52.4-y)*i),(x,52.4*i)],.117,.011,-.011)
        p.cylinder('line',0,41.5*i,-.024,-.009,.149,10)
        a,b=(.648,2.493) if i<0 else (pi+.648,pi+2.493)
        p.path('line',arc(0,41.5*i,9.15,9.15,a,b,21),.117,.008,-.009)
        y=52.42*i
        for x in (-3.66,3.66):
            p.cylinder('line',x,y,-.03,2.44,.064,8)
            p.beam('pearl',(x,y,2.39),(x,y+i*1.99,0),.044)
        p.beam('line',(-3.66,y,2.44),(3.66,y,2.44),.13)
        for j in range(18):
            x=-3.64+j*7.28/17
            p.beam('pearl',(x,y,2.37),(x,y+i*1.89,.042),.012)
        for j in range(7):
            p.beam('pearl',(-3.63,y+i*j*.314,2.38-j*.39),(3.63,y+i*j*.314,2.38-j*.39),.011)
        for side in (-1,1):
            x=side*36.83;y=i*69.73
            p.tube('steel',(x,y,-.11),(x,y,21.21),.197,.129,8)
            p.box('charcoal',x,y,21.05,3.11,.29,1.87)
            for j in range(3):
                for k in range(2):
                    p.box('opal',x-.95+j*.956,y-i*.177,20.62+.86*k,.87,.154,.683)
    # Stadium service areas and the short eastern stand along the hillside.
    if east:
        p.box('walk',-51.,0,-.06,9.21,79,.15)
        p.stair('step',-48.55,0,.018,5.05,32.,2.84,9,pi)
        p.box('roof',-50.6,0,5.08,8.69,34.6,.29)
        for j in range(5):p.box('steel',-53.31,-14.3+7.15*j,2.53,.23,.31,5.)
    else:
        # A low exhibition passage separates the track from the sports hall.
        p.box('walk',-53.1,0,-.075,13.,104,.15)
        p.stair('step',-46.93,0,.02,13.,104.,5.16,18,pi)
        p.box('white',-53.3,0,8.26,15.31,110,.42)
        for j in range(20):
            p.box('pearl',-59.6,-50.51+5.33*j,4.12,.231,.183,8.12)
        for y in (-45,-15,15,45):
            p.box('step',-53.3,y,1.39,13.44,2.41,2.82)
    for j in range(13):
        park.local(p,'human',-27.41+((j*19)%54),-39.+((j*43)%79),-.02,j*.31,conf=3 if j%2 else 4)
    s.meta.setdefault('tracks',[]).append(dict(key=p.key,center=p.transforms[0][:2],
        estimated_lane1=2*84.39+2*pi*36.8,axis_rad=p.transforms[0][3]))


def court(s,park,key,u,v,cols,rows,angle=0,tennis=False):
    p=s.site("06_sport",key,"网球场" if tennis else "篮球场",u,v,deg=angle)
    a=11.0 if tennis else 15.; b=23.77 if tennis else 28.
    dx=a+(6.41 if tennis else 4.45);dy=b+5.5
    W=cols*dx;H=rows*dy
    s.avoid(p,rect(0,0,W+.94,H+.94))
    p.box('blue',0,0,-.09,W,H,.116)
    for j in range(rows):
        for i in range(cols):
            x=(i-(cols-1)/2)*dx;y=(j-(rows-1)/2)*dy
            p.box('grass' if tennis else 'court',x,y,-.041,a+.51,b+.37,.048)
            p.path('line',rect(x,y,a,b),.074,.008,-.008,True)
            p.box('line',x,y,-.01,a,.078,.009)
            for k in (-1,1):
                if tennis:
                    p.box('line',x+k*4.11,y,-.01,.077,b,.011)
                    p.box('line',x,y+k*6.4,-.01,8.24,.078,.011)
                    p.box('line',x,y+k*3.2,-.01,.078,6.4,.011)
                    p.box('iron',x+k*6.04,y,.47,.048,.051,.98)
                    if k>0:
                        p.box('clear',x,y,.48,12.11,.018,.92)
                        p.box('line',x,y,.97,12.13,.042,.03)
                else:
                    Y=y+k*(b/2-.97)
                    p.path("line",rect(x,y+k*(b/2-2.9),4.91,5.8),.079,.011,-.006,True)
                    p.beam('jade',(x,Y+k*2.11,-.04),(x,Y+k*2.11,2.91),.15)
                    p.beam('jade',(x,Y+k*2.11,2.91),(x,Y,3.49),.118)
                    p.box('line',x,Y,3.49,1.87,.082,1.)
                    p.circlewall('scarlet',x,Y-.31*k,.26,.26,.046,3.05,3.11,n=12)
            line_loop(p,ring(x,y,1.82,1.82,22),ring(x,y,1.74,1.74,22),-.007)
    edge=rect(0,0,W+.4,H+.4)
    for a,b in zip(edge,edge[1:]+edge[:1]):
        p.rail((*a,-.058),(*b,-.058),3.41,3.25,'jade')
        p.wall('clear',a,b,.11,3.1,.014)


def gym(s,park):
    p=s.site('06_sport','gym','文体中心 | 体育馆与倾斜红肋',253,447,tags=(30,))
    s.avoid(p,rect(0,0,104.71,133.41))
    p.box('walk',0,0,-.057,105,131,.17)
    # Span runs north–south. East elevation addresses the west field;
    # end panels are kept independently adjustable.
    p.box('graphite',-4.,0,9.72,69.,102.,19.33)
    p.box('slate',-4.,0,19.57,71.,104.,.54)
    p.box('tar',-4.,0,24.33,72.54,106.7,.29)
    for i in range(18):
        p.box('pearl',-4.,-51.+i*6,24.64,72.68,.71,.58)
    for side in (-1,1):
        y=side*51.
        glazed(p,(-38.5,y),(30.5,y),.01,18.41,1.68,'jade','iron',cross=6)
        for j in range(35):
            x=-38.5+69*j/34;u=(x+4)/34.5
            p.beam('vermilion',(x,y,1.28),(x+8.69*u,y+side*(6.8-3.1*u*u),18.17),.46,1.07)
            p.beam('rouge',(x,y,18.07),(x+8.69*u,y+side*(6.8-3.1*u*u),18.27),.26,.59)
            p.box('pearl',x,y+side*.42,21.44,1.03,1.04,6.39)
        x=-38.51 if side<0 else 30.56
        glazed(p,(x,-51),(x,51),.03,18.63,2.42,'graphite','iron',cross=5)
        p.box('stone',x,0,21.38,.81,103,6.44)
        for j in range(59):
            y=-50.9+j*101.8/58;t=y/50.9
            p.beam('scarlet',(x,y,1.41),(x+side*(7.34-2.1*t*t),y+9.86*t,18.11),.63,1.17)
            p.box('pearl',x+side*.913,y,21.58,1.19,.64,6.42)
            if j>0:
                prev=y-101.8/58
                old=(x+side*(7.34-2.1*(prev/50.9)**2),prev+9.86*prev/50.9,18.11)
                p.beam('rouge',old,(x+side*(7.34-2.1*t*t),y+9.86*t,18.11),.58,.4)
        if side<0:
            p.box('cloud',x-6.75,0,4.12,12.,22.3,.49)
            p.box('jade',x-3.11,0,2.04,6.,21.91,4.09)
            for y in (-9.61,-3.41,3.41,9.61):
                p.box('steel',x-11.91,y,2.05,.21,.241,4.13)
    # Suspended perforated red veil overlooking the grandstand.
    for j in range(69):
        y=-61.2+j*1.8
        x=44.27-8.4*exp_veil(y)
        p.box('winery',x,y,13.56,1.46,.38,15.63)
        for k in range(7):
            if ((j*7+k*5)%11)<4:continue
            p.box('scarlet' if k%2 else 'rouge',x+.42,y,6.79+2.23*k,.58,1.65,1.66)
    p.box('winery',44.26,0,21.49,.96,123.24,.28)
    for j in range(8):
        for side in (-1,1):park.local(p,'tree',side*47.,-39.37+11.41*j,.021,j*.3,k=.91)
    q=s.site('06_sport','pool','游泳馆',254,539,tags=(29,))
    s.avoid(q,rect(0,0,84,48))
    q.box('walk',0,0,-.067,83.,48.13,.16)
    q.box('jade',0,0,6.33,64.22,38.71,12.62)
    for sign in (-1,1):
        for j in range(23):q.box('alum',-32.1+j*2.91,sign*19.6,6.44,.293,.64,12.89)
    for i in range(27):
        x=-33.75+i*2.5;X=x+2.5
        z=12.71+4.12*(1-(x/33.75)**2);Z=12.71+4.12*(1-(X/33.75)**2)
        q.inclined('pearl',[(x,-22.7),(X,-22.7),(X,22.7),(x,22.7)],[z,Z,Z,z],.41)
        for y in (-19.41,19.41):
            q.poly('vision',[(x,y,12.48),(X,y,12.48),(X,y,Z),(x,y,z)])
    r=s.site('06_sport','activities','大学生活动中心 | 环形平台与中央礼堂',256,334,tags=(31,))
    s.avoid(r,rect(0,0,85,92))
    r.cylinder('stone',0,-5,-.11,.61,37.3,44)
    r.cylinder('vision',0,-5,.6,12.51,27.,44)
    r.cylinder('roof',0,-5,12.51,13.23,30,44)
    r.cylinder('rouge',0,-5,13.23,13.78,26.,44)
    for j in range(52):
        t=2*pi*j/52
        r.box('alum',27*cos(t),-5+27*sin(t),6.59,.62,.37,12.29,t)
    block(r,0,31.,67,11.,0,3,4.24,'glass','stone','sky')


def exp_veil(y):
    return max(0,1-abs(y)/12.)**2


def west(s,park):
    track(s,park,False)
    gym(s,park)
    court(s,park,'west_basketball',334,333,3,2,0)
    court(s,park,'west_tennis',363,550,6,1,0,True)
    court(s,park,'residence_courts',590,533,2,1,0)


def east(s,park):
    track(s,park,True)
    court(s,park,'east_basketball',1087,683,4,2,30.)
    court(s,park,'east_housing_court',774,249,1,1,90.)
