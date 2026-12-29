"""Independent, reversible Rabe house for the 2026 Gulou camera tests.

JJC4 sheet 51a gives a first floor, south and east elevations and a section.
Read relative distances inside a view, not lengths off a browser preview.
The national grid stays fixed. The original facade width is the metric datum.
Compare the entrance, doors, lights and railing with university VR08 and the
site photographs of sheet 50b. The back, colours and interiors are estimates.
"""
import math,hashlib
import numpy as np
from summerforms6 import Mesh
from courtyard6 import box,z,BOX

W,E=111.160,124.240
S=-739.100
D=12.75
R=3.35
N=S+D
A=113.746
P=S-3.043
B=-11.567
FL=.864
T=5.065
PARAPET=T-.151
ORB=3.118
ROOF=9.042
DOOR=1.437
LAMP=1.679
LSTEP=P-.35
STAIR=LSTEP-1.372
MAT=STAIR-1.775
HALF=2.167
STONE='bdb098/9'
CAP='bbb19f/9'
PLINTH='706857/9'
BRICK='847f75/3'
WHITE='e1d4b9'
PALE='d3c7ae'
SHADOW='887d69/9'
PANE='52605a/2'
HALL='332920/17'
TILE='545554/10'
LEAD='42433d/6'
RED='992423'
BASE='775d45/17'


class Wall:
    """Plan moves to the right in the facade; positive depth faces outside."""
    def __init__(self,g,x,y,direction):
        self.g=g
        self.x=x;self.y=y
        self.phi=math.pi*.5*direction
        self.c=round(math.cos(self.phi))
        self.s=round(math.sin(self.phi))

    def point(self,u,h,t):
        return np.array([self.x+u*self.c+t*self.s,self.y+u*self.s-t*self.c,B+h])

    def block(self,u,h,t,w,r,d,c):
        if min(w,r,d)<.0001:raise ValueError(('Thin member',w,r,d,c))
        x,y,p=self.point(u,h,t)
        box(self.g,x,y,p,w,d,r,c,self.phi)

    def rod(self,a,b,r,c,n=9,r2=None):
        self.g.tube([self.point(*a),self.point(*b)],[r,r2 or r],c,n=n)

    def surface(self,pts,c):
        self.g.add([self.point(*p) for p in pts],[[0,i,i+1] for i in range(1,len(pts)-1)],c)

    def panel(self,a,b,h,t,c,depth=.324):
        if b-a<.0006 or t-h<.0006:return
        self.block((a+b)*.5,(t+h)*.5,-depth*.5,b-a,t-h,depth,c)

    def solid(self,a,b,holes,low=0,high=ROOF,c=BRICK,d=.324):
        # Horizontal courses stop at reveals. True openings are required for
        # the light entering the stairs and the view through the vestibule.
        levels=sorted({low,high}|{p for r in holes for p in r[2:4] if low<p<high})
        for u,v in zip(levels,levels[1:]):
            cut=sorted((x-w/2,x+w/2) for x,w,k,l in holes if k<v and l>u)
            end=a
            for left,right in cut:
                if left<end-.0005 or right>b+.0005:raise ValueError(('Overlap',left,right,end,b))
                self.panel(end,left,u,v,c,d)
                end=right
            self.panel(end,b,u,v,c,d)

    def foot(self,a,b):
        for l,k in [(-.39,.763),(.768,.819)]:
            self.block((a+b)*.5,(k+l)*.5,.02,b-a,k-l,.158 if l<0 else .231,PLINTH if l<0 else CAP)

    def sash(self,x,h,w,r,n=2,m=3,deep=0.,sill=True):
        # Each opening has timber reveals, two stepped frames, rails,
        # narrow glazing bars, a deep sill and separate cast head stone.
        z0=h+r*.5;t=-.091+deep
        self.block(x,z0,t-.038,w-.119,r-.121,.024,PANE)
        for sign in [-1,1]:
            u=x+sign*(w*.5-.042)
            self.block(u,z0,t,.095,r,.21,WHITE)
            self.block(u-sign*.041,z0,t+.083,.049,r-.102,.084,PALE)
            self.block(x,z0+sign*(r*.5-.052),t,w-.094,.104,.206,WHITE)
        cap=r*.229
        self.block(x,h+r-cap,t+.048,w-.141,.081,.118,WHITE)
        for s in range(1,n):
            xx=x+w*(s/n-.5)
            self.block(xx,z0,t+.05,.062,r-.15,.116,PALE)
            self.block(xx,z0,t+.115,.031,r-.19,.037,WHITE)
        for j in range(1,m):
            self.block(x,h+(r-cap)*j/m,t+.036,w-.153,.036,.053,PALE)
        if sill:
            self.block(x,h-.082,.031,w+.386,.148,.29,CAP)
            self.block(x,h-.156,.077,w+.279,.045,.241,SHADOW)
            self.block(x,h+r+.122,.021,w+.356,.244,.205,STONE)
            self.block(x,h+r+.229,.047,w+.398,.046,.247,CAP)

    def head(self,u,w,top):
        for h,height,depth,extra,mat in [(top-.181,.228,.187,.0,STONE),
                (top-.055,.069,.282,.145,SHADOW),(top+.032,.114,.344,.244,CAP),
                (top+.108,.047,.397,.278,LEAD)]:
            self.block(u,h,.035,w+extra,height,depth,mat)


def square(data):
    g=Mesh(data,'rabe_51a_envelope')
    width=E-W
    extension=7.412
    # Two solid slabs retain a western stairwell. The rear wing covers
    # only its western bay, matching the return on the plan and east view.
    for x,y,w,d in [((W+E)*.5,S+D*.5,width,D),(W+extension*.5,N+R*.5,extension,R)]:
        box(g,x,y,B+.171,w,d,1.302,PLINTH)
        box(g,x,y,B+FL-.026,w-.033,d-.029,.049,'8d765c/17')
        box(g,x,y,B+ROOF-.217,w-.117,d-.117,.179,'a09581')
    for x0,x1,y0,y1 in [(W,W+4.08,S,S+6.084),(W,W+4.08,S+9.501,N),
            (W+4.08,E,S,N),(W,W+extension,N,N+R)]:
        box(g,(x0+x1)*.5,(y0+y1)*.5,B+T-.123,x1-x0,y1-y0,.264,BASE)
    front=Wall(g,W,S,0)
    lower=[(6.46,2.189,2.015,4.061),(10.61,2.164,2.015,4.061)]
    upper=[(1.469,1.206,6.426,8.407),(3.079,.979,T,8.397),
           (6.502,1.195,6.392,8.431),(10.636,2.172,6.112,8.421)]
    front.solid(0,width,[(A-W,2*HALF-.376,FL,T-.239)]+lower+upper,FL)
    front.foot(HALF+A-W,width)
    front.foot(0,A-W-HALF)
    for i,(u,w,k,l) in enumerate(lower+upper):
        front.sash(u,k,w,l-k,3 if i<2 else 4 if i==5 else 2,1 if i<2 else 3,sill=i!=3)
        if i==3:
            front.block(u,k+.438,.015,w-.101,.801,.092,WHITE)
            front.block(u,k+.437,.061,w-.247,.576,.059,PALE)
    for u in (6.392,10.724):
        front.block(u,.439,.117,.642,.38,.056,'413b31/6')
        for j in range(6):front.block(u-.24+j*.091,.439,.162,.029,.353,.042,SHADOW)
    for u in (4.901,12.711):
        front.rod((u,.314,.103),(u,ROOF,.102),.067,'786e5a/6')
        for h in [1.179,3.881,6.437,8.444]:front.block(u,h,.097,.167,.044,.163,LEAD)
    for side,x,origin,heading in [('east',E,S,1),('west',W,N+R,3)]:
        east=side=='east'
        face=Wall(g,x,origin,heading)
        span=D if east else R+D
        cols=[(1.684,1.16),(4.674,1.172),(10.01,2.223)] if east else [
            (1.68,1.02),(5.807,2.156),(9.9,2.423),(13.13,1.138),(15.122,1.006)]
        holes=[(u,w,k,k+2.047) for u,w in cols for k in (2.029,6.129)]
        face.solid(0,span,holes,FL)
        face.foot(0,span)
        for u,w,k,l in holes:face.sash(u,k,w,l-k,3 if w>1.8 else 2)
        for u in ([.043,6.467,7.501,D-.024] if east else [.09,3.43,8.1,15.94]):
            face.block(u,(ROOF+FL)*.5,.066,.194,ROOF-FL,.167,BRICK)
            for h in [FL+.22,T,ROOF-.26]:face.block(u,h,.104,.219,.146,.196,STONE)
    # The infill around the north-east side entrance is a lower return.
    face=Wall(g,E,N,2)
    cols=[(1.476,1.648),(4.042,1.684)]
    holes=[(u,w,h,h+2.024) for u,w in cols for h in (2.078,6.198)]
    face.solid(0,width-extension,holes,FL)
    face.foot(0,width-extension)
    for a,w,k,l in holes:face.sash(a,k,w,l-k,2)
    face=Wall(g,W+extension,N,1)
    face.solid(0,R,[(.872,1.137,FL,3.568),(1.664,1.287,5.997,8.017)],FL)
    face.foot(0,R)
    face.sash(1.664,5.997,1.287,2.02)
    face.block(.872,2.213,-.066,1.132,2.701,.11,'68513b/17')
    for j in range(5):face.block(.872,1.171+j*.498,.009,.904,.314,.044,'866347/17')
    face.block(.872,3.672,.148,1.642,.186,.569,CAP)
    for k in range(6):
        r=(6-k)*FL/6
        face.block(.884,r*.5-.242,.162+.326*k,1.449,r+.484,.326,PLINTH)
        face.block(.884,r-.021,.174+.326*k,1.513,.06,.351,CAP)
    face=Wall(g,W+extension,N+R,2)
    holes=[(x,w,h,h+2.) for x,w in [(1.476,1.152),(4.815,2.139)] for h in (2.104,6.177)]
    face.solid(0,extension,holes,FL)
    face.foot(0,extension)
    for u,w,k,l in holes:face.sash(u,k,w,l-k,2)
    g.finish()


def porch(data):
    # Balcony curb projects lower than the interior second-storey floor.
    T=PARAPET
    g=Mesh(data,'rabe_51a_porch')
    e=Wall(g,A,P,0)
    e.solid(-HALF,HALF,[(0,DOOR*2,FL,T-.335)],FL,T)
    e.foot(-HALF,-DOOR)
    e.foot(DOOR,HALF)
    for x,y,sign in [(A-HALF,S,3),(A+HALF,P,1)]:
        u=Wall(g,x,y,sign)
        u.solid(0,S-P,[(1.553,1.071,2.017,4.108)],FL,T)
        u.sash(1.553,2.017,1.071,2.091)
        u.foot(0,S-P)
        u.head((S-P)*.5,S-P,T)
    e.head(0,2*HALF,T)
    room=S-P
    box(g,A,(P+S)*.5,B+.163,2*HALF,room,1.31,PLINTH)
    box(g,A,(P+S)*.5,B+FL-.02,2*HALF,room,.043,'887353/17')
    box(g,A,(P+S)*.5,B+T-.121,2*HALF,room,.263,STONE)
    box(g,A,(P+S)*.5,B+FL+.014,1.452,room+.086,.018,'822125')
    g.finish()
    g=Mesh(data,'rabe_08_transom_and_door')
    e=Wall(g,A,P,0)
    # Low white panels, square glass lights and the dark open central leaf.
    for u in [-DOOR+.041,-.553,.553,DOOR-.041]:
        e.block(u,2.719,.002,.115,3.741,.184,PALE)
        e.block(u,2.768,.105,.064,3.625,.083,WHITE)
    for u in [-.961,.961]:
        e.block(u,1.614,-.023,.809,1.485,.112,PALE)
        for h in [1.124,1.577,2.016]:
            e.block(u,h,.038,.725,.379,.037,'c7b999')
            e.block(u,h,.063,.66,.306,.032,WHITE)
        e.sash(u,2.304,.815,.996,2,2,sill=False)
    for h in [FL+.047,3.313,4.436]:e.block(0,h,.027,DOOR*2,.101,.178,PALE)
    for u,w,n in [(-.961,.815,2),(0.,1.055,3),(.961,.815,2)]:
        e.sash(u,3.381,w,1.055,n,2,sill=False)
    # Open inwards, into the vestibule. No billboard over the doorway.
    e=Wall(g,A+.481,P+.61,1)
    e.block(0,2.062,0.,1.093,2.397,.089,'ccba9b/17')
    e.block(0,2.407,-.052,.914,1.241,.041,'40392b/2')
    for h in [1.173,1.551]:e.block(0,h,-.052,.856,.327,.041,PALE)
    e.rod((.419,1.827,-.109),(.419,1.992,-.109),.019,'978057/6',10)
    g.finish()
    g=Mesh(data,'rabe_51a_seven_roundels')
    e=Wall(g,A,P-.055,0)
    for h,w,r in [(T+.198,4.484,.115),(T+1.329,4.622,.104),(T+1.404,4.668,.053)]:
        e.block(0,h,.032,w,r,.253,CAP)
    for u in [-2.03,2.03]:
        e.block(u,T+.785,.018,.267,1.142,.252,STONE)
        e.block(u,T+1.223,.021,.311,.088,.294,CAP)
        e.block(u,T+.331,.021,.29,.135,.284,CAP)
    for i in range(7):
        u=(i-3)*.531
        for v in [u-.259,u+.259]:
            e.block(v,T+.751,-.021,.036,1.011,.106,STONE)
        for v in [T+.377,T+1.154]:
            e.block(u,v,.023,.115,.281,.168,CAP)
        for j in range(32):
            a,b=j*math.tau/32,(j+1)*math.tau/32
            rim=[]
            for dep in [-.063,.108]:
                for r,t in [(.146,a),(.245,a),(.245,b),(.146,b)]:
                    rim.append(e.point(u+r*math.cos(t),T+.768+r*math.sin(t),dep))
            g.add(rim,BOX,CAP)
        for sign in [-1,1]:
            for k in [-1,1]:
                e.rod((u+sign*.111,T+.77+k*.192,.014),
                      (u+sign*.227,T+.77+k*.51,.014),.034,STONE,n=7)
    for k in [-1,1]:
        side=Wall(g,A+k*2.032,P if k==1 else S,1 if k==1 else 3)
        side.block(room*.5,T+.834,.0,room,1.064,.197,BRICK)
        side.block(room*.5,T+1.36,.0,room,.135,.236,CAP)
    g.finish()


def stairs(data):
    g=Mesh(data,'rabe_08_five_steps')
    landing=P-LSTEP
    tread=(LSTEP-STAIR)/4
    for i in range(5):
        h=FL*(5-i)/5
        y=P-landing*.5 if not i else LSTEP-tread*(i-.5)
        d=landing if not i else tread
        box(g,A,y,B+h*.5-.1,3.505,d,h+.176,PLINTH)
        box(g,A,y,B+h-.033,3.522,d+.043,.066,STONE)
        # Short pile wrapping over the edge, red top on each individual tread.
        box(g,A,y-.014,B+h+.008,2.783,d+.036,.016,RED)
        box(g,A,y-d*.5-.028,B+h-FL/10+.002,2.783,.013,FL/5+.003,RED)
        for sign in [-1,1]:
            x=A+sign*1.584
            box(g,x,y,B+h*.5+.111,.311,d+.004,h+.377,PLINTH)
            box(g,x,y,B+h+.325,.326,d+.025,.058,CAP)
    # Match the height of every corner of the stone crossing. The carpet is
    # flat against the paving, not a bridge from the landing to the courtyard.
    knots=[A-1.74,112.,114.,A+1.74]
    knots=sorted(set(v for v in knots if A-1.74<=v<=A+1.74))
    for a,b in zip(knots,knots[1:]):
        box(g,(a+b)*.5,(STAIR+MAT)*.5-.021,.008,b-a,STAIR-MAT,.015,'b0252a',grade=True)
    g.finish()
    g=Mesh(data,'rabe_08_entrance_lanterns')
    for sign in [-1,1]:
        x=A+sign*LAMP
        y=LSTEP+.111
        brass='664f31/6'
        black='403931/6'
        box(g,x,y,B+FL+.111,.427,.459,.297,STONE)
        box(g,x,y,B+FL+.28,.49,.488,.082,CAP)
        g.loft([(x,y,B+k,r,r) for k,r in [(1.16,.129),(1.296,.119),(1.347,.083),
                (1.5,.061),(1.601,.04),(ORB-.237,.036),(ORB-.193,.084),(ORB-.119,.088)]],black,n=15)
        for k,r in [(1.307,.127),(1.49,.075),(ORB-.193,.099)]:
            g.tube([[x,y,B+k],[x,y,B+k+.026]],[r,r],brass,n=14)
        g.ball([x,y,B+ORB],[.155,.155,.163],'f0d28e',n=22,k=12)
    g.finish()


def roof_build(data):
    g=Mesh(data,'rabe_51a_roof')
    # The eaves project past the south wall. Four sloped fields meet behind
    # the dormer. The back return has its own ridge and two small stacks.
    def ridge(pts,d=.083,c=LEAD):
        g.tube(pts,[d]*len(pts),c,n=8)
    def field(a,b,c,d):
        pts=np.asarray([a,b,c,d])
        tri=[[0,1,2],[0,2,3]] if np.linalg.norm(d-c)>.001 else [[0,1,2]]
        g.add(pts,tri,TILE)
        # Shallow shadow at each overlap. Follow the pitch on all slopes.
        for t in np.arange(.039,.98,.0341):
            p=a*(1-t)+d*t+[0,0,.012]
            q=b*(1-t)+c*t+[0,0,.012]
            if np.linalg.norm(p-q)>.028:ridge([p,q],.012,'474840/10')
    def heap(x0,x1,y0,y1,h,k,axis):
        q=np.array([[x0,y0,B+h],[x1,y0,B+h],[x1,y1,B+h],[x0,y1,B+h]])
        u,v=(x0+x1)*.5,(y0+y1)*.5
        v0,v1=axis
        top=np.array([[u,v0,B+k],[u,v0,B+k],[u,v1,B+k],[u,v1,B+k]])
        for i in range(4):
            j=(i+1)%4
            field(q[i],q[j],top[j],top[i])
            ridge([q[i],top[i]],.068,'494942/10')
            ridge([q[i],q[j]],.064,'333530/6')
        if abs(v0-v1)>.002:ridge([top[0],top[2]],.093,'474740/10')
        box(g,u,v,B+h-.091,x1-x0,y1-y0,.146,'746853/17')
        box(g,u,v,B+h-.174,x1-x0-.151,y1-y0-.149,.044,'bfb192/9')
    heap(W-.566,E+.566,S-.566,N+.472,ROOF,13.199,(S+6.33,S+6.79))
    heap(W-.392,W+7.846,N-3.21,N+R+.377,ROOF-.028,11.169,(N-.573,N+.457))
    for x,y,dir in [((W+E)*.5,S+1.08,0),(E-1.108,S+D*.516,1),
                    (W+1.108,S+D*.483,3),((W+E)*.5,N-1.08,2)]:
        f=Wall(g,x,y,dir)
        f.solid(-1.573,1.573,[(0,2.765,9.619,11.326)],9.137,11.461,c='877763/17',d=.196)
        f.sash(0,9.619,2.765,1.707,4,sill=False)
        f.surface([(-1.578,11.441,0),(1.578,11.441,0),(0,12.639,0)],'8b785f/17')
        for sign in (-1,1):
            u=1.574*sign
            f.surface([(u,9.411,0),(u,11.441,0),(u,11.441,-2.63)],'766956/17')
            f.surface([(0,12.726,.284),(u*1.173,11.407,.284),
                       (u*1.173,11.407,-2.75),(0,12.726,-4.74)],TILE)
            f.rod((0,12.708,.284),(u*1.171,11.407,.284),.077,'594b3d/17',5)
            f.rod((0,12.61,.291),(u*1.15,11.327,.291),.039,'aaa082/9',5)
        f.rod((0,12.721,.31),(0,12.721,-4.88),.083,TILE,7)
        f.block(0,11.435,.083,3.669,.071,.157,CAP)
    for x,y,h in [(W+.765,S+3.423,12.417),(E-.855,N-3.224,12.176)]:
        box(g,x,y,B+10.69,.587,.692,2*(h-10.69),BRICK)
        box(g,x,y,B+h,.817,.857,.186,CAP)
        box(g,x,y,B+h+.102,.497,.553,.059,'423a2e')
    g.finish()


def inside(data):
    g=Mesh(data,'rabe_51a_vestibule_and_stair')
    timber='6c4730/17'
    paint='85765d'
    # Cross wall and dogleg by the western stair. Approximate plan from
    # the catalogue. The passage aligned to the entry remains open.
    length=6.142
    w=Wall(g,W,S+length,0)
    w.solid(0,E-W,[(A-W,1.211,FL,3.782),(8.299,1.426,FL,3.55)],FL,T-.09,c=paint,d=.173)
    w.solid(0,E-W,[(A-W,1.211,T,7.92)],T,ROOF-.26,c=paint,d=.173)
    u=Wall(g,W+4.188,S,1)
    u.solid(0,D,[(2.771,1.11,FL,3.58),(7.821,1.191,FL,3.657),
                 (2.734,1.188,T,7.833),(7.732,1.229,T,7.719)],FL,ROOF-.232,c=paint,d=.167)
    for k in [1.983,4.812]:
        box(g,W+3.944,S+k,B+2.382,.089,1.389,2.317,'853e2c')
        box(g,W+3.873,S+k,B+2.426,.061,1.174,1.608,'bdac92')
        for j in range(4):
            box(g,W+3.831,S+k,B+1.786+j*.309,.027,.875,.136,'81755e')
    # The right-hand display is geometric. The archival exhibits are not
    # reproduced. A chair and a small desk echo the institutional photograph.
    for x,y in [(W+1.284,S+2.248),(W+2.142,S+3.392)]:
        for i in [-1,1]:
            for j in [-1,1]:
                box(g,x+i*.216,y+j*.201,B+FL+.243,.041,.039,.484,timber)
            box(g,x+i*.214,y+.201,B+FL+.719,.049,.05,.553,timber)
        box(g,x,y,B+FL+.478,.472,.487,.075,'936949/17')
        for h in [.784,.916]:box(g,x,y+.206,B+FL+h,.43,.057,.104,timber)
    for k in [-1,1]:
        for j in [-1,1]:
            box(g,W+1.146+k*.331,S+3.647+j*.566,B+FL+.408,.072,.072,.805,timber)
    box(g,W+1.146,S+3.647,B+FL+.826,.834,1.272,.098,timber)
    box(g,W+1.158,S+3.787,B+FL+.901,.312,.448,.059,'aa9b7f')
    # Two flights with actual treads, landings and handrails in section.
    rise=(T-FL)/24
    x=W+.773
    for j in range(2):
        sign=1 if j==0 else -1
        yy=S+6.841+j*1.577
        h=FL+12*rise*j
        for i in range(12):
            xx=x+(.249*i if not j else .249*(11-i))
            top=B+h+rise*(i+1)
            box(g,xx,yy,top-.112,.253,1.116,.222,'83644b/17')
            box(g,xx,yy,top-.017,.268,1.139,.041,'a07c54/17')
            if i%2==0:box(g,xx,yy+sign*.516,top+.408,.041,.046,.829,timber)
        pts=[[x,yy+sign*.516,B+h+.88+rise*(1+j*11)],
             [x+.249*11,yy+sign*.516,B+h+.88+rise*(12-j*11)]]
        g.tube(pts,[.043,.043],timber,n=8)
    box(g,W+3.902,S+7.651,B+FL+12*rise-.092,.562,2.781,.188,timber)
    g.finish()


def rebuild(data,scene):
    rows=[24,25]
    expected=['gulou_bld_156229064_envelope_06','gulou_bld_156229064_details_06']
    if [scene.objects[i][1] for i in rows]!=expected or any(
            scene.objects[i][0]!='gulou_bld_osm_156229064_06' for i in rows):
        raise ValueError('Old Rabe mesh indices changed')
    before=len(data.meshes)
    square(data)
    porch(data)
    stairs(data)
    roof_build(data)
    inside(data)
    names=[n for n,*_ in data.meshes[before:]]
    if len(names)!=len(set(names)):raise ValueError('House names')
    return dict(rows=rows,names=expected,objects=names,metric_width=E-W,
                axis=A,door_fraction=(A-W)/(E-W),runner=[A,MAT,B],porch=[A,P,B+FL],
                shaft=B+ROOF,sha256=hashlib.sha256(b'24 25\n').hexdigest(),
                sources=['JJC4 sheet 51a, south/east elevation and plan','JJC4 sheet 50b','VR08'])
