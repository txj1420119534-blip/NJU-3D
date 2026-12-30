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
           ((-26.41,80.53),(-4.81,80.53)),((55.1,34.19),(55.1,40.805))]
    roof=sh.union_all([gallery(s,p,a,b) for a,b in spans])
    edge=roof.buffer(.039,join_style='mitre').difference(roof.buffer(-.04,join_style='mitre'))
    extrude(p,'walk',roof.buffer(.226,join_style='mitre'),-.173,LEVEL+.021,edge='stone')
    # Paired approaches on the route between the two shopping galleries,
    # then through the covered path to the north street.
    for x,y in ((8.46,38.18),(-14.16,80.53)):
        for side in (-1,1):
            h=(.05,.05,.009,.009)
            p.inclined('step',rect(x,y+side*3.163,3.07,1.987),h if side>0 else h[::-1],.093)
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
    from ren_service import SHOPS,shop
    p=part(s,'ren_street','仁园 | 宿舍商业街与连廊',tags=(23,42))
    for row in SHOPS:
        _,x,a,b,entry=row
        d=b-a
        y=(a+b)/2
        s.avoid(p,rect(x,y,12.51,d))
        p.box('walk',x,y,-.09,12.38,d,.298)
        p.box('inside',x-1.27,y,6.844,6.87,d-.18,4.654)
        p.box('alabaster',x-3.94,y,2.14,2.31,d-.171,4.139)
        shop(s,p,row)
        park.local(p,'human',x-.908,a+.17+(entry+.5)*(d-.34)/6.+.11,.059,
                   .06,conf=3 if entry==1 else 6)
        for z,h in ((.059,4.3),(4.68,9.15)):
            glazed(p,(x-5.46,a),(x-5.46,b),z,h,1.44,'jade','anodized',cross=2)
            if z>1.:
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
            if j!=entry:
                park.local(p,'bike',x+5.941,v,.059,1.491)
    for x,y in [(-3.28,33.01),(-27.89,73.53)]:
        p.box('stone',x,y,1.833,9.37,6.367,3.68)
        p.box('slate',x,y,3.734,9.86,6.604,.218)
        p.box('moss',x,y,3.895,9.52,6.32,.128)
        glazed(p,(x-4.51,y-3.261),(x+4.51,y-3.261),.033,3.51,1.217,'jade','iron')
        s.avoid(p,rect(x,y,9.89,6.88))


def streetfront(s,park):
    # Map numbers 07 and 43 are uses of Yong ground-floor frontages.
    from ren_service import COUNTERS,lobby
    for index in (2,0):
        offset,tag,name=COUNTERS[index]
        _,x,y,w,d,deg,*_=YONG[index]
        a=radians(deg)
        u,v=rotate(offset,-d/2-.272,a)
        m=part(s,'east_service' if tag==7 else 'yong_post',
               '勇园 | '+name,x+u,y+v,a,tags=(tag,24))
        m.box('step',0,-1.57,-.079,15.18,5.39,.316)
        if tag==7:
            # Connect the clinic apron to the river walk, avoiding the
            # column under the canopy. Lower side faces the river.
            m.inclined('step',rect(8.621,-2.481,2.428,3.278),(.082,.031,.031,.082),.177)
        m.inclined('step',rect(0.,-5.316,3.372,2.371),(.021,.021,.082,.082),.164)
        m.box('slate',0,-1.349,3.82,14.87,4.17,.239)
        m.box('cloud',0,-1.384,3.912,14.96,4.25,.18)
        m.box('teak' if tag==43 else 'post_dark',0,-3.42,3.577,14.64,.169,.758)
        for i in (-1,1):
            m.box('iron',i*6.69,-3.14,1.926,.18,.2,3.728)
        lobby(m,tag)
        park.local(m,'human',-.416 if tag==7 else .307,4.51 if tag==7 else 4.449,
                   .084,-pi/2+.11,conf=6 if tag==7 else 3)
        key='clinic' if tag==7 else 'post'
        letters=part(s,key+'_letters','勇园 | '+name+'入口标识',x+u,y+v,a-pi/2,tags=(tag,24))
        relief(letters,'white',key,3.574,0.,3.573,.081,source='residence-signs.json')
        s.avoid(m,rect(0,-1.46,15.21,5.88))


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
    from ren_service import frontage as street
    street(s,p,park)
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
    import seventeen
    podium(s,park)
    streetfront(s,park)
    seventeen.build(s,park)
    courtyard(s,park)
    frontage(s,park)
