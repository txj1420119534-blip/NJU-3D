"""The two green shoulders on the stair beside the former seventh canteen."""
from math import sin,cos,tau,atan2,hypot
from random import Random
import numpy as np
import seven_rise as r
from seven_rise import point,local,PAD,END,BASE,GO,TOP,WIDTH,YAW,STEP_GROUP as KEY

HALF=WIDTH*.5
SHADE="sevenTrees"


def shoulder(s,t,side,reach):
    x,y=point(t,side*(HALF+reach))
    h=s.z(x,y)
    # Piecewise continuous edge against the steps. Backfill the taper
    # with grass as it approaches the native campus terrain.
    e=min(END,max(0.,t))
    v=max(0.,min(1.,(t+.296)/1.497,(PAD+6.-t)/4.69))
    f=np.interp(e,[0.,10*GO,10*GO+r.FLAT,20*GO+r.FLAT,
                   20*GO+2*r.FLAT,END],BASE+r.UP*np.array([0.,10.5,11.,21.5,22.,32.5]))
    high=s.z(*point(t,side*HALF))
    width=2.897 if side<0 else 3.391
    g=1.-max(.0,min(1.,reach/width))
    z=h+g*(v*max(0.,f-high-.165)+.108*g-.126)
    # Low, soft shoulders at the top crossing, easing onto grass clear
    # of the transverse stone band. Keep the lower retaining edge visible.
    if t>=END-.73:
        b=np.clip((t-PAD)/(r.SEAM-PAD),0.,1.)
        level=TOP+b*(high+.089-TOP)
        ease=max(0.,min(1.,(t-END+.73)/1.072,(r.MEET-3.08-t)/2.47))
        z+=ease*(h-.045+max(0.,level-h+.012)*g-z)
    return x,y,z


def shoulders(c,s):
    p=c.part(KEY,"banks")
    for side in (-1,1):
        for i in range(53):
            a,b=[-.439+u*(PAD+6.771)/53. for u in (i,i+1)]
            for j,(u,v) in enumerate(zip((-.044,.41,1.,1.68,2.53),(.41,1.,1.68,2.53,3.51))):
                pts=[shoulder(s,t,side,w) for t,w in ((a,u),(b,u),(b,v),(a,v))]
                p.panel(pts if side>0 else pts[::-1],"soil" if side>0 and j==0 and a<END else "turf0" if side<0 else "turf1")


def lamps(c,s):
    p=c.part(KEY,"fan_lamp")
    p.cyl(0.,0.,-.372,.147,.562,"gunmetal",10)
    p.frustum(0.,0.,.156,.138,.061,.482,"iron",10)
    p.frustum(0.,0.,.628,.061,.041,3.027,"rail",9)
    p.frustum(0.,0.,3.64,.076,.148,.085,"iron",9)
    p.frustum(0.,0.,3.717,.111,.359,.314,"beam",13)
    p.frustum(0.,0.,4.027,.398,.39,.036,"gunmetal",13)
    p.frustum(0.,0.,4.063,.376,.031,.083,"rail",13)
    for j in range(5):
        t=tau*j/5
        p.tube((.109*cos(t),.109*sin(t),3.677),(.372*cos(t),.372*sin(t),4.041),.014,"rail",5)
    for x,y in [(-415.027,-171.112),(-414.82,-151.952),point(10.743,-2.776),
                point(19.576,-2.487),(-411.617,-184.964),(-456.314,-201.371)]:
        t,w=local(x,y)
        z=s.z(x,y)
        if 0<t<PAD+6.:z=max(z,side_height(s,t,w),shoulder(s,t,1 if w>0 else -1,abs(w)-HALF)[2])
        c.instance(p,x,y,z)
        c.obstacle(KEY,x,y,.278,.278,z-.131,4.233)


# Centres from 2-17_d intersected with the new hillside. The colours
# refer to the south view. Their order and exact diameters are estimates.
RINGS=[(-411.43,-161.49,"ivory"),(-407.99,-162.42,"court_yellow"),
       (-405.35,-160.09,"cyan_pottery"),(-402.52,-158.97,"ivory"),
       (-400.37,-158.03,"cyan_pottery"),(-401.58,-156.97,"red_lacquer"),
       (-401.92,-155.37,"cyan_pottery"),(-400.25,-155.63,"court_yellow"),
       (-402.467,-157.401,"cyan_pottery")]


def tyres(c,s):
    p=c.part(KEY,"rings",1)
    for i,(x,y,colour) in enumerate(RINGS):
        z=s.z(x,y)
        # Rotate the section onto the slope before revolving it.
        dx=(s.z(x+.26,y)-s.z(x-.26,y))/.52
        dy=(s.z(x,y+.26)-s.z(x,y-.26))/.52
        u=np.array([1.,0.,dx])
        u/=np.linalg.norm(u)
        w=np.array([-dx,-dy,1.])
        w/=np.linalg.norm(w)
        v=np.cross(w,u)
        def band(radius,h):
            return [(radius*(np.cos(a)*u+np.sin(a)*v)+h*w+[x,y,z]).tolist()
                    for a in np.arange(20)*tau/20]
        section=[(.203,-.13),(.286,-.142),(.315,-.061),(.315,.048),
                 (.284,.082),(.231,.088),(.197,.073),(.182,.04),(.176,-.125)]
        for j,(lo,hi) in enumerate(zip(section,section[1:])):
            mat=colour if 2<=j<=6 else "tread"
            p.add(band(*lo)+band(*hi),[(a,(a+1)%20,(a+1)%20+20,a+20) for a in range(20)],mat)
        p.panel(band(.184,.014),"soil")


def side_height(s,t,d):
    """Short natural fall on either side of the transverse slabs."""
    reach=abs(d)-HALF
    end=r.SIDE[int(d>0.)]-HALF
    x,y=point(t,d)
    base=s.z(x,y)
    if not (.0<=reach<=end):return base-.095
    a=min(1.,max(0.,(t-r.CROSS_MIN+1.697)/1.697),max(0.,(r.CROSS_MAX+1.829-t)/1.829))
    h=base-.075
    if a<=0:return h
    level=TOP+(base+.094-TOP)*reach/end
    return h+a*a*(3.-2.*a)*(level-.049-h)


def flanks(c,s):
    p=c.part(KEY,"flanks")
    xx=[*np.linspace(r.CROSS_MIN-1.697,r.CROSS_MIN,6),r.CROSS_MAX,
        *np.linspace(r.CROSS_MAX+.305,r.CROSS_MAX+1.829,6)]
    for k,end in enumerate(r.SIDE):
        sign=(-1.,1.)[k]
        vv=sign*np.linspace(HALF,end,32)
        for a,t in zip(xx,xx[1:]):
            for u,v in zip(vv,vv[1:]):
                q=[(*point(x,d),side_height(s,x,d)) for x,d in ((a,u),(t,u),(t,v),(a,v))]
                p.panel(q if k else q[::-1],"turf1" if k else "turf0")

def ridge(s,a,d):
    """Rough soil bank. Blend back into the slope on all four sides."""
    x,y=point(a,d)
    low=s.z(x,y)
    w=np.interp(d,[2.35,2.62,3.284,4.16,5.33,6.847,7.616],
                  [0.,.27,.921,1.,.789,.213,.0])
    fade=np.interp(a,[-2.89,-2.147,-1.43,1.77,4.936,7.793,9.118,11.643],
                     [0.,.436,.824,1.,1.,.972,.597,.0])
    peak=BASE+.769+min(max(0.,a+1.)*.516,3.368)
    rough=.073*sin(4.182*a+1.02*d)+.184*sin(1.891*a-.703*d)+.113*cos(2.841*d)
    high=low-.125+fade*w*max(0.,peak-low+rough+.119)
    return high


def bed(s,a,d):
    z=max(s.z(*point(a,d)),side_height(s,a,d))
    if d>0.:
        z=max(z,ridge(s,a,d),shoulder(s,a,1,d-HALF)[2])
    return z


def crags(c,s):
    """Tapered rough blocks beside the lower landing, below the thicket."""
    rng=Random(501206)
    stone=c.part(KEY,"outcrop")
    back=c.part(KEY,"earth")
    n=7
    def block(x,y,z,wx,wy,h):
        a=np.arange(n)*tau/n+rng.uniform(0.,1.)
        ring=np.stack([wx*np.cos(a),wy*np.sin(a)],axis=1)
        ring*=np.array([rng.uniform(.806,1.195) for j in a])[:,None]
        points=[]
        offset=rng.uniform(-.197,.169)
        for k,(level,reach) in enumerate(((.0,.818),(.22,1.026),(.749,.938),(1.,.749))):
            for j,(dx,dy) in enumerate(ring):
                bump=reach*rng.uniform(.964,1.05)
                points.append((x+dx*bump+offset*k*.278,y+dy*bump+.045*k,
                               z+(level+rng.uniform(-.086,.093))*h))
        faces=[(n-1-i) for i in range(n)]
        other=[(k*n+j,k*n+(j+1)%n,(k+1)*n+(j+1)%n,(k+1)*n+j)
               for k in range(3) for j in range(n)]
        stone.add(points,[faces,*other,range(3*n,4*n)],rng.choice(
            ("karst_stone","karst_base","karst_band","rock","foundation","terrace_tan","aggregate")))
    with back.at(r.X,r.Y,0,YAW),stone.at(r.X,r.Y,0,YAW):
        a0=-2.89
        d0=2.35
        xx=np.linspace(a0,11.643,51)
        yy=np.linspace(d0,7.616,23)
        surface=[(a,d,ridge(s,a,d)) for a in xx for d in yy]
        ncol=len(yy)
        for i in range(len(xx)-1):
            for j in range(ncol-1):
                k=i*ncol+j
                face=[surface[t] for t in (k,k+ncol,k+ncol+1,k+1)]
                back.panel(face,"turf1" if j>6 else "soil")
        # Courses step backwards into the earth and vary in length.
        # A short return closes the once exposed end facing the landing.
        for j in range(18):
            a=-2.173+j*.611
            base=s.z(*point(a,2.91))
            target=ridge(s,a,3.83)+rng.uniform(-.142,.244)
            h=min(base,shoulder(s,a,1,.966)[2])-.207
            while h<target:
                height=rng.uniform(.208,.491)
                x=a+rng.uniform(-.217,.186)
                y=2.833+.207*(h-base)+.122*sin(2.4*a)+rng.uniform(-.066,.134)
                block(x,y,h,rng.uniform(.364,.656),rng.uniform(.432,.648),height)
                h+=height*.763
            if h>base+.251:
                block(a,3.787,h-.412,.524,.644,.412)
        for j in range(29):
            a=rng.choice((rng.uniform(-2.358,-.542),rng.uniform(6.386,9.231)))
            d=rng.uniform(3.322,6.581)
            height=rng.uniform(.242,.637)
            z=ridge(s,a,d)
            if z>s.z(*point(a,d))-.06:
                block(a,d,z-.51*height,.587,.447,height)


        # Scattered low stones north of the exposed pebble band.
        for a,d,rx,ry,h in [(16.471,2.425,.317,.312,.357),
                            (17.534,3.296,.618,.414,.587),
                            (15.976,4.511,.282,.404,.32),
                            (14.235,5.08,.616,.511,.698),
                            (18.935,2.722,.279,.194,.33),
                            (14.418,5.797,.333,.46,.354)]:
            block(a,d,bed(s,a,d)-.175,rx,ry,h+.149)


def shrubs(c,s):
    from landscape import hedge
    rng=Random(500903)
    p=c.part(SHADE,"brush")
    hedge(p,rng,"hedge")
    for j in range(22):
        a=.49+j*1.139
        d=-rng.uniform(2.997,3.601)
        if 9.<a<12. or 18.16<a<22.932:continue
        x,y,z=shoulder(s,a,-1,-d-HALF)
        c.instance(p,x,y,z-.127,rng.random()*tau,rng.uniform(.431,.774))
    for j in range(43):
        a=rng.uniform(1.32,18.31)
        d=rng.uniform(3.269,7.734)
        x,y=point(a,d)
        z=bed(s,a,d)
        c.instance(p,x,y,z-.203,rng.random()*tau,rng.uniform(.624,1.217))
    for j in range(16):
        a=-2.062+j*.75
        d=rng.uniform(4.16,5.163)
        x,y=point(a,d)
        c.instance(p,x,y,bed(s,a,d)-.256,rng.random()*tau,rng.uniform(.469,1.042))


def trees(c,s):
    from rowtree import tree
    import verge,laneway
    from shapely import Point
    rng=Random(503412)
    wide=c.part(SHADE,"plane")
    tall=c.part(SHADE,"laurel")
    tree(wide,Random(506192),1)
    tree(tall,Random(506282),0,False)
    seeds=[(5.662,5.587,1.14),(9.877,7.043,1.235),(12.007,3.674,.838),
           (16.362,5.87,1.27),(22.274,3.467,1.104),(22.134,-2.757,.926),
           (21.875,-9.114,1.10),(23.785,6.317,1.037),(8.377,11.38,1.141),
           (13.448,11.536,1.243),(2.669,9.676,.916),(-.146,10.874,.982),
           (17.207,-10.461,.953),(21.197,-14.103,1.173),(23.038,-18.812,1.293)]
    road=verge.axis()
    link=laneway.bed(laneway.roadway()).buffer(.96)
    positions=[]
    def plant(x,y,size):
        if road.distance(Point(x,y))<3.721 or link.contains(Point(x,y)):return
        if any(hypot(x-u,y-v)<2.913 for u,v in positions):return
        t,d=local(x,y)
        if -20.<t<r.MEET+1. and abs(d)<2.617:return
        if r.CROSS_MIN-.619<t<r.CROSS_MAX+.619 and -r.SIDE[0]-.21<d<r.SIDE[1]+.21:return
        positions.append((x,y))
        z=bed(s,*local(x,y))
        c.instance(tall if rng.random()<.524 else wide,x,y,z-.123,rng.random()*tau,size)
        c.obstacle(SHADE,x,y,.485*size,.485*size,z-.211,3.655)
    for a,d,scale in seeds:plant(*point(a,d),scale)
    # The two rows of trunks give a gap over the exit at the speed hump.
    for d in (-5.111,5.037):
        for t in (115.11,121.278,127.931,134.339,140.41,146.281,152.924):
            if t<119. and d>0.:continue  # Trunks behind the notice case belong to bathShade.
            p=road.interpolate(t)
            q=road.interpolate(t-.1)
            yaw=atan2(p.y-q.y,p.x-q.x)
            plant(p.x-d*sin(yaw),p.y+d*cos(yaw),rng.uniform(.941,1.199))
    for j in range(6):
        plant(-429.711-7.157*j,-204.338+.375*sin(j*1.674),rng.uniform(.976,1.177))
    for j in range(3):
        plant(-412.37-1.083*j,-182.05-4.07*j,rng.uniform(.911,1.096))


def cars(c,s):
    from motor import on_slope
    # Colour and parking pattern from 2-17 and 2-18. No plate lettering.
    on_slope(c,KEY,s,[(-417.438,-174.615,.137,"car_gray"),
                      (-416.875,-166.209,-.034,"car_blue"),
                      (-416.701,-159.799,.064,"white")],r.APRON)


def build(c,s):
    c.group(SHADE,"原七食堂 · 草坡与上口树阵","veg","VR 2-18 / 2-17",
            point(8.,-.823),"estimated planting")
    shoulders(c,s)
    flanks(c,s)
    lamps(c,s)
    tyres(c,s)
    crags(c,s)
    shrubs(c,s)
    trees(c,s)
    cars(c,s)
