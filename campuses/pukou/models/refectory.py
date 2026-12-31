"""Dining Hall 15. Separate exterior, roof members and an accessible ground floor."""
import dining as s
from dining import HALF,DEPTH,WALL,TOP,SECOND,THIRD,END,LOBBY
from dining_apron import KEY,part,apron
from dining_front import entrance
from dining_roof import roofscape,DECK
from masonry import SchoolWalls

BOUND=HALF-.409


def envelope(c,walls):
    """Retain the two return bays of the west plinth. Internal rooms are
    not implied in the two upper levels of closed windowed masonry."""
    with part(c,"walls") as p:
        p.block(.075,DEPTH-.197,-BOUND-.079,BOUND+.079,-.381,TOP,"plaza")
        for j,z in enumerate((SECOND,THIRD)):
            p.block(1.382,DEPTH-.372,-BOUND-.09,BOUND+.09,z-.337,z,"stone")
            p.block(LOBBY+.114,1.382,-4.,4.,z-.316,z,"concrete")
            for k in (-1,1):
                a,b=sorted((k*12.596,k*(END+.204)))
                p.block(LOBBY+.06,1.382,a,b,z-.315,z,"concrete")
        # Return bays. The two generous roof voids above the internal
        # stairs also have a continuous slab at the roof datum.
        p.block(LOBBY+.142,.312,-END-.289,END+.289,DECK-.347,DECK+.046,"membrane")
        p.block(LOBBY+.061,.188,-END-.313,END+.313,DECK-.197,WALL-.395,"wall")
    import refectory_returns,refectory_gallery
    refectory_returns.build(c,walls)
    refectory_gallery.build(c,walls)


def refectory(c,site):
    from dining_room import public_room
    c.group(KEY,"第十五食堂 · 学生餐厅",ref="w89782173 · VR 2-03 / 2-06 / 2-11 / 2-12 / 2-17 / 3-13",
            xy=s.meal_world(.5*DEPTH,0.),confidence="multi-view estimate, interior inferred")
    walls=SchoolWalls(c,KEY)
    envelope(c,walls)
    entrance(c)
    roofscape(c,walls)
    import refectory_stairs,refectory_yard
    refectory_stairs.build(c)
    apron(c,walls)
    refectory_yard.yard(c,site,walls)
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
        ("DinnerRear","学生餐厅 · 望东侧三层外廊",(69.443,27.572,21.731),(43.61,2.061,8.038),16.3),
        ("DinnerLoading","学生餐厅 · 南侧服务口",(39.288,-39.204,1.982),(39.818,-29.4,3.115),19.864),
        ("DinnerAir","学生餐厅 · 屋面排架",(-26.663,-25.536,63.67),(21.59,-1.263,9.924),28.95),
        ("DinnerGate","学生餐厅 · 入口回望",(-.42,-.436,TOP+1.66),(-8.972,.312,TOP+1.524),17.1),
        ("DinnerAisle","学生餐厅 · 首层推定",(1.324,-.161,TOP+1.66),(14.944,1.309,TOP+1.614),18.7),
        ("DinnerSeat","学生餐厅 · 用餐区推定",(11.625,-1.218,TOP+1.476),(6.792,-6.943,TOP+1.075),19.2),
        ("DinnerCounter","学生餐厅 · 取餐窗推定",(20.57,-5.65,TOP+1.66),(22.825,.574,TOP+1.476),18.6),
        ("DinnerHall","学生餐厅 · 售餐区回望",(20.916,1.588,TOP+1.662),(6.241,.52,TOP+1.349),18.74),
        ("DinnerShop","学生餐厅 · 超市位置推定",(10.1,16.916,TOP+1.661),(12.75,23.21,TOP+1.348),18.9)):
        c.camera(key,title,s.meal_world(*eye),s.meal_world(*target),lens)
    # Include the curved well, projecting service stair and the raised masts.
    mid=s.meal_world(23.813,2.65,12.746)
    for key,title,x,y,w in (
        ("DiningOrtho","西立面",-115.,2.65,84.071),
        ("DiningRearOrtho","东立面",119.,2.65,84.071),
        ("DiningNorthOrtho","北立面局部推定",23.813,132.,74.963),
        ("DiningSouthOrtho","南立面局部推定",23.813,-132.,74.963)):
        c.camera(key,"第十五食堂 · "+title,s.meal_world(x,y,12.746),mid,ortho=w)
