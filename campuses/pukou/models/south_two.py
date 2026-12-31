"""Xuefu Road entrance at the south end of Jinling Avenue.

The campus map calls it South Gate Two. The 'west gate' is the name
on the referenced panorama. Fences and fittings describe that view only.
"""
from contextlib import contextmanager
from math import sin,cos,pi,ceil,hypot,atan2
import dining as g
import jinling_lane
import xiping as x
from residence_wings import place
from masonry import SchoolWalls
from west_court import barrier,plant,Q,slope
from life import bicycle

KEY="south2"
Z=x.BASE


@contextmanager
def part(c,name,a=0.,b=0.,yaw=0.,detail=0):
    with place(c,KEY,name,a,b,yaw,detail) as p,p.at(0.,0.,Z):
        yield p


def block(c,a,b,w,d,h,z=0.,yaw=0.):
    barrier(c,KEY,a,b,w,d,z+Z,h,yaw)


def posts(c):
    left,right,line,h=x.POSTS
    for j,a in enumerate((left,right)):
        with part(c,("west_pier","east_pier")[j],a,line) as p:
            p.box(0.,0.,.122,1.203,1.297,.509,"granite")
            p.box(0.,0.,.427,1.016,1.113,.132,"stone")
            p.box(0.,0.,(h-.287)*.5,.923,.986,h-.39,"pearl")
            for k in (-1,1):
                p.box(.423*k,0.,2.242,.126,1.087,3.619,"marble_warm")
                p.box(0.,.513*k,2.24,.485,.076,3.524,"sandstone")
                p.box(0.,.558*k,2.14,.342,.031,3.017,"marble_cap")
                p.box(0.,.573*k,3.868,.202,.015,.203,"brushed")
                p.box(.482*k,0.,2.244,.035,.36,3.475,"stone")
                for i in range(6):
                    p.box(0.,k*.552,.563+.542*i,.717,.011,.009,"smoke")
            p.box(0.,0.,h-.623,.99,1.075,.103,"rail")
            p.box(0.,0.,h-.318,.898,.957,.558,"sky_glass")
            for side in (-1,1):
                for k in (-1,1):
                    p.box(side*.427,k*.462,h-.31,.061,.062,.571,"chrome")
            p.box(0.,0.,h-.039,1.037,1.104,.078,"metal")
        block(c,a,line,1.205,1.298,h)
    with part(c,"sliding_gates",0.,line,detail=1) as p:
        for u,t in ((left+1.394,1),(right-2.645,-1)):
            n=8 if t==1 else 23
            for k in range(n):
                a=u+(k-n*.5)*.147
                p.box(a,0.,.768,.055,.51,1.316,"brushed")
                for sign in (-1,1):
                    p.box(a,.287*sign,.744,.041,.043,1.341,"rail")
                    if k<n-1:
                        p.tube((a,.301*sign,.174),(a+.147,.301*sign,1.087),.016,"chrome",5)
                if not k%3:
                    p.box(a,0.,.118,.112,.673,.197,"tread")
            for z0 in (.235,1.39):p.box(u-.074,0.,z0,.147*n,.586,.051,"brushed")
            block(c,u-.074,line,n*.147,.68,1.41)


def glazed(p,u,v,yaw,w,top,lower=.913,panes=4):
    with p.at(u,v,0.,yaw):
        p.box(0.,.021,.5*(lower+top),w,.137,top-lower,"pane0")
        for i in range(panes):
            a=(i+.5)*w/panes-w/2
            p.box(a,-.016,.5*(lower+top),w/panes-.035,.109,top-lower-.051,
                  ("reflect","pane2","bay_glass","pane1")[i%4])
        for i in range(panes+1):
            p.box((i/panes-.5)*w,-.057,.5*(lower+top),.041,.091,top-lower+.033,"chrome")
        for z0 in (lower,top-.312,top):p.box(0.,-.067,z0,w+.082,.067,.049,"metal")
        p.box(0.,-.031,lower-.036,w+.126,.227,.046,"stone")


def lodge(c):
    l,r,b,t,h=x.LODGE
    a,y=(l+r)/2,(b+t)/2
    w,d=r-l,t-b
    block(c,a,y,w,d,h)
    with part(c,"lodge",a,y) as p:
        p.box(0.,0.,(h-.448)*.5,w-.233,d-.192,h+.054,"pearl")
        p.box(0.,0.,.267,w-.175,d-.142,.599,"granite")
        p.box(0.,0.,h-.365,w,d,.29,"stone")
        p.box(0.,0.,h-.18,w-.235,d-.211,.08,"seam")
        p.box(0.,0.,h-.103,w,.222,.179,"metal")
        for side in (-1,1):
            p.box(0.,side*(d-.215)*.5,h-.227,w,.218,.454,"pearl")
            p.box(side*(w-.215)*.5,0.,h-.224,.218,d,.453,"pearl")
            p.box(0.,side*d*.5,3.174,w+.059,.067,.056,"clad")
            for j in range(1,5):
                p.box((j/5-.5)*w,side*(d*.5-.089),1.959,.014,.039,2.769,"cool")
            for k in range(-2,3):
                p.box(1.201*k,side*(d*.25),h-.119,.029,d*.441,.049,"slate")
        glazed(p,-1.611,-d/2+.043,0.,1.751,2.754,1.38,2)
        glazed(p,1.511,-d/2+.043,0.,1.421,2.729,1.32,2)
        glazed(p,0.,d/2-.076,pi,3.651,2.491)
        glazed(p,-w/2+.068,0.,-Q,3.191,2.457)
        glazed(p,w/2-.079,1.06,Q,4.77,2.482,1.023,5)
        with p.at(w/2-.07,-2.49,0.,Q):
            p.box(0.,0.,1.301,1.497,.166,2.534,"gunmetal")
            p.box(0.,-.099,1.892,1.196,.117,1.17,"pane1")
            p.box(.463,-.183,1.135,.027,.053,.372,"chrome")
    with part(c,"awning",r,0.) as p:
        p.block(-.085,3.408,-252.53,-242.964,2.654,2.744,"sky_glass")
        p.block(-.114,.052,-252.69,-242.827,2.517,2.806,"metal")
        for j in range(9):
            a=-252.53+9.566*j/8
            p.box(1.671,a,2.751,3.462,.071,.064,"pearl")
            if j%4:continue
            p.cyl(3.117,a,-.058,.067,2.751,"brushed",8)
            p.tube((3.11,a,2.068),(2.275,a,2.636),.05,"pearl",6)
            block(c,r+3.117,a,.145,.145,2.713)
        p.box(3.338,-247.747,2.702,.135,9.692,.177,"pearl")
        p.block(-6.57,-.512,t+.031,t+1.58,2.461,2.592,"pane2")
        for k in range(5):p.box(-6.566+k*1.51,t+.818,2.625,.054,1.632,.098,"rail")


def booth(c):
    l,r,b,t,h=x.BOOTH
    a,y=(l+r)/2,(b+t)/2
    w,d=r-l,t-b
    block(c,a,y,w+.162,d+.551,h)
    with part(c,"control_booth",a,y) as p:
        p.box(0.,0.,.038,w+.166,d+.634,.271,"slate")
        p.box(0.,0.,h/2,w-.085,d-.117,h-.094,"gunmetal")
        p.box(0.,0.,h-.153,w+.102,d+.171,.218,"rail")
        p.box(0.,0.,h-.384,w+.056,d+.105,.145,"gunmetal")
        for side in (-1,1):
            glazed(p,0.,side*(d/2-.017),0. if side<0 else pi,w-.118,h-.57,1.073,1)
            glazed(p,side*(w/2-.019),.511,side*Q,1.529,h-.57,1.073,2)
            p.box(side*(w/2-.016),-.751,1.337,.107,.935,2.145,"slate")
            p.box(side*(w/2+.04),-.741,1.749,.057,.711,.954,"reflect")
            p.box(0.,side*d/2,h-.067,w+.09,.051,.072,"chrome")
        for i in range(3):p.box(0.,-d/2,.302+i*.128,w-.146,.062,.026,"rail")
        p.box(.413,-d/2-.045,1.373,.37,.028,.159,"court_red")
        p.box(.412,-d/2-.063,1.363,.244,.018,.049,"ivory")
        p.box(-.32,.394,h+.099,.271,.232,.271,"dark")

def shelter(c):
    kit=SchoolWalls(c,KEY)
    l,r,b,t,h=x.SHELTER
    u,v=(l+r)*.5,(b+t)*.5
    a,d=(r-l)*.5,(t-b)*.5
    with part(c,"cycle_shelter",u,v) as p:
        p.box(0.,0.,h-.104,2*a,2*d,.158,"seam")
        for i in (-1,1):
            p.box(i*(a-.044),0.,h-.089,.12,2*d,.178,"dining_ceramic")
            p.box(0.,i*(d-.039),h-.092,2*a,.125,.184,"dining_ceramic")
        p.box(0.,0.,h-.245,.117,2*d,.152,"dining_ceramic")
        for i in range(9):
            y=(i*.25-1)*(d-.267)
            p.box(0.,y,h-.245,2*a,.135,.167,"dining_ceramic")
            p.box(0.,y,h-.03,2*a,.05,.084,"rust")
            if i%4:continue
            p.box(.037,y,1.468,.248,.191,2.936,"dining_ceramic")
            p.box(.037,y,.119,.363,.333,.262,"rail")
            for sign in (-1,1):
                p.tube((.037,y,2.432),(1.26*sign,y,h-.288),.08,"dining_ceramic",6)
        for sign in (-1,1):
            # Own simplified graphic shapes, no traces of the original ads.
            y=sign*d*.489
            p.box(.057,y,1.787,.115,4.351,1.822,"gunmetal")
            p.box(.003,y,1.831,.114,4.173,1.646,"blue_rubber" if sign>0 else "tray_green")
            for i in (-1,1):
                p.box(.006,y,1.824+i*.852,.222,4.31,.084,"charcoal")
            for k in range(4):
                p.box(-.062,y-.936,1.681+.173*k,.039,1.634-.187*k,.054,"ivory")
            p.box(-.06,y+.852,1.823,.058,1.473,1.106,"yellow" if sign>0 else "dove")
            p.box(-.079,y+.897,1.594,.05,1.114,.604,"white_tile")
    block(c,u,v,.373,2*d,h)
    with part(c,"stands",0.,0.,detail=1) as p:
        for side in (-1,1):
            x0=u+1.166*side
            p.box(x0,v,.042,.155,2*d-.197,.089,"rail")
            for j in range(20):
                y=b+.538+j*.648
                colour=("teal","blue","car_green","yellow","brushed")[j%5]
                if (j+side)%13!=3:
                    kit.repeat(p,"parked_"+colour,(x0+.078*sin(j*3.),y,.004,Q*side+.072*cos(j)),
                               bicycle,colour)
                p.box(x0,y-.302,.112,.532,.045,.271,"brushed")
            block(c,x0,v,1.897,2*d-.266,1.167)


def divider(c,p,u,v,a,b,h=.828):
    w=hypot(a-u,b-v)
    yaw=atan2(b-v,a-u)
    with p.at((a+u)*.5,(b+v)*.5,0.,yaw):
        n=ceil(w/2.97)
        for k in range(n+1):
            y=-w*.5+w*k/n
            p.box(y,0.,h/2,.062,.064,h,"pearl")
            p.box(y,0.,.049,.223,.389,.114,"rail")
        for z in (.189,h-.047):p.box(0.,0.,z,w,.042,.062,"white")
        m=max(2,round(w/.234))
        for j in range(m):p.box(w*((j+.5)/m-.5),0.,h*.5+.076,.023,.025,h-.205,"pearl")
    block(c,(a+u)*.5,(b+v)*.5,w,.171,h,yaw=yaw)


def control(c,old):
    with part(c,"lane_dividers",detail=1) as p:
        divider(c,p,-43.621,-253.871,-43.616,-280.278)
        divider(c,p,-28.816,-254.125,-28.341,-286.447)
        divider(c,p,-37.861,-264.121,-37.883,-270.49,.674)
        divider(c,p,-33.256,-253.476,-33.348,-266.241,.682)
    with part(c,"stops") as p:
        for a,b,y in ((-43.276,-28.595,-254.898),(-42.738,-39.714,-259.354),(-37.004,-29.014,-265.924)):
            n=round((b-a)/.526)
            w=(b-a)/n
            for j in range(n):
                with p.at(a+(j+.5)*w,y,0.):
                    shade="tread" if j%2 else "yellow"
                    slope(p,-w*.5,w*.5,-.213,-.08,.012,.051,.079,shade)
                    p.box(0.,0.,.018,w,.16,.066,shade)
                    slope(p,-w*.5,w*.5,.08,.213,.051,.012,.079,shade)
        for i,(a,b,y) in enumerate(((-38.773,-42.951,-263.832),(-30.204,-37.176,-259.305))):
            p.box(a,y,.576,.311,.321,1.167,"dining_ceramic")
            p.box(a,y,1.173,.321,.334,.121,"rail")
            p.box(a,y,.111,.338,.364,.157,"rail")
            p.box((a+b)*.5,y,1.045,abs(a-b),.074,.128,"white")
            n=int(abs(a-b)/.741)
            for k in range(n):
                p.box(a+(b-a)*(k+.5)/n,y,1.045,.313,.078,.134,"poppy")
            block(c,(a+b)*.5,y,abs(b-a)+.238,.37,1.272)
        for a,y in ((-29.578,-261.94),(-28.314,-262.141),(-31.549,-267.016),(-26.327,-253.92)):
            p.box(a,y,.067,.429,.429,.099,"tread")
            for i in range(5):
                p.frustum(a,y,.092+.113*i,.211-.033*i,.179-.033*i,.119,
                          "yellow" if i%2==0 else "tread",8)
            block(c,a,y,.41,.41,.667)
    with part(c,"signs",-25.83,-255.978,detail=1) as p:
        p.cyl(0.,0.,-.18,.061,4.415,"metal",8)
        for j in range(4):
            z=1.957+j*.637
            with p.at(.011,0.,z):
                p.tube((0.,-.088,0.),(0.,-.179,0.),.324,"bright_gold" if j==2 else "poppy",24)
                p.tube((0.,-.18,0.),(0.,-.192,0.),.257,"pearl",24)
                if j!=1:p.tube((-.198,-.195,.19),(.198,-.195,-.19),.038,"poppy",6)
                else:
                    from details import sign
                    sign(p,"10",0.,-.197,0.,.277,"dark",thick=.009)
        block(c,-25.83,-255.978,.425,.391,4.17)
    if old:
        with part(c,"temporary_violet",-45.794,-258.083) as p:
            for side in (-1,1):
                for k in (-1,1):
                    y=k*2.893
                    p.box(side*1.568,y,1.149,.065,.065,2.36,"metal")
                    block(c,-45.794+side*1.568,-258.083+y,.081,.081,2.415)
                with p.at(yaw=Q*side):
                    slope(p,-3.073,3.073,0.,1.744,2.919,2.357,.095,"lilac")
                    p.box(0.,1.708,2.262,6.152,.07,.248,"lilac")
                    for k in (-1,1):p.tube((k*3.021,1.648,2.296),(k*3.021,0.,2.853),.044,"metal",6)

def avenue(c,s):
    """Connect the apron to the mapped road; allow for registration error."""
    with part(c,"concourse") as p:
        p.block(-43.714,-28.154,-291.333,-239.498,-.298,0.,"concrete")
        p.block(-47.791,-43.714,-291.333,-253.124,-.246,.007,"terrace_rose")
        p.block(-47.791,-43.714,-253.124,-242.865,-.276,.018,"walk")
        p.block(-54.811,-47.791,-291.333,-252.583,-.251,.012,"light_walk")
        p.block(-28.154,-19.488,-291.333,-253.047,-.271,.003,"walk")
        p.prism([(-47.791,-291.333),(-54.023,-301.922),(-19.532,-301.922),
                 (-28.154,-291.333)],-.249,.012,"concrete")
    with part(c,"paving_joints",detail=1) as p:
        for a in (-42.916,-37.76,-33.418,-28.591):p.box(a,-265.44,.001,.033,51.73,.005,"seam")
        for i in range(8):p.box(-35.934,-290.449+i*6.554,.001,15.504,.039,.005,"smoke")
        for a in (-47.796,-43.726,-28.162):
            p.box(a,-272.244,.015,.086,38.116,.026,"stone")
        for i in range(18):
            p.box(-45.768,-290.719+i*2.091,.009,4.002,.016,.006,"stone")
        for a,b in ((-45.094,-273.62),(-29.177,-284.611),(-35.689,-251.223)):
            p.cyl(a,b,.003,.312,.009,"rail",16)
            p.cyl(a,b,.012,.293,.004,"slate",16)
            for j in range(-2,3):p.box(a+.079*j,b,.018,.017,.394,.005,"rail")
    with part(c,"rail_fence") as p:
        for u,v,a,b in ((-54.866,-252.873,-54.866,-291.25),
                         (-19.511,-252.851,-19.511,-290.281),
                         (-54.867,-252.873,-63.761,-252.873),
                         (-27.034,-252.835,-15.375,-252.835)):
            d=hypot(a-u,b-v)
            yaw=atan2(b-v,a-u)
            U,V=(a+u)*.5,(b+v)*.5
            with p.at(U,V,0.,yaw):
                p.box(0.,0.,-.016,d,.243,.32,"stone")
                n=round(d/3.282)
                for i in range(n+1):
                    p.box(d*(i/n-.5),0.,.917,.106,.106,1.985,"iron")
                for h in (.235,1.437,1.672):
                    p.box(0.,0.,h,d,.061,.055,"iron")
                n=round(d/.217)
                for i in range(n):
                    a0=d*((i+.5)/n-.5)
                    p.box(a0,0.,.997,.027,.026,1.612,"iron")
                    p.frustum(a0,0.,1.782,.044,.007,.148,"iron",4)
            block(c,U,V,d,.234,1.913,yaw=yaw)
    s.free(*g.world(-36.5,-268.7),37.,64.12,g.ANGLE)
    for side in (-1,1):
        for i in range(12):
            v=-238.845+i*6.42
            if -187.<v<-165.:continue
            u=-36.055+jinling_lane.shift(v)+11.8*side+.422*sin(i)
            if v<-231.74 and side<0:continue
            plant(c,KEY,u,v,s.z(*g.world(u,v))-g.Z,"shade",i,.922+.164*cos(i))
    for i,(u,v) in enumerate(((-59.56,-248.303),(-54.557,-238.113),(-56.987,-264.716),
                              (-59.808,-277.58),(-16.15,-260.225),(-12.66,-275.135))):
        plant(c,KEY,u,v,s.z(*g.world(u,v))-g.Z,"fir" if i<3 else "shade",i,1.122-.177*sin(i))


def build(c,s):
    c.group(KEY,"南二门 · 金陵大道南口","prop","NJU 2024 · VR 2-16_f, 2-20_d",
            g.world(-36.15,-253.44),"estimate")
    posts(c)
    lodge(c)
    booth(c)
    shelter(c)
    control(c,getattr(c,"west_era","review")=="vr")
    avenue(c,s)


def cameras(c):
    def view(k,title,a,b,lens=25,ortho=None):
        c.camera(k,title,g.world(*a),g.world(*b),lens,ortho)
    u,south,h,angle,*_=x.STREET
    theta=angle*pi/180
    view("SouthTwo","南二门 · 门外金陵大道", (u,-south,h),
         (u+34*sin(theta),-south+34*cos(theta),h+.486),32)
    view("SouthTwoClose","南二门 · 校门与自行车棚",(-39.817,-276.53,.144),(-36.942,-255.,.714),21)
    view("SouthTwoEdge","南二门 · 星湖一侧检查路基",(-21.65,-244.6,.471),(-32.26,-236.,-1.37),25)
    view("SouthTwoLane","南二门 · 车道向北",(-36.31,-242.83,.096),(-25.,-222.81,-.457),25)
    view("SouthTwoBack","南二门 · 校内回望",(-40.822,-241.964,.156),(-36.02,-258.92,.183),20)
    view("SouthTwoBikes","南二门 · 车棚",(-27.481,-270.831,.153),(-22.994,-261.461,.082),19)
    view("SouthTwoSide","南二门 · 步行侧道",(-46.256,-270.967,.146),(-45.475,-249.637,.477),25)
    view("SouthTwoLodge","南二门 · 门房推定",(-41.39,-257.122,.122),(-50.515,-247.614,.426),19)
    view("SouthTwoAir","南二门 · 金陵大道北望",(-59.281,-313.832,40.071),(-34.741,-233.887,.138),31)
    view("SouthTwoOrtho","南二门 · 南面",(-37.081,-316.,.652),(-37.081,-253.,.652),ortho=39.874)
    view("SouthTwoRearOrtho","南二门 · 北面",(-37.081,-196.,.652),(-37.081,-253.,.652),ortho=39.874)
