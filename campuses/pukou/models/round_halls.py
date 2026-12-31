"""Passable semicircular lobbies between the Pukou student residences.

The two entrances on 3-02 and 3-04 are measured. Four others follow the
adjacent wing planes. Keep the visible stair, roof, doors, service rooms
and planting in independent objects for correction after a field visit.
"""
from math import hypot,pi,sin,cos,radians,atan2,sqrt
from residence_wings import place,arc,Q,panel
from dining_apron import wedge
from foresteps import clipped_shrub
from life import bicycle
from masonry import SchoolWalls
import residence as r
import dining as g


def sector(p,angle,radius,z0,z1,mat,n=64):
    points=[(radius*cos(k*angle/n),radius*sin(k*angle/n)) for k in range(-n,n+1)]
    if angle<Q-.0001:points.append((0.,0.))
    p.prism(points,z0,z1,mat)


def mark(p,a,b,z,w,mat="seam",h=.007):
    dx=b[0]-a[0]
    dy=b[1]-a[1]
    p.box((a[0]+b[0])*.5,(a[1]+b[1])*.5,z,hypot(dx,dy),w,h,mat,atan2(dy,dx))


class Rotunda:
    def __init__(self,c,key,i,kit):
        self.c,self.key,self.i,self.kit=c,key,i,kit
        _,self.x,self.y,self.s,self.n,self.rise,self.grade,self.edge,self.toe,self.top=r.layout(i)
        self.turn=0. if self.s>0 else pi
        self.roof=self.top+r.portal(i)[-1]
        # Distances to opposite window walls, measured from the door axis.
        # Facing portals share sightlines, so the returns need not be equal.
        self.ends={side:abs(self.y-r.wing(i+(side==self.s))[1])-.5*r.DEPTH
                   for side in (-1,1)}
        self.width=.5*(self.ends[1]+self.ends[-1])
        self.middle=.5*(self.ends[1]-self.ends[-1])
        self.low=self.roof-r.LIP

    def part(self,title,n=0):
        return place(self.c,self.key,title,self.x,self.y,self.turn,n)

    def wall(self,x,y,dx,dy,angle=0.,bottom=None,hi=None):
        z=self.top if bottom is None else bottom
        top=self.low if hi is None else hi
        self.c.obstacle(self.key,*g.world(*r.centre(self.i,x,y)),dx,dy,
                        g.Z+z,top-z,g.ANGLE+self.turn+angle)

    def rail(self,a,b,thick=.08,bottom=None,hi=None):
        u,v=b[0]-a[0],b[1]-a[1]
        self.wall((a[0]+b[0])/2,(a[1]+b[1])/2,hypot(u,v),thick,atan2(v,u),bottom,hi)

    def stairs(self):
        z=self.top
        t=r.THETA
        with self.part("nosing") as p,self.part("stone_joints",1) as q:
            sector(p,Q,r.SPLAY,self.grade-.11,z,"granite")
            arc(p,-t,t,r.SPLAY,r.HEAD,self.grade-.119,z,"granite",112)
            for j in range(self.n):
                height=z-self.rise*j
                R=r.HEAD+r.GO*j
                if j:
                    arc(p,-t,t,R-r.GO,R,self.grade-.088,height,"flag_light" if j%4 else "flag_grey",112)
                arc(q,-t,t,R-.017,R+.002,height-.019,height+.002,"sandstone",112)
                for k in range(-4,5):
                    a=(k+.5*(j%2))*t/5
                    v,u=R-.031,R-r.GO+.005 if j else R-1.74
                    mark(q,(u*cos(a),u*sin(a)),(v*cos(a),v*sin(a)),height,.009,"seam")
            for j in range(1,8):
                u=j*.858
                v=sqrt(r.SPLAY**2-u*u)-.037
                q.box(u,0.,z,.012,2*v,.005,"seam")
            for k in range(-7,8):
                v=k*.856
                u=sqrt(r.SPLAY**2-v*v)-.047
                q.box(u*.5,v,z,u,.009,.005,"seam")
            # Each side planter stops outside the stepped sector.
            for a,b in [(-Q,-t),(t,Q)]:
                arc(p,a,b,r.SPLAY-.023,r.GARDEN,-.134,z+.162,"white_tile",32)
                arc(q,a,b,r.SPLAY-.048,r.GARDEN+.022,z+.138,z+.234,"stone",32)
                arc(q,a+.012,b-.012,r.SPLAY+.075,r.GARDEN-.091,z+.223,z+.259,"soil",32)
                for j in range(8):
                    u=a+(b-a)*j/8
                    v=a+(b-a)*(j+1)/8
                    mid=(r.SPLAY+r.GARDEN)*.5
                    self.rail((mid*cos(u),mid*sin(u)),(mid*cos(v),mid*sin(v)),
                              r.GARDEN-r.SPLAY,self.grade,z+.62)
                for j in range(16):
                    t1=a+(b-a)*(j+.5)/16
                    rad=mid+.065*sin(j*37.2)
                    mode=(j+self.i)%3
                    self.kit.repeat(p,"rotunda_hedge"+str(mode),
                          (rad*cos(t1),rad*sin(t1),z+.243,t1),clipped_shrub,
                          0.,0.,0.,.405,.49 if self.s>0 else .353,67+mode,0)
            # Low white walls under the return glazing.
            for sign in (-1,1):
                a,b=sorted((sign*(r.GARDEN-.03),sign*self.ends[sign]))
                p.block(-.48,.061,a,b,self.grade-.169,z,"white_tile")

    def forecourt(self):
        # Keep the level support for the staircase visible when the
        # exterior ramp and parking strip are hidden for a flat elevation.
        with self.part("step_bed") as bed:
            bed.block(-.071,r.APRON,-r.HALF,r.HALF,-.288,self.grade,"concrete")
        with self.part("street_apron") as p,self.part("parking",1) as q:
            z=self.grade
            wedge(p,r.APRON,self.edge,-r.HALF,r.HALF,-.289,-.289,z,0.,"concrete")
            gradient=z/(self.edge-r.APRON)
            def dh(x):
                return z-gradient*max(0.,x-r.APRON)
            # Slab edges follow the same fall as the approaching walk.
            for k in range(4):
                x=r.APRON+k*(self.edge-r.APRON)/4
                q.box(x,0.,dh(x),.021,2*r.HALF,.009,"seam")
            for k in range(-2,3):
                y=k*4.03
                q.box(.5*r.APRON,y,z,r.APRON,.016,.009,"seam")
                wedge(q,r.APRON,self.edge,y-.009,y+.009,z-.014,-.014,z+.004,.004,"seam")
            for side in (-1,1):
                a,b=sorted((side*8.484,side*10.622))
                q.box(5.467,.5*(a+b),z+.004,8.848,b-a,.021,"service")
                for y in (a,b):q.box(5.467,y,z+.013,8.859,.055,.012,"court_yellow")
                for x in (1.062,9.878):q.box(x,.5*(a+b),z+.014,.063,b-a,.012,"court_yellow")
                for j in range(9 if self.i in (19,20,23) else 6):
                    if (self.i*5+j*7+side)%11==1:continue
                    x=1.829+j*.886
                    y=side*(9.52+.149*sin(5.*j))
                    tint=("chrome","teal","car_red","blue")[(self.i+j*11+side)%4]
                    self.kit.repeat(p,"student_bike_"+tint,(x,y,z+.012,(0. if side<0 else pi)+.15*cos(j)),
                                    bicycle,tint)
                self.wall(5.47,.5*(a+b),8.86,b-a,bottom=z,hi=z+1.161)
            # Two more white parking rows on the measured ramp to the
            # northwestern hall. The double drain follows the slab grade.
            if self.i==23:
                start,end=11.019,20.237
                for side in (-1,1):
                    a,b=sorted((5.137*side,7.461*side))
                    for y in (a,b):
                        wedge(q,start,end,y-.034,y+.034,dh(start)-.025,dh(end)-.025,
                              dh(start)+.011,dh(end)+.011,"paint")
                    q.box(end,.5*(a+b),dh(end),.093,b-a,.019,"paint")
                    q.box(end-2.211,.5*(a+b),dh(end-2.211),.113,b-a,.03,"rail")
                    for j in range(11):
                        if (j+3*side)%13==0:continue
                        x=start+.617+j*.779
                        y=side*(6.29+.095*sin(j*1.48))
                        colour=("chrome","teal","blue")[(j+side)%3]
                        self.kit.repeat(p,"student_bike_"+colour,(x,y,dh(x)+.012,
                                           (pi if side>0 else 0.)+.116*sin(j)),bicycle,colour)
                    self.wall(.5*(start+end),.5*(b+a),end-start,b-a,bottom=dh(end),hi=z+1.185)
                q.box(end-2.211,0.,dh(end-2.211),.111,10.301,.032,"service")
            t=1 if self.s<0 else -1
            x,y=6.174,8.177*t
            p.cyl(x,y,z,.051,2.977,"metal",10)
            for k in range(6):p.cyl(x,y,z+.171+k*.381,.055,.167,"red",10)
            with q.at(x,y,z,Q):
                q.box(0.,0.,2.531,.757,.061,1.086,"blue")
                q.box(0.,.018,2.532,.807,.031,1.137,"pearl")
                for a in (-1,1):q.wall(a*.133,-.037,2.729,.058,.388 if a==-1 else .222,"white")
                for h in (2.702,2.908):q.wall(0.,-.039,h,.269,.053,"white")
                for u in (-.124,.124):
                    with q.at(u,-.038,2.31,Q):
                        for j in range(12):
                            d,e=pi*j/6,pi*(j+1)/6
                            q.tube((0.,.069*cos(d),.069*sin(d)),(0.,.069*cos(e),.069*sin(e)),.009,"pearl",4)
                for a,b in [((-.124,2.312),(.018,2.314)),((-.13,2.312),(-.04,2.438)),
                            ((-.04,2.438),(.096,2.411)),((.014,2.312),(.096,2.411)),((.124,2.312),(.088,2.489))]:
                    q.tube((a[0],-.042,a[1]),(b[0],-.042,b[1]),.01,"pearl",4)
            self.wall(x,y,.144,.144,bottom=z,hi=z+2.986)

    def glazing(self,p,a,b,bottom,top,opaque=False,access=False):
        """One chord with reveal, mullions and head. Positive normal
        points outside the vestibule or toward the public corridor."""
        dx,dy=b[0]-a[0],b[1]-a[1]
        L=hypot(dx,dy)
        turn=atan2(dy,dx)
        with p.at(.5*(a[0]+b[0]),.5*(a[1]+b[1]),bottom,turn):
            h=top-bottom
            for x in (-L/2,L/2):
                p.box(x,0.,h/2,.085,.133,h,"white_tile")
            for z in (2.274,h-.036):
                p.box(0.,0.,z,L,.132,.081,"pearl")
            p.wall(0.,0.,.5*(h+2.274),L-.037,h-2.312,"curtain")
            if not access:
                u=.978 if opaque else 0.
                if u:p.box(0.,0.,u/2,L,.172,u,"white_tile")
                p.wall(0.,0.,(u+2.274)/2,L-.057,2.261-u,"curtain")
                p.box(0.,0.,u+.051,L,.094,.101,"metal")
                p.box(0.,-.007,1.398,L,.035,.078,"oxblood")
                self.rail(a,b,.134)
                return
            # Both leaves are already open. The primary walking lane
            # remains clear through its complete swept depth.
            for side in (-1,1):
                w=L*.5-.081
                x=(L*.5-.041)*side
                with p.at(x,w/2,0.,Q):
                    p.wall(0.,0.,1.169,w-.066,2.124,"curtain")
                    for u in (-w/2,w/2):
                        p.box(u,0.,1.146,.083,.098,2.238,"pearl")
                    for z in (.126,1.044,2.193):
                        p.box(0.,0.,z,w,.117,.092,"metal")
                    p.box(w*.381,side*.103,1.245,.038,.035,.518,"chrome")
                    for z in (1.008,1.466):
                        p.box(w*.38,side*.06,z,.038,.114,.041,"chrome")
            p.box(0.,-.029,2.445,1.214,.18,.183,"metal")
            p.box(0.,-.136,2.44,.204,.056,.117,"shadowline")
        x,y=a
        # Reproduce the actual leaf positions at the radial street door.
        for j in (1,-1):
            self.wall(r.GLASS-.411,j*(r.DOOR-.044),.89,.14)

    def walls(self):
        top,z=self.low,self.top
        outer=hypot(r.DOOR,r.GLASS)
        split=atan2(r.DOOR,r.GLASS)
        with self.part("door_glass") as p,self.part("lobby") as q:
            q.block(r.BACK,.009,-self.ends[-1]-.503,self.ends[1]+.503,-.219,z,"granite")
            for u in [r.BACK+j*.91 for j in range(1,9)]:
                q.box(u,self.middle,z,.014,2.*self.width+1.006,.006,"seam")
            for j in range(-13,14):
                q.box(.5*r.BACK,.87*j,z,-r.BACK,.014,.006,"seam")
            # Curved portico. The two extra piers at the straight-wall
            # returns are transferred from the less obscured east view.
            for angle in (-83.,-r.WIDE,-r.SPREAD,r.SPREAD,r.WIDE,83.):
                t=radians(angle)
                x,y=r.POSTS*cos(t),r.POSTS*sin(t)
                q.cyl(x,y,z-.033,.275,top-z+.056,"white_tile",24)
                q.cyl(x,y,z,.298,.071,"metal",24)
                q.cyl(x,y,top-.071,.297,.089,"stone",24)
                self.wall(x,y,.571,.571)
            self.glazing(p,(r.GLASS,-r.DOOR),(r.GLASS,r.DOOR),z,top,access=True)
            for t1,t2 in ((-Q,-split),(split,Q)):
                points=[(outer*cos(t1+j*(t2-t1)/5),outer*sin(t1+j*(t2-t1)/5)) for j in range(6)]
                for a,b in zip(points,points[1:]):self.glazing(p,a,b,z,top)
            for side in (-1,1):
                width=self.ends[side]+.503
                a,b=sorted((side*outer,side*width))
                y=side*(outer+3.917)
                q.cyl(.094,y,z-.031,.229,top-z+.047,"pearl",16)
                for j in range(6):
                    lo=a+(b-a)*j/6
                    hi=a+(b-a)*(j+1)/6
                    self.glazing(p,(0.,lo),(0.,hi),z,top,True)
                # Rear glazing faces the enclosed garden. The wall under
                # the return windows continues down to the courtyard slab.
                for j in range(7):
                    u=side*(1.12+(width-1.12)*j/7)
                    v=side*(1.12+(width-1.12)*(j+1)/7)
                    hi,lo=max(u,v),min(u,v)
                    self.glazing(p,(r.BACK,hi),(r.BACK,lo),z,top,True)
                y=side*(width-.102)
                q.box(r.BACK*.5,y,(z+top)/2,-r.BACK,.211,top-z,"white_tile")
                self.wall(r.BACK*.5,y,-r.BACK,.221)
                q.box(-.094,side*(width-.461),z+.131,.271,.312,.281,"stone")
            q.block(r.BACK-.102,r.BACK+.17,-1.139,1.139,z,top,"white_tile")
            self.wall(r.BACK,.0,.244,2.291)

    def cover(self):
        roof,ceiling=self.roof,self.low
        b=r.BACK-.371
        lo,hi=-self.ends[-1]-.509,self.ends[1]+.509
        with self.part("entrance_slab") as p,self.part("edge_fascia",1) as q:
            p.block(b,.0,lo,hi,ceiling,roof-.229,"white_tile")
            p.block(b+.074,-.025,lo+.136,hi-.136,roof-.26,roof-.173,"concrete")
            sector(p,Q,r.CANOPY-.169,ceiling,roof-.236,"white_tile")
            sector(p,Q,r.CANOPY-.109,roof-.242,roof-.172,"concrete")
            arc(p,-Q,Q,r.CANOPY-.233,r.CANOPY-.043,roof-.248,roof-.048,"white_tile",66)
            arc(p,-Q,Q,r.CANOPY-.279,r.CANOPY,roof-.056,roof,"weatherbar",66)
            arc(p,-Q,Q,r.CANOPY-.279,r.CANOPY-.007,roof-.425,roof-.323,"stone",66)
            for y in (-1,1):
                w=self.ends[y]+.509
                a,c=sorted((y*(r.CANOPY-.128),y*w))
                p.block(-.127,.086,a,c,roof-.46,roof-.055,"white_tile")
                p.box(-.027,.5*(a+c),roof-.059,.319,c-a,.122,"weatherbar")
                p.box(.026,.5*(a+c),roof-.384,.283,c-a,.096,"stone")
                p.box(b/2,y*(w-.061),roof-.118,-b,.168,.26,"stone")
                for j in range(3):
                    q.cyl(b+.701,2.17*y+j*2.833*y,roof-.182,.061,.328,"clad",8)
            p.box(b+.058,self.middle,roof-.131,.169,hi-lo,.274,"stone")
            for j in range(1,10):
                x=b+j*(-b/10)
                q.box(x,self.middle,roof-.165,.029,hi-lo-.167,.014,"seam")
            q.box(-.036,0.,roof-.208,.087,2*(r.CANOPY-.072),.09,"concrete")
            q.cyl(r.CANOPY-.112,0.,ceiling+.198,.089,.149,"metal",12)
            q.box(r.CANOPY-.132,0.,ceiling+.21,.141,.218,.108,"tube_light")
            for x in (-5.83,-2.63):
                for j in range(-3,4):
                    q.box(x,j*3.288,ceiling-.03,.659,.664,.06,"stone")
                    q.box(x,j*3.288,ceiling-.061,.588,.591,.012,"tube_light")
            for t in (-55,-32,0,32,55):
                a=radians(t)
                for k in (2.32,5.223):
                    q.cyl(k*cos(a),k*sin(a),ceiling-.04,.124,.055,"metal",12)
                    q.cyl(k*cos(a),k*sin(a),ceiling-.046,.102,.012,"tube_light",12)

    def amenities(self):
        """Only the functions at No. 19 have dated evidence. These
        representative rooms and all of their fittings are provisional."""
        z=self.top
        with self.part("public_room") as p,self.part("notice",1) as q:
            self.notice(p,q)
            if self.i!=19:return
            from details import sign
            for side in (-1,1):
                with p.at(-3.659,2.364*side,z,0. if side>0 else pi):
                    # 1.72 m clear doorway. Both the title and the timber
                    # lining face the small common hall.
                    height=self.low-z
                    for s in (-1,1):
                        a,b=sorted((s*.881,s*3.611))
                        p.block(a,b,0.,.173,0.,height,"running_tile")
                        p.box(s*.905,.064,1.113,.104,.214,2.208,"mahogany")
                        p.box(.5*(a+b),-.031,.076,b-a,.084,.152,"stone")
                    p.block(-.945,.945,0.,.172,2.201,height,"running_tile")
                    p.box(0.,.04,2.206,1.902,.219,.121,"mahogany")
                    p.box(0.,-.053,2.583,1.261,.069,.362,"mahogany")
                    sign(p,"自习室" if side>0 else "洗衣房",0.,-.096,2.569,.232,"pearl",
                         spacing=1.192,thick=.01)
                    p.box(0.,8.885,height/2,7.32,.178,height,"running_tile")
                    p.box(0.,8.764,.083,7.22,.093,.164,"slate")
                    if side>0:
                        p.box(0.,8.731,1.598,3.713,.098,1.25,"metal")
                        p.box(0.,8.654,1.598,3.576,.072,1.171,"chalk")
                        p.box(0.,8.602,1.021,3.671,.122,.048,"metal")
                        for j in range(3):
                            p.box(-.3+j*.084,8.583,1.067,.033,.036,.041,"poppy" if j==1 else "seam")
                        for j in range(5):
                            for k in (-1,1):
                                style=(j*3+(1 if k>0 else -1))%3
                                self.kit.repeat(p,"study_"+str(style),
                                    (2.748*k,1.102+1.527*j,0.,Q if k<0 else -Q),reading,style,detail=0)
                    else:
                        for k in (-1,1):
                            for j in range(4):
                                self.kit.repeat(p,"washer",(3.026*k,1.13+1.144*j,0.,Q if k<0 else -Q),
                                                washer,detail=0)
                            p.box(k*3.089,2.903,1.881,.7,4.642,.079,"wood")
                            p.box(k*3.103,6.841,.893,.885,2.67,.092,"maple")
                            for j in (-1,1):
                                p.box(k*3.103,6.841+j*1.17,.432,.846,.089,.855,"wall")
                        for j in (-1,1):
                            p.box(j*1.36,8.64,1.577,1.472,.211,.956,"metal")
                            p.box(j*1.36,8.526,1.577,1.397,.05,.876,"frost")
                            for a in range(6):
                                p.box(j*1.36,8.451,1.334+.102*a,1.24,.071,.049,"pearl")
                for t in (-1,1):
                    self.wall(-3.659+2.246*t,2.451*side,2.764,.196)
                    self.wall(-3.659+2.676*t,6.831*side,1.864 if side<0 else 2.207,8.251)
                self.wall(-3.659,side*11.249,7.344,.215)

    def notice(self,p,q):
        z=self.top
        # Mapboard at the end of the lobby. Only schematic strokes.
        p.box(r.BACK+.224,0.,z+1.477,.113,1.866,1.102,"mahogany")
        p.box(r.BACK+.292,0.,z+1.477,.052,1.761,1.013,"alabaster")
        for k in range(-1,2):
            q.box(r.BACK+.328,k*.534,z+1.772,.017,.472,.103,"oxblood")
            for j in range(6):
                q.box(r.BACK+.331,k*.534,z+1.164+.09*j,.018,
                      .289 if (j+k)%4==1 else .432,.021,"dove")
        if self.i==19:return
        # The doors to the sleeping quarters remain closed.
        from life import bench
        for side in (-1,1):
            for j in range(2):
                x=-5.875+4.164*j
                v=side*(self.ends[side]+.285)
                with p.at(x,v,z,0 if side==1 else pi):
                    p.box(0.,-.055,1.138,1.77,.177,2.299,"mahogany")
                    p.box(0.,-.141,1.131,1.621,.074,2.212,"wood")
                    for k in (-1,1):
                        p.box(k*.405,-.199,1.582,.633,.045,.972,"frost")
                        p.box(k*.087,-.242,1.043,.058,.043,.271,"chrome")
            self.kit.repeat(p,"rest",(r.BACK+.854,5.718*side,z,Q),bench)
            self.wall(r.BACK+.854,5.718*side,.948,2.412,bottom=z,hi=z+.987)


def reading(p,style):
    """One place, facing away from the circulation aisle at local -Y."""
    p.box(0.,0.,.746,1.407,.794,.065,"maple")
    p.box(0.,-.394,.747,1.4,.021,.061,"desk_edge")
    for t in (-1,1):
        p.box(t*.646,.018,.37,.067,.734,.729,"oak_light")
    p.box(0.,.321,.574,1.293,.062,.367,"birch")
    p.box(0.,-.772,.462,.441,.438,.067,"timber")
    p.box(0.,-.99,.728,.467,.066,.353,"timber")
    for k in (-1,1):
        for j in (-1,1):
            h=.939 if j<0 else .425
            p.box(k*.192,-.77+j*.184,h*.5,.037,.043,h,"rail")
    if style==1:
        p.box(.002,.142,.796,.376,.244,.032,"dove")
        p.box(.002,.243,.922,.378,.022,.231,"rail")
        p.box(.002,.221,.927,.341,.005,.202,"screen_idle")
        for j in range(5):
            p.box(.005,.044+j*.028,.815,.319,.021,.006,"rail")
    else:
        p.box(-.207,.025,.791,.327,.241,.018,"paper",-.184)
        for j in range(4):
            p.box(.423,.143,.813+j*.053,.249,.317,.051,("blue","teal","paper","poppy")[j],.229*j)
    p.box(.576,0.,.899,.073,.762,.255,"dove")
    p.box(.576,0.,1.04,.089,.773,.031,"oak_light")
    p.box(-.523,.233,.872,.174,.182,.211,"metal")
    for j in (-1,1):
        p.box(-.526+j*.033,.241,1.028,.018,.021,.139,"wood")


def washer(p):
    """Front-loading washer on a plinth, facing local -Y."""
    p.box(0.,0.,.061,.831,.786,.117,"slate")
    p.box(0.,0.,.609,.793,.756,.982,"pearl")
    p.box(0.,-.387,.965,.773,.058,.197,"cool_tile")
    p.box(.189,-.428,.982,.313,.027,.096,"screen_idle")
    p.box(-.222,-.427,.981,.247,.031,.072,"stone")
    p.box(0.,0.,1.119,.81,.774,.042,"metal")
    p.tube((0.,-.404,.566),(0.,-.372,.566),.309,"gunmetal",24)
    p.tube((0.,-.44,.566),(0.,-.405,.566),.274,"chrome",24)
    p.tube((0.,-.449,.566),(0.,-.437,.566),.226,"pane0",24)
    p.tube((0.,-.452,.566),(0.,-.447,.566),.178,"glass",24)
    p.box(.241,-.455,.562,.043,.039,.152,"metal")
    p.box(0.,-.385,.214,.666,.04,.041,"clad")
    p.tube((0.,-.45,.985),(0.,-.403,.985),.055,"chrome",12)
    p.tube((.142,.362,.942),(.14,.481,1.274),.031,"slate",7)
    p.tube((.14,.48,1.274),(.283,.48,1.274),.03,"metal",7)


def lobby(c,key,i,kit,site=None):
    a=Rotunda(c,key,i,kit)
    a.stairs()
    a.forecourt()
    a.walls()
    a.cover()
    a.amenities()
    annex(a)
    c.glazing(key)
    if site:
        # The generic tree sampler uses the original seed masks. Actual
        # doors and stairs are protected by their new placement in siting.
        _,x,y,s,_,_,_,edge,*_=r.layout(i,r.survey_portal)
        width=r.ROWS[i+1][1]-r.ROWS[i][1]-r.DEPTH
        site.free(*g.world(x+s*(edge+r.BACK)*.5,y),edge-r.BACK+.719,width+.21,g.ANGLE)


def annex(a):
    """Rear service pavilion, visible above the flat entrance roof. Its
    purpose and wall openings remain unknown. The southern rear room is
    rectangular in 2-17_d. Only two rear curves are clear in 3-04."""
    if a.i==16:return
    z,h=a.top,a.roof-.133
    with a.part("annex") as p,a.part("annex_detail",1) as q:
        if a.i==17:
            mid=-9.568
            p.block(-21.313,-9.058,-5.021,7.248,-.178,h-.141,"running_tile")
            p.block(-21.491,-8.899,-5.176,7.441,h-.181,h,"membrane")
            for t in (-21.32,-9.027):
                p.box(t,1.13,h+.11,.251,12.57,.259,"white_tile")
            for t in (-5.061,7.319):
                p.box(-15.199,t,h+.11,12.498,.231,.251,"white_tile")
            with p.at(-21.314,0.,0.,-Q):
                for j in range(4):
                    panel(p,-5.497+2.957*j,z+.809,1.475,1.408,"pane1")
            a.wall(-15.24,1.111,12.149,12.345,bottom=0.,hi=h)
        else:
            west=a.s>0
            mid=-15.893 if west else -15.091
            radius=5.714 if west else 5.45
            rear=mid-radius
            p.block(rear,mid,-radius,radius,-.161,h-.471,"white_tile")
            with p.at(rear,0.,0.,pi):
                sector(p,Q,radius,-.155,h-.459,"white_tile",24)
                arc(p,-Q,Q,radius-.174,radius+.034,h-.408,h+.028,"bitumen",48)
                sector(p,Q,radius+.032,h-.537,h-.37,"stone",24)
                for j in range(-5,6):
                    t=j*pi/12
                    with p.at(radius*cos(t),radius*sin(t),z,Q+t):
                        for k in (-1,1):
                            p.box(k*.298,-.012,1.341,.546,.044,1.368,"pane2")
                        p.box(0.,-.052,.656,1.248,.18,.079,"metal")
                        p.box(0.,-.048,1.366,1.201,.091,.066,"metal")
                        for end in (-.599,0.,.599):
                            p.box(end,-.043,1.369,.061,.109,1.377,"metal")
            p.block(rear,mid,-radius-.047,radius+.047,h-.586,h-.349,"stone")
            p.block(mid-.12,mid+.068,-radius-.024,radius+.024,h-.48,h+.008,"white_tile")
            for t in (-radius,radius):
                p.box(mid-radius*.5,t,h-.222,radius,.104,.46,"bitumen")
            p.cyl(mid-1.84,0.,h-.394,.122,.649,"pearl",12)
            p.cyl(mid-1.84,0.,h+.141,.136,.084,"rail",12)
            a.wall(mid-radius,0.,2*radius,radius*2,bottom=0.,hi=h)
        p.block(mid,r.BACK-.104,-1.127,1.127,.021,h-.481,"cool_tile")
        p.block(mid,r.BACK-.109,-1.308,1.308,h-.514,h-.363,"stone")
        a.wall((mid+r.BACK)*.5,0.,r.BACK-mid,2.54,bottom=0.,hi=h)
