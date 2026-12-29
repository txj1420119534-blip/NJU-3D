"""East 400 m oval and track-side facilities.

The 9 stripe centres are an explicit export feature in lane_stripes.
North-curve foreground follows V127. M1 and M2 guide the ancillary pads.
The staggered markers, drains, seats and masts are adjustable estimates.
"""
from math import pi,cos,sin
from geometry import arc,rect
from lane_frame import field

SEMI=42.195
RIM=46.734
INNER=36.5
SEGMENTS=192
LEVEL=-.04
WEST=-46.773


def oval_loop(radius):
    a=arc(0,SEMI,radius,radius,0,pi,SEGMENTS)
    b=arc(0,-SEMI,radius,radius,pi,2*pi,SEGMENTS)
    return a+b


def ribbon(m,mat,r,R,h):
    a,b=oval_loop(r),oval_loop(R)
    for i in range(len(a)):
        j=(i+1)%len(a)
        m.poly(mat,[(*p,h) for p in (b[i],b[j],a[j],a[i])])


def oval(s,p):
    p.prism('lane_blue',oval_loop(RIM),-.157,LEVEL)
    p.prism('infield',oval_loop(INNER),-.049,-.038)
    m=field(s,'stripes','八道环跑 · 九条白线')
    for i in range(9):
        r=INNER+1.22*i
        ribbon(m,'line',r,r+.05,-.032)
    q=field(s,'drain','内外沿与排水缝',level=1)
    ribbon(q,'denim',46.327,46.691,-.038)
    ribbon(q,'anodized',46.348,46.363,-.036)
    ribbon(q,'greyblue',46.682,46.728,-.037)
    ribbon(q,'pearl',36.419,36.49,-.033)
    for side in (-1,1):
        for i in range(173):
            a=(i+.5)*pi/173
            if side<0:a+=pi
            q.box('iron',46.532*cos(a),side*SEMI+46.532*sin(a),-.038,
                  .286,.026,.009,a)
        for i in range(80):
            q.box('iron',side*46.533,-SEMI+(i+.5)*SEMI/40.,-.038,.278,.026,.009)
    # Extended straights beside the western side of the field. Their
    # upper surface sits below the curve, avoiding coincident faces.
    a=field(s,'sprint','西侧直道与预备带')
    for side,tail in [(-1,63.151),(1,70.742)]:
        d=side*SEMI
        D=side*tail
        a.slab('lane_blue',WEST,d,-36.476,D,-.159,LEVEL-.002)
        # Straight running lines overlap the bend at either end.
        for i in range(9):
            x=-36.525-i*1.22
            a.slab('line',x-.025,d,x+.025,D,-.042,-.0304)
    for y in (-60.51,-51.608,48.392,58.392,68.52):
        a.box('line',-41.414,y,-.034,9.812,.05,.008)
    relay(s)
    events(s)


def relay(s):
    m=field(s,'relay','接力、起跑与号码',level=1)
    for i in range(8):
        r=37.11+i*1.22
        a=(2*pi*max(0.,i*1.22-.1))/(r-.51)
        # One start bar per lane, staggered after the common tangent.
        m.box('line',r*cos(a),SEMI+r*sin(a),-.032,1.205,.067,.01,a)
        for u in (-.48,.48):
            m.box('line',(r+u)*cos(a)+.112*sin(a),SEMI+(r+u)*sin(a)-.112*cos(a),
                  -.032,.046,.251,.01,a)
        for j,b in enumerate((.217,.714,2.188,3.608,5.315)):
            t=b+.202*i
            Y=SEMI if sin(t)>0 else -SEMI
            v=(-1)**(i+j)
            x,y=r*cos(t),Y+r*sin(t)
            m.box('amber' if j in (0,4) else 'line',x,y,-.031,.95,.032,.012,t)
            m.poly('ochre',[(x+v*u*cos(t)-w*sin(t),y+v*u*sin(t)+w*cos(t),-.023)
                              for u,w in ((.286,-.098),(.587,0.),(.286,.098))][::v])
        for x,y in [(r,SEMI-1.49),(-r,57.017)]:digit(m,x,y,i+1)
    # Back-projected stagger, independent of the fitted longitudinal stripes.
    pts=[(36.428,44.148),(38.23,44.91),(39.758,45.682),(40.963,46.286),
         (42.253,47.027),(43.326,47.71),(44.534,48.734),(45.623,49.806)]
    m.path('line',pts,.05,.012,-.023)
    m.wall('ochre',(44.067,51.16),(45.19,51.383),-.041,-.022,.052)
    m.poly('amber',[(45.04,51.275,-.021),(45.244,51.398,-.021),(45.018,51.472,-.021)])
    m.wall('ochre',(42.356,47.072),(43.804,47.249),-.041,-.022,.052)


def digit(m,x,y,k):
    bars=['bc','abdeg','abcdg','bcfg','acdfg','acdefg','abc','abcdefg'][k-1]
    for key,u,v in [('a',0,.532),('b',.174,.271),('c',.174,-.271),('d',0,-.532),
                    ('e',-.174,-.271),('f',-.174,.271),('g',0,.0)]:
        if key not in bars:continue
        w,h=(.351,.059) if not u else (.049,.518)
        m.box('line',x+u,y+v,-.032,w,h,.011)


def events(s):
    m=field(s,'events','北端助跑带、沙坑和南端投掷区')
    for x,y in ((-19.3,62.35),(19.3,62.35),(-21.21,56.638),(21.21,56.638)):
        side=1 if x>0 else -1
        m.box('alum',x,y,-.036,6.23,2.84,.014)
        m.box('paper',x,y,-.032,5.951,2.612,.014)
        m.box('sand',x,y,-.03,5.789,2.507,.018)
        m.box('line',x-side*4.55,y,-.034,.235,1.255,.012)
        for i in (-1,1):
            m.box('line',x/2-side*1.53,y+.61*i,-.035,abs(x)-3.116,.054,.014)
    # Blue apron under the north end of the track, beside the tree bed.
    a=field(s,'apron','东侧蓝色辅助场地')
    a.prism('infield',[(33.813,64.728),(49.89,67.554),(49.89,78.551),
                        (32.154,77.385)],-.164,-.047)
    s.avoid(a,rect(41.02,71.59,18.06,14.94))
    for j,d in enumerate((64.5,69.5,74.5)):
        m.box('line',0,-d,-.035,3.42+.75*j,.042,.013)
    for side in (-1,1):
        m.wall('line',(0.,-72.549),(side*25.252,-54.901),-.041,-.029,.052)
    for i in range(3):
        points=arc(0,-72.549,12.+i*5.,12.+i*5.,.609,pi-.609,36)
        m.path('line',points,.048,.009,-.03)
    m.cylinder('alabaster',0.,-72.549,-.051,-.033,1.297,32)
    m.circlewall('line',0.,-72.549,1.258,1.258,.061,-.04,-.023,n=32)


def trackside(s,park):
    import lane_side
    lane_side.build(s,park)
