"""Nanyong indoor promenade. Photo locations are in moon_frame.py."""
from math import pi, cos, sin

import shapely as sh

from contour import extrude
from moon_frame import PANELS, SPAN, HEIGHT, CENTRE, RADIUS, NECK, local
from moon_frame import COLUMNS


def screens(s):
    """Closed panels with a continuous oak reveal down to the floor."""
    m=s.east('atrium_moon','南雍楼 | 月洞与折屏')
    def outline(offset,opening):
        face=sh.box(-SPAN/2+offset,offset,SPAN/2-offset,HEIGHT-offset)
        if not opening:return face
        void=sh.union(sh.Point(0,CENTRE).buffer(RADIUS+offset,quad_segs=32),
                      sh.box(-NECK-offset,-.05,NECK+offset,CENTRE))
        return sh.difference(face,void)
    for i,panel in enumerate(PANELS):
        def place(u,z,d):
            return local(panel,u,z,d)
        shape=outline(0,i in (0,3))
        inner=outline(.023,i in (0,3))
        extrude(m,'white',shape,-.187,0,edge='oak',place=place)
        # Two fine lines around the opening and sheet edges. Both faces can
        # be approached and seen in close-up, from either end of the walk.
        trim=sh.difference(shape,inner)
        for a,b in ((.0005,.0065),(-.1935,-.1875)):
            extrude(m,'oak',trim,a,b,place=place)
    s.meta['moon']={'faces':PANELS,'opening_base_m':NECK*2,
                    'diameter_m':2*RADIUS,'base_to_crown_m':CENTRE+RADIUS,
                    'outer_m':[SPAN,HEIGHT,.2]}


def slot(s,height):
    """Carry the western slot down to the ground. Leave the central cross path open."""
    m=s.east('atrium_slot','南雍楼 | 室内狭院 · 点支幕墙与通廊')
    x=-9.036
    # Steel upper beams support the new vertical glass. Glazing above the
    # beam belongs to the existing sloping roof structure.
    for a,b in [(-91.78,-69.15),(-65.1,-54.)]:
        n=round((b-a)/1.78)
        for j in range(n):
            y=a+(b-a)*j/n
            Y=a+(b-a)*(j+1)/n
            for h,H in ((.13,.861),(.861,3.30),(3.30,5.20)):
                m.poly('clear',[(x,y,h),(x,Y,h),(x,Y,H),(x,y,H)])
            m.box('alum',x+.054,y,2.599,.21,.042,5.17)
            m.box('steel',x-.041,y,2.62,.079,.038,5.17)
            for z in (.95,3.3,5.09):
                m.box('alum',x+.126,y,z,.085,.247,.027)
                for d in (-.092,.092):m.box('steel',x+.08,y+d,z,.18,.048,.054)
        for z,thick in ((.065,.13),(.86,.084),(3.30,.033)):
            m.box('steel',x,(a+b)/2,z,.107,b-a,thick)
        m.box('alum',x,b,2.6,.215,.06,5.2)
        m.box('steel',x+.051,(a+b)/2,5.19,.336,b-a,.17)
        # Outdoor planting in the cut, clear entrance between beds.
        m.slab('limestone',-12.53,a+.68,-9.56,b-.62,-.03,.23)
        m.slab('earth',-12.37,a+.82,-9.71,b-.76,.21,.254)
        m.slab('moss',-12.28,a+.89,-9.8,b-.85,.25,.266)
    m.slab('walk',-13.06,-69.15,x+.15,-65.10,-.062,.008)
    m.slab('charcoal',x-.1,-69.15,x+.11,-65.1,3.37,3.52)
    m.slab('clear',x,-69.15,x+.016,-65.1,3.52,5.12)
    m.slab('steel',x-.12,-69.16,x+.14,-65.10,5.10,5.26)
    for y in (-54.,-91.78):
        m.wall('bluebrick',(-13.15,y),(x,y),.03,5.16,.26)
        m.rail((-13.09,y,5.2),(-8.79,y,5.2),1.15,1.3,glass=True)
    # Access from the existing upper west opening is retained, with rails.
    m.slab('walk',-13.19,-70.57,-9.53,-67.15,9.22,9.54)
    for y in (-70.52,-67.20):
        m.rail((-13.2,y,9.54),(-9.58,y,9.54),1.12,1.3,glass=True)
    m.rail((-9.58,-70.5,9.54),(-9.58,-67.2,9.54),1.12,1.3,glass=True)
    for x,y in COLUMNS:
        high=height(-y)-.593
        radius=.243 if x<0 else .286
        m.cylinder('white',x,y,.012,high,radius,28)
        m.cylinder('alum',x,y,0,.062,radius+.014,28)
        if x<0:
            for z in (3.36,4.88):
                m.cylinder('alum',x,y,z,z+.042,radius+.022,24)
    # Lower slot is narrower than the upper one. Recessed glass joints
    # sit under the projecting edge of the main roof.
    for d in range(54,92,2):
        m.slab('alum',-9.067,-d-2,-8.721,-d,5.13,5.23)


def lining(s,height):
    """Continuous soffit returns to the slot. Timber battens span the walk."""
    m=s.east('atrium_lining','南雍楼 | 白色反檐与木格栅')
    for j in range(268):
        d=54+j*.25
        z=height(d)
        # Timber is dropped at the higher end, following the visual fold.
        h=min(z-.79,9.38+(98-d)*.057)
        mid=-4.28+.0058*(d-76)**2
        for a,b,u,v in ((-8.784,mid,h,h+.26),(mid,.884,h+.26,h+.083)):
            m.beam('oak',(a,-d,u),(b,-d,v),.071,.204)
            if j%12==4:
                m.cylinder('light',(a+b)/2,-d,(u+v)/2-.17,(u+v)/2-.045,.087,10)
        if j%4:continue
        Z=height(d+1)
        H=min(Z-.79,9.38+(97-d)*.057)
        t=[(-8.788,-d-1),(.911,-d-1),(.911,-d),(-8.788,-d)]
        m.inclined('paper',t,[H+.396,H+.396,h+.396,h+.396],.119)
        m.inclined('white',[(.804,-d-1),(4.45,-d-1),(4.45,-d),(.804,-d)],
                   [Z-.52,Z-.52,z-.52,z-.52],.38)
        for x in (.895,4.36):
            m.solid('white',[(u,-k,b) for df in (False,True)
                    for u,k,b in [(x-.053,d+1,Z-.46 if df else H-.20),
                                  (x+.053,d+1,Z-.46 if df else H-.20),
                                  (x+.053,d,z-.46 if df else h-.20),
                                  (x-.053,d,z-.46 if df else h-.20)]])
            if x>1:
                m.beam('light',(x-.11,-d,h-.145),(x-.11,-d-1,H-.145),.055,.064)
        if j%12==4:m.cylinder('light',2.72,-d,z-.927,z-.862,.068,12)


def south_return(s):
    """Dark red folding wall at the end of the view in F102–105.

    A cross passage behind it gives access to the auditorium. Door locations,
    fold dimensions and return depth are estimates, not visible on the FPV.
    """
    m=s.east('atrium_red','南雍楼 | 红色折屏与报告厅前室')
    for x,X in [(-12.94,-4.12),(-3.81,6.84)]:
        m.slab('oxblood',x,-119.82,X,-119.59,.028,3.76)
        n=round((X-x)/.714)
        for j in range(n):
            L=x+j*(X-x)/n
            R=L+(X-x)/n
            m.wall('rouge',(L+.006,-119.586),(R-.006,-119.537),.12,3.67,.055)
        m.slab('wine_seam',x,-119.83,X,-119.48,-.008,.136)
        m.slab('light',x,-119.59,X,-119.46,3.758,3.794)
    for x in (-3.965,6.95):
        m.box('redwood',x,-119.64,2.05,.29,.477,4.1)
    m.slab('white',-13.09,-121.13,7.096,-119.17,3.83,4.57)
    m.slab('paper',-12.96,-129.68,11.48,-121.,3.847,4.265)
    for j in range(7):
        for y in (-122.91,-126.72):
            m.cylinder('light',-11.71+j*3.66,y,3.814,3.87,.091,12)
    m.slab('oak',-12.94,-119.55,-2.71,-110.5,-.021,.006)
    for y in (-111.1,-116.2):
        m.slab('brass',-12.94,y-.023,-2.71,y+.023,.006,.009)


def islands(s):
    """Rounded ash platforms, dark planting trays, stone/sand and study bays."""
    from geometry import ring
    m=s.east('atrium_islands','南雍楼 | 弧座、白砂与植栽')
    for j,(y,run) in enumerate(((-69.55,5.56),(-77.51,7.92),(-86.22,6.66),(-97.46,5.47))):
        x=3.54 if j<3 else -3.22
        def oval(w,h,r):
            return sh.box(x-w/2+r,y-h/2+r,x+w/2-r,y+h/2-r).buffer(r,quad_segs=8)
        # Warm inlay below an overhanging seat and a shaded plinth.
        extrude(m,'oak',oval(3.64,run+.32,.99),-.02,.013)
        extrude(m,'teak',oval(3.0,run-.32,.71),.014,.14)
        extrude(m,'ivory',oval(3.17,run-.26,.74),.139,.426)
        extrude(m,'oak',oval(3.43,run,.90),.417,.502)
        if j in (1,2):
            extrude(m,'smoke',oval(2.03,run-1.47,.72),.49,.987)
            extrude(m,'white',oval(2.127,run-1.38,.72),.98,1.062)
            extrude(m,'earth',oval(1.929,run-1.54,.67),1.051,1.073)
            s.meta.setdefault('indoor_beds',[]).append((x,y,1.072,run))
        else:
            # A dry landscape has a raised rim without obstructing the bench.
            pad=oval(1.95,run-1.35,.84)
            extrude(m,'alum',pad,.494,.533)
            extrude(m,'paper',pad.buffer(-.055),.528,.542)
            for k in range(4):
                xx=x+.295*cos(2.54*k)
                yy=y+.827*sin(2.54*k)
                ground=ring(xx,yy,.276+.087*cos(k),.42,7)
                upper=ring(xx+.096,yy-.048,.151,.263,7)
                h=.18+.117*(1+cos(k))
                base=m.verts([(u,v,.539) for u,v in ground]+
                             [(u,v,.53+h+.034*sin(i*2.4)) for i,(u,v) in enumerate(upper)]
                             +[(xx+.065,yy,.59+h)])
                m.index(base,[(i,(i+1)%7,(i+1)%7+7,i+7) for i in range(7)]
                        +[(i+7,(i+1)%7+7,14) for i in range(7)]
                        +[(0,i+1,i) for i in range(1,6)],'base' if k%2==0 else 'slate')
    # Small red seating loop west of the column row in A26. Leave the
    # southern moon gate open, with a return path around the east end.
    x,y=-5.655,-91.227
    c,b=cos(.631),sin(.631)
    def loop(u,z,d):
        return x+u*c+b*d,y+u*b-c*d,z
    back=sh.Point(0.,1.008).buffer(1.071,quad_segs=21).intersection(sh.box(-1.2,.033,1.2,2.2))
    opening=sh.Point(0.,1.008).buffer(.907,quad_segs=21).intersection(sh.box(-1.2,.429,1.2,2.2))
    extrude(m,'vermilion',back.difference(opening),-.369,.369,base='rouge',place=loop)
    extrude(m,'oxblood',sh.box(-.651,.395,.651,.479).buffer(.019),-.352,.358,place=loop)
    for i in (-1,1):
        m.cylinder('steel',x+i*.291*c,y+i*.291*b,.003,.044,.144,16)
    # Small independent work surfaces like the one facing the west glazing.
    for x,y in ((-7.32,-63.25),(-6.96,-94.57),(-1.54,-82.46)):
        m.cylinder('steel',x,y,.012,.712,.071,12)
        m.cylinder('alum',x,y,.011,.061,.29)
        m.cylinder('oak',x,y,.71,.76,.55,28)
        for sign in (-1,1):
            Y=y+.91*sign
            mat='lilac' if sign<0 else 'yellow'
            m.cylinder(mat,x,Y,.43,.511,.298,22)
            m.circlewall(mat,x,Y,.281,.274,.071,.461,.831,.45*sign,2.69*sign,14)
            for i in (-1,1):
                for k in (-1,1):
                    m.beam('oak',(x+i*.218,Y+k*.221,.008),(x+i*.146,Y+k*.141,.447),.04)


def populate(m,park,meta):
    for j,(x,y,z,d) in enumerate(meta.get('indoor_beds',[])):
        park.local(m,'tree',x,y,z,.51+j*1.07,k=.407 if j==0 else .325,conf=j,mode='spec')
        for i in range(12):
            v=(i//2-2.5)*(d-2.44)/5
            park.local(m,'shrub',x+.54*(-1)**i,y+v,z,.86*i,k=.535,conf=i%4,mode='spec')
        for i in (-1,1):
            park.local(m,'seated',x+i*1.42,y-.87,.01,pi if i<0 else 0.,conf=2*j+(i>0))
    for i,(y,k) in enumerate(((-58.8,.52),(-74.65,.484),(-81.22,.6),(-87.8,.54))):
        park.local(m,'tree',-11.01,y,.26,1.68*i,k=k,conf=i%3,mode='spec')
        for j in range(6):
            park.local(m,'shrub',-11.+.674*(-1)**j,y+(j//2-1)*1.212,.251,
                       .81*j,k=.703,conf=j%4,mode='spec')
    for j,(x,y) in enumerate(((3.54,-69.55),(-3.22,-97.46))):
        park.local(m,'reed',x+.12,y+.63,.528,1.2*j,k=.53)
        park.local(m,'reed',x-.15,y-.52,.528,2.4*j,k=.87)


def build(s,height):
    screens(s)
    slot(s,height)
    lining(s,height)
    islands(s)
    south_return(s)
