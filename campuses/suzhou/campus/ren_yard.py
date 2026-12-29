"""Public lanes, green islands, covered pedestrian links and street fronts."""
from math import pi, atan2, hypot, radians
import shapely as sh

from facade import glazed
from geometry import lerp, rect, rotate
from ren import part, YONG
from terrain import fill
from signs import relief
from contour import extrude

LEVEL=.026
EAVE=4.605


def gallery(s,p,a,b,width=4.1):
    dx,dy=b[0]-a[0],b[1]-a[1]
    length=hypot(dx,dy)
    # Let orthogonal runs meet without piers in the middle of the crossing.
    for side in (-1,1):
        def point(q,lateral):
            x,y=lerp(a,b,q)
            return x-dy/length*lateral*side,y+dx/length*lateral*side
        n=max(1,round(length/7.28))
        for i in range(n):
            x,y=point((i+.5)/n,width/2-.271)
            p.cylinder('steel',x,y,LEVEL,EAVE-.304,.095,9)
            p.cylinder('base',x,y,LEVEL,.29,.129,9)
    s.avoid(p,rect(*lerp(a,b,.5),length+.37,width+1.31,atan2(dy,dx)))
    return sh.LineString([a,b]).buffer(width/2,cap_style='flat')


def canopy(s,p):
    spans=[((25.09,-3.21),(47.1,-3.21)),((37.34,-3.26),(37.34,37.13)),
           ((18.85,35.32),(46.67,35.32)),((-.54,38.18),(21.99,38.18)),
           ((-26.41,80.53),(-4.81,80.53)),((55.1,34.19),(55.1,42.85))]
    roof=sh.union_all([gallery(s,p,a,b) for a,b in spans])
    edge=roof.buffer(.039,join_style='mitre').difference(roof.buffer(-.04,join_style='mitre'))
    extrude(p,'walk',roof.buffer(.226,join_style='mitre'),-.173,LEVEL+.021,edge='stone')
    extrude(p,'cloud',roof,EAVE-.317,EAVE,base='alabaster',edge='alum')
    extrude(p,'pearl',edge,EAVE-.232,EAVE+.057)


def inlay(p,shape):
    """Clip two paving colours and remove overlapping triangles at the seams."""
    gold=[]
    grey=[]
    for x,y,n in [(10.,10.,3),(-16.3,51.,3),(-41.81,93.2,3),
                  (30.26,.37,1),(8.3,36.38,1),(-16.57,81.33,1)]:
        for j in range(n):
            long=n==1
            a=x+(j-(n-1)*.5)*8.
            pts=[(a+(2.62 if k%2 else -2.62),y+4.11*k) for k in range(9 if long else 5)]
            gold.append(sh.LineString(pts).buffer(1.481,join_style='mitre'))
            grey.append(sh.LineString([(u+3.241,v) for u,v in pts]).buffer(1.153,join_style='mitre'))
    a=sh.union_all(gold).intersection(shape)
    b=sh.union_all(grey).intersection(shape).difference(a)
    fill(p,'sand',sh.set_precision(a,.001),.012)
    fill(p,'alabaster',sh.set_precision(b,.001),.012)


def podium(s,park):
    p=part(s,'ren_street','仁园 | 宿舍商业街与连廊',tags=(23,42))
    for x,a,b in ((-19.89,9.4,36.49),(-45.68,51.39,77.61)):
        d=b-a
        y=(a+b)/2
        s.avoid(p,rect(x,y,12.51,d))
        p.box('walk',x,y,-.09,12.38,d,.298)
        p.box('inside',x-1.27,y,4.64,6.87,d-.18,9.062)
        for z,h in ((.059,4.3),(4.68,9.15)):
            glazed(p,(x-5.46,a),(x-5.46,b),z,h,1.44,'jade','anodized',cross=2)
            glazed(p,(x+3.5,a),(x+3.5,b),z,h,1.37,'vision','iron',cross=2)
            for j in range(7):
                v=a+.17+j*(d-.34)/6
                p.box('steel',x+3.861,v,(z+h)*.5,1.103,.084,h-z)
                if z<1.:
                    p.box('alum',x+4.73,v,2.28,.211,.183,4.5)
                    p.box('cedar',x+3.696,v,2.11,.288,.47,4.216)
                    p.box('light',x+4.48,v+.66,3.95,.114,1.35,.089)
            p.box('charcoal',x,y,h+.044,11.12,d,.269)
        p.box('white',x,y,9.351,11.19,d,.248)
        p.box('walk',x-.61,y,9.49,8.65,d-.6,.095)
        for sign in (-1,1):
            p.box('stone',x+sign*5.09,y,9.729,1.018,d,.53)
            p.box('box',x+sign*5.1,y,10.01,.841,d-.66,.368)
            p.rail((x+sign*4.365,a+.26,9.54),(x+sign*4.365,b-.26,9.54),1.17,1.72,'steel',True)
        for j in range(6):
            v=a+(j+.5)*d/6
            p.box('oak',x+3.82,v,3.37,.17,3.35,.819)
            p.box('claret' if j%2 else 'bluecoat',x+3.929,v,3.42,.082,1.677,.46)
            park.local(p,'bike',x+6.27,v,.035,1.346)
    for x,y in [(-3.28,33.01),(-27.89,73.53)]:
        p.box('stone',x,y,1.833,9.37,6.367,3.68)
        p.box('slate',x,y,3.734,9.86,6.604,.218)
        p.box('moss',x,y,3.895,9.52,6.32,.128)
        glazed(p,(x-4.51,y-3.261),(x+4.51,y-3.261),.033,3.51,1.217,'jade','iron')
        s.avoid(p,rect(x,y,9.89,6.88))


def streetfront(s,park):
    # Map numbers 07 and 43 are uses of Yong ground-floor frontages.
    for index,name,offset,tag in ((2,'校区门诊部',9.41,7),(0,'快递网点',8.72,43)):
        _,x,y,w,d,deg,*_=YONG[index]
        a=radians(deg)
        u,v=rotate(offset,-d/2-.272,a)
        m=part(s,'east_service' if tag==7 else 'yong_post',
               '勇园 | '+name,x+u,y+v,a,tags=(tag,24))
        m.box('step',0,-1.57,-.079,15.18,5.39,.316)
        m.box('slate',0,-1.349,3.82,14.87,4.17,.239)
        m.box('cloud',0,-1.384,3.912,14.96,4.25,.18)
        m.box('teak' if tag==43 else 'jade',0,-3.42,3.577,14.64,.169,.758)
        for i in (-1,1):
            m.box('iron',i*6.69,-3.14,1.926,.18,.2,3.728)
            glazed(m,(i*1.07,-.191),(i*7.21,-.191),.079,3.82,1.35,'jade','steel')
        if tag==43:
            for j in range(7):
                for k in range(4):
                    m.box('amber' if j%3 else 'stone',1.89+.677*j,-.489,.34+.489*k,.659,.59,.469)
                    m.box('steel',2.07+.677*j,-.79,.378+.489*k,.069,.063,.044)
        key='clinic' if tag==7 else 'post'
        letters=part(s,key+'_letters','勇园 | '+name+'入口标识',x+u,y+v,a-pi/2,tags=(tag,24))
        relief(letters,'white',key,3.574,0.,3.573,.081,source='residence-signs.json')
        s.avoid(m,rect(0,-1.46,15.21,5.88))


def seventeen(s,park):
    # Long wedge against the river, with a lower western return on M2.
    p=part(s,'canteen_17','十七食堂 | 临河楔形餐厅与折檐',tags=(37,))
    A,B=(15.73,119.61),(26.12,119.61)
    C,D=(65.16,42.83),(44.71,42.83)
    p.prism('inside',(A,B,C,D),.061,12.49)
    p.prism('walk',(A,B,C,D),-.14,.071)
    p.prism('steel',(A,B,C,D),12.49,12.74)
    p.prism('limestone',(A,B,C,D),12.74,12.887)
    p.path('stone',[A,B,C,D],.237,.653,13.246,True)
    s.avoid(p,[A,B,C,D])
    for i,(a,b) in enumerate(((B,A),(A,D),(D,C),(C,B))):
        dx,dy=b[0]-a[0],b[1]-a[1]
        length=hypot(dx,dy)
        angle=atan2(dy,dx)
        def q(t,off):
            x,y=lerp(a,b,t)
            return x+off*dy/length,y-off*dx/length
        for j in range(3):
            z=.083+j*4.13
            glazed(p,q(0,.057),q(1,.057),z+.116,z+3.907,1.358,'graphite' if i==3 else 'jade','iron')
            p.wall('base',q(0,.068),q(1,.068),z+3.79,z+4.22,.45)
        count=round(length/3.12)
        for j in range(count+1):
            p.box('alum',*q(j/count,.239),6.31,.186,.76,12.535,angle)
        if i in (1,3):
            p.wall('pearl',q(0,.991),q(1,.991),4.16,4.39,2.24)
            for j in range(round(length/5.8)):
                p.box('stone',*q((j+.5)/round(length/5.8),1.76),2.142,.27,.33,4.31,angle)
    for j in range(35):
        u=.057+j*.025
        v=u+.022
        def roof(t,h):
            a,b=lerp(A,D,t),lerp(B,C,t)
            return lerp(a,b,h)
        p.inclined('roof',[roof(u,.321),roof(u,.921),roof(v,.921),roof(v,.321)],
                   [13.17,15.23,15.23,13.17],.177)
        p.beam('alum',(*roof(u,.322),13.26),(*roof(u,.921),15.31),.084,.106)
    p.slab('jade',16.52,81.97,28.08,117.33,.07,8.07)
    p.slab('roof',16.34,81.84,28.49,117.46,8.08,8.356)
    p.slab('walk',16.69,82.03,28.04,117.07,8.35,8.468)
    p.path('alloy',rect(22.19,99.66,11.90,35.47),.144,.38,8.74,True)
    s.avoid(p,rect(22.19,99.66,11.90,35.47))
    p.slab('step',44.32,39.78,65.53,42.89,-.176,.069)
    p.box('slate',54.91,42.039,3.743,8.75,1.124,.834)
    p.box('cloud',54.91,41.42,4.213,9.25,3.62,.155)
    p.box('alum',54.91,39.61,4.242,9.29,.079,.187)
    m=part(s,'food_17_letters','十七食堂 | 门楣',54.91,42.83,-pi/2,tags=(37,))
    relief(m,'white','food',1.431,0.,3.761,.091,1.27,1.27,source='residence-signs.json')
    for sign in (-1,1):
        for i in range(5):
            park.local(p,'bike',54.91+sign*(4.51+.83*i),40.92,.073,pi*.477)


def courtyard(s,park):
    p=part(s,'ren_yard','仁园 | 架空联系与院落拼花')
    # The three lanes are offset by one residential slab at every stage.
    court=[(-26.14,-6.22),(69.28,-6.22),(68.16,38.58),(42.48,40.68),
           (37.5,75.06),(15.86,82.23),(15.86,119.6),(-12.97,119.6),
           (-12.97,109.27),(-52.54,109.27),(-74.67,101.81),(-74.67,74.14),(-54.16,53.02),
           (-52.68,34.79),(-36.33,25.86)]
    extrude(p,'walk',sh.Polygon(court),-.225,.001,edge='stone')
    inlay(p,sh.Polygon(court))
    s.avoid(p,court)
    # Quietly alternating bands of stone in the communal lane.
    for i,(x,y) in enumerate(((10.,17.),(-16.3,58.),(-41.81,100.2))):
        for sign in (-1,1):
            x1=x+sign*14.1
            y1=y-2.24*sign
            # Broad low kerbs follow each planting pocket.
            p.box('limestone',x1,y1,.119,4.72,8.46,.248)
            p.box('lawn',x1,y1,.252,4.4,8.16,.079)
            for k in (-1,1):
                park.local(p,'tree',x1,y1+k*2.14,.27,k*.679,k=.749,conf=3+i%2,mode='sapling')
                park.local(p,'shrub',x1+.99,y1+k*2.63,.27,k*.876,k=.68,conf=3)
            park.local(p,'bench',x1+2.91,y1,.026,pi*.5)
            park.local(p,'light',x1+sign*1.88,y1+sign*3.633,.267,pi if sign>0 else 0.)
    canopy(s,p)
    p.box('walk',34.38,-22.18,-.084,5.52,2.284,.216)
    for k in range(7):
        p.box('line',37.34,-13.7+.909*k,.044,3.86,.414,.009)
    for x,y,dx,dy in [(27.35,31.51,12.986,2.674),(43.24,16.26,3.57,28.46),
                      (17.56,55.84,2.45,27.),(-7.15,94.,2.361,17.66)]:
        p.box('base',x,y,.051,dx,dy,.147)
        p.box('lawn',x,y,.134,dx-.211,dy-.191,.08)
        n=round(max(dx,dy)/6.77)
        for i in range(n):
            a=(i+.5)/n-.5
            u=x+dx*a if dx>dy else x
            v=y+dy*a if dy>dx else y
            park.local(p,'tree',u,v,.164,i*.55,k=.817,mode='sapling',conf=i%5)
            park.local(p,'shrub',u+.461,v-.743,.171,i*.49,k=.921,conf=4)
    for v in (6.51,23.51):
        for j in range(3):
            x=29.01+1.82*j
            p.path('line',rect(x,v,1.432,4.23),.071,.01,.023,True)
            for i in range(2):
                park.local(p,'bike',x-.371+i*.68,v+.69,.029,pi*.5)
    for x,y,f in [(34.02,15.,.74),(40.57,24.87,.22),(10.71,43.77,.125),(-16.5,89.27,.78)]:
        park.local(p,'human',x,y,LEVEL,f)
    for i,(x,y) in enumerate([(0.,0.),(-26.,41.7),(-51.5,83.13)]):
        for j in range(6):
            X=x-20.+8*j
            Y=y-(8.05 if i else 6.48)
            if (i==1 and X>-27) or (i==2 and X>-54):continue
            p.box('fern',X,Y,.043,6.55,2.43 if i else 1.55,.134)
            park.local(p,'tree',X,Y,.094,.51*j,k=.749+.05*(j%2),mode='sapling',conf=j%5)


def frontage(s,park):
    # Secondary paths from the curved lane to the two service entrances.
    p=part(s,'yong_edges','勇园 | 步道和自行车棚',tags=(24,))
    walks=[]
    for a,b,w in [((-28.8,116.53),(-28.8,129.17),4.65),
                   ((-20.21,116.57),(-20.21,125.34),4.1),
                   ((-40.69,125.26),(-12.56,125.26),4.75),
                   ((-113.78,74.23),(-123.17,84.48),3.97),
                   ((-107.27,83.35),(-113.85,90.6),4.26),
                   ((-131.56,73.83),(-106.73,95.92),4.04),
                   ((-78.26,102.85),(-83.,115.06),4.61),
                   ((-96.61,106.64),(-61.83,122.6),4.29)]:
        walks.append(sh.LineString([a,b]).buffer(w*.5,cap_style='flat'))
        s.avoid(p,rect(*lerp(a,b,.5),hypot(b[0]-a[0],b[1]-a[1]),w+.17,
                       atan2(b[1]-a[1],b[0]-a[0])))
    extrude(p,'walk',sh.union_all(walks),-.197,.023,edge='stone')
    for x,y,deg in [(-45.,121.652,0),(-67.2,115.3,24.48),(-102.43,95.36,42.15)]:
        t=radians(deg)
        p.box('walk',x,y,-.067,11.56,3.411,.17,t)
        s.avoid(p,rect(x,y,11.94,3.72,t))
        p.box('slate',x,y,2.561,11.88,3.691,.166,t)
        p.box('stone',x,y,2.671,11.932,3.716,.116,t)
        for j in range(13):
            u,v=rotate((j-6)*.864,0.,t)
            if j%4==0:
                a,b=rotate((j-6)*.864,1.377,t)
                p.box('steel',x+a,y+b,1.355,.131,.146,2.719,t)
                p.box('steel',x+u,y+v,2.461,.079,3.39,.174,t)
            elif j!=7:
                park.local(p,'bike',x+u,y+v,.018,pi*.464+t)


def build(s,park):
    podium(s,park)
    streetfront(s,park)
    seventeen(s,park)
    courtyard(s,park)
    frontage(s,park)
