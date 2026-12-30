"""Twin ground-floor rooms in Nanyong, in the wing coordinate frame.

Plan stations are estimates from the published first floor A29. The drawing
distinguishes three seating sectors. Stage, pitch and fit-out are inferred.
"""
from math import cos,sin,pi
from geometry import AXIS,wing
from link_frame import point


def views(s):
    for key,label,p,q,lens in [
        ('OvalRear','山侧南厅 · 后排',(-64.153,-86.72,3.47),(-52.931,-88.23,2.407),16.684),
        ('OvalBoard','山侧南厅 · 从讲台看座席',(-53.38,-88.58,2.14),(-63.458,-88.17,2.06),14.116),
        ('OvalWest','山侧北厅 · 阶梯与排桌',(-59.928,-31.33,3.06),(-56.39,-21.94,2.23),16.122),
        ('OvalLamp','山侧北厅 · 弧壁与天窗',(-52.72,-19.615,2.02),(-60.434,-25.475,3.173),16.32),
        ('OvalIn','山侧南厅 · 双侧入口',(-51.169,-80.75,1.64),(-58.72,-85.52,2.16),16.34),
        ('OvalGlass','山侧南厅 · 折窗内侧',(-67.081,-78.81,1.69),(-68.93,-91.279,1.93),17.88),
        ('OvalRidge','山侧南厅 · 屋顶花园',(-62.11,-65.86,6.87),(-57.83,-90.01,6.47),20.577),
        ('OvalHigh','山侧两厅 · 屋顶采光',(-90.76,-104.27,57.27),(-56.83,-54.65,5.62),26.45)]:
        s.camera(key,label,point(*p),point(*q),lens)

# Centre of curvature lies east of the projection wall. Both side aisles
# open out toward the back of the fan. Positive angles face the north door.
SHIFT=12.366785
FRONT=SHIFT+4.075
ROWS=8
PITCH=1.018
RISE=.226
BASE=.049
LINE=.232953
HALF=.034
END=.426
OFFSETS=(.042760,-.393970)
KEYS=('oval_north_seats','oval_south_seats')
AREAS=((-END,-LINE-HALF),(-LINE+HALF,LINE-HALF),(LINE+HALF,END))


def centre(room):
    from mountain import ROOMS
    return room[1]+OFFSETS[ROOMS.index(room)]


def point_at(room,r,a,z):
    x,y,rx,_=room
    return (x+rx+SHIFT-r*cos(a),centre(room)+r*sin(a),z)


def perch(room,j):
    x,y,rx,ry=room
    return (x+rx-1.311,y,j)


def blocks(room):
    """Each item is a placed seat with the two edges of its writing ledge."""
    for row in range(ROWS):
        r=FRONT+PITCH*(row+.627)
        for group,(l,h) in enumerate(AREAS):
            n=int(((h-l)*r-.158)/.651)
            for i in range(n):
                # Leave two wheelchair bays next to the front radial aisles.
                if group==1 and row==0 and (i<2 or i>=n-2):continue
                q=(h-l)/n
                t=l+(i+.5)*q
                yield row,group,i,n,r,t,q


def fan(s,m,room,index):
    from southwest import chair
    x,y,rx,ry=room
    y=centre(room)
    focus=x+rx+SHIFT
    def arc(mat,r,R,lo,hi,z,Z):
        n=max(3,round(R*(hi-lo)/.419))
        m.circlewall(mat,focus,y,R,R,R-r,z,Z,pi-hi,pi-lo,n)
    for j in range(ROWS):
        r=FRONT+j*PITCH
        top=BASE+j*RISE
        for l,h in AREAS:
            arc('oak',r,r+PITCH,l,h,.019,top)
            if j:
                arc('teak',r-.031,r,l,h,top-RISE,top)
                arc('brass',r-.013,r+.033,l,h,top-.021,top+.003)
        for a in (-LINE,LINE):
            for half in (0,1):
                u=r+half*PITCH*.5
                step=top-(1-half)*RISE*.5*int(j>0)
                arc('grey_tile',u,u+PITCH*.5,a-HALF,a+HALF,.02,step)
                if j:
                    arc('alum',u,u+.058,a-HALF,a+HALF,step-.022,step+.004)
                    for b in (-1,1):
                        t=a+b*HALF
                        X,Y,_=point_at(room,u+.109,t,step)
                        m.box('light',X,Y,step-.062,.175,.024,.018,-t)
    # Guard the exposed ends of the upper seating, leaving both entrances clear.
    for side in (-1,1):
        a=side*END
        for j in range(1,ROWS):
            u=FRONT+j*PITCH+.023;v=u+PITCH
            z=BASE+j*RISE
            A=point_at(room,u,a,z)
            B=point_at(room,v,a,z)
            m.tube('iron',A,(*A[:2],z+.91),.022,.022,7)
            m.tube('oak',(*A[:2],z+.91),(*B[:2],z+.91+RISE),.037,.037,8)
            if j==ROWS-1:m.tube('iron',B,(*B[:2],z+.91+RISE),.022,.022,7)
    r=FRONT+ROWS*PITCH
    z=BASE+(ROWS-1)*RISE
    arc('teak',r,r+.103,-END,END,.026,z+.264)
    for j in range(37):
        a=END*(j/18-1.)
        p=point_at(room,r,a,z+.261)
        if j%3==0:m.tube('iron',p,(*p[:2],z+1.074),.019,.019,7)
        if j:
            m.tube('oak',(*b[:2],z+1.074),(*p[:2],z+1.074),.036,.036,8)
            m.beam('iron',(*b[:2],z+.71),(*p[:2],z+.71),.033,.035)
        b=p
    seats=chair(s,KEYS[index],('临山北厅','临山南厅')[index]+' | 排椅',.57)
    counts=[0]*ROWS
    for row,g,i,n,r,t,q in blocks(room):
        z=BASE+row*RISE
        X,Y,_=point_at(room,r,t,z)
        seats.add(*wing(X,Y),z,AXIS-t)
        counts[row]+=1
        a,b=t-q*.481,t+q*.481
        def at(d,k):return point_at(room,r-d,k,z)[:2]
        m.prism('teak',[at(.227,a),at(.544,a),at(.544,b),at(.227,b)],z+.737,z+.786)
        m.wall('cedar',at(.229,a),at(.229,b),z+.734,z+.777,.019)
        m.wall('iron',at(.475,a),at(.475,b),z+.431,z+.722,.021)
        m.box('gunmetal',*at(.448,t),z+.384,.147,.05,.731,-t)
        if (row*11+g*3+i*7)%17==3:
            m.box('paper',*at(.383,t),z+.797,.243,.384,.019,-t+.042)
    return counts


def front(m,room):
    """Level timber stage and screen. A low console on the south side."""
    x,y,rx,ry=room
    face=x+rx
    def at(t,u,z,w,d,h,c):
        m.box(c,face-t,y+u,z,w,d,h)
    at(1.04,0,3.286,.217,9.904,6.478,'charcoal')
    at(1.179,0,3.296,.116,8.91,3.856,'ivory')
    at(1.141,0,5.796,.093,9.61,.519,'gunmetal')
    for k in range(63):
        at(1.14,-4.696+.1515*k,.69,.052,.063,1.27,'teak')
    for d in (-1.,1.):
        at(1.246,d*4.54,3.296,.192,.091,4.108,'steel')
        at(1.248,d*4.78,3.296,.184,.316,3.93,'teak')
        at(1.321,d*4.78,3.42,.095,.233,1.46,'charcoal')
    for z in (1.318,5.274):
        at(1.219,0,z,.17,9.07,.115,'iron')
        at(1.233,0,z,.202,8.912,.022,'alum')
    at(1.306,0,5.551,.049,8.9,.039,'light')
    # The dais follows the first entrance landing with a shallow joint.
    at(2.071,0,.02,2.087,9.2,.074,'oak')
    at(3.104,0,.047,.033,9.19,.023,'brass')
    t=1.845
    at(t,-3.285,.147,.515,1.333,.145,'iron')
    at(t,-3.285,.622,.376,1.178,.845,'teak')
    at(t+.205,-3.285,.66,.045,1.03,.593,'cedar')
    at(t,-3.285,1.071,.661,1.456,.09,'oak')
    X=face-t
    m.beam('iron',(X-.034,y-3.74,1.118),(X+.098,y-3.66,1.392),.022)
    m.beam('iron',(X+.098,y-3.66,1.392),(X+.145,y-3.597,1.427),.049)
    m.beam('gunmetal',(X+.175,y-3.204,1.138),(X-.031,y-3.204,1.33),.449,.04)
    for d in (1,-1):
        m.box('base',face-1.019,y+d*6.59,1.04,.121,.228,.369)
        m.box('light',face-1.104,y+d*6.59,1.102,.051,.163,.038)


def lining(m,room):
    """Faceted timber backing and suspended acoustic bands under a central light."""
    x,y,rx,ry=room
    def at(a,d):
        return (x+(rx-d)*cos(a),y+(ry-d)*sin(a))
    # Stop above the lintels at each entrance. The two upper lips wrap
    # all the way around the oval.
    for z,h,tint,d in [(3.297,.127,'oak',.306),(4.416,.061,'light',.372),
                       (4.482,.146,'teak',.329),(5.755,.341,'inside',.323)]:
        m.circlewall(tint,x,y,rx-.222,ry-.222,d-.154,z,z+h,n=84)
    # Keep the maximum thickness outside the 1.6 m high rear plinth.
    count=64
    for j in range(count):
        a=.737+j*(2*pi-1.474)/count
        b=.737+(j+1)*(2*pi-1.474)/count
        A,B=at(a,.245),at(b,.245)
        m.wall('teak' if j%9 in (0,6) else 'oak',A,B,.029,1.037,.054)
        m.wall('charcoal',A,B,1.024,1.092,.102)
        m.wall('inside' if j%7 else 'ivory',A,B,1.091,3.298,.053)
        m.wall('teak' if j%4==1 else 'oak',A,B,3.39,4.437,.074)
        m.wall('coalbrick',A,B,4.57,5.77,.071)
        m.wall('gunmetal',A,B,5.758,6.654,.069)
        m.box('teak',*at(a,.301),2.396,.098,.06,4.589,a)
        if j%3==1:
            for k in range(1,6):
                t=a+(b-a)*k/6.
                m.box('cedar',*at(t,.301),3.901,.087,.025,.964,t)
        if j in (6,16,26,38,48,57):
            m.box('brass',*at(a,.349),3.529,.17,.171,.742,a)
            m.box('light',*at(a,.428),3.529,.078,.142,.626,a)
    # Separate ring baffles leave an aperture aligned to the two roof trusses.
    for j in range(4):
        X,Y=rx-.192-j*.79,ry-.204-j*1.414
        top=6.168+j*.132
        t=.994 if j<3 else .76
        m.circlewall('inside',x,y,X,Y,t,top-.165,top,n=72)
        m.circlewall('teak',x,y,X-t+.089,Y-t+.089,.109,top-.206,top+.067,n=72)
        m.circlewall('light',x,y,X-t-.024,Y-t-.024,.057,top-.108,top-.062,n=72)
        for k in range(16):
            a=k*pi/8
            p=(x+(X-.449)*cos(a),y+(Y-.495)*sin(a))
            m.cylinder('graphite',*p,top-.233,top-.159,.156,12)
            m.cylinder('light',*p,top-.238,top-.231,.108,12)
    for z in (-1,1):
        # Small twin projectors, suspended to either side of the centre.
        m.cylinder('charcoal',x-2.691,y+z*2.9,5.424,6.646,.043,7)
        m.box('alloy',x-2.691,y+z*2.9,5.358,.421,.521,.166)
        m.box('iron',x-2.463,y+z*2.813,5.358,.068,.151,.139)
        m.box('vision',x-2.421,y+z*2.813,5.358,.042,.128,.119)


def fitout(s,m,room,index):
    front(m,room)
    lining(m,room)
    if index==1:
        import tongue
        tongue.return_end(m)
    return fan(s,m,room,index)
