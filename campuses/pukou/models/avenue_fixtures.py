"""The low bent arm, tall blue heads and small furnishings opposite the stairs."""
from math import atan2,cos,pi,sin
import numpy as np
import shapely as sh
import avenue_bays as b
import avenue_posts as g
from avenue_surface import gradient
import yu


def head(p):
    # 1-04_b. Two shafts part at the top and are joined by the small
    # white yoke at the start of the blue housing.
    p.box(0,0,-.065,.438,.396,.265,"seam")
    p.box(0,0,.086,.308,.286,.051,"porcelain")
    for sign in (-1,1):
        for i in (-1,1):p.cyl(.119*sign,.091*i,.099,.021,.032,"chrome",8)
        v=.068*sign
        p.frustum(0,v,.112,.066,.039,6.78,"post_skin",10)
        p.box(0,v,6.703,.084,.08,.219,"post_skin")
    p.box(0,0,.597,.212,.292,.997,"post_skin")
    p.box(0,0,1.119,.233,.303,.047,"metal")
    p.box(.103,0,.603,.012,.201,.715,"clad")
    for z in (1.362,2.945,6.489,6.801,6.954):
        p.box(0,0,z,.157,.237,.031,"silver")
    p.box(.047,0,6.831,.23,.258,.236,"post_skin")
    p.box(.124,0,6.896,.056,.207,.129,"metal")
    # Oval underside nestles into a curved cap. Cross sections taper to
    # give the road-facing end a rounded nose and a distinct overhang.
    def shell(t0,t1,w,h,d,mat):
        ribs=[]
        n=16
        for i in range(17):
            r=i/16.
            t=t0+(t1-t0)*r
            z=6.867+.356*sin(t*1.945)+d
            x=.066+.898*t
            a=.026+w*sin(r*pi)**.613
            v=.014+h*sin(r*pi)**.474
            ribs.extend((x,a*cos(j*2*pi/n),z+v*sin(j*2*pi/n)) for j in range(n))
        end=len(ribs)-n
        faces=[tuple(reversed(range(n))),tuple(range(end,end+n))]
        for i in range(0,end,n):
            for j in range(n):
                u,v=i+j,i+(j+1)%n
                faces.append((u,v,v+n,u+n))
        p.add(ribs,faces,mat)
    shell(.0,1.,.191,.078,0.,"post_blue")
    shell(.297,.956,.142,.046,-.074,"ivory")


def wings(p):
    # Paired campus pennants in 1-14. Leave their ephemeral printed
    # matter unspecified. Two blank fields and a folded red foot.
    for z in (1.518,3.286):
        p.tube((-.744,0,z),(.744,0,z),.022,"chrome",8)
        for i in (-1,1):p.oval(i*.752,0,z,.045,.038,.052,"silver",8,4)
    for sign in (-1,1):
        x=.413*sign
        p.box(x,0,2.401,.536,.021,1.67,"paper")
        p.box(x,0,1.604,.542,.027,.116,"poppy")
        p.box(x+sign*.231,0,2.582,.016,.029,1.255,"post_rose")
        for j in range(3):
            p.box(x-.105*sign,0,2.76-j*.091,.185-.034*j,.028,.02,"post_rose")
        for side in (-1,1):
            y=.018*side
            face=[(x-.265,y,1.66),(x+.266,y,1.66),
                  (x+.265,y,1.779),(x-.265,y,1.925)]
            p.panel(face[::-side],"post_rose")


def bent(p):
    p.box(0.,0.,-.024,.289,.311,.19,"ash3")
    p.cyl(0.,0.,.081,.139,.101,"metal",10)
    p.frustum(0.,0.,.17,.103,.064,3.838,"post_skin",14)
    p.box(-.109,0.,2.11,.226,.203,.398,"clad")
    p.box(-.19,0.,2.143,.095,.196,.364,"post_skin")
    for z in (1.933,2.238,3.283,3.683):p.cyl(0.,0.,z,.093,.044,"silver",12)
    p.tube((0.,0.,3.927),(0.,1.873,3.946),.047,"post_skin",10)
    last=(0.,0.,3.177)
    for j in range(1,8):
        t=j/7.
        tip=(0.,1.712*t,3.177+.768*(2.*t-t*t))
        p.tube(last,tip,.026,"post_skin",8)
        last=tip
    p.cyl(0.,1.793,3.679,.042,.264,"silver",10)
    p.frustum(0.,1.793,3.538,.126,.072,.192,"post_skin",16)
    p.oval(0.,1.793,3.511,.097,.103,.121,"rail",12,6)
    p.cyl(0.,1.793,3.542,.147,.046,"post_skin",16)


def bins(p):
    p.box(0.,0.,.056,.411,.82,.17,"rail")
    for sign in (-1,1):
        y=sign*.205
        p.box(0.,y,.429,.402,.396,.698,"clad")
        p.box(0.,y,.741,.436,.39,.041,"chrome")
        for side in (-1,1):
            x=.204*side
            p.box(x,y,.616,.019,.275,.129,"iron")
            p.box(x,y,.337,.021,.214,.186,"teal" if sign==1 else "blue")
            p.box(x,y,.307,.027,.136,.021,"white")
            p.box(x,y,.406,.028,.096,.021,"white")
    for y in (-.403,.403):
        p.tube((0.,y,-.017),(0.,y,.941),.028,"chrome",8)
    p.box(0.,0.,.917,.519,.941,.083,"post_skin")
    p.box(0.,0.,.868,.453,.923,.023,"rail")


def rail(c,p):
    lo,hi,v=g.RAIL
    def pt(t,z):
        x,y=yu.world(lo+(hi-lo)*t,v)
        return x,y,gradient(x,y)+z
    for j in range(7):
        x,y,z=pt(j/6.,0.)
        p.box(x,y,z+.472,.061,.072,1.023,"rail",yu.ANGLE)
        p.box(x,y,z+.036,.146,.122,.083,"chrome",yu.ANGLE)
        p.oval(x,y,z+.97,.056,.064,.047,"chrome",8,4)
    for j in range(1,54):
        if j%9==0:continue
        p.tube(pt(j/54.,.116),pt(j/54.,.786),.013,"metal",6)
    for h,r in ((.132,.024),(.779,.022),(.951,.031)):
        p.tube(pt(0.,h),pt(1.,h),r,"chrome",10)
    x,y,z=pt(.5,0.)
    c.obstacle(g.HARD,x,y,hi-lo+.126,.134,z-.084,1.162,yu.ANGLE)


class Road:
    """Use the clipped triangles, including the blend south of the stairs."""
    def __init__(self,c):
        tri=np.asarray(c.avenue_road).reshape(-1,3,3)
        self.tree=sh.STRtree(sh.polygons(tri[:,:,:2]))
        self.a=tri[:,0]
        self.n=np.cross(tri[:,1]-self.a,tri[:,2]-self.a)

    def z(self,x,y):
        k=self.tree.query(sh.Point(x,y),predicate="intersects")
        if not len(k):raise ValueError(("Post outside road",x,y))
        a,n=self.a[k],self.n[k]
        return float(max(a[:,2]-((np.array([x,y])-a[:,:2])*n[:,:2]).sum(1)/n[:,2]))


def parking(c,road):
    from motor import on_slope
    key=c.group(g.PARKED,"中央大道 · 三辆示意车","prop",
                "VR 1 d, 1 f · no badges or plates",(.72,-265.),"illustration")
    stalls=[]
    for row,i,angle,colour in ((b.WEST,.506,-pi/2,"car_red"),(b.EAST,.521,-pi/2,"ink"),
                               (b.SIDE,.518,pi,"clad")):
        dx,dy=np.subtract(row.end,row.start)
        yaw=angle-atan2(dx*np.sign(dy),abs(dy))
        stalls.append((*row.point(i,row.depth*.5),float(yaw),colour))
    on_slope(c,key,road,stalls,0.,tall=(1,),sizes=(.962,.939,.917))


def build(c,s):
    from avenue_garden import plant_height
    key=c.group(g.HARD,"中央大道 · 路灯、矮杆和护栏","prop",
                "VR 1, 1-04, 1-14",(.1,-286.))
    tall=c.part(key,"paired")
    banners=c.part(key,"banners",1)
    short=c.part(key,"bow")
    binpair=c.part(key,"twins",1)
    head(tall)
    wings(banners)
    bent(short)
    bins(binpair)
    rail(c,c.part(key,"railing"))
    for j,(x,y,yaw,scale,dress) in enumerate(g.LAMPS):
        z=s.z(x,y)+.163 if not j else plant_height(s,g.LAMP_BEDS[j],x,y)
        c.instance(tall,x,y,z,yaw,scale)
        c.obstacle(key,x,y,.44*scale,.4*scale,z-.145,7.498*scale,yaw)
        if dress:
            c.instance(banners,x,y,z,yaw,scale)
            c.obstacle(key,x,y,1.531*scale,.048,z+1.504*scale,1.81*scale,yaw)
    x,y=yu.world(*g.BENT)
    z=gradient(x,y)
    c.instance(short,x,y,z,yu.ANGLE)
    c.obstacle(key,x,y,.263,.295,z-.108,4.135,yu.ANGLE)
    road=Road(c)
    for i,(x,y,yaw) in enumerate((*g.BINS,(*yu.world(*g.UP_BIN),yu.ANGLE+pi/2.))):
        z=gradient(x,y) if i==len(g.BINS) else road.z(x,y)
        c.instance(binpair,x,y,z,yaw)
        c.obstacle(key,x,y,.528,.956,z-.045,1.038,yaw)
    parking(c,road)
