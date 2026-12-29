"""Teaching complex, mountain edge. E1 lecture rooms and E2 roof garden.

The fixed western bar is x=-49.25. Below the second storey its edge follows
the public plan in a double curve. Section EW suggests roughly 3.7 m between
the lower storey and upper western edge. Fins and seating are estimated.
"""
from math import sin,cos,pi,hypot
from geometry import arc,ring,lerp,rect
from facade import glazed,local
from plants import bulb

# Local metres in the +Y northward architectural frame. Two projected ovals
# from the floor plans, and a separately fitted outline of the garden edge.
ROOMS=((-56.96,-23.71,6.78,12.79),(-58.88,-88.18,7.03,13.18))
# Keep external scoops clear of the stepped lecture rooms and their doors.
SCOOPS=[(-50.27,-35.45,2.55,6.814),(-54.31,-38.35,2.02,5.89),
        (-53.12,-102.97,3.18,6.23),(-50.17,-97.35,2.69,4.84)]
EDGE=[(-64.17,-9.86),(-66.26,-14.83),(-67.95,-20.42),(-68.46,-26.27),
      (-67.66,-32.49),(-65.68,-40.93),(-69.18,-42.07),(-67.32,-46.83),
      (-66.44,-51.56),(-66.62,-56.3),(-68.02,-60.62),(-70.13,-64.94),
      (-67.61,-66.71),(-69.24,-72.27),(-70.38,-78.92),(-70.57,-85.22),
      (-70.18,-91.38),(-68.11,-97.4),(-65.41,-102.47)]


def balconies(s,levels):
    slab=s.east('mountain_balconies','南雍楼 | 观山退台、金属遮阳片与红色竖梃')
    f=s.east('mountain_vitrines','南雍楼 | 观山教室、玻璃门与窗台')
    # The last bay has the southwest lecture room and screen instead.
    for i in range(3):
        a=-4.2-36*i;b=a-18
        # On the ground floor galleries between the first two lecture rooms
        # and the main teaching bar open at their centre.
        for u,v in ((a,a-7.16),(a-10.84,b)):
            glazed(f,(-49.17,u),(-49.17,v),.037,4.99,1.47,'clear','steel',cross=2)
        f.box('coalbrick',-49.21,a-9,4.83,.54,18,.592)
        for j in range(1,5):
            z,Z=levels[j:j+2]
            xo=-49.2-(3.71-.63*(j-1))
            glazed(f,(-49.18,a),(-49.18,a-7.51),z,Z-.21,1.45,'vision','iron')
            glazed(f,(-49.18,a-10.49),(-49.18,b),z,Z-.21,1.45,'vision','iron')
            glazed(f,(-49.18,a-7.51),(-49.18,a-10.49),z+2.76,Z-.21,1.45,'jade','iron')
            for side in (-1,1):
                f.box('iron',-49.25,a-9+1.50*side,z+1.38,.12,.12,2.77)
            # Level 2 is partially continuous with the garden deck. Keep the
            # first balcony set back from the opening of the north rooflight.
            if j==1:
                xo=-49.74 if i<3 else -51.58
                if i==0:slab.slab('walk',-53.04,-9.84,-49.23,a,4.982,5.284)
            slab.slab('walk',xo,b+.14,-49.19,a-.14,z-.225,z+.026)
            slab.box('graphite',xo,a-9,z-.13,.238,17.93,.395)
            if j>1 or i==3:
                x=xo+.14
                slab.rail((x,a-.32,z+.034),(x,b+.32,z+.034),1.13,1.32)
                for y in (a-.29,b+.29):
                    slab.rail((x,y,z+.034),(-49.32,y,z+.034),1.13,1.11)
                    slab.box('bluebrick',(-49.28+xo)/2,y,z+2.122,-49.28-xo,.29,4.23)
            if j>=2:
                for k in range(12):
                    y=a-.79-k*1.49
                    hue=('scarlet','rouge','iron','slate')[(k//3+i)%4]
                    p=(xo-.05,y,z+.089)
                    q=(xo+.55,y-.153*sin(i*2.+k),Z-.22 if j<4 else Z+1.23)
                    slab.beam(hue,p,q,.078,.282)
                    slab.box('iron',xo+.17,y,z+.102,.51,.073,.08)
            if j==4:
                slab.slab('tar',xo-.23,b+.18,-49.22,a-.17,Z-.297,Z+.02)
                slab.box('steel',xo-.14,a-9,Z+.192,.21,17.7,.594)
                for y in (a-.22,b+.22):slab.box('bluebrick',xo+.92,y,Z+.315,2.5,.41,.72)


def lecture(p,x,y,rx,ry):
    """A stepped fan, thin shell, red ring roof and glazed roof lantern."""
    p.prism('teak',ring(x,y,rx+.086,ry+.083,48),-.265,.036)
    for a,b,n in [(-.497,.497,12),(.714,2*pi-.714,40)]:
        p.circlewall('rouge',x,y,rx,ry,.219,.01,6.75,lo=a,hi=b,n=n)
    for sign in (-1,1):
        a,b=(.497,.714) if sign>0 else (-.714,-.497)
        p.circlewall('rouge',x,y,rx,ry,.219,2.91,6.75,lo=a,hi=b,n=4)
        for theta in (a,b):
            p.cylinder('steel',x+rx*cos(theta),y+ry*sin(theta),.014,2.97,.087,8)
    p.circlewall('vermilion',x,y,rx+.105,ry+.114,.143,5.02,6.87,n=50)
    p.circlewall('steel',x,y,rx+.136,ry+.138,.238,6.79,6.965,n=50)
    p.prism('vision',ring(x,y,rx-.173,ry-.15,48),6.65,6.782)
    for b in range(-7,8):
        t=b/8
        dy=t*ry
        w=rx*(1.-t*t)**.5
        p.box('steel',x,y+dy,6.819,w*2-.16,.108,.237)
    for side in (-1,1):
        p.box('steel',x+1.32*side,y,6.92,.156,ry*1.982,.21)
    # Projector wall at the east edge. Clear side entries are left on both
    # sides and the rear seating rises away from the screen.
    p.box('coalbrick',x+rx-1.04,y,3.22,.217,10.,6.41)
    p.box('white',x+rx-1.183,y,3.26,.11,8.91,3.88)
    p.box('oak',x+rx-2.05,y,.241,2.18,10.05,.419)
    count=0
    stage=x+rx-.08
    for j in range(8):
        r=3.93+1.153*j
        z=.076+j*.227
        p.circlewall('teak',stage,y,r+.571,r+.571,1.151,.003,z,pi-.667,pi+.667,25)
        each=max(2,int((.567*r-.435)/.688))
        for h in (-1,1):
            for k in range(each):
                a=h*(.51+(k+.5)*.688)/r
                c,s=cos(a),sin(a)
                X,Y=stage-r*c,y+r*s
                p.box('steel',X,Y,z+.233,.224,.296,.439,-a)
                p.box('winery',X,Y,z+.448,.468,.561,.114,-a)
                p.box('rouge',X-.218*c,Y+.218*s,z+.718,.121,.576,.629,-a)
                count+=1
    for j in (1,4,7):
        for h in (-1,1):
            p.cylinder('light',x+.75*(j-4),y+h*3.55,6.572,6.695,.113,10)
    return count


def scoop(p,x,y,r,h):
    # Sloping plates wrap the protruding red wells. Panel laps form narrow
    # shadow lines on the exterior, separate from the internal library.
    for j in range(9):
        s,t=j/9,(j+1)/9
        def radius(v):return r*(1.-v*.209)
        def outline(v,step=0):
            return ring(x-.23*v,y,radius(v)+step,radius(v)*1.05+step,24)
        A,B=outline(s),outline(t)
        for k in range(24):
            g=(k+1)%24
            a,b=A[k],A[g];c,d=B[g],B[k]
            p.poly('scarlet' if (k+j)%5==2 else 'vermilion',
                   [(*a,h*s),(*b,h*s),(*c,h*t),(*d,h*t)])
        p.path('rouge',outline(t,.034),.076,.064,h*t+.012,closed=True)
    p.prism('vision',B,h-.079,h-.009)


def build(s,levels):
    import shapely as sh
    balconies(s,levels)
    m=s.east('mountain_low','南雍楼 | 低层双弧轮廓、斜向金属折面与玻璃')
    deck=s.east('mountain_garden','南雍楼 | 二层屋顶花园与礼堂天窗边缘')
    rear=s.east('mountain_shell','南雍楼 | 临山红色采光罩与薄板接缝')
    plan=EDGE+[(-49.27,EDGE[-1][1]),(-49.27,EDGE[0][1])]
    deck_poly=sh.Polygon(plan,holes=[ring(x,y,rx-.11,ry-.11,48) for x,y,rx,ry in ROOMS])
    assert deck_poly.is_valid,sh.is_valid_reason(deck_poly)
    for triangle in sh.get_parts(sh.constrained_delaunay_triangles(deck_poly)):
        m.prism('step',list(triangle.exterior.coords)[:-1],-.28,.021)
    rooms=sh.union_all([sh.Polygon(ring(x,y,u+.14,v+.14,96)) for x,y,u,v in ROOMS])
    gaps=[]
    for x,y,r,h in SCOOPS:
        external=sh.Polygon(ring(x,y,r+.035,r*1.05+.035,48))
        gaps.append(round(external.distance(rooms),3))
        if h>=4.93:
            t=5.1/h
            R=r*(1-t*.209)
            aperture=sh.Polygon(ring(x-.23*t,y,R+.079,R*1.05+.079,24))
            deck_poly=deck_poly.difference(aperture)
    if min(gaps)<.081:raise ValueError(('lecture shell intrusion',gaps))
    s.meta['western_scoop_clearance_m']=gaps
    for triangle in sh.get_parts(sh.constrained_delaunay_triangles(deck_poly)):
        deck.prism('walk',list(triangle.exterior.coords)[:-1],4.935,5.25)
    s.avoid(m,plan)
    for i,(u,v) in enumerate(zip(EDGE,EDGE[1:])):
        n=max(1,round(hypot(u[0]-v[0],u[1]-v[1])/1.77))
        for j in range(n):
            a,b=lerp(u,v,j/n),lerp(u,v,(j+1)/n)
            # Surface facing the neighbouring foothill. The lower glass leans
            # out slightly. The upper folded metal wraps back over the deck.
            p0=(*a,.018);q0=(*b,.018)
            p1=(a[0]-.698,a[1],3.12);q1=(b[0]-.698,b[1],3.12)
            p2=(a[0]+.524,a[1]+.92,6.443)
            q2=(b[0]+.524,b[1]+.92,6.443)
            if not (i==7 and j==0):
                m.poly('clear',[p0,q0,q1,p1])
                m.beam('iron',p0,p1,.097,.191)
            m.poly('alloy' if (i+j)%3 else 'pearl',[p1,q1,q2,p2])
            m.beam('slate',p1,p2,.118,.206)
            m.beam('iron',p1,q1,.085,.177)
            m.beam('steel',p2,q2,.138,.189)
            m.beam('opal',(p1[0]+.153,p1[1],3.02),(q1[0]+.153,q1[1],3.02),.043)
            m.beam('slate',(a[0]+.18,a[1],.061),(b[0]+.18,b[1],.061),.44,.148)
            if i%4==1 and j==0:
                m.cylinder('bluebrick',a[0]+1.11,a[1],-.165,4.984,.27,12)
    for r,(x,y,rx,ry) in enumerate(ROOMS):
        room=s.east(f'mountain_room_{r+1}',f'南雍楼 | 西侧阶梯教室 {r+1}')
        count=lecture(room,x,y,rx,ry)
        s.meta.setdefault('western_lecture',[]).append(dict(x=x,y=y,rx=rx,ry=ry,estimate_seats=count))
        deck.circlewall('iron',x,y,rx+.228,ry+.236,.151,5.218,5.344,n=48)
        for i in range(3):
            deck.circlewall('rouge',x,y,rx+.138,ry+.138,.177,5.62+i*.39,5.684+i*.39,n=48)
    # Red canted blades between the side garden and the two lecture rooms.
    for x,y,r,h in SCOOPS:
        scoop(rear,x,y,r,h)
        rear.beam('vermilion',(x+1.53,y-r,.03),(x+.26,y-r+.16,h+.285),.644,1.19)
    for z in (5.29,6.428):
        for y,x in [(-9.93,-64.15),(-102.39,-65.46)]:
            deck.beam('steel',(x,y,z),(-49.34,y,z),.133,.128)
    for y,x in [(-9.93,-64.15),(-102.39,-65.46)]:
        right=-55.86 if y<-90 else -49.26
        glazed(m,(x,y),(right,y),0,4.982,1.47,'vision','iron',cross=1)
        if y<-90:glazed(m,(-50.46,y),(-49.26,y),0,4.982,1.47,'vision','iron')
        deck.rail((x,y,5.27),(-49.34,y,5.27),1.11,1.46,glass=True)
    # Two long planted beds frame a continuous walk between the skylights.
    for u,v,w,d in [(-62.74,-51.23,4.81,19.72),(-54.51,-50.48,4.81,13.45),(-57.08,-68.07,10.7,4.35)]:
        deck.box('step',u,v,5.392,w,d,.339)
        deck.box('moss',u,v,5.569,w-.29,d-.29,.118)
        deck.box('cedar',u+w/2,v,5.701,.443,d-.19,.106)
    # Edge facing the three planted courts.
    for k in range(3):
        y=-31.2-36*k
        for a,b in ((y-8.85,y-1.35),(y+1.35,y+8.85)):
            if k==0 and b<y:
                glazed(m,(-49.275,a),(-49.275,-37.81),.051,4.95,1.47,'clear','slate')
                continue
            if k==2 or a<EDGE[-1][1]:continue
            glazed(m,(-49.275,a),(-49.275,b),.051,4.95,1.47,'clear','slate')
        if k==2:continue
        deck.rail((-49.45,y+8.91,5.27),(-49.45,y-8.91,5.27),1.094,1.47,glass=True)


def planting(parent,park):
    # Forecourt aligned with the east_inner road. A narrow paved strip
    # returns towards the southern court. Leave the middle entrance free.
    p=parent
    p.slab('stone',-74.35,-109.77,-49.07,-102.36,-.219,.013)
    p.slab('walk',-74.81,-104.58,-49.,-102.14,.007,.023)
    p.slab('step',-73.91,-49.88,-66.26,-45.7,-.213,.015)
    for i in range(31):
        p.box('joint',-73.8+.811*i,-103.36,.025,.014,2.42,.007)
    for i,(x,y,k) in enumerate([(-67.63,-109.27,.953),(-57.71,-108.8,1.04),
                                (-70.16,-96.98,1.08),(-71.97,-81.23,1.16),
                                (-71.2,-63.55,1.17),(-69.12,-39.79,1.06),(-70.22,-16.27,1.19)]):
        p.prism('earth',ring(x,y,1.32,1.36,18),-.22,.037)
        park.local(p,'tree',x,y,.034,.627*i,k=k,conf=i%3,mode='spec')
        for j in range(8):
            park.local(p,'shrub',x+1.02*cos(.789*j),y+1.11*sin(.789*j),.024,
                       .43*j,k=.651,conf=(j+i)%4,mode='spec')
    for i in range(22):
        x=-66.94+i*.71
        y=-106.7-.86*sin(i*.44)
        park.local(p,'shrub',x,y,.028,.52*i,k=.57,conf=i%4,mode='spec' if i%2 else 1)
        if i%3==0:park.local(p,'reed',x,y-.45,.033,k=.53)
    for j in range(5):
        p.box('slate',-71.8+4.23*j,-110.8,.368,.18,.182,.805)
        p.box('opal',-71.8+4.23*j,-110.8,.79,.136,.151,.172)
    for i,(x,y) in enumerate([(-63,-45),(-62.3,-54.9),(-54.11,-47.7),(-55.7,-54.36),(-60.19,-68.17)]):
        park.local(parent,'tree',x,y,5.583,.813*i,k=.524,conf=i%4,mode='spec')
        for j in range(7):
            park.local(parent,'shrub',x+1.04*cos(.9*j),y+1.33*sin(.9*j),5.59,
                       j*.33,k=.729,conf=i%3,mode='spec')
    for y in (-49.2,-58.8):
        park.local(parent,'human',-58.86,y,5.264,1.87 if y<-50 else -1.45,conf=1 if y<-50 else 4)
