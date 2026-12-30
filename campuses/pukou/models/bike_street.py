"""Fixed street furniture and cycle hire area opposite Shuangtingyuan."""
from math import pi,cos,sin
from random import Random
import numpy as np
from shapely.geometry import Polygon,LineString
from ribbons import cover
from details import sign
import laneway as l
import verge

KEY="yuying"


def bicycle(p,colour):
    """A low step-through frame. No operator, contact or registration marks."""
    for j in (-1,1):
        y=.539*j
        prev=None
        for k in range(25):
            a=k*pi/12
            u,v=cos(a),sin(a)
            pt=(0.,y+.306*u,.335+.306*v)
            ring=(0.,y+.266*u,.335+.266*v)
            if prev:
                p.tube(prev[0],pt,.027,"tread",8)
                p.tube(prev[1],ring,.014,colour,5)
                if 1<=k<=12:p.tube(prev[2],(0.,y+.344*u,.335+.344*v),.029,"metal",5)
                if k%2:p.tube((.043*(-1 if k%4==1 else 1),y,.335),ring,.0045,"brushed",4)
            prev=(pt,ring,(0.,y+.344*u,.335+.344*v))
        p.tube((-.078,y,.335),(.078,y,.335),.046,"chrome",9)
    for a,b,mat,r in [
        ((0.,-.538,.335),(0.,-.117,.773),colour,.018),
        ((0.,-.537,.335),(0.,.011,.327),"ash1",.024),
        ((0.,.011,.327),(0.,-.155,.929),colour,.028),
        ((0.,.011,.327),(0.,.135,.493),"brushed",.047),
        ((0.,.135,.493),(0.,.39,.813),"brushed",.038),
        ((0.,-.061,.532),(0.,.371,.808),colour,.026),
        ((0.,.549,.34),(0.,.321,1.024),colour,.025),
        ((0.,.325,1.046),(0.,.216,1.102),"metal",.022),
        ((-.278,.216,1.102),(.278,.216,1.102),"brushed",.021),
        ((-.034,-.27,.327),(-.19,-.277,.0),"iron",.013)]:
        p.tube(a,b,r,mat,7)
    p.oval(0,-.171,.934,.103,.147,.047,"ink",10,4)
    p.tube((-.066,0,.345),(.067,0,.345),.091,colour,12)
    for side in (-1,1):
        p.tube((side*.171,.216,1.102),(side*.289,.211,1.102),.027,"ink",8)
        p.tube((side*.068,0,.345),(side*.113,.106*side,.345+.065*side),.017,"iron",6)
        p.box(side*.14,.106*side,.345+.065*side,.106,.067,.036,"rail")
    p.box(0.,.556,.791,.356,.271,.026,colour)
    for i in range(4):
        for a in (-1,1):
            p.box(a*.176,.555,.807+i*.049,.011,.266,.014,"rail")
            p.box(0.,.555+a*.131,.807+i*.049,.352,.011,.013,"rail")
            p.box(a*.174,.43+.084*i,.878,.014,.013,.177,"rail")
            p.box(-.144+.096*i,.555+a*.131,.878,.013,.014,.177,"rail")
    p.box(0.,.686,.887,.192,.014,.085,colour)
    # The two tyre contacts are each supported by the paved, graded bay.
    # Keep the four linked colour variants rigid, including the mudguards.
    a=-.00855
    p.vertices[:]=[(x,y*cos(a)-z*sin(a),z*cos(a)+y*sin(a)) for x,y,z in p.vertices]


def boards(c,s):
    p=c.part(KEY,"cycle_plates",1)
    for x,y,yaw,height in ((-304.21,-114.163,.512,2.902),(-302.224,-126.941,1.459,2.648)):
        floor=s.z(x,y)+.096
        with p.at(x,y,floor,yaw):
            p.cyl(0.,0.,-.124,.056,height+.038,"iron",10)
            for j in range(6):
                p.cyl(0.,0.,.173+.299*j,.06,.298,"white" if j%2==0 else "red",10)
            p.box(0.,-.051,height-.564,.698,.081,1.173,"metal")
            p.box(0.,-.103,height-.564,.681,.026,1.137,"blue")
            for label,z,size in (("P",height-.318,.433),("非机动车",height-.764,.139),
                                 ("停放点",height-.957,.145)):
                sign(p,label,0.,-.124,z,size,"white",spacing=1.055,thick=.008)
            for i in (-1,1):
                p.box(i*.339,-.117,height-.571,.011,.012,1.113,"white")
                p.box(0.,-.117,height-.571+i*.56,.681,.012,.012,"white")
        c.obstacle(KEY,x,y,.145,.141,floor-.13,height+.184)
    # No-entry disk and crossing warning, in the order seen from 2-10.
    for x,y,yaw,cross in [(-379.452,-123.282,-.896,True),(-375.961,-122.619,.056,False)]:
        z=s.z(x,y)
        with p.at(x,y,z-.258 if cross else z,yaw):
            p.cyl(0.,0.,-.084,.04,2.683,"rail",10)
            for k in range(7):p.cyl(0.,0.,.08+.29*k,.045,.288,"white" if k%2==0 else "red",8)
            if not cross:
                p.tube((0.,.02,2.481),(0.,-.094,2.481),.354,"pearl",28)
                p.tube((0.,-.092,2.481),(0.,-.112,2.481),.325,"red",28)
                p.box(0.,-.114,2.483,.451,.016,.117,"paper")
            else:
                for r,v,mat in ((.472,-.044,"ink"),(.412,-.056,"yellow")):
                    pts=[(u,d,h) for d in (v,v+(.047 if mat=="ink" else .013))
                         for u,h in ((0,2.373+r),(-r*.866,2.373-r*.5),(r*.866,2.373-r*.5))]
                    p.add(pts,[(0,1,2),(3,5,4),(0,3,4,1),(1,4,5,2),(2,5,3,0)],mat)
                p.tube((0.,-.061,2.497),(0.,-.081,2.497),.059,"ink",9)
                p.box(0.,-.08,2.357,.067,.031,.176,"ink")
                for side in (-1,1):
                    p.tube((0.,-.074,2.381),(.119*side,-.074,2.374+side*.04),.021,"ink",6)
                    p.tube((0.,-.074,2.31),(.089*side,-.074,2.202),.026,"ink",6)
        c.obstacle(KEY,x,y,.157,.157,z-.021,2.273)


def bikeway(c,s):
    rack=[]
    for i,mat in enumerate(("teal","yellow","silver","blue")):
        p=c.part(KEY,"cycle_"+str(i))
        bicycle(p,mat)
        rack.append(p)
    rng=Random(24761)
    for j in range(24):
        if j==17:continue
        x,y=-317.789+.576*j,-117.636-.025*j
        angle=pi+.326+.054*rng.uniform(-1.,1.)
        alpha=rng.uniform(.952,1.028)
        z=.5*sum(s.z(x-d*sin(angle),y+d*cos(angle)) for d in [-.539*alpha,.539*alpha])
        c.instance(rack[0 if j%4 else 1+j%3],x,y,z+.112-.00223*alpha,angle,alpha)
    c.obstacle(KEY,-311.125,-117.975,14.27,1.727,4.596,1.656,-.0434)
    paint=c.part(KEY,"cycle_bay")
    ring=Polygon([(-318.41,-116.835),(-303.885,-117.352),(-303.779,-119.183),(-318.379,-118.61)])
    # The bay is paved up to the compacted tree pit on the north.
    cover(s,paint,ring.buffer(.247,join_style="mitre"),"asphalt",.112)
    cover(s,paint,ring.difference(ring.buffer(-.129,join_style="mitre")),"yellow",.119,False)
    path=verge.spline(l.LANE+[(-303.,-121.78),(-299.,-122.819),
                             (-294.,-125.),(-287.46,-130.56),(-283.,-135.)],.229)
    def tick(t):
        pts=np.array([path.interpolate(path.length-t-d).coords[0] for d in (.153,.0,-.153)])
        tangent=(pts[2]-pts[0])/.306
        return pts[1],np.array([-tangent[1],tangent[0]])
    studs=c.part(KEY,"reflectors",1)
    for u in np.arange(.383,23.,.553):
        a,n=tick(u)
        x,y=a+n*3.939
        studs.frustum(x,y,s.z(x,y)+.092,.073,.042,.044,"cyan_pottery",8)
    line=LineString([p+n*3.175 for p,n in map(tick,np.arange(.286,22.431,.341))])
    cover(s,paint,line.buffer(.052,cap_style="flat"),"yellow",.11,False)


def barrier(c,s):
    p=c.part(KEY,"granite_orbs")
    for j,points in enumerate((l.WEST,l.EAST)):
        r,base=(.268255,.094124) if j==0 else (.246769,.088246)
        for x,y in points:
            z=s.z(x,y)+verge.HEIGHT
            with p.at(x,y,z):
                p.frustum(0.,0.,-.061,r+.041,r+.033,base+.046,"flag_hint",32)
                p.frustum(0.,0.,base-.016,r+.031,r-.042,.061,"stone",32)
                p.oval(0.,0.,base+r,r,r,r,"granite",38,23)
            c.obstacle(KEY,x,y,2*r,2*r,z-.013,2*r+base+.047)
    a,b=(-382.135,-125.972),(-379.054,-132.486)
    p=c.part(KEY,"hump")
    # Rubber strips with bevelled shoulders follow the actual road mesh.
    n=26
    def point(i,k):
        x=a[0]+(b[0]-a[0])*i/n+.904*k
        y=a[1]+(b[1]-a[1])*i/n+.428*k
        return x,y
    for i in range(n):
        colour="yellow" if i%2 else "tread"
        for u,mat,z in ((.129,colour,.143),(.179,"tread",.121)):
            poly=Polygon([point(j,k) for j,k in ((i,-u),(i+1,-u),(i+1,u),(i,u))])
            cover(s,p,poly,mat,z)
    boards(c,s)


def build(c,s):
    c.group(KEY,"育英路 · 球桩及自行车泊位","prop","VR 2-02 / 2-08 / 2-10",(-341.1,-123.3))
    bikeway(c,s)
    barrier(c,s)
    c.camera("TwinStones","育英路 · 西口",(-390.864,-130.854,8.516),(-358.39,-124.27,6.786),23.121)
    c.camera("TwinBikes","育英路 · 回看泊位",(-296.2,-122.34,s.z(-296.2,-122.34)+1.722),
             (-308.137,-119.676,5.735),24.413)
