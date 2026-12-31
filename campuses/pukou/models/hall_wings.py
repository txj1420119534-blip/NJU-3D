"""Long elevations of the science hall, in its avenue frame.

Mount one side facing east, one facing west. In that local plane the
positive normal coordinate is depth INTO the building. Cut the actual
openings before lining the returns and setting the window frames.
"""
from contextlib import ExitStack
from math import pi

import crown as g
from forecourt import SOFFIT


def subtract(region,openings):
    rects=[region]
    for a,b,c,d in openings:
        out=[]
        for l,r,u,v in rects:
            if a>=r or b<=l or c>=v or d<=u:
                out.append((l,r,u,v))
            else:
                if l<a:out.append((l,a,u,v))
                if r>b:out.append((b,r,u,v))
                if u<c:out.append((max(l,a),min(r,b),u,c))
                if v>d:out.append((max(l,a),min(r,b),d,v))
        rects=out
    return [(l,r,u,v) for l,r,u,v in rects if min(r-l,v-u)>.0006]


def handles(p,x,y,z):
    for s in (-1,1):
        u=x+s*.117
        p.cyl(u,y-.211,z+.794,.019,.886,"brushed",9)
        for h in (.861,1.593):
            p.tube((u,y-.211,z+h),(u,y-.048,z+h),.014,"brushed",8)
            p.tube((u,y-.089,z+h),(u,y-.061,z+h),.039,"silver",9)


class Wing:
    def __init__(self,c,key,d):
        self.d=d
        face="east" if d>0 else "west"
        self.wall=g.EAST if d>0 else g.WEST
        self.frame=ExitStack()
        def layer(name,depth=0):
            p=c.part(key,face+"_"+name,depth)
            self.frame.enter_context(p.at(self.wall,0,0,d*pi/2))
            return p
        self.p=layer("shell")
        self.q=layer("panels",1)
        self.s=layer("frames")
        self.trim=layer("hardware",1)
        self.glass=layer("glazing")
        self.room=layer("reveals",1)

    def plane(self,p,t0,t1,region,mat):
        l,r,u,v=region
        a,b=(l,r) if self.d>0 else (-r,-l)
        p.block(a,b,t0,t1,u,v,mat)

    def back(self,region,depth=.286):
        # The narrow side corridors of the old seating plan are opaque.
        l,r,u,v=region
        self.plane(self.p,depth+.041,depth+.125,(l-.018,r+.018,u-.015,v+.016),"slate")

    def panel(self,region,openings=()):
        l,r,u,v=region
        for sub in subtract(region,openings):
            self.plane(self.p,.034,.36,sub,"weatherbar")
        finish=[(x0+.008,x1-.008,z0+.008,z1-.008) for x0,x1,z0,z1 in openings]
        pitch=(v-u-.098)/16
        for j in range(16):
            bot=u+.045+j*pitch
            for k in range(21):
                a=l+k*(r-l)/21
                b=l+(k+1)*(r-l)/21
                color=("ash1","ash2","ash3","ash2","ash1","ash3")[(j+k*7+k*j)%6]
                for rect in subtract((a+.006,b-.007,bot+.007,bot+pitch-.006),finish):
                    self.plane(self.q,-.005,.055,rect,color)
                    x,y,z,h=rect
                    if j in (3,7,11) and h>=bot+pitch-.01:
                        if h-z>.204:
                            self.plane(self.q,-.021,-.004,(x,y,h-.202,h),"cool")
                        self.plane(self.q,-.037,-.014,(x,y,h-.022,h),"seam")

    def window(self,region,depth=.209,cols=1,rows=2,door=False):
        l,r,u,v=region
        x=self.d*(l+r)*.5
        z=(u+v)*.5
        w,h=r-l,v-u
        self.back(region,depth)
        s=self.s
        s.box(x,depth,z,w,.069,h,"iron")
        for a in (-1,1):
            s.box(x+a*(w*.5-.018),depth*.5,z,.055,depth+.077,h+.039,"stone")
            s.box(x,depth*.46,z+a*(h*.5-.023),w+.014,depth+.087,.054,
                  "seam" if a==1 else "cool")
        dz=h/rows;dx=w/cols
        for i in range(cols):
            a=x-w/2+(i+.5)*dx
            for j in range(rows):
                finish="pane1" if door else ("pane2","pane1","pane0")[(i*2+j+round(l))%3]
                z0=u+(j+.5)*dz
                s.wall(a,depth-.0376,z0,dx-.055,dz-.071,finish)
                if not door:
                    self.trim.box(a,depth-.063,z0+.126*dz,dx-.03,.083,.038,"silver")
        for i in range(cols+1):
            s.box(x-w*.5+dx*i,depth-.05,z,.056,.09,h,"rail")
        for j in range(1,rows):
            s.box(x,depth-.043,u+j*dz,w-.068,.077,.047,"chrome")
        if door:
            handles(self.trim,x,depth,u)
            self.trim.box(x,depth-.065,u+.152,w-.108,.065,.189,"metal")
            for a in (-1,1):
                self.trim.box(x+a*w*.255,depth-.041,u+1.385,w*.406,.024,.035,"pale")
        else:
            self.trim.box(x,-.012,u-.011,w+.057,.122,.039,"metal")

    def hall_window(self):
        # First opening: five panel widths. Frosted spandrels below an
        # inset three-bay light. The reveal is visible from the avenue.
        l,r,b,t=3.413,9.568,3.303,8.192
        a,u=15.164,18.814
        p,q=self.p,self.q
        end=g.PORTAL[0]
        self.panel((.084,end,SOFFIT,g.CAP-.065),
                   ((l,r,b,t),(a,u,2.559,8.305)))
        self.plane(p,.001,.331,(.081,end,-.06,SOFFIT),"iron")
        for i in range(21):
            w=(end-.096)/21
            x=self.d*(.091+w*(i+.5))
            col="pane1" if i in (7,11,12,16,17,18) else "frost"
            self.s.wall(x,-.049,1.235,w-.039,2.378,col)
            self.s.box(x+w*.5,-.08,1.204,.037,.168,2.408,"rail")
        x=self.d*(.092+end)*.5
        self.s.box(x,-.016,SOFFIT-.06,end-.094,.159,.113,"iron")
        self.s.box(x,-.009,.079,end-.079,.136,.142,"stone")
        self.window((l,r,b,t),.904,3,2)
        for side in (-1,1):
            x=self.d*(l+r)/2+side*((r-l)*.5-.017)
            for j in range(7):
                q.box(x,.434,b+(j+.5)*(t-b)/7,
                      .038,.88,(t-b)/7-.012,"ash3")
        x=self.d*(l+r)*.5
        for i in range(5):
            q.box(x-2.436+1.218*i,.391,b+.042,1.207,.937,.069,"ash1")
        self.s.box(x,.867,b+.157,r-l-.144,.078,.163,"shadowline")
        self.trim.box(x,.671,b+1.341,r-l-.11,.068,.045,"chrome")
        for i in range(12):
            self.trim.cyl(x+(i-5.5)*.527,.673,b+.012,.016,1.323,"brushed",6)
        # The second frame projects beyond the polished wall.
        x=self.d*(a+u)/2
        z=5.408
        w=u-a
        for i in (-1,1):
            p.box(x+i*(w*.5-.315),-.519,z,.647,1.266,5.836,"weatherbar")
            p.box(x,-.573,z+i*2.603,w-.814,1.258,.623,"stone")
            for j in range(9):
                for k in range(2):
                    q.box(x+i*(w*.5-.312),-.291-.607*k,z+.648*(j-4),.674,.596,
                          .637,("ash3","ash1","ash2")[(i+j+k)%3])
            for j in range(4):
                q.box(x+(j-1.5)*.59,-1.197,z+i*2.609,.579,.074,.591,"ash3")
        p.box(x,.279,z,w-.913,.251,4.875,"slate")
        self.s.box(x,-.842,z,2.377,.077,4.791,"iron")
        for j in range(2):
            for i in (-1,1):
                self.s.wall(x+.584*i,-.885,z+(j-.5)*2.291,1.123,2.254,"pane1")
        self.trim.box(x,-.894,z,.049,.108,4.587,"rail")
        self.trim.box(x,-.907,z,2.374,.117,.062,"metal")
        self.trim.box(x,-1.153,8.327,w+.076,.247,.067,"stone")

    def gallery(self):
        a,b=g.PORTAL
        z=9.534
        x=self.d*(a+b)*.5
        w=b-a
        # Recessed curtain wall. A dark box several metres behind it
        # is a separate corridor. No access through these glazed doors.
        p=self.p
        p.box(x,.278,(z+g.CAP-.082)/2,w,.298,g.CAP-.082-z,"stone")
        self.q.box(x,.121,z+.047,w-.058,.111,.104,"rail")
        self.q.box(x,.117,g.CAP-.12,w-.041,.116,.081,"clad")
        for j in range(1,4):
            self.q.box(x,.119,z+j*.919,w-.126,.032,.018,"weatherbar")
        for sign in (-1,1):
            p.box(x+sign*(w*.5-.056),.249,z*.5,.126,.482,z+.163,"clad")
        self.s.box(x,.195,.071,w-.111,.234,.142,"iron")
        step=(w-.20)/8
        wide=w-.2
        for j in range(9):
            u=x+(j-4)*step
            col="silver" if j%4==0 else "rail"
            self.s.box(u,.19,z/2,.062,.158,z-.041,col)
            self.trim.box(u,.098,z/2,.022,.049,z-.054,"chrome")
        levels=(.11,2.891,3.826,4.886,7.793,z)
        for j,h in enumerate(levels[1:]):
            self.s.box(x,.138,h,wide,.196,.112 if j%2 else .083,"rail")
            self.trim.box(x,.043,h-.027,wide-.032,.023,.019,"brushed")
        for j,(u,v) in enumerate(zip(levels,levels[1:])):
            for i in range(8):
                t=x+(i-3.5)*step
                if j in (1,4):
                    self.s.wall(t,.185,(u+v)*.5,step-.031,v-u-.021,"clerestory")
                else:
                    self.glass.wall(t,.196,(u+v)*.5,step-.032,v-u-.026,"curtain")
                if j==2:
                    self.trim.box(t,.127,u+.55,step-.023,.047,.039,"rail")
        handles(self.trim,x,.17,.102)
        self.s.box(x,.173,2.323,step*2-.054,.079,.087,"brushed")
        # Limited depth to avoid the main auditorium panelling.
        far=3.768 if self.d<0 else 4.873
        r=self.room
        p.box(x,far,4.694,w-.032,.228,9.621,"pane0")
        p.box(x,far*.5+.102,9.53,w,far-.101,.216,"stone")
        for k in (-1,1):
            p.box(x+k*(w*.5-.055),far/2+.176,4.747,.109,far-.342,9.509,"wall")
        for floor in (0.,3.661):
            p.box(x,far/2+.106,floor-.117,w-.074,far-.225,.225,"cinder")
            r.box(x,far-.201,floor+1.147,3.13,.317,2.263,"silver")
            for k in (-1,1):
                r.box(x+k*.721,far-.402,floor+1.092,1.39,.151,2.159,"pane1")
                r.box(x+k*3.793,far-.277,floor+1.48,1.74,.192,2.791,"stone")
                r.cyl(x+k*2.104,1.43,floor,.168,3.3,"cool",10)
                r.box(x+k*2.11,2.168,floor+3.14,1.19,.523,.076,"beam")
            r.box(x,2.12,floor+3.32,w-.12,far-.691,.168,"wall")
            r.box(x,.756,floor+1.184,w-.195,.035,.041,"brushed")
            for k in range(22):
                r.cyl(x+(k-10.5)*.415,.758,floor,.012,1.192,"silver",6)
        r.box(x,2.338,8.294,w-.218,far-.473,.121,"cinder")

    def north(self):
        a,b=g.PORTAL[1],g.NORTH
        end=g.CAP-.096
        high=[(y-.442,y+.442,4.73,8.004) for y in g.SLOTS]
        # Forward deck and two more doors with a lower sill. The large
        # first step on the previous south wall was not visible here.
        doors=[(44.083,46.496,g.PEDESTAL,4.013),
               (56.766,59.121,0.,2.697),(74.627,76.798,0.,2.736)]
        lower=[(38.216,40.694,1.433,3.613),(50.612,53.135,1.411,3.647),
               (60.234,62.769,1.375,3.696),(69.158,71.526,1.4,3.591)]
        windows=high+lower+doors
        p=self.p
        for sub in subtract((a,b,-.113,end),windows):
            self.plane(p,.002,.286,sub,"ash1" if sub[2]>=4.73 else "clad")
        for z in (3.953,4.267,9.125,9.377,11.509,11.786):
            for region in subtract((a,b,z-.013,z+.013),windows):
                self.plane(self.q,-.013,.017,region,"weatherbar")
        for port in [a+.021,47.364,66.348,77.312]:
            x=self.d*port
            p.box(x,-.151,4.371,.576,.509,8.963,"stone")
            self.q.box(x,-.244,8.886,.652,.434,.12,"metal")
            self.q.box(x,-.158,4.273,.599,.56,.095,"ash2")
        for k in range(1,37):
            y=a+(b-a)*k/37
            for region in subtract((y-.006,y+.006,8.94,end),windows):
                self.plane(self.q,-.003,.018,region,"weatherbar")
        for opening in high:self.window(opening,.203,1,2)
        for opening in lower:self.window(opening,.177,2,1)
        for opening in doors:
            self.window(opening,.194,2,1,True)
            l,r,u,v=opening
            x=self.d*(l+r)*.5
            self.trim.box(x,-.047,v+.144,.571,.092,.161,"silver")
            self.trim.box(x,-.097,v+.155,.507,.019,.116,"beam")
        for y in (48.724,65.124,80.698):
            x=self.d*y
            self.trim.cyl(x,-.109,.089,.057,end-.107,"clad",9)
            for i in range(8):
                self.trim.cyl(x,-.108,.521+i*1.712,.067,.062,"rail",8)
            self.trim.tube((x,-.109,.111),(x,-.276,.058),.057,"rail",9)


def build(c,key):
    for d in (-1,1):
        w=Wing(c,key,d)
        with w.frame:
            w.hall_window()
            w.gallery()
            w.north()
