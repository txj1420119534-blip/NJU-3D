"""Riverfront halls at Ren. Public circulation is a spatial hypothesis.

Two dining volumes stand apart at grade. A common landing crosses the
opening upstairs. Both the staircase and the lift get real floor cuts.
"""
from math import cos,sin,pi,hypot
import shapely as sh
from geometry import rect,rotate
from ren import part,THETA
from ren_frame import site
from facade import local,glazed
from contour import extrude
from circulation import install_lift
from seventeen_frame import (DIM,YS,YM,YN,YA,YB,SW,NW,ZA,ZB,N_START,DECK,ENTRY,
    REAR,HIGH,LOW,N_TOP,WIDTH,LIFT,SKEW,FLIGHT,LAND,STAIR_WIDTH,
    STAIR_LENGTH,east_s,east_n,porch,stair_xy,stair_z)
from seventeen_roof import (build as roofs,heights,panel,SLIDE,FRONT)

DOOR=55.10
BRIM=DECK-.355
FEET=ENTRY-.236


def corners(a,b,f,west):
    return [(west,a),(f(a),a),(f(b),b),(west,b)]


def plans(northern):
    x,a,b,e=(NW,N_START,YN,east_n) if northern else (SW,YS,YM,east_s)
    return x,a,b,e


def plate(northern):
    west,a,b,e=plans(northern)
    return sh.Polygon(corners(a+.185,b-.185,lambda y:e(y)-FRONT,west+.126))


def landing():
    pts=[(28.51,78.204),(36.189,78.204),(36.189,YA),(porch(YA),YA),(porch(YB),YB),
         (porch(YB+3.514),YB+3.514),(28.51,YB+3.514)]
    return sh.Polygon(pts)


def slot():
    a,b=0.,STAIR_LENGTH+.285
    g=STAIR_WIDTH/2+.096
    return sh.Polygon([stair_xy(t,d) for t,d in [(a,g),(b,g),(b,-g),(a,-g)]])


def shaft():
    x,y=LIFT
    return sh.box(x-1.18,y-1.34,x+1.18,y+1.34)


def apron():
    y=48.74
    x=east_s(y)-.61
    r=6.944
    return x,y,r


def footprint():
    ground=[]
    for i in (False,True):
        west,a,b,e=plans(i)
        ground.append(sh.Polygon(corners(a,b,e,west)))
    x,y,r=apron()
    return [*ground,landing(),sh.Point(x,y).buffer(r,quad_segs=16)]


def floors(s,make):
    m=make('','首层石材地面与连廊')
    parts=footprint()
    for p in parts:s.avoid(m,list(p.exterior.coords)[:-1])
    # The nearest approach extends north from the existing covered court.
    cover=sh.union_all(parts+[sh.box(SW,38.63,65.97,YS+.8),
        sh.box(NW-.03,79.86,28.72,N_START+.21),
        sh.Polygon([(35.61,81.67),(39.42,74.93),(45.63,75.12),
                    (49.87,78.43),(48.78,82.65),(42.,86.83)]),
        sh.box(12.916,YN-.33,28.387,YN+2.291)])
    extrude(m,'step',cover.difference(shaft()),FEET,ENTRY,base='slate',edge='stone')
    # Both west doors meet the existing paving at +1 mm. Return to the
    # level of the hall across the full door width, including the jambs.
    for x,y in [(SW,60.81),(NW,97.47)]:
        m.inclined('step',rect(x-.841,y,1.682,4.16),(.006,ENTRY,ENTRY,.006),.167)
    m=make('deck','二层连桥与挑出平台')
    shape=sh.union_all([plate(False),plate(True),landing()])
    assert shape.contains(slot()) and shape.contains(shaft())
    shape=shape.difference(sh.union_all([slot(),shaft()]))
    extrude(m,'terrazzo',shape,BRIM,DECK,base='felt17',edge='plinth17')
    for point in (YA,YB):
        # Small vertical boundary posts retain the two measured corners
        # even if a collinear vertex of the slab was simplified by GEOS.
        m.cylinder('joint17',porch(point),point,DECK,DECK+1.054,.042,10)
    def lift_key(k,title):return part(s,k,title,tags=(37,))
    install_lift(s,lift_key,'seventeen','十七食堂北厅','十七食堂',
                 *LIFT,(ENTRY,DECK),('1','2'),site(*LIFT),THETA)
    s.meta['seventeen'].update(ground_m2=round(cover.area-shaft().area,3),
                  deck_m2=round(shape.area,3),stair_m2=round(slot().area,3))


def flight(p):
    h=(DECK-ENTRY)*.5
    for t in (STAIR_LENGTH,FLIGHT):
        z=stair_z(t)
        a,b=stair_xy(t),stair_xy(t-FLIGHT)
        p.stair('step',*a,z,FLIGHT,STAIR_WIDTH,h,12,SLIDE-pi/2,'steel',.222)
        p.beam('plinth17',(*a,z-.115),(*b,z+h-.115),STAIR_WIDTH,.211)
    mid=stair_z(FLIGHT)
    def grate(t,side):return stair_xy(t,side*STAIR_WIDTH*.5)
    p.prism('step',[grate(t,k) for t,k in [(FLIGHT,-1),(FLIGHT,1),(FLIGHT+LAND,1),
                                            (FLIGHT+LAND,-1)]],mid-.24,mid)
    for sign in (-1,1):
        off=sign*(STAIR_WIDTH*.5-.067)
        for a,b in [(0.,FLIGHT),(FLIGHT,FLIGHT+LAND),(FLIGHT+LAND,STAIR_LENGTH)]:
            A=(*stair_xy(a,off),stair_z(a)+.057)
            B=(*stair_xy(b,off),stair_z(b)+.057)
            p.rail(A,B,.986,1.435,'steel')
            p.tube('pearl',(*A[:2],A[2]+1.013),(*B[:2],B[2]+1.013),.047,n=8)
        start,end=stair_xy(0.,sign*1.308),stair_xy(STAIR_LENGTH+.286,sign*1.308)
        p.rail((*start,DECK),(*end,DECK),1.181,1.173,'alum',True)
    a,b=[stair_xy(STAIR_LENGTH+.291,s*1.303) for s in (-1.,1.)]
    p.rail((*a,DECK),(*b,DECK),1.181,1.126,'alum',True)
    p.rail((porch(YA)-.123,YA+.16,DECK),(porch(YB+3.396)-.123,YB+3.396,DECK),
           1.095,1.347,'pearl',True)
    p.rail((porch(YB+3.396)-.123,YB+3.396,DECK),
           (east_n(YB+3.396)-.58,YB+3.396,DECK),1.095,1.13,'pearl',True)


def arcade(p):
    flight(p)
    # Short upper guard segments on the three exposed sides of the landing.
    for a,b in [((28.62,78.342),(36.331,78.342)),((36.331,78.342),(36.331,77.461)),
                ((36.331,77.461),(40.71,77.461)),((28.62,78.341),(28.62,82.694))]:
        p.rail((*a,DECK),(*b,DECK),1.108,1.319,'iron',True)
    # Five tall oblique supports. The horizontal white tubes continue across
    # the stair. Spacing follows the exterior solar shading, with interruptions.
    def rib(i,f):
        y=YA+.615+(YB-YA-1.33)*i/4
        a=y-.326*f
        z=heights(ZA,ZB,(a-YA)/(YB-YA))-.269
        return porch(a)-.067+f*.814,a,DECK+(z-DECK)*f
    for i in range(5):
        p.beam('ribbon17',rib(i,0.),rib(i,1.),.179,.218)
        p.box('steel',*rib(i,.014),.256,.245,.16,SLIDE)
        for s in (1.,-1.):
            x,y,z=rib(i,.97)
            p.beam('iron',(x,y,z),(x-.467,y+.078*s,z+.104),.074,.112)
    for i in range(4):
        for j in range(7):
            z=DECK+.439+.731*j+(i%2)*.27
            def end(k,d):
                a,b=rib(k,0.),rib(k,1.)
                if b[2]<z+.1:return
                f=(z-DECK)/(b[2]-DECK)
                x,y,_=rib(k,f)
                return x+.14-d*SKEW,y+d,z
            a,b=end(i,-.091),end(i+1,.098)
            if a and b:p.beam('ribbon17',a,b,.144,.084)
    for u in [0,1]:
        y=79.51+12.17*u
        x=porch(y)-5.264
        p.cylinder('plinth17',x,y,ENTRY,BRIM+.008,.207,12)
        if not u:p.cylinder('slate',x,y,DECK,REAR-.481,.177,12)
    for y in (78.94,80.41,81.89):
        p.box('light',37.03,y,BRIM-.036,3.556,.084,.067)
    # Canopy soffit above the opening between the two wings.
    for i in range(4):
        t=.242+.173*i
        y=YA+t*(YB-YA)
        p.box('light',porch(y)-2.14,y,heights(ZA,ZB,t)*.74+REAR*.26-.527,.367,.173,.102)


def door(p,a,b,base,top,entry=0.,width=0.):
    """A wall run with a real two-leaf clear opening measured from a."""
    n=hypot(b[0]-a[0],b[1]-a[1])
    def q(d,o=0.):return local(a,b,d,o)
    if not width:
        glazed(p,a,b,base,top,1.524,'clear','iron')
        return
    l,r=entry-width/2,entry+width/2
    assert l>.05 and r<n-.05,(a,b,entry,width)
    for u,v in [(0.,l),(r,n)]:
        glazed(p,q(u),q(v),base,top,1.367,'clear','iron')
    glazed(p,q(l),q(r),base+2.624,top,1.321,'clear','iron',cross=0)
    p.wall('anodized',q(l),q(r),base+2.574,base+2.718,.291,.124)
    for x,sign in [(l,-1.),(r,1.)]:
        p.wall('iron',q(x-.061),q(x+.061),base,base+2.692,.239)
        edge=x+sign*.09
        p.wall('veilglass',q(edge,.086),q(edge+sign*1.129,.086),base+.078,base+2.564,.032)
        for z in [base+.112,base+2.513]:
            p.wall('alum',q(edge,.086),q(edge+sign*1.129,.086),z-.056,z+.055,.061)
        p.wall('steel',q(edge-.027,.097),q(edge+.027,.097),base+.023,base+2.569,.076)
        p.beam('pearl',(*q(edge+.115*sign,.153),base+.663),
               (*q(edge+.115*sign,.153),base+1.637),.032,.041)


def base_wall(p,i):
    west,a,b,e=plans(i)
    left=west+.639
    y0,y1=(a+.742 if i else 42.83),b-1.024
    x0,x1=e(y0)-1.291,e(y1)-1.291
    # Recesses face the courtyard and the paths under the common landing.
    door(p,(left,y0),(x0,y0),ENTRY,BRIM, (26.8 if i else DOOR)-left,3.127)
    door(p,(left,y1),(x1,y1),ENTRY,BRIM, (20.61 if i else 45.41)-left,3.08)
    line=[(x0,y0),(x1,y1)]
    if i:
        door(p,(left,y0),(left,y1),ENTRY,BRIM,97.47-y0,2.99)
    else:
        door(p,(left,y0),(left,y1),ENTRY,BRIM,60.81-y0,2.99)
    glazed(p,*line,ENTRY,BRIM,1.701,'veilglass','iron',cross=1)
    # A triangular return is visible under the high end of each screen.
    d=hypot(x1-x0,y1-y0)
    for sign in (-1.,1.):
        x=0. if sign<0. else d
        def q(t):return local(*line,x-sign*t,.314)
        h=BRIM+.022
        panel(p,'plinth17',q(0.),q(3.615),ENTRY,h,h,.574)
        panel(p,'plinth17',q(3.615),q(10.33),ENTRY,h,ENTRY+.041,.576)
        p.beam('joint17',(*q(3.615),h),(*q(10.33),ENTRY+.027),.628,.107)
        p.wall('plinth17',q(.026),q(10.32),ENTRY-.083,ENTRY+.16,.597)
    for x in [left,x1]:
        p.box('plinth17',x,y1-.16,(ENTRY+BRIM)/2,.517,.507,BRIM-ENTRY)
    for j in range(1,5):
        y=a+(b-a)*j/5.
        p.box('joint17',e(y)-1.691,y,BRIM/2,.249,.257,BRIM,SLIDE)
        if i and j==2:y-=2.127
        p.box('stone',left+.302,y,BRIM/2,.271,.291,BRIM)


def upper_wall(p,i):
    x,a,b,e=plans(i)
    left=x+.507
    inner=REAR-1.11
    y0,y1=a+.185,b-.185
    door(p,(left,y0),(left,y1),DECK,inner)
    for y,tip,z,sign in [(y0,e(y0)-FRONT-.227,LOW,1),
                         (y1,e(y1)-FRONT,N_TOP if i else HIGH,-1)]:
        line=e(y)-WIDTH
        def head(u):
            # Triangular terrace below the west portion of the window wall.
            return REAR+(u-line)/WIDTH*(z-REAR)-.32
        def section(u,v,low):
            if v-u<.1:return
            n=max(1,round((v-u)/1.54))
            span=(v-u)/n
            for j in range(n):
                x0=u+j*span
                x1=x0+span
                h,k=head(x0),head(x1)
                panel(p,'veilglass',(x0,y),(x1,y),low,h,k,.063)
                for r in (.35,.72):
                    p.beam('joint17',(x0,y,low+r*(h-low)),(x1,y,low+r*(k-low)),.132,.091)
                for r in ([x0,x1] if j==n-1 else [x0]):
                    high=head(r)
                    p.box('iron',r,y,(low+high)/2,.099,.168,high-low)
                p.beam('anodized',(x0,y,h-.06),(x1,y,k-.06),.176,.152)
        if sign==1:
            glazed(p,(left,y),(line,y),DECK,inner,1.381,'clear','iron',cross=2)
        else:
            line=left
        entrance=31.56 if i and sign==1 else 42.946 if not i and sign<0 else None
        if entrance is None:
            section(line,tip,DECK)
        else:
            w=1.434
            section(line,entrance-w-.111,DECK)
            section(entrance+w+.111,tip,DECK)
            door(p,(entrance-w-.111,y),(entrance+w+.111,y),DECK,DECK+3.23,w+.111,2*w)
            section(entrance-w-.11,entrance+w+.11,DECK+3.23)
    for j in range(1,5):
        y=a+(b-a)*j/5
        h=heights(LOW,N_TOP if i else HIGH,j/5)
        p.box('joint17',left+.306,y-(2.127 if i and j==2 else 0.),
              (inner+DECK)*.5,.261,.304,inner-DECK)
        p.box('joint17',e(y)-1.47,y,(h+DECK-.326)*.5,.213,.205,h-DECK-.326,SLIDE)
        # A short diagonal carries the eave. Do not span the public opening.
        p.beam('steel',(e(y)-1.467,y,h-1.491),(e(y)-3.262,y,h-.491),.118,.123)


def cylinder(p):
    x,y,r=apron()
    # Half-round service volume on the low end of the south hall.
    a=SLIDE-pi*.5
    b=SLIDE+pi*.5
    def pt(t,w=0.):return x+(r+w)*cos(t),y+(r+w)*sin(t)
    angles=[a+(b-a)*i/42 for i in range(43)]
    ring=[pt(t) for t in angles]
    p.prism('plinth17',ring,ENTRY,DECK-.094)
    p.prism('parchment',ring,DECK-.094,DECK+.021)
    for j,(s,t) in enumerate(zip(angles,angles[1:])):
        p.wall('ivory',pt(s,-.144),pt(t,-.144),DECK+.011,DECK+.683,.183,.007)
        p.wall('alum',pt(s,-.144),pt(t,-.144),DECK+.674,DECK+.713,.209,.009)
        p.wall('stone',pt(s),pt(t),ENTRY,ENTRY+.204,.14)
        if j%3==0:
            p.cylinder('felt17',*pt(s,.008),ENTRY+.17,DECK-.089,.017,6)
    # Vertical ladder within the curved wall, just below the downturned tip.
    for o in (-.298,.298):
        u,v=pt(a+.167+o/r,-.431)
        p.cylinder('pearl',u,v,DECK,LOW+.189,.033,8)
    for j in range(7):
        z=DECK+.23+.279*j
        p.tube('pearl',(*pt(a+.167-.299/r,-.431),z),(*pt(a+.167+.299/r,-.431),z),.022,n=6)
    # Last panel of the round wall returns onto the ground-floor façade.
    for t in (a,b):
        u,v=pt(t)
        p.wall('plinth17',(u,v),(u-1.315,v),ENTRY,BRIM,.181)


def entrance(s,p,park):
    from signs import relief
    # M2 shows the B-to-17 link. The lettering and suspended lights are
    # wayfinding aids using the project typeface, not a traced photograph.
    p.box('slate',54.91,42.389,3.185,7.811,.648,.776)
    p.box('pearl',54.91,42.029,3.624,8.413,2.271,.132)
    p.box('iron',54.91,40.922,3.617,8.422,.085,.129)
    m=part(s,'food_17_letters','十七食堂 | 门楣',54.91,42.83,-pi/2,tags=(37,))
    relief(m,'white','food',.861,0.,3.192,.074,1.245,1.108,source='residence-signs.json')
    for sign in (-1,1):
        for i in range(5):
            park.local(p,'bike',54.91+sign*(4.51+.83*i),40.211,ENTRY+.001,pi*.477)
        for j in range(3):
            p.cylinder('light',54.91+sign*(.815+1.155*j),41.519,3.515,3.562,.119,10)


def approaches():
    # The two light-coloured paths in F114.80, from the edge of the
    # courtyard to the river lane. Reserve them before adding the verge.
    return sh.union_all([sh.LineString(path).buffer(w,join_style='round') for path,w in [
        ([(43.58,80.61),(48.1,80.12),(54.02,78.11)],2.09),
        ([(20.61,118.83),(20.61,121.52),(16.24,124.11),(15.53,127.52)],2.44)]])


def clear(park,s):
    # Remove only conflicts in the two entrance strips, after the shared
    # deterministic planting pass. Keep the smaller planting either side.
    zone=approaches()
    trees=zone.buffer(2.41)
    x0,y0=site(0.,0.)
    counts={}
    for key,m in park.kind.items():
        if key.startswith('leaf_') and not key.startswith(('leaf_context','leaf_grove')):
            mask,counter=trees,'tree'
        elif key.startswith('shrub_'):
            mask,counter=zone,'shrub'
        else:continue
        def keep(x,y,*rest):
            if abs(x-x0)>150. or abs(y-y0)>150.:return True
            return not sh.contains_xy(mask,*rotate(x-x0,y-y0,-THETA))
        n=len(m.transforms)
        m.transforms[:]=[q for q in m.transforms if keep(*q)]
        removed=n-len(m.transforms)
        if removed:
            park.count[counter]-=removed
            counts[key]=removed
    s.meta['seventeen']['entrance_planting']=counts


def build(s,park):
    def make(key,title):
        name='canteen_17'+('_'+key if key else '')
        return part(s,name,'十七食堂 | '+title,tags=(37,))
    s.meta['seventeen']=dict(dim=DIM)
    floors(s,make)
    for i,name in enumerate(('南','北')):
        p=make(('south','north')[i],name+'厅 | 门厅、立柱和端墙')
        base_wall(p,i)
        upper_wall(p,i)
    roofs(s,make)
    arcade(make('steps','临河架空连桥与外梯'))
    cylinder(make('round','南端半圆与爬梯'))
    entrance(s,make('sign','南入口导向'),park)
    from seventeen_inside import interior,views
    interior(s,make)
    views(s)
