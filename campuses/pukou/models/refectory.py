"""Dining Hall 15. Separate exterior, roof members and an accessible ground floor."""
from math import pi
import dining as s
from dining import (HALF,DEPTH,WALL,TOP,SECOND,THIRD,END,LOBBY,JAW,TOE,HEAD)
from dining_apron import KEY,part,barrier,apron,Q
from dining_front import entrance,window
from dining_roof import roofscape,DECK
from masonry import SchoolWalls
from details import handrail

LEVELS=((TOP+.825,SECOND-1.166),(SECOND+.857,THIRD-1.036),(THIRD+.767,DECK-.407))
BOUND=HALF-.409


def envelope(c,walls):
    """Retain the two return bays of the west plinth. Internal rooms are
    not implied in the two upper levels of closed windowed masonry."""
    with part(c,"walls") as p,part(c,"side_details",1) as q:
        p.block(.075,DEPTH-.197,-BOUND-.079,BOUND+.079,-.381,TOP,"plaza")
        for j,z in enumerate((SECOND,THIRD)):
            p.block(1.382,DEPTH-.204,-BOUND-.09,BOUND+.09,z-.337,z,"stone")
            p.block(LOBBY+.114,1.382,-4.,4.,z-.316,z,"concrete")
            for k in (-1,1):
                a,b=sorted((k*12.596,k*(END+.204)))
                p.block(LOBBY+.06,1.382,a,b,z-.315,z,"concrete")
        # Return bays. The two generous roof voids above the internal
        # stairs also have a continuous slab at the roof datum.
        p.block(LOBBY+.142,.312,-END-.289,END+.289,DECK-.347,DECK+.046,"membrane")
        p.block(LOBBY+.061,.188,-END-.313,END+.313,DECK-.197,WALL-.395,"wall")
        for sign in (-1,1):
            r=DEPTH-.375
            pitch=(r-1.09)/8
            spans=[(1.09+(i+.5)*pitch,4.68,6) for i in range(8)]
            # At the rear return 2-17_d shows continuous strips of
            # windows, interrupted near the service room. Count inferred.
            if sign==-1:
                walls.face(p,0.,-HALF,0.,1.09,r,-.344,WALL,LEVELS,spans,
                           skirting=TOP+.046,colour="wall",guard=False,
                           sash="metal",crown=False,seed=7,depth=.409)
            else:
                walls.face(p,0.,HALF,pi,-r,-1.09,-.344,WALL,LEVELS,
                           [(-x,d,k) for x,d,k in spans[::-1]],
                           skirting=TOP+.045,colour="wall",guard=False,
                           sash="metal",crown=False,seed=16,depth=.409)
            a,b=sorted((sign*BOUND,sign*HALF))
            barrier(c,.39,DEPTH-.058,a,b,-.341,WALL)
            for i in range(9):
                x=1.09+i*pitch
                q.box(x,sign*(HALF+.051),9.471,.629,.214,13.9,"pale")
                if i in (1,4,7):
                    y=sign*(HALF+.278)
                    q.cyl(x,y,.153,.072,DECK+.07,"brushed",10)
                    for j in range(7):
                        q.cyl(x,y,.853+2.03*j,.09,.084,"rail",9)
            for h in (SECOND,THIRD,WALL-.454):
                q.box(DEPTH/2,sign*(HALF+.081),h-.383,DEPTH+.008,.269,.403,"stone")
        # Far face. Keep the ochre rear bay visible from the bamboo side.
        for k in (-1,1):
            a,b=sorted((k*9.45,k*HALF))
            spans=[(a+(i+.5)*(b-a)/4,(b-a)/4-.937,5) for i in range(4)]
            walls.face(p,DEPTH,0.,Q,a,b,-.313,WALL,LEVELS,spans,
                       skirting=TOP+.083,colour="shell",guard=False,sash="metal",
                       seed=11,depth=.375)
        p.block(DEPTH-.39,s.BACK_X,-9.45,9.45,-.431,DECK-.072,"dining_ceramic")
        for j,z in enumerate((TOP,SECOND,THIRD)):
            for k in (-1,1):
                x=s.BACK_X
                with q.at(x,k*4.326,z,Q):
                    q.wall(0.,-.019,2.179,6.831,2.185,"pane1")
                    for n in range(-5,6):
                        q.box(n*.676,-.063,2.179,.064,.174,2.202,"metal")
                    for h in (1.098,2.725,3.251):
                        q.box(0.,-.068,h,6.804,.228,.078,"metal")
            q.box(x+.143,0.,z+.612,.491,18.946,.467,"wall")
        barrier(c,DEPTH-.37,DEPTH,-HALF,HALF,-.249,WALL)
        barrier(c,DEPTH,s.BACK_X,-9.45,9.45,-.351,WALL)


def loading(c):
    """Exterior stair and service landing seen obliquely above the bamboo.
    Rear access is closed. The height, direction and details are inferred.
    """
    with part(c,"delivery") as p,part(c,"service_rails",1) as f:
        x,y=41.36,-HALF
        with p.at(x,y,0.),f.at(x,y,0.):
            p.block(-2.82,2.82,-1.524,-.05,-.33,TOP,"granite")
            p.box(0.,-.28,TOP+1.46,3.972,.073,2.86,"chrome_edge")
            p.box(0.,-.345,TOP+1.441,3.813,.092,2.77,"smoke")
            p.box(0.,-.811,TOP+3.015,5.122,1.83,.234,"dining_ceramic")
            for j in range(10):
                h=(j+1)*s.RISE
                p.block(-2.716,2.716,-4.717+.3193*j,-4.717+.3193*(j+1),-.317,h,"stair")
                f.box(0.,-4.714+.3193*j,h-.028,5.42,.063,.031,"weatherbar")
            for k in (-1,1):
                f.box(.506*k,-.425,TOP+1.18,.042,.104,.47,"brushed")
                for z in (TOP+.98,TOP+1.47):
                    f.box(1.271*k,-.416,z,1.572,.081,.028,"iron")
                f.tube((k*2.614,-4.691,1.062),(k*2.614,-1.515,TOP+1.014),.042,"brushed",8)
                for j in (0,3,6,9):
                    f.cyl(k*2.614,-4.686+.3193*j,j*s.RISE,.034,1.102,"chrome",8)
                handrail(f,(k*2.61,-1.51),(k*2.61,-.404),TOP)
            p.box(0.,-2.781,-.062,5.433,4.347,.057,"concrete")
        # The apron extends 1.6 m further here to meet the loading lane.
        p.block(x-3.37,x+3.21,y-5.271,-33.862,-.347,.0,"light_walk")
        barrier(c,x-2.813,x+2.813,y-4.72,y,-.172,TOP+3.041)


def refectory(c,site):
    from dining_room import public_room
    c.group(KEY,"第十五食堂 · 学生餐厅",ref="w89782173 · VR 2-03 / 2-06 / 2-17 · 2026-08 / 09",
            xy=s.meal_world(.5*DEPTH,0.),confidence="multi-view estimate, interior inferred")
    walls=SchoolWalls(c,KEY)
    envelope(c,walls)
    entrance(c)
    roofscape(c,walls)
    loading(c)
    apron(c,walls)
    public_room(c,walls)
    c.glazing(KEY)
    site.free(*s.world(14.,0.),86.,72.,s.ANGLE)


def cameras(c):
    for key,title,eye,target,lens in (
        ("Dining","第十五食堂 · 金陵大道",(-36.173,1.12,1.66),(-2.43,0.,8.258),18.65),
        ("DinnerFront","第十五食堂 · 三跑入口",(-19.23,2.11,1.66),(-3.2,.18,5.621),18.73),
        ("DinnerSteps","学生餐厅 · 门前十级踏步",(-12.46,-7.94,1.66),(-4.29,-5.26,2.686),17.851),
        ("DinnerVisor","学生餐厅 · 门头雨棚",(-12.257,.315,1.66),(-4.852,.28,6.411),15.943),
        ("DinnerWash","学生餐厅 · 南侧水槽",(-12.482,-19.303,1.66),(-8.296,-16.218,1.398),22.166),
        ("DinnerRim","学生餐厅 · 北侧檐廊",(-15.673,22.412,1.66),(-5.144,16.453,2.689),21.941),
        ("DinnerSide","学生餐厅 · 西南侧",(-28.31,-41.744,9.272),(8.073,-16.235,8.34),21.1),
        ("DinnerRear","学生餐厅 · 竹山侧推定",(69.443,27.572,21.731),(43.61,2.061,8.038),16.3),
        ("DinnerLoading","学生餐厅 · 南侧服务口推定",(38.87,-38.816,1.846),(41.374,-29.4,3.115),19.864),
        ("DinnerAir","学生餐厅 · 屋面排架",(-26.663,-25.536,63.67),(21.59,-1.263,9.924),28.95),
        ("DinnerGate","学生餐厅 · 入口回望",(-.42,-.436,TOP+1.66),(-8.972,.312,TOP+1.524),17.1),
        ("DinnerAisle","学生餐厅 · 首层推定",(1.324,-.161,TOP+1.66),(14.944,1.309,TOP+1.614),18.7),
        ("DinnerSeat","学生餐厅 · 用餐区推定",(11.625,-1.218,TOP+1.476),(6.792,-6.943,TOP+1.075),19.2),
        ("DinnerCounter","学生餐厅 · 取餐窗推定",(20.57,-5.65,TOP+1.66),(22.825,.574,TOP+1.476),18.6),
        ("DinnerHall","学生餐厅 · 售餐区回望",(20.916,1.588,TOP+1.662),(6.241,.52,TOP+1.349),18.74),
        ("DinnerShop","学生餐厅 · 超市位置推定",(10.1,16.916,TOP+1.661),(12.75,23.21,TOP+1.348),18.9)):
        c.camera(key,title,s.meal_world(*eye),s.meal_world(*target),lens)
    # Include the projecting southern service stair as well as the masts.
    mid=s.meal_world(22.34,-1.391,12.576)
    for key,title,x,y,w in (
        ("DiningOrtho","西立面",-115.,-1.391,74.31),
        ("DiningRearOrtho","东立面推定",119.,-1.391,74.31),
        ("DiningNorthOrtho","北立面推定",22.34,132.,71.14),
        ("DiningSouthOrtho","南立面推定",22.34,-132.,71.14)):
        c.camera(key,"第十五食堂 · "+title,s.meal_world(x,y,12.576),mid,ortho=w)
