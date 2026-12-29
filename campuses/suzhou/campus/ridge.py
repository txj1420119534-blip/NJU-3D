"""The section-driven public spine. Garden, deck, atrium and sunken hall.

The local datum is the north door threshold. The profile can be replaced by a
survey without changing the wing grid, roof handrails or the camera track.
"""
from math import sqrt,cos,sin,pi,atan2,hypot
from random import Random

from geometry import wing,ring,arc,rect,lerp
from facade import glazed
import interior
from skywalk import LINKS

# Smoothed NS trace. Each pair is station from the entrance and top profile.
PROFILE=[(0,9.78),(15,9.81),(26,10.08),(35,10.24),(39,10.65),(45,11.58),
         (51,12.48),(58,13.99),(60.2,14.03),(68,12.81),(79,10.92),(98,7.67),
         (113,5.16),(120,5.12),(130,5.48),(138,4.62),(146,3.29),(155,1.75),(164,.03)]


def height(d):
    """Continuous C1 cubic, distance d toward the playing field."""
    for i,((x,h),(X,H)) in enumerate(zip(PROFILE,PROFILE[1:])):
        if d<=X:
            if d<=0:return PROFILE[0][1]
            L=X-x
            low=(H-PROFILE[i-1][1])/(X-PROFILE[i-1][0]) if i else 0
            high=(PROFILE[i+2][1]-h)/(PROFILE[i+2][0]-x) if i+2<len(PROFILE) else (H-h)/L
            t=(d-x)/L
            return h*(1-t)**2*(1+2*t)+H*t*t*(3-2*t)+L*t*(1-t)*((1-t)*low-t*high)
    return PROFILE[-1][1]


def trail(d):
    t=max(0,min(1,(138-d)/10))
    return (-4.35-2*sin((d-60)*.076)+.8*sin(d*.129))*t-4.1*(1-t)


def west(d):
    """The left edge of the planted roof recedes from the glazed teaching bar.

    Widths are estimated from the open slot and railing in completion view 20.
    Maintain clear width along the stepping stones when the path bends west.
    """
    def smooth(t):
        t=max(0.,min(1.,t))
        return t*t*(3-2*t)
    return -13.2+4.41*smooth((d-17)/25)*smooth((127-d)/25)


def slope(m,material,L,R,d,D,z,Z,t):
    m.inclined(material,[(L,-D),(R,-D),(R,-d),(L,-d)],[Z,Z,z,z],t)


def diamond(m,d,D,Z0,Z1):
    """Fold the external veil back from the gallery. The separate low sheet
    below remains clear where the bridges pass through the outer skin."""
    def cross(t,base):
        apex=max(14.23,20.37-max(0,t-101)*.201)
        return [(4.48,-t,base-.055),(10.74,-t,base+1.42),
                (13.37,-t,base+.48*(apex-base)),(17.87,-t,apex)]
    a,b=cross(d,Z0),cross(D,Z1)
    if any(abs((d+D)/2 + y) <= 3 for y, _ in LINKS):
        # Walkable bridges occupy an opening in the sloped outer veil.
        return
    for j,count in enumerate((3,2,3)):
        for k in range(count):
            x=lerp(a[j],a[j+1],k/count)
            y=lerp(a[j],a[j+1],(k+1)/count)
            u=lerp(b[j],b[j+1],k/count)
            v=lerp(b[j],b[j+1],(k+1)/count)
            # The inner transom reflects the ceiling; only the middle folded
            # strip uses continuous clear panels. Outer edges catch blue skylight.
            m.poly('clear' if j==1 or (k+d//2)%7==0 else 'sky',[u,v,y,x])
            m.beam('alum',x,u,.074,.085)
            m.beam('steel',x,y,.073,.104)
            m.beam('iron',u,y,.052,.094)
    m.beam('steel',a[-1],b[-1],.26,.35)


def plant_walk(s,planters):
    """Tapered turf edge against the pavers, sedges at railing and tree roots.

    Small independent blades use the actual two-metre deck interpolation,
    keeping root and crown attached where the roof pitch changes abruptly.
    """
    rng=Random(3481)
    bed=s.east("ridge_grass","南雍楼 | 坡顶草本、地被与滴水线",level=1)
    def level(d):
        n=int(d/2)*2
        return height(n)+(height(n+2)-height(n))*(d-n)*.5
    def tuft(x,d,base,width,maximum,count):
        for j in range(count):
            a=rng.random()*2*pi
            w=width*rng.uniform(.56,1.21)
            h=maximum*rng.uniform(.42,1.09)
            dx=sin(a)*w;dy=cos(a)*w;t=rng.uniform(1.29,4.59)
            px=x+rng.uniform(-.044,.044);py=-d+rng.uniform(-.051,.051)
            bed.poly(rng.choice(['grass_dark','spring','spring','flax','pale']),
                     [(px-dx,py-dy,base-.014),(px+dx,py+dy,base-.014),
                      (px-dy*t+.24*h,py+dx*t,base+h)])
    for j in range(6900):
        d=rng.uniform(5.2,135.5);side=rng.choice((-1,1));t=trail(d)
        x=t+side*(1.16+5.1*rng.random()**2)
        if x<west(d)+.81 or x>3.98 or (x>1.3 and 81.88<d<88.12):continue
        if any(((x-X)/1.9)**2+((d+Y)/2.49)**2<1.04 for X,Y,Z,key in planters):continue
        z=level(d)
        tuft(x,d,z,.012,.105*rng.uniform(.56,1.38),7)
    for j in range(3030):
        d=rng.uniform(5.,124.)
        side=rng.randrange(2)
        x=3.72 if side else west(d)+1.04
        if side and 81.<d<88.8:continue
        tuft(x+rng.uniform(-.27,.24),d,level(d),.023,.42,6)
    for x,y,z,k in planters:
        if x>10:continue
        bed.circlewall('stone',x,y,1.829,2.411,.25,z+.069,z+.153,n=32)
        bed.circlewall('slate',x,y,1.826,2.41,.036,z+.024,z+.071,n=32)
        for j in range(187):
            a=rng.random()*2*pi
            tuft(x+1.48*cos(a)*rng.uniform(.74,1.),-y+1.99*sin(a)*rng.uniform(.74,1.),
                 z+.014,.016,.35,6)
    for x in (-12.33,3.19):
        for d in range(6,125,2):
            if x>0 and 80<=d<90:continue
            u=west(d)+.78 if x<0 else x
            v=west(d+2)+.78 if x<0 else x
            bed.beam("joint",(u,-d,level(d)+.006),(v,-d-2,level(d+2)+.006),.046,.055)
    for d in (47,58,83,98,122):
        x=trail(d)+2.67
        z=level(d)
        bed.box("slate",x,-d,z+.231,.18,.12,.551)
        bed.box("opal",x-.091,-d,z+.351,.031,.116,.124)
        bed.box("alum",x,-d,z+.499,.22,.163,.04)


def roof(s):
    deck=s.east('ridge_deck','南雍楼 | 负一至三层剖面 · 屋面结构')
    lawn=s.east('ridge_garden','南雍楼 | 屋脊花园 · 草坡踏石')
    glazing=s.east('ridge_glass','南雍楼 | 斜玻璃及折线龙骨')
    screen=s.east('ridge_veil','南雍楼 | 采光廊垂直玻璃鳍')
    stair=s.east('ridge_stand','运动场北看台 | 平台与大台阶')
    reveal=s.east("ridge_slot","南雍楼 | 西侧采光狭院、板边与层间玻璃")
    # The grass plate tapers out north of the last bridge. A glazed strip
    # lights the upper gallery and rises to a saw-tooth return.
    for i in range(82):
        d=2*i;D=d+2;z=height(d);Z=height(D)
        end = d>=130
        xr=13.6 if end else 4.45
        # The green walk continues even where a side stair interrupts the veil.
        if 4<=d<138:
            for k in range(3):
                a=d+2*k/3;b=a+.535
                t=trail((a+b)/2)
                slope(lawn,'step',t-1.07,t+1.07,a,b,height(a)+.055,height(b)+.055,.083)
        if d<138:
            A,B=west(d),west(D)
            deck.inclined("stone",[(B,-D),(xr,-D),(xr,-d),(A,-d)],
                          [Z-.13,Z-.13,z-.13,z-.13],.43)
            lawn.inclined("lawn",[(B+.1,-D),(xr-.1,-D),(xr-.1,-d),(A+.1,-d)],[Z,Z,z,z],.165)
            if d<128:
                deck.beam('limestone',(A+.27,-d,z+.06),(B+.27,-D,Z+.06),.29,.32)
                deck.rail((A+.25,-d,z+.09),(B+.25,-D,Z+.09),1.07,2.2,glass=True)
                reveal.beam("steel",(A+.22,-d,z+1.16),(B+.22,-D,Z+1.16),.141,.093)
                reveal.inclined("gravel",[(B+.4,-D),(B+.79,-D),(A+.79,-d),(A+.4,-d)],
                                [Z+.025,Z+.025,z+.025,z+.025],.067)
                if 18<=d<110:
                    lo=7.91 if 48<=d<52 else 5.19
                    reveal.poly("clear",[(A,-d,lo),(B,-D,lo),(B,-D,Z-.46),(A,-d,z-.46)])
                    reveal.beam("charcoal",(A,-d,(7.91 if d==50 else 5.11)),(A,-d,z-.36),.082,.135)
                    reveal.beam("iron",(A,-d,z-.51),(B,-D,Z-.51),.146,.183)
                    if not 48<=d<52:
                        reveal.beam("steel",(A,-d,5.65),(B,-D,5.65),.095,.127)
                    if 30<=d<104:
                        reveal.beam("light",(A+.09,-d,z-.63),(B+.09,-D,Z-.63),.038,.039)
                if d>=1 and not 82<=d<88:
                    deck.beam('steel',(4.19,-d,z+.03),(4.19,-D,Z+.03),.18,.25)
                    deck.rail((4.04,-d,z),(4.04,-D,Z),1.13,2.1)
            # The ceiling battens follow the walking gradient.
            if d<121:
                for j in range(14):
                    a=A+.4+j*(3.87-A)/14
                    b=B+.4+j*(3.87-B)/14
                    deck.beam('oak',(a,-d,z-.71),(b,-D,Z-.71),.14,.25)
            if 20<=d<130:
                # x=5 to 17.7, right edge drops towards the basin. Keep at
                # least head + handrail clearance over the suspended stair.
                # Lift the local lateral return over the suspended AV room.
                h0=max(5.36,z-2.24,10.09-max(0,40-d)*.24)
                h1=max(5.36,Z-2.24,10.09-max(0,40-D)*.24)
                if d>=60:h0=max(5.36,z-2.24)
                if D>=60:h1=max(5.36,Z-2.24)
                if 56 <= d <= 62:h0=max(h0,12.11)
                if 56 <= D <= 62:h1=max(h1,12.11)
                R=17.94;L=4.45
                if 82<=d<88:continue
                for j in range(5):
                    a=j/5;b=(j+1)/5
                    def at(f,t):
                        level=Z if t else z
                        return (L+f*(R-L),-(D if t else d),level-.07+((h1 if t else h0)-level)*f)
                    u,v,w,r=at(a,1),at(b,1),at(b,0),at(a,0)
                    glazing.poly('clear',[u,v,w,r])
                    glazing.beam('iron',u,r,.075,.118)
                    glazing.beam('steel',r,w,.082,.139)
                    if (i+j)%2==0:glazing.beam('alum',u,w,.047,.081)
                glazing.beam('iron',(L,-d,z-.12),(R,-d,h0-.13),.12,.21)
                if i%3==0 and d not in (42,48,54,60,78):
                    x=14.56 if d<42 else 4.82
                    top=z+(h0-z)*(x-L)/(R-L)-.107
                    glazing.cylinder('white',x,-d,0,top,.24,12)
                # Vertical diagonal fins and inset clerestory on the ridge side.
                if 76<=d<94:continue
                h=19.52 if d<109 else max(10.9,19.52-(d-109)*.31)
                diamond(screen,d,D,z,Z)
                # The sloped outer panels and the inner curtain occupy the
                # same jamb openings. Do not leave a clear wall in a bridge.
                link = next((j for y,j in LINKS if abs((d+D)/2+y) <= 3), None)
                if link is not None:
                    sill = (13.79 if link == 3 else 18.06) - .44
                    screen.poly('clear',[(17.98,-d,h0-.30),(17.98,-D,h1-.30),
                                         (17.98,-D,sill),(17.98,-d,sill)])
                    screen.beam('iron',(17.91,-d,h0-.28),(17.91,-d,sill),.105,.114)
                    if h > sill + 4.43:
                        screen.poly('clear',[(17.98,-d,sill+4.43),(17.98,-D,sill+4.43),
                                             (17.98,-D,h),(17.98,-d,h)])
                    continue
                screen.poly('clear',[(17.98,-d,h0-.3),(17.98,-D,h1-.3),(17.98,-D,h),(17.98,-d,h)])
                screen.beam('charcoal',(17.81,-d,h0-.2),(17.81,-d,h+.05),.12,.085)
                screen.beam('alum',(17.9,-d,h),(17.9,-D,h),.47,.2)
                n=4
                for j in range(n):
                    p=((h0-.23)*(1-j/n)+h*j/n)
                    q=((h1-.23)*(1-(j+1)/n)+h*(j+1)/n)
                    screen.beam('iron',(17.81,-d,p),(17.81,-D,q),.079,.107)
                    if i%2==0:
                        screen.beam('alum',(17.75,-D,p),(17.75,-d,q),.051,.09)
            elif d<20:
                slope(deck,"tar",4.43,17.93,d,D,z,Z,.39)
                deck.beam("steel",(17.91,-d,z-.18),(17.91,-D,Z-.18),.23,.56)
                # Room 13 on the second-floor drawing occupies the outer corner.
                if d<14:
                    slope(deck,"tar",17.91,26.51,d,D,z,Z,.39)
                    deck.beam("steel",(26.43,-d,z-.18),(26.43,-D,Z-.18),.25,.56)
    for d in (17,46,76,91,110,125):
        x=1.3 if d in (76,91,110) else -6.62 if d==46 else -9.9
        z=height(d)
        lawn.circlewall('step',x,-d,1.8,2.4,.22,z-.49,z+.39,n=30)
        lawn.prism('moss',ring(x,-d,1.66,2.2,24),z-.45,z+.31)
        s.meta.setdefault('roof_trees',[]).append((x,-d,z+.3,d))
    plant_walk(s,s.meta['roof_trees'])
    # Stadium stair, each top tread at the sectional elevation. Present a
    # genuine underside for the buried auditorium, not a full rectangular block.
    n=30
    z=height(138)
    stair.stair('step',.2,-164,0,26,24.8,z,n,pi/2,'joint',.36)
    for i in range(n):
        for x in (-10,10):
            stair.box("light",x,-164+i*26/n,z*(i+.45)/n,.36,.06,.044)
    slope(stair,"slate",-12.2,12.6,138,164,z-.33,-.32,.47)
    for x in (-12.38,12.78):
        stair.beam('scarlet',(x,-164,.39),(x,-138,z+.39),.55,1.22)
        stair.rail((x,-164,.056),(x,-138,z+.056),1.14,2)
    # Long folded side guards and east-facing stair to the garden, on the
    # centreline that remains clear between the two teaching fingers.
    for y in (-92.8,-77.6):
        deck.wall('bluebrick',(16.8,y),(39.3,y),0,4.2,.39)
        deck.rail((17.3,y,4.22),(39.3,y,4.22),1.04,1.5)
        stair.beam('scarlet',(39.3,y,4.5),(60.2,y,.61),.5,1.05)
    # First approach at grade also supports the detached building asset.
    stair.slab('step',60.175,-92.49,65.24,-77.91,-.272,.018)
    stair.stair("step",60.2,-85.2,0,20.9,14.52,4.05,25,pi,'walk')
    stair.slab('walk',17.9,-92.56,39.3,-77.85,3.68,4.05)
    for x in (19.,25.,35.5):
        for y in (-91.6,-78.9):
            stair.cylinder('steel',x,y,0,3.78,.22,10)
    for y in (-90.2,-80.1):
        stair.rail((60.2,y,.07),(39.3,y,4.07),1.06,1.65)
    # Open well links the side stair to the green walk above the glazed gallery.
    z=height(85.0)+.57
    stair.slab('step',17.49,-87.9,18.01,-82.1,3.65,4.05)
    stair.stair('step',17.56,-85,4.05,13.2,5.72,z-4.05,44,pi,'walk',.32)
    for y in (-87.9,-82.1):
        stair.beam('alum',(17.56,y,3.78),(4.36,y,z-.29),.23,.37)
        stair.rail((17.56,y,4.09),(4.36,y,z+.04),1.1,1.65,glass=True)
    stair.inclined('step',[(1.49,-87.86),(4.44,-87.86),(4.44,-82.14),(1.49,-82.14)],
                   [height(87.86)+.03,z,height(82.14)+.06,height(82.14)+.03],.33)
    for x in (20.6,29.7,37):
        for y in (-90.3,-79.7):
            stair.box('step',x,y,4.28,3.4,3.3,.49)
            stair.box('fern',x,y,4.56,3.05,2.95,.15)
            s.meta.setdefault('roof_trees',[]).append((x,y,4.63,x%10+20))
    s.meta['section']=[(d,height(d)) for d in range(165)]
    s.avoid(deck,rect(2,-81.5,33,165))

    # The grass falls across the approach. Provide a level turning terrace
    # across that crossfall, with a short return to the paving on the west.
    landing = s.east('garden_access', '南雍楼 | 东翼二层接花园的缓坡')
    landing.slab('walk',1.34,-133.81,13.45,-131.21,5.14,5.435)
    for x, X, z, Z in ((13.45,18.23,5.435,5.26),(-1.32,1.34,5.319,5.435)):
        landing.inclined('step',[(x,-133.81),(X,-133.81),(X,-131.21),(x,-131.21)],
                         [z,Z,Z,z],.265)
    for d in (131.21,133.81):
        landing.rail((13.45,-d,5.435),(18.16,-d,5.26),1.12,1.25,glass=True)
    for x in (3.62,7.51,11.4):
        landing.box('stone',x,-134.15,5.419,3.59,.78,.782)
        landing.box('oak',x,-134.15,5.86,3.61,.83,.107)
        landing.box('light',x,-133.744,5.692,3.23,.042,.054)


def void_and_hall(s):
    """Basement openings, clear lobby passage, stepped seats and a low stage."""
    m=s.east('hall_floor','南雍楼 | 入口门厅与下沉庭院')
    # The plaza / ceiling is deliberately cut around the lower garden and hall.
    m.slab('terrazzo',-13.25,-67,18.2,0,-.26,0)
    m.slab('walk',-13.25,-121,6.0,-67,-.26,0)
    m.slab('step',16.45,-121,18.2,-67,-.26,0)
    m.slab('walk',6.,-121,16.45,-88,-.26,0)
    m.slab('walk',-13.25,-129.7,18.2,-121,-.26,0)
    m.slab('walk',6.,-70,16.45,-67,-.26,0)
    for x in (6.,16.45):
        m.rail((x,-88,0),(x,-70,0),1.16,1.6,glass=True)
        m.box("ivory",x,-79,-2.63,.22,18,4.91)
    for a,b in ((6.,12.53),(14.91,16.45)):
        m.rail((a,-88,0),(b,-88,0),1.16,glass=True)
    m.rail((6,-70,0),(12.3,-70,0),1.16,glass=True)
    m.slab('walk',6,-88,16.45,-70,-5.24,-4.91)
    m.slab('ivory',5.93,-88.1,16.5,-87.87,-5.06,-.16)
    m.slab('ivory',5.93,-70.15,16.6,-69.93,-5.06,-.16)
    m.stair('walk',14.43,-80.3,-4.91,10.3,3.3,4.91,30,pi/2,'steel')
    m.rail((12.75,-80.3,-4.88),(12.75,-70,0))
    m.slab('fern',6.3,-84.47,11.86,-71.4,-4.91,-4.74)
    # The tree in the lower court shares the branch and leaf library. Seats
    # face the garden and keep the east-side stair and landing clear.
    for y in (-73.8,-82.83):
        m.box('cedar',11.94,y,-4.452,.69,2.97,.089)
        for b in (-1.17,1.17):
            m.box('slate',11.96,y+b,-4.715,.50,.127,.419)
    # Floor to floor shopfronts are transparent and leave access slots.
    for x in (-13.05,17.95):
        spans=(((4.5,20),(24,29.27),(33.14,46),(50,65.21),(69.13,77),
                (96,101.17),(105.23,122)) if x<0 else
               ((4.5,20),(24,46),(50,67),(70,77),(96,105),(109,118.31),(123.48,128)))
        for start,end in spans:
            glazed(m,(x,-start),(x,-end),0,5.09,1.67,'clear','steel',cross=1)
    for L,R in ((-13.28,-3.4),(3.4,18.1)):
        glazed(m,(L,-.12),(R,-.12),0,5.06,1.47,'clear','iron',cross=1)
        m.slab('bluebrick',L,-.2,R,.22,5.07,9.36)
    glazed(m,(-3.4,-.12),(3.4,-.12),3.54,9.38,1.6,'clear','iron',cross=2)
    m.slab('iron',-4.1,-.35,4.1,3.2,3.45,3.69)
    m.slab('step',-7,0,7,10,-.19,.015)
    # Accessible west gallery, with a break at the AV door.
    interior.studio(s)
    m.slab('ivory',-13.2,-119,-8.7,-22,4.88,5.2)
    for south,north in [(-119,-51.48),(-47.84,-22)]:
        m.rail((-8.69,south,5.2),(-8.69,north,5.2),1.11,1.58,glass=True)
    m.slab('white',-13,-83,-9.6,-55,9.23,9.54)
    m.rail((-9.62,-83,9.54),(-9.62,-55,9.54),1.10,1.4,glass=True)
    for i in range(1,12):
        y=-18-i*8.9
        m.cylinder('white',-8.94,y,.01,4.91,.21)
        m.cylinder('alum',-8.94,y,.01,.155,.246)
    # The outer reception partition has to align with the court threshold.
    for a,b in [(-39,-33.13),(-29.27,-4)]:
        m.slab('paper',-12.74,a,-11.98,b,.02,4.93)
    m.slab('paper',-12.74,-33.13,-11.98,-29.27,3.24,4.93)
    for y in (-33.13,-29.27):m.box('oak',-12.36,y,1.63,.86,.161,3.26)
    m.slab('stone',-11.8,-22,-9.5,-7,.015,1.03)
    m.slab('oak',-11.94,-22.18,-9.34,-6.81,1.03,1.12)
    # Below grade 500-seat brief. Local model uses 20 rows of 25 shells.
    hall=s.east("sunken_theatre","南雍楼 | 五百席地下报告厅",level=1)
    hall.slab("teak",-12.7,-163.95,13.,-129.7,-5.94,-5.6)
    for x in (-12.78,13.05):
        hall.box("redwood",x,-146.75,-2.5,.36,34.52,6.93)
    hall.slab("inside",-12.94,-164.,13.05,-163.8,-5.95,-.23)
    hall.slab("cedar",-11,-162.9,11,-158.25,-5.62,-5.07)
    hall.slab("paper",-8.1,-163.7,8.1,-163.61,-4.78,-.76)
    hall.slab('inside',-12.9,-129.9,-3.1,-129.7,-5.86,4.7)
    hall.slab('inside',3.1,-129.9,13.1,-129.7,-5.86,4.7)
    hall.slab('cloud',-3.1,-129.9,3.1,-129.7,3.22,4.95)
    for z in (-4,-2.02):
        for side in (-1,1):
            hall.box('brass',.11+12.48*side,-147,z,.05,29,.094)
    for j in range(20):
        z=-(j+1)*.26
        y=-129.7-(j+.5)*1.34
        hall.box('slate',.1,y,(-5.71+z)/2,24.9,1.34,z+5.71)
        for i in range(25):
            x=.14+(i-12)*.746+(-1.5 if i<8 else 1.5 if i>16 else 0)
            hall.box('iron',x,y,z+.24,.25,.28,.43)
            hall.box('winery',x,y,z+.48,.63,.53,.135)
            hall.box('rouge',x,y+.25,z+.76,.63,.118,.65)
    s.meta["sunken_seats"]=500
    s.meta["well"]=[(6,-88),(16.45,-88),(16.45,-70),(6,-70)]


def concept(s):
    """Room 13, look-through study landing, vertical link and furniture.

    The published plan fixes the position and stagger of the room. Internal
    partitions, details of the approach stair and desk arrangements are estimates.
    """
    m=s.east('north_room','南雍楼 | 东北概念教室、转角廊及楼梯')
    m.slab('step',17.85,-20.01,26.29,0,-.25,0)
    s.avoid(m,rect(22.,-10.,9.51,21))
    m.slab('walk',4.36,-20.04,17.95,-.04,4.95,5.25)
    m.slab('oak',17.95,-14.11,26.31,-.01,4.95,5.25)
    for y in (-13.55,-.61):
        m.cylinder('lightbrick',25.63,y,-.024,5.06,.35,12)
        m.cylinder('lightbrick',18.79,y,-.025,5.06,.31,12)
        m.box('steel',22.29,y,4.84,8.03,.37,.43)
    for x in (6.51,12.23,17.5):
        m.cylinder('white',x,-19.45,.002,5.11,.23,12)
    glazed(m,(18.03,-.12),(26.23,-.12),.03,4.88,1.52,'vision','steel',cross=1)
    glazed(m,(26.24,-14),(26.24,-.12),.03,4.88,1.71,'graphite','steel',cross=1)
    m.wall('bluebrick',(18.,-.12),(26.44,-.12),5.,5.93,.34)
    glazed(m,(18.01,-.13),(26.29,-.13),5.9,8.68,1.65,'sky','steel',cross=1)
    glazed(m,(26.31,-14.12),(26.31,-.1),5.27,8.69,1.72,'vision','alum',cross=1)
    for j in range(11):
        m.box("scarlet",26.55,-.29-1.34*j,7,.56,.183,3.76)
    # A shallow splayed room opens onto the gallery outside.
    for p,q in [((17.91,-13.88),(26.31,-13.88)),((17.91,-19.91),(17.91,-14.12)),
                ((13.21,-.13),(13.21,-8.57)),((13.21,-8.57),(15.56,-11.28))]:
        glazed(m,p,q,5.25,8.71,1.38,'clear','iron',cross=1)
    m.box('paper',20.72,-.46,7.01,7.48,.23,3.57)
    m.box('inside',20.98,-.615,6.97,5.11,.06,2.31)
    m.box('sky',20.98,-.671,6.97,4.97,.068,2.17)
    for j in range(4):
        for i in range(5):
            x=16.96+i*1.77
            y=-3.43-2.13*j-.093*(i-2)**2
            m.box("oak",x,y,6.047,1.62,.83,.078)
            for a in (-1,1):
                m.box("iron",x+.63*a,y,5.64,.078,.47,.77)
            m.box("redwood",x,y-.87,5.699,.61,.53,.09)
            m.box("cedar",x,y-1.014,6.02,.66,.078,.66)
            m.cylinder("charcoal",x,y-.84,5.25,5.67,.073,6)
    # East guard and open return into the ground floor.
    m.rail((4.39,-.25,5.25),(4.39,-19.97,5.25),glass=True)
    for x,X in ((4.39,6.79),(10.08,17.9)):
        m.rail((x,-19.97,5.25),(X,-19.97,5.25),glass=True)
    for x in (6.8,10.08):
        m.beam('slate',(x,-32.77,-.15),(x,-20.01,4.94),.2,.29)
        m.rail((x,-32.77,.07),(x,-20.02,5.33),1.07,1.51,glass=True)
    m.stair('oak',8.44,-32.77,.0,12.76,3.28,5.25,32,pi/2,'pearl',.33)
    for k in range(14):
        m.box("teak",4.69+k*.65,-14.38,4.853,.137,7.14,.22)
    for x in (9.9,18.8,22.9):
        m.box("light",x,-8.35,8.37,.087,9.7,.107)


def curved_stair(s):
    """A single cantilevered two-flight walk, with real treads and fascia."""
    m=s.east('atrium_stair','南雍楼 | 中庭弧形悬挑梯与栏杆')
    # Top landing is under the tall portion of the north-south section.
    def pointseg(t):
        return 9.01+1.65*sin(t*2*pi-.4), -96.9+38.4*t
    def edge(t,d,z):
        x,y=pointseg(t)
        theta=atan2(38.4,1.65*2*pi*cos(t*2*pi-.4))
        return x+d*sin(theta),y-d*cos(theta),z
    stations=[]
    count=68
    for i in range(count+1):
        if i<32:z=5.25*i/32
        elif i<38:z=5.25
        elif i<64:z=5.25+4.27*(i-38)/26
        else:z=9.52
        stations.append((i/count,z))
    for i, ((t,z),(u,Z)) in enumerate(zip(stations,stations[1:])):
        strip=[edge(t,-1.6,0)[:2],edge(t,1.6,0)[:2],edge(u,1.6,0)[:2],edge(u,-1.6,0)[:2]]
        m.prism("oak",strip,Z-.31,Z)
        m.inclined('white',strip,[z-.208,z-.208,Z-.208,Z-.208],.22)
        for d in (-1.58,1.58):
            if d>0 and (32<=i<38 or i>=64):continue
            a,b=edge(t,d,z+.43),edge(u,d,Z+.43)
            m.beam("cedar",a,b,.155,1.15)
            m.beam("oak",edge(t,d,z+1.06),edge(u,d,Z+1.06),.19,.09)
            m.beam("brass",edge(t,d*.91,z+.88),edge(u,d*.91,Z+.88),.036)
    m.slab("walk",9.67,-78.5,17.95,-76.14,4.9,5.25)
    m.slab("walk",15.35,-76.16,18.22,-72.56,4.9,5.25)
    m.slab("walk",8.17,-61.47,18.22,-58.1,9.18,9.52)
    m.slab("walk",6.05,-58.52,17.9,-56.14,9.18,9.52)
    for z, pts in ((5.25, [(11.57,-78.5),(17.95,-78.5),(17.95,-76.1)]),
                   (5.25, [(11.02,-76.14),(15.35,-76.14),(15.35,-72.56),(18.01,-72.56)]),
                   (9.52, [(9.54,-61.47),(18.07,-61.47)]),
                   (9.52, [(6.22,-58.43),(6.22,-56.14),(17.9,-56.14),(17.9,-58.14)])):
        for a,b in zip(pts,pts[1:]):
            m.rail((*a,z),(*b,z),1.06,1.4,glass=True)
    for x,z,y in [(15.59,5.25,-77.96),(7.3,9.52,-58.4)]:
        m.box("cloud",x,y,(z-.42)/2,.42,.63,z-.42)
    # A trimmed expanding landing, clearly distinct from the side staircase.
    m.box('step',8.3,-97.8,.04,5.1,1.55,.11)


def furniture(s):
    m=s.east("atrium_study","南雍楼 | 月门、格栅、座榻与阅览角",level=1)
    # Moon openings run across the near-dimensional field of view. Each
    # quadrant is tessellated to a rectangle so the circle is genuinely open.
    for y,x in [(-30.,-6.08),(-108.,-5.2)]:
        H=4.28;r=1.52;mid=1.565
        for i in range(48):
            a=2*pi*i/48;b=2*pi*(i+1)/48
            def rim(t):
                return (x+r*cos(t),mid+r*sin(t))
            def edge(t):
                k=1/max(abs(cos(t))/2.38,abs(sin(t))/1.565)
                return (x+k*cos(t),mid+k*sin(t))
            pts=[rim(a),edge(a),edge(b),rim(b)]
            m.solid("paper",[(u,Y,z) for Y in (y+.13,y-.13) for (u,z) in pts])
            m.beam('oak',(rim(a)[0],y+.15,rim(a)[1]),(rim(b)[0],y+.15,rim(b)[1]),.09,.085)
        m.box("paper",x,y,(H+3.13)/2,4.76,.26,H-3.13)
    interior.portal(s)
    for i in range(1,6):
        y=-26.1-i*12.33
        x=-3.75
        m.box('charcoal',x,y,.101,3.47,5.69,.204)
        m.box('graphite',x,y,.431,3.44,5.64,.69)
        m.box('charcoal',x,y,.863,3.37,5.6,.232)
        m.box('cloud',x,y,.969,3.64,5.87,.105)
        m.box('earth',x,y,1.026,3.41,5.58,.072)
        s.meta.setdefault('atrium_trees',[]).append((x,y,1.055))
        for j in (-1,1):
            m.box("oak",x+j*2.18,y,.46,.87,4.81,.092)
            m.box("teak",x+j*2.18,y,.205,.58,4.61,.41)
    for y in (-33.5,-47.17,-58,-107):
        for x in (-7.25,2.67):
            m.cylinder('base',x,y,0,.68,.108)
            m.cylinder('oak',x,y,.68,.755,.71,24)
            for sign in (-1,1):
                b=y+1.08*sign
                m.box("lilac",x,b,.435,.59,.52,.12)
                m.box("lilac",x,b+.24*sign,.718,.59,.105,.64)
                for a in (-1,1):
                    m.box("oak",x+a*.21,b,.22,.045,.42,.44)


def build(s):
    roof(s)
    void_and_hall(s)
    concept(s)
    curved_stair(s)
    furniture(s)
