"""Re-usable street equipment, campus movement and scenes of daily life.

The individual people, vehicles and parking positions are illustrative.
"""
from random import Random
from math import sin,cos,pi,tau,atan2,hypot
from shapely.geometry import LineString
from details import sign
import siyuan
import plaza


def wheel(p,x,y,z,r,mat):
    n=20
    points=[];faces=[]
    for j in range(n+1):
        a=j*tau/n
        for off in (-.026,.026):
            points.append((x,y+cos(a)*(r+off),z+sin(a)*(r+off)))
        if j:
            i=2*j
            faces.append((i-2,i,i+1,i-1))
            faces.append((i-1,i+1,i,i-2))
        if j%4==0 and j<20:p.tube((x,y,z),(x,y+r*cos(a),z+r*sin(a)),.006,"rail",4)
    p.add(points,faces,mat)


def bicycle(p,col):
    for a in (-.55,.55):wheel(p,0,a,.34,.323,"tread")
    for a,b in [((0,-.55,.34),(0,-.2,.81)),((0,-.55,.34),(0,-.04,.36)),((0,-.04,.36),(0,-.2,.91)),
                ((0,-.04,.36),(0,.37,.82)),((0,-.18,.75),(0,.37,.82)),((0,.55,.34),(0,.34,1.06))]:
        p.tube(a,b,.022,col,6)
    p.tube((-.29,.34,1.08),(.29,.34,1.08),.019,"rail",6)
    p.oval(0,-.21,.945,.092,.13,.047,"tread",7,3)
    p.box(0,.601,.856,.364,.239,.19,"rail")
    p.top(0,.601,.953,.31,.2,"dark")


def pedestrian(p,shirt,trouser,bag,step,long):
    # Local face +Y, opposite arm and foot advance. Feet retain contact.
    c="skin"
    p.oval(0,0,1.559,.107,.113,.138,c,9,5)
    p.oval(0,-.022,1.61,.116,.114,.099,"hair",9,5)
    p.oval(0,-.078,1.538,.099,.064,.095 if not long else .17,"hair",8,4)
    if long:p.oval(0,-.116,1.403,.104,.069,.141,"hair",8,4)
    for side in (-1,1):
        p.oval(side*.041,.099,1.557,.012,.009,.009,"hair",7,3)
        p.oval(side*.103,0,1.528,.017,.028,.041,c,6,4)
    p.oval(0,.102,1.529,.017,.021,.024,c,6,4)
    p.tube((-.031,.09,1.497),(.031,.09,1.497),.005,"leather",5)
    p.oval(0,.012,1.375,.087,.094,.028,shirt,9,4)
    p.cyl(0,.009,1.366,.062,.112,c,7)
    p.frustum(0,0,.87,(.164,.124),(.178,.109),.471,shirt,10)
    p.oval(0,0,1.316,.208,.123,.09,shirt,10,4)
    p.oval(0,0,.874,.168,.106,.127,trouser,8,4)
    if bag:
        p.oval(0,-.14,1.155,.147,.119,.232,bag,8,4)
        p.oval(0,-.237,1.067,.124,.044,.089,"leather",7,3)
    for t in (-1,1):
        foot=t*step
        ankle=(t*.104,foot,.099)
        knee=(t*.086,foot*.45+.059,.462)
        elbow=(t*.216,-foot*.7-.062,1.064)
        wrist=(t*.193,-foot+.018,.829)
        p.tube((t*.082,0,.888),knee,.087,trouser,7,end=.069)
        p.tube(knee,ankle,.069,trouser,7,end=.051)
        p.oval(knee[0],knee[1],knee[2],.071,.078,.084,trouser,7,3)
        p.oval(t*.104,foot+.046,.082,.061,.128,.059,"ivory" if bag else "dark",8,4)
        p.tube((t*.153,.014,1.306),elbow,.074,shirt,8,end=.054)
        p.tube(elbow,wrist,.053,c if not long else shirt,7,end=.035)
        p.oval(*wrist,.041,.041,.064,c,6,4)
        if bag:p.tube((t*.126,-.043,1.381),(t*.13,.086,1.083),.026,bag,5)


def reader(p,coat,short):
    # Seated at the existing bench. Local +Y faces out from its timber back.
    p.frustum(0,-.028,.566,(.172,.113),(.179,.124),.443,coat,9)
    p.oval(0,-.014,1.011,.204,.126,.089,coat,9,4)
    p.cyl(0,.015,1.04,.067,.112,"skin",8)
    p.oval(0,.046,1.228,.11,.113,.136,"skin",10,6)
    p.oval(0,.016,1.289,.113,.128,.093,"hair",10,5)
    p.oval(0,-.042,1.207,.107,.079,.101 if short else .186,"hair",8,4)
    for t in (-1,1):
        p.oval(t*.043,.147,1.212,.011,.009,.008,"hair",6,4)
        p.oval(t*.106,.018,1.206,.018,.026,.031,"skin",6,4)
        p.tube((t*.073,.146,1.234),(t*.028,.156,1.237),.006,"hair",6)
        p.tube((t*.081,.146,1.204),(t*.105,.026,1.224),.005,"iron",5)
        for j in range(10):
            a=tau*j/10;b=tau*(j+1)/10
            p.tube((t*.049+.039*cos(a),.157,1.211+.024*sin(a)),
                   (t*.049+.039*cos(b),.157,1.211+.024*sin(b)),.004,"iron",4)
    p.oval(0,.153,1.192,.019,.024,.021,"skin",6,4)
    p.tube((-.026,.141,1.169),(.026,.141,1.169),.005,"leather",5)
    for t in (-1,1):
        p.tube((.09*t,-.027,.581),(.134*t,.399,.533),.099,"denim",8,end=.077)
        p.tube((.134*t,.397,.561),(.15*t,.376,.094),.079,"denim",8,end=.052)
        p.oval(.15*t,.439,.066,.071,.131,.065,"ivory",9,4)
        p.tube((.163*t,-.006,1.012),(.214*t,.046,.805),.073,coat,7,end=.063)
        p.tube((.214*t,.046,.811),(.152*t,.274,.842),.059,"skin",7,end=.038)
        p.oval(.157*t,.287,.844,.039,.058,.062,"skin",8,5)
        p.panel([(0,.211,.808),(.151*t,.197,.852),(.151*t,.358,.986),(0,.374,.928)],"paper")
        p.tube((0,.216,.806),(.146*t,.197,.844),.009,"red",5)
    p.oval(.392,-.066,.728,.166,.105,.226,"leather",9,4)
    p.box(.394,.029,.686,.249,.085,.108,"timber")


def car(p,paint):
    from motor import standing
    standing(p,paint)


def lamp(p,large):
    h=7.11 if large else 4.1
    p.frustum(0,0,-.11,.162,.096,.71,"iron",9)
    p.frustum(0,0,.6,.092,.067,h-.56,"rail",9)
    if large:
        p.tube((0,0,h-.61),(.87,0,h+.15),.054,"rail",7)
        p.tube((.83,0,h+.14),(1.97,0,h+.27),.058,"rail",6)
        p.oval(2.16,0,h+.27,.51,.241,.136,"metal",8,4)
        p.box(2.16,0,h+.16,.58,.246,.042,"beam")
    else:
        p.frustum(0,0,h-.17,.08,.198,.17,"iron",8)
        p.oval(0,0,h+.157,.21,.21,.241,"beam",8,4)
        p.frustum(0,0,h+.32,.27,.084,.13,"iron",8)


def bench(p):
    for i in (-1,1):
        p.box(i*.702,0,.24,.146,.41,.48,"iron")
        p.tube((i*.709,-.14,.29),(i*.704,-.34,.89),.047,"iron",6)
    for j in range(4):p.box(0,-.19+j*.14,.491,1.893,.131,.069,"timber")
    for j in range(3):p.box(0,-.32-.02*j,.653+j*.126,1.883,.083,.113,"timber")


def populate(c,s):
    rng=Random(6017)
    street=c.group("lighting","路灯、矮桩与长椅","prop","VR 1-03 / 1-13 / 2-09",(-123,-137),"estimated")
    cycles=c.group("bikes","自行车停放","prop","VR 3-04",(-331,-110),"illustration")
    mobility=c.group("cars","通勤车辆","prop","VR 1-08",(-62,-217),"illustration")
    people=c.group("walkers","校园生活","life","scale study",(-50,-186),"illustration")
    def spawn(p,x,y,angle=0,scale=1,z=None):
        c.instance(p,x,y,round(float(s.z(x,y)+.066 if z is None else z),4),angle,scale)
    poles=[]
    for i in (0,1):
        p=c.part(street,"lamp"+str(i))
        lamp(p,i);poles.append(p)
    p=c.part(street,"bollard")
    p.cyl(0,0,-.041,.117,.72,"iron",8)
    p.cyl(0,0,.51,.124,.097,"white",8)
    p.frustum(0,0,.69,.118,.081,.062,"rail",8)
    for side in (-1,1):
        for j in (-92,-87,-82,-80,-63,-58,-53,-48,-43,-40):
            spawn(p,(10.47 if side>0 else -4.87) if j<=-77 else (10.62 if side>0 else -5.54),j)
        # Keep the lit aisle clear along the east edge of the sculpture.
        for y,west,east in ((-139.3,-2.37,11.02),(-115.8,-4.03,10.37),(-45.3,-5.037,10.78)):
            spawn(poles[0],west if side<0 else east,y,0)
        for j in range(7):
            spawn(poles[1],side*12.86,-381+j*14.96,0 if side<0 else pi)
        for j in range(4):spawn(poles[0],-357.94 if side>0 else -388.97,165+j*10,pi if side>0 else 0)
        for j in range(15):spawn(poles[1],-653+side*6.6,-356+j*28.2,0 if side<0 else pi)
    import bath,jinling_lane
    for lane in bath.seeds(jinling_lane.seeds(c.lanes)):
        if lane["name"] not in ("孔子路","育英路","行知路","西山路","金陵大道","东环路","翠坪路","学府路","宿舍环道"):continue
        line=LineString(lane["points"])
        for j in range(1,round(line.length/29)):
            station=j*29.
            # Keep the posts beside the two west portals and the side
            # paths. Stagger west-side lamps between the plane trees.
            if lane["name"]=="行知路":
                station+={4:-1.643,5:-4.563,6:3.727,7:4.74}.get(j,0.)
            u=line.interpolate(station);v=line.interpolate(station-.89)
            if lane["name"]=="金陵大道" and u.y<40: continue
            if lane["name"]=="学府路" and abs(u.x)<98.:continue
            if lane["name"]=="育英路" and u.x<-258.:continue
            if lane["name"]=="育英路" and -209.<u.x<-160. and j%2==0:continue
            if lane["name"]=="孔子路" and -366.24<u.x<-229.:continue
            # Keep the centre of the old Dining Hall 8 apron free.
            # palm_street already builds the white cantilever to the east.
            if lane["name"]=="宿舍环道" and -398.<u.x<-389.3 and -22.2<u.y<-6.3:continue
            a=atan2(u.y-v.y,u.x-v.x)+pi*.5*(-1)**j
            r=lane["width"]/2+.79
            spawn(poles[1],u.x+cos(a)*r,u.y+sin(a)*r,a+pi)
    b=c.part(street,"bench")
    bench(b)
    for x,y,d,a in [(-98,-334,8,pi),(-148,-19,2,pi),(-637,-210,4,-pi/2),
                    (28,-112,7,pi/2),(-83,-118,7,pi),(-123,78,4,0),(-95,-394,5,0)]:
        for i in range(d):spawn(b,x+cos(a)*4.38*i,y+sin(a)*4.38*i,a)
    for j,(x,y,a) in enumerate([(-98,-334,pi),(-148,-19,pi),(28,-112,pi/2),(-83,-118,pi),(-95,-394,0)]):
        p=c.part(people,f"reader_{j}")
        reader(p,("teal","ginger","white","lemon","slate")[j],j%2)
        spawn(p,x,y,a)
    p=c.part(street,"roadlines",1)
    # 1_f/b, 1-05_f, 1-11_b and 2-14 support the pavement joints, parking
    # edges and local centre line. The eight provisional zebra crossings
    # were not substantiated. See notes/walkability.md for the old stations.
    highway=LineString(next(q["points"] for q in c.lanes if q["name"]=="学府路"))
    for i in range(1,round(highway.length/19.15)):
        a=highway.interpolate(19.15*i)
        b=highway.interpolate(19.15*i+8.31)
        if a.x<49. and b.x>-49.:continue
        if a.distance(b)<2:continue
        s.strip(p,(a.x,a.y),(b.x,b.y),.147,"paint",.17)
    for i in range(-19,25):
        y=17.31*i
        # 2-03_l/r, 3-04_b and 3-08_r show the concrete central joint without
        # yellow dashes in the residential section.
        if -320.<y:continue
        s.strip(p,(-653.3,y),(-653.3,y+6.91),.112,"yellow",.177)
    p=c.part(street,"stand")
    with p.at(-24,-100,s.z(-24,-100)+.086,-pi/2):
        for j in (-3,3):
            p.box(j,0,1.64,.19,.19,3.31,"rail")
            p.box(j,-1.71,1.64,.14,.14,3.31,"rail")
        p.box(0,0,1.61,7.53,.12,1.58,"glass")
        p.box(0,-.91,3.32,8.46,2.52,.19,"teal")
        p.box(0,-2.1,2.98,8.47,.17,.66,"teal")
        sign(p,"校车停靠点",0,-2.22,3.02,.28,"white")
        p.box(0,-.35,.51,6.3,.43,.13,"wood")
    rack=[]
    for j,col in enumerate(["yellow","dark","blue","chrome"]):
        p=c.part(cycles,"bike"+str(j))
        bicycle(p,col);rack.append(p)
    for x,y,n,a in [(-629,-245,13,-pi/2),(-632,-187,14,-pi/2),(-668,-85,14,pi/2),
                    (-665,18,19,pi/2),(-641,10,21,pi/2),(-627,-65,10,-pi/2),
                    (-313,-88,20,pi/2),(-326,-186,13,0),(-187,-313,25,0),
                    (-215,64,23,0),(-15,-267,17,pi/2),(50,-290,14,0),(40,-230,8,0),(-153,-11,17,0),(-731,-65,9,0),(-693,-73,11,0)]:
        for j in range(n):
            u=x+.79*j*cos(a);v=y+.79*j*sin(a)
            bike=rng.choice(rack)
            dx,dy=rng.uniform(-.18,.18),rng.uniform(-.14,.14)
            da,scale=rng.uniform(-.22,.22),rng.uniform(.9,1.04)
            # Shuangtingyuan now has bikes in its own short shelter.
            # Consume the original draws so that distant instances do not move.
            if (x,y)==(-326,-186):continue
            spawn(bike,u+dx,v+dy,a+da,scale)
    park=[]
    for j,col in enumerate(("metal","car_gray","car_blue","car_red","car_green","black","white")):
        p=c.part(mobility,"sedan"+str(j));car(p,col);park.append(p)
    for x,y,a in [(-15.36,-104,0),(-13.74,-124,.04),(17.59,-86,pi),(-15.08,-41.5,0),
                  (-15.4,-66.01,pi),(8.92,-222,.04),(10.52,-356,-1.57),(-10.8,-325,1.57),
                  (10.6,-350,-1.57),(10.55,-344,-1.57),(-648,-174,0),(-657,19,pi),
                  (-656,-284,pi),(-640,-109,1.51),(-277,-325,1.56),(-25,-454,1.57),
                  (-75,-458,-1.57),(51,-459,1.57),(-642,-455,1.57),(-73,-159,1.61),(-631,-154,.21),
                  (29.72,-408.26,-1.49),(-29.79,-408.17,1.514)]:
        sedan=rng.choice(park)
        # Three cars on the new crossfall have separately grounded tyres.
        if -472.<y<-447. and abs(x)<90.:continue
        spawn(sedan,x,y,a,z=s.z(x,y)+.071 if -409<y<-407 and abs(x)<31 else None)
    from gate_square import parked
    parked(c,park)
    for x,y,a,n in [(-642,-170,pi/2,4),(-198,-18,0,4),(-477,-185,0,4),
                    (43,-287,0,5),(-647,24,pi/2,6),(-66,-322,0,7)]:
        for j in range(n):
            if rng.random()<.22:continue
            spawn(rng.choice(park),x+cos(a)*j*2.96,y+sin(a)*j*2.96,a+rng.uniform(-.04,.04))
    for u,j,col in [(15.22,0,6),(15.22,1,5),(15.22,2,2),(15.22,5,0),
                    (3.42,4,3),(3.42,7,5),(3.42,12,1),(15.22,10,2)]:
        spawn(park[col],*siyuan.world(u,6.755-2.57*j),-pi/2+siyuan.ANGLE,.953,siyuan.Z)
    for k in range(24):
        u=-79.+(k%12)*.746
        v=-28.22+(k//12)*2.31
        spawn(rack[(k*7)%4],*siyuan.world(u,v),-.08+(k%5)*.042,.97,siyuan.Z)
    for j,col in ((1,6),(9,0),(13,2)):
        spawn(park[col],-412.93+(j+.5)*2.74,204.67,0,1.,-.746)
    figures=[]
    for j,col in enumerate(("ginger","blue","white","ivory","teal","slate","rose",
                            "brick","red","sand","ink","lemon")):
        p=c.part(people,"student"+str(j))
        pedestrian(p,col,rng.choice(("denim","dark","leather","cool")),rng.choice(("leather","blue","slate",None)),
                   rng.uniform(.074,.285)*(-1)**j,j%3==1)
        figures.append(p)
    for ix,(x,y,a,n) in enumerate([
        (-3.1,-33.745,.21,2),(13.8,-61,.12,1),(-13.383,-74,.27,1),(15.03,-109,pi,2),
        (-14.8,-135,.39,1),(10.32,-24.5,1.37,2),(-11.41,-316,.05,2),(-12,-280,.31,2),
        (-49.6,-309,1.5,2),(-35,-310,-1.51,2),(10.1,-274,1.74,2),(18,-272,.73,1),
        (32,-273,.16,2),(-130,-318,-.17,1),(-113,-318,-1.38,2),(-177,-17,.54,2),
        (-152.88,-24,1.13,3),(-71,-129,.04,2),(-119,-345,.53,1),(-154,-335,.817,1),
        (-641,-103,3.1,3),(-637,-135,.9,2),(-628,-150,-1.57,1),(-646,-215,.64,2),
        (-643,-69,.12,2),(-654,-216,.069,1),(-606,-190,1.68,2),(-295,179,pi,3),
        (-164,124,.6,1),(-369,219,-.1,3),(-418,204,.57,2),(-390,208,.58,1),
        (-299,-195,.47,2),(-522,-29,pi,2),(-365,-280,.41,2),(-59,13,2.12,1)]):
        for j in range(n):
            u=x+.842*j*cos(a);v=y+.842*j*sin(a)-.35*j
            p,turn,size=rng.choice(figures),a+rng.uniform(-.16,.19),rng.uniform(.925,1.061)
            z=None
            if ix<=5:
                # Keep the first pair on the north side of the crossing,
                # leaving the return track open. Shoe soles are 23 mm
                # above local zero. Retain the random stream elsewhere.
                from forecourt import APRON
                from star_lane import EAST_Z,WEST_Z,BRICK
                levels=(BRICK,0.,WEST_Z,EAST_Z,WEST_Z)
                z=(s.z(u,v)+levels[ix] if ix<5 else APRON+.012)-.023*size
            spawn(p,u,v,turn,size,z)
    from forecourt import LANDING
    for x,y,a,z in [(6.98,-10.42,.72,LANDING+.006),(-7.4,-9.77,pi,LANDING+.006),(2.77,-3.31,.62,.01),
                    (-5.41,5.04,pi,.013),(6.24,8.15,.32,.016),(5.55,9.31,2.67,.013),
                    (-72,-317,1.33,None),(-80,-315,-1.54,None)]:
        spawn(rng.choice(figures),x,y,a,1.005,z)


def fallen(c,s):
    # Sparse early-autumn leaves. Individual fan veins and folded corners
    # avoid flat texture cards. Use only level lawn, plaza or draped road.
    p=c.part("garden","leaf_litter",1)
    r=Random(88113)
    for i in range(3204):
        side=r.choice([-1,1])
        if i<1218:
            x=side*r.uniform(7.24,11.14);y=r.uniform(-375,-309)
            z=s.z(x,y)+.068
        elif i<2100:
            x=side*r.uniform(7.6,12.16);y=r.uniform(-142,-96)
            z=s.z(x,y)+(.087 if abs(x)>9.77 else .026)
        elif i<2480:
            x,y=plaza.world(-17.49+side*r.uniform(2.34,4.53),r.uniform(-53.03,-13.28))
            z=plaza.Z+plaza.MID+.009
        else:
            x,y=plaza.world(side*r.uniform(5.1,14.36),r.uniform(20.06,63.74))
            z=plaza.Z+plaza.LAWN+.019
        a=r.uniform(0,tau)
        d=r.uniform(.068,.193)
        with p.at(x,y,z,a):
            col=r.choice(("leaf5_3","leaf3_3","leaf5_2","leaf4_3","leaf3_2"))
            for t in (-1,1):
                p.panel([(0,-d*.31,.003),(t*d*.24,-d*.14,.017),(t*d*.31,d*.244,.013),(0,d*.68,.011)],col)
            p.panel([(-.003,-d*.614,0),(.003,-d*.61,0),(.004,-d*.24,.017)],"timber")
