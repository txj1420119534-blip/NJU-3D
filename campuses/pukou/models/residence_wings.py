"""Six-storey courts along Jinling Avenue. See notes/residences.md.

The origin of each wing is the centre of its projecting end wall. Local
+X points away from the street, +Y to its left. Turn the whole assembly
180 degrees on the west side, preserving face winding and mesh transforms.
"""
from contextlib import contextmanager
from math import sin,cos,pi,atan2,hypot,tau
from masonry import SchoolWalls,antenna
import dining as g
import residence as r

Q=pi/2


@contextmanager
def place(c,key,name,x,y,turn=0.,detail=0):
    p=c.part(key,name,detail)
    with p.at(*g.world(x,y,0.),g.ANGLE+turn):
        yield p


def arc(p,a,b,r0,r1,lo,hi,mat,n=28):
    """Closed plate between two concentric circular arcs, anticlockwise."""
    if not (b>a and r1>r0>0. and hi>lo):raise ValueError((a,b,r0,r1,lo,hi))
    pts=[]
    faces=[]
    for j in range(n+1):
        t=a+(b-a)*j/n
        pts.extend((k*cos(t),k*sin(t),z) for z in (lo,hi) for k in (r0,r1))
        if j==0:continue
        i=4*j-4
        faces.extend((i+u,i+v,i+w,i+l) for u,v,w,l in
                     ((0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)))
    last=n*4
    faces.extend([(0,1,3,2),(last,last+2,last+3,last+1)])
    p.add(pts,faces,mat)


def panel(p,x,z,w,h,mat="pane1",trim="pearl",frame=.047):
    p.box(x,.023,z,w,.065,h,mat)
    for u in (x-w*.5,x+w*.5):
        p.box(u,-.022,z,frame,.086,h+.035,trim)
    for b in (z-h*.5,z+h*.5):p.box(x,-.021,b,w,.092,frame,trim)


def window(p,w,h,seed,closed=False):
    """Projecting glazed return, two sliding frames and the top light.
    The cast sill also supports the side lights and the condenser rack."""
    far=w/2
    p.box(0.,-.351,.005,w+.17,.91,.134,"sandstone")
    p.box(0.,-.35,h+.043,w+.132,.884,.098,"white_tile")
    p.box(0.,-.012,h*.5,w,.062,h,"shadowline")
    for u in (-far,far):
        turn=-Q if u<0 else Q
        with p.at(u,-.351,0.,turn):
            panel(p,0.,h/2,.662,h,"pane2" if seed==1 else "pane1",frame=.087)
            p.box(0.,-.045,h-.427,.689,.076,.064,"pearl")
    t=h-.427
    n=4 if w<2.5 else 6
    spacing=w/n
    p.box(0.,-.696,h*.5,w,.032,h,"ink")
    for j in range(n):
        x=spacing*(j+.5)-far
        kind=(seed*19+j+j//2*3)%9
        colour=("pane2","pane0","pane1","pane1","bay_glass","reflect","pane3","pane0","pane2")[kind]
        p.box(x,-.738,t+.199,spacing-.012,.041,h-t-.016,"pane1" if j%2 else colour)
        if not closed and seed==2 and j==1:
            p.panel([(x-spacing*.465,-.991,.078),(x+spacing*.465,-.991,.078),
                     (x+spacing*.465,-.764,t),(x-spacing*.465,-.764,t)],colour)
            for k in (-1,1):
                u=x+k*spacing*.464
                p.tube((u,-.991,.078),(u,-.764,t),.029,"pearl",4)
            p.box(x,-.989,.083,spacing,.046,.051,"metal")
        else:
            p.box(x,-.729-.012*(j%2),.5*t,spacing-.021,.032,t-.057,colour)
            if seed==1 and j in (1,n-1):
                for k in range(5):
                    p.wall(x+spacing*(k-2)*.176,-.766,t*.5,spacing*.177,t-.086,
                           "seam" if k%2 else "pane4")
    for j in range(n+1):
        full=(j==0 or j==n or j%2==1)
        a=h if full else t
        p.box(j*spacing-far,-.776,.5*a,.075 if full else .044,.098,a,"pearl")
    for h0 in (.061,t,h):
        p.box(0.,-.777,h0,w,.113,.072,"pearl")
    if closed:
        for j in range(1,round(w/.158)):
            p.box(-far+j*.158,-.873,t*.5,.021,.023,t-.072,"gunmetal")
        for z in (.27,t-.14):p.box(0.,-.876,z,w,.031,.028,"gunmetal")


def vent(p,seed):
    p.box(0.,-.027,0.,1.42,.065,.764,"sandstone")
    for x in (-.323,.323):
        c="pane1" if seed!=0 else "pane3"
        p.box(x,-.083,0.,.576,.048,.646,c)
        if seed and x>0:
            p.panel([(x-.28,-.275,-.303),(x+.28,-.275,-.303),
                     (x+.28,-.118,.285),(x-.28,-.118,.285)],"frost")
            p.box(x,-.276,-.299,.599,.032,.041,"metal")
            for u in (x-.292,x+.292):
                p.tube((u,-.264,-.298),(u,-.118,.29),.022,"metal",5)
    p.box(0.,-.059,-.382,1.502,.192,.054,"stone")


def string(p,a,b,offset,z,colour):
    p.box(.5*(a+b),offset+.041,z,b-a,.112,.383,colour)


def facade(p,kit,i,length,h,floor,band,wall,face):
    """Six paired rooms between two half bays, with a small opening
    between neighbouring glazed projections. The sight lines at the
    corners are continuous around the full width of the sill."""
    east=i<22
    pitch=(h-floor)/6
    narrow=1.934 if east else 2.102
    wide=4.164 if east else 4.421
    edge=narrow/2+.278
    bay=(length-2*edge)/7.
    with p.at(0. if face<0 else length,face*(r.DEPTH*.5-.777),0.,0. if face<0 else pi):
        p.block(.008,length-.008,0.,.524,-.16,h,wall)
        p.block(.002,length-.002,-.092,.526,-.23,floor+.16,"sandstone")
        for j in range(8):
            x=edge+j*bay
            w=narrow if j in (0,7) else wide
            x1,x2=x-w/2,x+w/2
            typ="end" if j in (0,7) else "pair"
            p.block(x1-.042,x2+.042,-.686,.271,-.111,floor,wall)
            if j<7:
                # A recessed service riser on the less visible return.
                u=x+.5*(w*.5+bay-(narrow if j==6 else wide)*.5)
                if j in (1,3,5):
                    p.cyl(u-.966,-.127,.03,.06,h-.089,"clad",8)
                    for k in range(6):
                        p.cyl(u-.966,-.127,floor+(k+.62)*pitch,.079,.06,"rail",8)
            for k in range(6):
                s=floor+k*pitch
                kind=(i*3+j*7+k*11+face)%3
                top=s+pitch-.328
                sill=top-1.631
                p.block(x1-.042,x2+.042,-.686,.271,s,sill,wall)
                p.block(x1-.042,x2+.042,-.686,.271,top,s+pitch,wall)
                kit.repeat(p,f"{typ}_bay_{kind}_{int(k==0)}",(x,0.,sill,0.),
                           window,w,1.631,kind,k==0,detail=0)
                # A recessed dark reveal is visible behind each AC pair.
                if typ=="pair":
                    p.wall(x,-.692,(s+sill)/2,w-.582,.613,"shadowline")
                    for t in range(-6,7):
                        p.box(x+t*.216,-.712,(s+sill)/2,.036,.039,.62,"rail")
                for t in ((0,) if typ=="end" else (-1,1)):
                    kit.ac(p,x+t*(w*.5-.556),-.678,sill-.872)
                if j<7:
                    mode=int((i+k+3*j)%5==1)
                    kit.repeat(p,"hopper"+str(mode),(u,0.,top-.508,0.),vent,mode,detail=0)
                string(p,x1-.066,x2+.066,-.713,s,band)
                for a in (x1-.043,x2+.043):
                    p.box(a,-.345,s,.049,.731,.382,band)
        for k in range(6):
            string(p,0.,length,-.022,floor+k*pitch,band)
        p.box(length/2,-.34,h-.166,length+.18,1.28,.35,"white_tile")
        p.box(length/2,-.859,h-.011,length+.162,.232,.089,"weatherbar")


def drum(p,q,i,h,crown,floor,band,wall):
    """Half-round landing between the two faceted balconies. Each flight
    carries its own ribbon of short lights beneath the next floor band."""
    R=r.RADIUS
    x=R-r.TIP
    pitch=(h-floor)/6
    p.block(x,.037,-R,R,-.213,crown-.233,wall)
    with p.at(x,0.,0.):
        arc(p,Q,3*Q,.088,R,-.201,crown-.215,wall,36)
        p.cyl(0.,0.,-.213,.127,crown-.012,wall,18)
        for k in range(7):
            b=floor+(k+1)*pitch
            z=b+1.046
            if z>crown-.72:continue
            # A dark gasket around the continuous slotted openings.
            arc(p,Q-.007,3*Q+.007,R+.003,R+.038,z-.538,z+.538,"stone",30)
            arc(p,Q-.004,3*Q+.004,R+.036,R+.077,z-.466,z+.466,"pane0",30)
            for j in range(9):
                start=Q+j*pi/9
                end=start+pi/9
                arc(p,start+.031,end-.031,R+.072,R+.092,z-.438,z+.43,
                    ("pane2","pane1","pane3","pane1")[(j+3*k)%4],4)
                with p.at((R+.085)*cos(start),(R+.085)*sin(start),z,start):
                    p.box(0.,0.,0.,.14,.116,.991,"white_tile")
                    p.box(.055,.086,.011,.052,.043,.906,"metal")
            arc(p,Q,3*Q,R-.02,R+.147,z-.528,z-.46,"metal",36)
            arc(p,Q,3*Q,R-.03,R+.127,z+.458,z+.548,"stone",36)
        # The crown extends above the tiled roof. The narrowest band is
        # on the cap, quite separate from the roof coping itself.
        for t in [floor+k*pitch for k in range(7)]+[crown-.661]:
            arc(p,Q,3*Q,R-.016,R+.026,t-.192,t+.192,band,36)
            for side in (-1,1):
                p.box(-x*.5,side*(R+.005),t,-x,.049,.384,band)
        arc(p,Q,3*Q,R-.186,R+.01,crown-.31,crown,"cool_tile",36)
        arc(p,Q,3*Q,.046,R-.122,crown-.258,crown-.228,"bitumen",36)
        p.cyl(0.,0.,crown-.263,.125,.038,"bitumen",12)
        p.block(0.,-x,-R+.025,R-.025,crown-.258,crown-.226,"bitumen")
        for side in (-1,1):
            p.box(-x/2,side*(R-.082),crown-.138,-x,.169,.277,"cool_tile")
        p.box(-x-.091,0.,crown-.139,.167,2*R,.278,"cool_tile")
    for side in (-1,1):
        with p.at(-.956,side*R,0.,pi if side==1 else 0.):
            panel(p,0.,h+1.892,1.047,1.368,"pane1")
            p.box(0.,-.044,h+1.89,.052,.048,1.37,"metal")
            p.box(0.,-.038,h+2.189,1.051,.058,.053,"metal")
    if i in (20,21,23,24):
        for j in range(2):
            antenna(q,-3.1-j*2,.688*(-1)**i,crown-.23,1.312+j*.72)
        q.tube((-.71,-1.83,crown-.18),(-4.5,-1.83,crown+.147),.023,"seam",5)
    # Smaller wind-break joint at each change of substrate.
    for a in range(1,9):
        u=x*(a/9)
        for side in (-1,1):
            p.box(u,side*(R+.003),crown-1.84,.011,.014,3.44,"cool_tile")


def rails(p,a,b,z):
    x,y=a
    dx,dy=b[0]-x,b[1]-y
    w=hypot(dx,dy)
    with p.at(x,y,z,atan2(dy,dx)):
        p.box(w*.5,0.,1.059,w+.036,.063,.064,"court_railing")
        for h in (.133,.856):p.box(w*.5,0.,h,w,.043,.044,"court_railing")
        n=max(1,round(w/1.335))
        for k in range(n+1):
            p.box(k*w/n,0.,.54,.041,.048,1.067,"court_railing")
        for j in range(n):
            a,b=j*w/n,(j+1)*w/n
            for c,d in [(a,b),(b,a)]:
                p.tube((c,0.,.165),(d,0.,.828),.015,"court_railing",4)
            p.box(.5*(a+b),0.,.49,.126,.046,.122,"rust",pi/4)


def canopy(p,q,points,h,colour):
    k=points[0]
    eave=h-2.871
    p.prism(points,eave-.37,eave,"white_tile")
    p.prism(points,eave-.019,eave+.036,"metal")
    for j,(a,b) in enumerate(zip(points[1:],points[2:])):
        p.add([(*a,eave+.034),(*b,eave+.034),(*k,h)],[(0,1,2)],colour)
        if j:
            q.tube((*a,eave+.043),(*k,h+.011),.053,"tile",6)
        rise=h-eave-.034
        for i in range(1,13):
            t=i/14
            def edge(x):
                return x[0]+t*(k[0]-x[0]),x[1]+t*(k[1]-x[1]),eave+.069+t*rise
            q.tube(edge(a),edge(b),.019,"tile",4)
    for u in (points[1],points[-1]):
        p.panel([(*u,eave),(*k,eave),(*k,h-.018)] if u==points[1] else
                [(*k,eave),(*u,eave),(*k,h-.018)],"tile")


def galleries(p,q,i,side,h,floor,band,wall,opened):
    """Approximate quarter-polygon balcony, with the two piers measured
    from 3-04_l/r. The returns towards the dining forecourt are enclosed."""
    y=side*r.RADIUS
    d=h-floor
    pitch=d/6
    radius=4.287
    def bend(a,t):
        return -cos(a)*t,y+side*sin(a)*t
    def shape(t):
        pts=[bend(j*Q/3,t) for j in range(4)]
        return [(0.,y)]+(pts[::-1] if side>0 else pts)
    roof="gable_red" if i<=22 else "muted_eave"
    canopy(p,q,shape(radius),h,roof)
    ktop=h-3.239
    if opened:
        pts=shape(radius-.302)
        path=pts[1:]
        start=floor+pitch
        # Columns run from below the bottom balcony to the soffit.
        for a in (Q/3,Q*2/3):
            x,z=bend(a,radius-.70)
            p.box(x,z,(start+ktop)/2,.314,.341,ktop-start+.12,"ivory_tile",side*(Q-a))
        for k in range(1,5):
            z=floor+k*pitch
            if z+1.1>ktop:continue
            p.prism(pts,z-.21,z,band)
            p.prism(pts,z-.025,z+.027,"slate")
            for a,b in zip(path,path[1:]):rails(q,a,b,z+.029)
            with p.at(0.,y+side*.937,0.,-Q):
                p.box(0.,-.028,z+1.192,1.371,.072,2.39,"slate")
                panel(p,0.,z+1.156,1.207,2.24,"pane1")
                p.box(0.,-.045,z+1.944,1.2,.091,.065,"metal")
                p.box(0.,-.083,z+.958,.048,.078,1.813,"pearl")
                p.box(.429,-.121,z+1.11,.067,.114,.277,"rail")
    else:
        pts=shape(radius-.317)
        p.prism(pts,-.18,ktop,wall)
        for k in range(5):
            z=floor+k*pitch
            p.prism(shape(radius-.279),z-.203,z+.151,band)
            for j,(a,b) in enumerate(zip(pts[1:],pts[2:])):
                x,y0=(a[0]+b[0])*.5,(a[1]+b[1])*.5
                with p.at(x,y0,0.,atan2(b[1]-a[1],b[0]-a[0])):
                    w=1.388 if j==1 else .788
                    panel(p,0.,z+1.776,w,1.08,"pane2")
                    p.box(0.,-.067,z+1.756,.062,.047,1.104,"metal")
                    p.box(0.,-.088,z+1.236,w+.117,.186,.045,"stone")


def slope(p,q,a,b,x,y,lo,hi,colour,vents=True):
    """Pitched roof from x to y in the transverse direction. The narrow
    strip between the two pitches is walkable roofing, not a single ridge."""
    corners=[(a,x,lo),(b,x,lo),(b,y,hi),(a,y,hi)]
    if x>y:corners.reverse()
    p.add([(u,v,w+t) for t in (-.206,0.) for u,v,w in corners],
          [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],colour)
    for j in range(1,31):
        s=j/31
        z=lo+(hi-lo)*s
        q.box((a+b)*.5,x+s*(y-x),z+.006,b-a,.047,.041,"tile" if colour!="muted_eave" else "rail")
    for j in range(1,round((b-a)/1.04)):
        u=a+(b-a)*j/round((b-a)/1.04)
        q.tube((u,x,lo+.012),(u,y,hi+.012),.012,"tile",4)
    if vents:
        for j in range(7):
            u=a+(.51+j)*(b-a)/7
            v=x+.27*(y-x)
            z=lo+.27*(hi-lo)
            q.cyl(u,v,z-.104,.087,.793,"clad",8)
            q.cyl(u,v,z+.574,.11,.162,"white_tile",8)
            q.cyl(u,v,z+.74,.082,.005,"dark",8)
    for u in (a+.018,b-.018):
        p.panel([(u,x,lo-.129),(u,y,hi-.13),(u,y,lo-.129)] if (x<y)==(u<b-.3)
                else [(u,y,lo-.129),(u,y,hi-.13),(u,x,lo-.129)],"white_tile")
    p.box(.5*(a+b),y,hi-.011,b-a+.051,.161,.162,"tile")


def longroof(p,q,i,length,h,crown,band,wall):
    e=length-2.779
    shade="rose_eave" if i<=22 else "muted_eave"
    # The centre spine and the end stair are independent of the tiles.
    p.block(-.007,e+.218,-1.711,1.711,h-.246,crown-.22,wall)
    p.block(.018,e+.074,-1.658,1.658,crown-.247,crown-.179,"bitumen")
    p.box(e-.061,0.,crown-.136,.142,3.479,.29,"white_tile")
    for sign in (-1,1):
        u=sign*(r.DEPTH*.5+.119)
        t=sign*1.623
        z=h+2.523
        slope(p,q,.271,e+.287,u,t,h+.042,z,shade)
        # Fill the reveal at the verge above the sleeping quarters.
        p.block(.093,e+.11,min(t,u),max(t,u),h-.211,h+.025,"white_tile")
        p.box(e/2,sign*1.69,crown-.147,e+.101,.166,.304,"cool_tile")
        for j in range(12):
            with p.at((j+.49)*e/12,sign*1.728,0.,pi if sign==1 else 0.):
                p.wall(0.,-.017,z+.553,1.126,.17,"shadowline")
                for k in range(4):p.wall(k*.283-.415,-.022,z+.548,.049,.174,"metal")
        # The smaller stair landing has a square return at the far end.
        p.block(e,length+.362,min(.62*sign,u*.879),max(.62*sign,u*.879),h-.366,h+2.443,wall)
        p.box(e+1.597,sign*4.738,h+2.477,3.199,7.338,.154,"membrane")
        for x in (e+.062,length+.271):
            p.box(x,sign*4.5,h+2.578,.156,7.978,.247,"stone")
        with p.at(e+1.573,sign*8.213,0.,pi if sign==1 else 0.):
            panel(p,0.,h+1.293,1.136,1.009,"pane1")
            p.box(0.,-.022,h+1.293,.074,.115,1.026,"metal")
            p.box(0.,-.117,h+2.19,3.187,.123,.334,band)
            p.box(0.,-.081,h+2.494,3.196,.307,.367,"white_tile")
        # The dark joints are placed along the narrow drainage valley.
        for j in range(1,int(length/3.74)):
            q.box(j*3.74,sign*.852,crown-.171,.029,1.578,.026,"seam")
    p.block(e+.003,length+.661,-1.42,1.42,h-.074,h+2.585,"white_tile")
    if i==23:
        for j in range(2):
            antenna(q,e-4.682+j*1.4,0.,crown-.21,2.591+1.02*j)


def endwall(p,q,i,length,h,floor,band,wall):
    f=(h-floor)/6
    with p.at(length,0.,0.,Q):
        p.block(-8.394,8.394,0.,.451,-.238,h,wall)
        p.block(-1.743,1.743,-.603,.324,-.211,h+2.291,"cool_tile")
        for j in range(6):
            z=floor+j*f
            string(p,-8.405,8.405,-.041,z,band)
            string(p,-1.747,1.747,-.637,z,band)
            for t in (-1,1):
                panel(p,5.36*t,z+1.725,1.746,1.301,"pane2","metal")
                p.box(5.36*t,-.028,z+1.727,.052,.072,1.29,"pearl")
            with p.at(0.,-.668):
                panel(p,0.,z+2.31,1.573,1.022,"pane1")
                for x in (-.397,0.,.397):
                    p.box(x,-.06,z+2.288,.041,.043,1.04,"metal")
        for x in (-3.879,3.902):
            p.cyl(x,-.11,-.13,.072,h+.531,"stone",8)
            for j in range(6):
                p.cyl(x,-.11,j*f+floor+.694,.092,.076,"rail",8)
    with p.at(0.,0.,0.,-Q),q.at(0.,0.,0.,-Q):
        p.block(-8.481,8.481,0.,.361,-.23,h,wall)
        p.box(0.,-.064,(floor-.031)*.5,16.961,.157,floor+.245,"sandstone")
        for k in range(6):
            string(p,-8.494,8.494,-.026,floor+k*f,band)
        # The sloping stringcourse follows the edge of the stepped gable.
        for side in (-1,1):
            x=side*r.RADIUS
            t=8.475*side
            verts=[(x,h-.047),(t,h-.047),(x,h+3.402)]
            if side==-1:verts.reverse()
            p.add([(u,v,w) for u in (-.029,.308) for v,w in verts],
                  [(0,2,1),(3,4,5),(1,2,5,4),(2,0,3,5),(0,1,4,3)],wall)
            p.box((x+t)/2,-.055,h+.013,abs(t-x),.079,.372,band)
            q.box(side*6.545,-.089,h/2,.076,.099,h+.012,"stone")
            q.tube((side*6.545,-.102,h),(side*8.612,-.107,h+.066),.047,"rail",6)


def wing(c,key,i,site=None):
    x,y,h,s,crown,length,depth=r.wing(i)
    floor=(r.GRADE_W+9*r.RISE_W if i>=22 else r.GRADE_E+6*r.RISE_E)
    kit=SchoolWalls(c,key)
    turn=0. if s>0 else pi
    band="claret_band" if i>=22 else "rose_band"
    wall="facade_grey" if i>=22 else "ivory_tile"
    def part(label,n=0):return place(c,key,label,x,y,turn,n)
    with part("sleeping_wings") as p:
        for side in (-1,1):facade(p,kit,i,length,h,floor,band,wall,side)
        p.block(.107,length-.106,-8.197,8.197,-.186,floor+.054,"sandstone")
        p.block(.078,length-.109,-8.415,8.415,h-.318,h+.005,"porcelain")
    with part("end_walls") as p,part("leader",1) as q:
        endwall(p,q,i,length,h,floor,band,wall)
    with part("tower") as p,part("crown",1) as q:
        drum(p,q,i,h,crown,floor,band,wall)
    with part("pitched_roof") as p,part("battens",1) as q:
        longroof(p,q,i,length,h,crown,band,wall)
    with part("galleries") as p,part("balustrades",1) as q:
        for t in (-1,1):
            other=i if s*t>0 else i-1
            galleries(p,q,i,t,h,floor,band,wall,other in r.PAIRS)
    c.obstacle(key,*g.world(x+s*(length+.44)*.5,y),length+.89,depth+.132,g.Z-.26,h+.422,g.ANGLE)
    c.obstacle(key,*g.world(x-s*r.TIP*.5,y),r.TIP+.087,2*r.RADIUS+.16,
               g.Z-.26,crown+.42,g.ANGLE)
    if site:
        site.free(*g.world(x+s*(length-r.TIP)/2,y),length+r.TIP+1.9,depth+2.6,g.ANGLE)
    return kit


def blue_bay(p,pitch,w,style):
    """The alternate return has an exposed plant grille and a single
    central mullion. It has no projecting white box or curved tower."""
    dx=w-.373
    h=pitch-.668
    n=3 if style==1 else 4
    centre=.669+h*.49
    p.box(0.,.199,centre,w-.208,.148,h,"shadowline")
    for j in range(n):
        x=dx*((j+.5)/n-.5)
        k=(j+style)%5
        p.box(x,-.187,.66+.497*h,dx/n-.014,.051,h-.016,
              ("bay_glass","pane1","pane2","sky_glass","pane3")[k])
        p.box(x,-.211,.66+h*.863,dx/n-.01,.031,h*.26,"pane1" if k<3 else "bay_glass")
        if style==2 and j==n-1:
            for j0 in range(6):
                p.wall(x+dx/n*(j0-2.5)*.144,-.232,centre,dx/n*.143,h*.66,
                       "clad" if j0%2 else "pane4")
    for j in range(n+1):
        x=dx*(j/n-.5)
        p.box(x,-.249,centre,.047 if j%2 else .082,.151,h+.046,"dove")
    for z in (.682,.669+h*.361,.669+h*.737,pitch-.028):
        p.box(0.,-.252,z,dx+.061,.175,.054,"dove")
    p.box(0.,-.181,.32,w,.317,.684,"pale_band")
    p.box(0.,-.342,.687,w,.068,.055,"seam")
    if style in (1,3):
        p.box(-dx*.393,-.367,.5*pitch,.656,.091,pitch,"gunmetal")
        for j in range(16):
            p.box(-dx*.394,-.418,(j+.5)*pitch/16,.65,.055,.039,"rail")


def endhouse(c,key,site=None):
    east,south,L,depth,h,top,split,drop,bias,fall=r.END25
    center=east-L/2
    yc=south+depth/2
    floor=.981
    pitch=(h-floor)/6
    kit=SchoolWalls(c,key)
    def part(name,n=0):return place(c,key,name,center,yc,0.,n)
    w=L/18
    with part("wall_25") as p,part("roof_25") as f,part("battens_25",1) as q:
        p.block(-L/2,L/2,-depth/2+.174,depth/2-.382,-.21,floor,"stone")
        p.block(-L/2,L/2,-depth/2+.865,depth/2-.859,floor,h,"facade_grey")
        for side in (-1,1):
            lo=h-(fall if side>0 else 0.)
            high=top-(drop if side>0 else 0.)
            a=bias+side*split*.5
            b=side*(depth*.5+.024)
            slope(f,q,-L/2-.058,L/2+.058,b,a,lo,high,"gable_red",False)
            with p.at(0.,side*(depth/2-.399),0.,pi if side==1 else 0.):
                p.box(0.,-.026,h-.24,L+.019,.805,.51,"cool_tile")
                for k in range(19):
                    x=w*(k-9)
                    p.box(x,.191,(h+floor)*.5,.414,1.278,h-floor,"facade_grey")
                    if k==18:continue
                    for j in range(6):
                        style=(j//2+(3 if k%2 else 1)+k)%4
                        z=floor+j*pitch
                        kit.repeat(p,"blue_panel_"+str(style),(x+w/2,0.,z,0.),
                                   blue_bay,pitch,w,style,detail=0)
                        if k%3==2:
                            kit.ac(p,x+w*.264,-.323,z+.146)
                for j in range(7):
                    p.box(0.,.225,floor+j*pitch-.057,L,.752,.172,"concrete")
            # Split the stair spine at the two ridge heights.
            f.box(0.,a,high-.934,L,.213,1.88,"cool_tile")
        f.block(-L*.5,L*.5,bias-split/2,bias+split/2,h-.16,h+.045,"membrane")
        for t in (-1,1):
            with p.at(t*L*.5,0.,0.,t*Q):
                p.block(-depth/2,depth/2,0.,.278,floor,h,"facade_grey")
                for j in range(6):
                    z=floor+j*pitch
                    p.box(t*(bias-1.228),-.284,z+1.809,2.382,.589,2.224,"gunmetal")
                    for k in range(3):
                        with p.at(t*(bias-1.228)+(k-1)*.735,-.582):
                            panel(p,0.,z+1.804,.703,1.986,"bay_glass","gunmetal")
                    p.box(t*(bias-1.229),-.63,z+1.271,2.277,.094,.071,"gunmetal")
                    panel(p,t*4.27,z+1.83,.691,1.69,"pane1","stone")
                p.box(t*bias,.01,h+.663,split,.185,1.384,"cool_tile")
    c.obstacle(key,*g.world(center,yc),L+1.4,depth+1.32,g.Z-.19,h+.314,g.ANGLE)
    if site:site.free(*g.world(center,yc),L+3,depth+3,g.ANGLE)
