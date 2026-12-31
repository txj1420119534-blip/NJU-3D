"""Service galleries, rear landings and outer paths at the Science Hall.

The long east flight and the opening under its landing are visible
in 1-07. Unobserved structure is separable, especially on the west.
Coordinates: X east, Y north in the local avenue frame. v is outboard.
"""
from math import hypot,atan2,pi
from details import stairs
from foresteps import slope
from forecourt import GROUND
import crown as g


def span(p,a,b,c,d,mat,side=0,base=GROUND-.124):
    """Make a solid section from four corners ordered with the road."""
    top=[a,b,c,d]
    if side<0:top.reverse()
    low=[(x,y,base) for x,y,z in top]
    p.add(low+top,((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)),mat)


def wall(c,key,a,b,width=.102):
    (x,y),(u,v)=a,b
    c.obstacle(key,(x+u)*.5,(y+v)*.5,hypot(x-u,y-v),width,
               GROUND-.12,5.561,atan2(v-y,u-x))


def baluster(p,q,a,b,h=0.,foot=.274):
    """Solid grey parapet and paired steel tubes."""
    (x,y),(u,v)=a,b
    dx,dy=u-x,v-y
    w=hypot(dx,dy)
    p.girder(a,b,h-.019,h+foot,.153,"cool")
    p.girder(a,b,h+foot-.007,h+foot+.046,.191,"stone")
    n=max(1,round(w/1.587))
    for i in range(n+1):
        f=(.077+(w-.154)*i/n)/w
        ox,oy=x+dx*f,y+dy*f
        q.cyl(ox,oy,h+foot+.017,.034,.983-foot,"rail",7)
        q.cyl(ox,oy,h+foot+.043,.064,.044,"silver",8)
    for z,r,m in ((.702,.022,"chrome"),(1.,.041,"brushed")):
        q.tube((x,y,z+h),(u,v,z+h),r,m,8)


def front(c,key,p,q):
    # Extend the continuous sill of the P18 terrace. Keep its four
    # clipped crowns over the eastern planted bank and both flights.
    for a,b in [(-17.28,g.WEST-g.GALLERY),(31.57,g.EAST+g.GALLERY)]:
        p.block(min(a,b),max(a,b),g.FRONT,0.,GROUND-.136,0,"plaza")
        n=round(abs(b-a)/.677)
        for i in range(n):
            q.top(a+(b-a)*(i+.5)/n,g.FRONT*.5,.003,.012,-g.FRONT,"weatherbar")
    for a,b in (((g.WEST-g.GALLERY+.077,-3.902),(-14.728,-3.902)),
                ((31.48,-3.902),(g.EAST+g.GALLERY-.077,-3.902)),
                ((31.48,-12.531),(31.48,-3.904))):
        baluster(p,q,a,b)
        wall(c,key,a,b,.157)
    wall(c,key,(14.451,-12.55),(31.541,-12.55),.147)
    wall(c,key,(14.457,-12.55),(14.457,-3.989),.132)


class Side:
    def __init__(self,c,key,d,x,door):
        self.d,self.x,self.door=d,x,door
        self.c,self.key=c,key
        name="east" if d>0 else "west"
        def part(s,l=0):return c.part(key,name+"_"+s,l)
        self.p=part("gallery")
        self.face=part("base_tiles",1)
        self.q=part("rails",1)
        self.legs=part("stairs")
        self.road=part("path")
        self.grass=part("banks")
        self.floor=part("stonework",1)

    def u(self,v):
        return self.x+self.d*v

    def block(self,p,a,b,y,w,h,z,mat):
        l,r=sorted((self.u(a),self.u(b)))
        p.block(l,r,y,w,h,z,mat)

    def fence(self,v,a,b,z=0.):
        x=self.u(v)
        baluster(self.p,self.q,(x,a),(x,b),z)
        wall(self.c,self.key,(x,a),(x,b),.159)

    def flight(self,toe,north):
        # The two longitudinal flights at the raised central door.
        p=self.legs
        q=self.q
        x=self.u(g.ABSCISSA)
        end=toe+north*g.N*g.RUN
        stairs(p,x,toe,0,g.OPEN,g.N,g.RUN,g.RISE,"stair",0 if north>0 else pi,
               base=GROUND-.159,curbs=False)
        for i in range(g.N):
            y=toe+north*g.RUN*(i+.5)
            z=g.RISE*(i+1)
            for j in (.041,.07):q.top(x,y+north*(j-g.RUN*.5),z+.0017,g.OPEN-.026,.013,"rail")
        y,b=sorted((toe,end))
        z0,z1=(0.,g.PEDESTAL) if north>0 else (g.PEDESTAL,0.)
        for sign in (-1,1):
            v=g.ABSCISSA+sign*g.OPEN*.5
            w=g.GALLERY if sign>0 else 0.
            l,r=sorted((self.u(v),self.u(w)))
            slope(p,l,r,y,b,GROUND-.198,GROUND-.198,z0+.136,z1+.136,"cool")
            slope(p,l+.004,r-.004,y,b,z0+.134,z1+.134,z0+.196,z1+.196,"stone")
            self.c.obstacle(self.key,(l+r)/2,(b+y)/2,r-l,b-y,GROUND,5.395)
            t=self.u(v+sign*.071)
            for i in (0,3,6,9):
                z=g.RISE*(i+1)
                q.cyl(t,toe+north*g.RUN*(i+.5),z+.066,.035,.902,"rail",7)
            for h,radius in ((.641,.023),(.982,.041)):
                a=(t,toe+north*.042,h+g.RISE*.52)
                e=(t,end-north*g.RUN*.485,h+g.PEDESTAL)
                q.tube(a,e,radius,"brushed",8)
                q.tube(e,(t,end+north*.106,h+g.PEDESTAL),radius,"brushed",8)
        x=self.u(g.GALLERY-.077)
        slope(p,x-.081,x+.081,y,b,z0+.149,z1+.149,z0+.312,z1+.312,"stone")
        q.tube((x,y,z0+1.0),(x,b,z1+1.0),.043,"brushed",7)
        q.tube((x,y,z0+.702),(x,b,z1+.702),.022,"chrome",7)
        for i in (.058,.51,.957):
            q.cyl(x,y+i*(b-y),z0+i*(z1-z0)+.296,.032,.699,"rail",7)

    def door_stair(self,y):
        # The photograph gives the two centres. The dimensions and
        # the rise to the outer path remain adjustable.
        p,q=self.legs,self.q
        dz=-g.LOWER/g.NARROW
        for i in range(g.NARROW):
            v=g.INNER-i*g.SIDE_RUN
            u=v-g.SIDE_RUN
            z=g.LOWER+dz*(i+1)
            self.block(p,u,v,y-g.WIDTH/2,y+g.WIDTH/2,GROUND-.13,z,"stair")
            q.box(self.u(v),y,z-.016,.041,g.WIDTH+.018,.031,"stone")
            for j in (.035,.065):
                q.top(self.u(v-j),y,z+.002,.013,g.WIDTH-.014,"charcoal")
            for sign in (-1,1):
                h=y+sign*(g.WIDTH*.5+.098)
                self.block(p,u,v,h-.098,h+.098,GROUND-.153,z+.152,"cool")
                if not i%2:q.cyl(self.u((v+u)*.5),h,z+.118,.031,.884,"rail",8)
        for sign in (-1,1):
            h=y+sign*(g.WIDTH*.5+.098)
            wall(self.c,self.key,(self.u(g.GALLERY-.02),h),(self.u(g.INNER),h),.189)
            for z,r in ((.666,.021),(1.,.042)):
                a=(self.u(g.INNER-.5*g.SIDE_RUN),h,g.LOWER+dz+z)
                b=(self.u(g.GALLERY+g.SIDE_RUN*.5),h,z)
                q.tube(a,b,r,"brushed",8)
                q.tube(b,(self.u(g.GALLERY-.087),h,z),r,"brushed",8)

    def stone(self,a,b,z):
        p,q=self.p,self.face
        v=g.GALLERY
        self.block(p,.008,v-.005,a,b,GROUND-.13,z-.102,"cool")
        self.block(p,.002,v,a+.0009,b-.0009,z-.105,z,"plaza2")
        n=round((b-a)/.721)
        for k in range(n):
            q.top(self.u(v*.5),a+(k+.48)*(b-a)/n,z+.001,v-.122,.012,"weatherbar")
        for j in (.469,1.002,2.114):
            q.top(self.u(j),(a+b)*.5,z+.002,.013,b-a-.004,"seam")
        for j in range(1,5):
            h=z-j*.501
            self.block(q,v-.019,v+.007,a+.002,b-.002,h-.008,h+.008,"weatherbar")
        for j in range(0,n,2):
            u=a+(j+.003)*(b-a)/n
            self.block(q,v-.011,v+.009,u,u+.015,GROUND,z-.117,"weatherbar")

    def bridge(self):
        p,q=self.p,self.face
        z=g.PEDESTAL
        a=g.FIRST_UP+g.N*g.RUN
        b=g.SECOND_UP-g.N*g.RUN
        l,r=38.068,44.184
        self.stone(a,l,z)
        self.stone(r,b,z)
        v=g.GALLERY
        self.block(p,0,v+.011,l,r,z-.33,z,"plaza2")
        self.block(p,.004,v-.186,l+.005,r-.005,z-.443,z-.28,"stone")
        self.block(p,.002,.112,l+.008,r-.008,GROUND-.34,z-.29,"slate")
        self.block(p,.103,.159,l+.16,r-.16,GROUND-.13,z-.548,"dark")
        for i in range(22):
            y=l+.227+i*(r-l-.454)/21
            self.block(q,.146,.206,y-.034,y+.034,GROUND+.17,z-.522,"duct")
        for k in range(9):
            q.top(self.u(v*.49),l+(k+.51)*(r-l)/9,z+.002,v-.112,.012,"weatherbar")
        # Short retaining walls at the shadowed lower opening. Do
        # not assume a route into the auditorium through the grille.
        for h in (l-.071,r+.071):
            self.block(p,v-.113,g.INNER-.207,h-.098,h+.098,GROUND-.127,-.467,"cool")
            self.block(p,v-.15,g.INNER-.183,h-.111,h+.111,-.479,-.417,"stone")
        for h in (l+1.284,r-1.284):
            q.box(self.u(1.486),h,z-.447,1.177,.184,.056,"beam")
        self.block(q,v-.086,v+.027,a+.263,b-.214,z-.125,z-.076,"metal")
        # The high platform carries its own guard above the opening.
        self.fence(v-.078,a,b,z)

    def back(self):
        # Reach the outside of the upper north landing without crossing
        # the rear wall or either collision plane of the closed exit.
        x=self.door+self.d*g.SPAN/2
        end=self.u(g.GALLERY)
        a,b=sorted((x,end))
        self.p.block(a,b,g.CROSS,g.BACK,GROUND-.14,0,"plaza2")
        self.p.block(a+.007,b-.007,g.NORTH-.056,g.CROSS-.002,GROUND-.132,-.007,"stone")
        self.p.block(x-.079,x+.079,g.NORTH-.009,g.LAND+.038,GROUND-.132,-.009,"plaza2")
        for k in range(11):
            self.face.top(a+(k+.5)*(b-a)/11,(g.CROSS+g.BACK)*.5,.002,.013,
                          g.BACK-g.CROSS-.007,"seam")
        lo=(x+self.d*.027,g.BACK-.079)
        hi=(end-self.d*.072,g.BACK-.079)
        baluster(self.p,self.q,lo,hi)
        wall(self.c,self.key,lo,hi,.166)
        # The inner divider of the landing closes the dropped stage edge.
        wall(self.c,self.key,(self.x,g.NORTH-.006),(x,g.NORTH+.02),.126)

    def build(self):
        self.stone(0.,g.FIRST_UP,0.)
        self.flight(g.FIRST_UP,1)
        self.bridge()
        self.flight(g.SECOND_UP,-1)
        self.stone(g.SECOND_UP,g.CROSS,0.)
        edge=g.GALLERY-.078
        self.fence(edge,g.FRONT+.079,g.FIRST_UP)
        end=g.SECOND_UP
        for y in g.DOORS:
            self.fence(edge,end,y-g.WIDTH/2-.091)
            self.door_stair(y)
            end=y+g.WIDTH/2+.091
        self.fence(edge,end,g.BACK-.079)
        self.back()
        self.path()

    def path(self):
        p,q=self.road,self.floor
        h=(g.OUTER-g.INNER)*.5
        stations=g.track(self.d)
        for i,((a,b,z),(u,t,w)) in enumerate(zip(stations,stations[1:])):
            def at(v,y,dz=0.):
                f=(y-b)/(t-b)
                return self.u(a+v+f*(u-a)),y,z+f*(w-z)+dz

            def strip(part,l,r,start,stop,dz,mat,solid=False):
                pts=(at(l,start,dz),at(r,start,dz),at(r,stop,dz),at(l,stop,dz))
                if solid:
                    span(part,*pts,mat,self.d,GROUND-.211 if l<0<r else GROUND-.131)
                else:part.panel(pts[::self.d],mat)

            strip(p,-h,h,b,t,0.,"asphalt",True)
            for l in (h-.063,-h-.063):
                cuts=[b,t]
                # Leave the inner kerb flush at all four stair feet.
                if l<0 and i==6:
                    for y in g.DOORS:cuts.extend((y-g.WIDTH/2-.172,y+g.WIDTH/2+.172))
                cuts.sort()
                for j in range(0,len(cuts),2):
                    strip(p,l,l+.126,cuts[j]+.002,cuts[j+1]-.002,.033,"edge",True)
            if i not in (4,5,6,7):continue
            for y in (11.764,27.421,49.612,58.273,75.906,84.816):
                if b<y-1.236<y+1.236<t:
                    strip(q,-h+.073,h-.073,y-1.218,y+1.218,.003,"concrete")
                    for k in range(-2,3):
                        strip(q,-h+.073,h-.073,y+k*.47,y+k*.47+.017,.004,"weatherbar")
            for y in (9.459,24.023,31.872,47.237,63.224,72.128):
                if b+.24<y<t-.24:
                    strip(q,-1.296,-.697,y-.235,y+.235,.003,"granite")
                    strip(q,-1.251,-.74,y-.206,y+.206,.005,"rail")
                    for k in range(-5,6):
                        strip(q,-1.181,-.81,y+k*.033,y+k*.033+.019,.007,"duct")
            if i<5:continue
            # Triangulate the small crossfall into turf. Short intervals
            # keep a smoothly changing edge on the steep return behind
            # the building. The path is tilted geometry, not a decal.
            count=max(1,round((t-b)/.358))
            for k in range(count):
                y=b+k*(t-b)/count
                v=b+(k+1)*(t-b)/count
                qa,qb=at(h,y,-.028),at(h,v,-.028)
                pts=(qa,(qa[0]+g.BANK*self.d,y,g.TURF),
                     (qb[0]+g.BANK*self.d,v,g.TURF),qb)
                self.grass.panel(pts[::self.d],"turf_ash")
                qa,qb=at(-h,y,-.029),at(-h,v,-.029)
                xa,xb=(self.u(g.GALLERY),y,qa[2]),(self.u(g.GALLERY),v,qb[2])
                pts=(xa,qa,qb,xb)
                self.grass.panel(pts[::self.d],"turf_dust")
                if v>=g.BACK:
                    pts=((self.x,y,g.TURF),xa,xb,(self.x,v,g.TURF))
                    self.grass.panel(pts[::self.d],"turf_dust")
        # The two small wing walls protect a recessed area under the
        # raised door. No navigation is inferred inside the dark void.
        for y in (37.99,44.26):
            wall(self.c,self.key,(self.u(g.GALLERY),y),(self.u(g.INNER-.184),y),.195)
        for y in (38.07,44.184):
            _,z=g.at(self.d,y)
            self.floor.box(self.u(1.596),y,z+.123,2.961,.112,.246,"granite")
        l,r=38.024,44.235
        x,y=sorted((self.u(.051),self.u(g.INNER)))
        slope(self.p,x,y,l,r,GROUND-.184,GROUND-.184,
              g.at(self.d,l)[1]-.028,g.at(self.d,r)[1]-.028,"concrete")


def build(c,key):
    front(c,key,c.part(key,"terrace_returns"),c.part(key,"terrace_trim",1))
    for bay in g.BAYS:Side(c,key,*bay).build()
