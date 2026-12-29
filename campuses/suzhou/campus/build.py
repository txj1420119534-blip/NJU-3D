"""Generate local mesh buffers. Run with the repository's GIS Python."""
from pathlib import Path
import argparse
import sys
from math import pi
sys.path.insert(0,str(Path(__file__).resolve().parent))

from geometry import Scene, wing, GRID, mapxy, AXIS
import nanyong
import ridge
import plants
import courts


def point(x,y,z):
    return (*wing(x,y),z)


def plan(u,v,z):
    return (*mapxy(u,v),z)


def cameras(s):
    views=[
        ('Court','东门镜池',(31.9,48,1.63),(-12,48,4.86),16.9),
        ('Facade','天枢楼折板',(36,48,1.72),(-15,48,8.35),25),
        ('Arcade','青砖柱廊',(-17.35,16.91,1.64),(-16.9,48,4.81),25),
        ('Threshold','南雍楼北入口',(0,29.8,2.15),(0,-22,6.9),31),
        ('Bridge','山脊看台',(-2.3,-248,1.64),(.2,-71,12.93),46),
        ('Steps','红色阶埂',(67,-85.36,1.65),(12,-85.36,10.61),22),
        ('Roof','覆土天街',(-8.2,-98.4,ridge.height(98.4)+1.72),(-1.1,-69,15.7),23),
        ('Garden','空中光庭',(-7.8,-87,ridge.height(87)+1.71),(12,-52,18.1),25),
        ('LightCourt','西侧采光狭院',(-9.71,-114.,ridge.height(114.)+1.58),(-7.5,-75.22,11.7),19.6),
        ('CrestWalk','坡顶回望',(-4.56,-111.4,ridge.height(111.4)+1.69),(-1.77,-75.16,13.57),21.6),
        ('Foyer','入口序列',(0,1.8,1.57),(0,-24,3.16),25),
        ('Portal','视听教室悬挑',(3.41,-11.32,1.64),(5.09,-40.48,3.96),27),
        ('AVRoom','视听教室',(-1.19,-49.58,6.88),(11.44,-49.84,6.07),18.2),
        ('Seat','光廊阅览角',(1.07,-35.3,1.61),(-4.28,-41.09,1.95),20),
        ('Moon','月门与座榻',(-7.35,-23.66,1.56),(-5.49,-31.1,1.84),27),
        ('Light','光廊与悬梯',(.29,-112,1.64),(7.5,-78,4.46),24),
        ('Stair','弧形悬梯',(2.31,-88.,7.11),(9.61,-72.,4.18),21),
        ('Subcourt','下沉庭院',(14.48,-83.78,-3.28),(8.24,-78.36,.09),19.7),
        ('Gallery','二层短桥',(-11.97,-49.86,6.85),(-1.98,-49.66,6.62),19.6),
        ('Sunken','报告厅',(-3.156,-132.05,1.34),(0,-158,-2.85),29),
        ('WestOne','西北院',(-47.27,-31.51,1.58),(-31.4,-29.72,4.68),19.1),
        ('Brook','石溪院',(-46.68,-29.78,1.39),(-34.57,-27.17,2.73),21.8),
        ('Tea','东南庭座席',(37.46,-120.36,1.62),(28.13,-125.32,2.41),21.7),
        ('WestTwo','西中院',(-48.3,-66.9,1.61),(-31.00,-67.,4.18),19.9),
        ('WestThree','西南院',(-48.18,-102.74,1.61),(-30.9,-103.03,5.21),19.8),
        ('CourtSouth','东南院',(20.15,-120.88,1.61),(42,-121.6,6.84),19.5),
        ('Clerestory','中央庭院',(.73,-61.7,1.61),(8.91,-75,4.06),21.8),
        ('Study','北端概念教室',(15.37,-15.74,6.89),(21.45,-5.3,6.78),19.9),
        ('CourtEast','东北院',(25,-48.5,1.67),(44,-49,8.51),22),
        ('WestRoad','沿山界面',(-79.32,-126.65,1.61),(-56.,-89.5,11.71),22.6),
        ('WestShade','观山阳台',(-72.86,-105.24,1.62),(-49.22,-89.34,7.13),20.8),
        ('LowGarden','临山屋顶花园',(-61.29,-37.21,6.88),(-56.31,-59.8,8.33),22),
        ('TwinHall','西侧阶梯教室',(-62.23,-23.72,3.11),(-50.32,-23.79,2.01),19.6),
        ('Scoop','临山红色采光罩',(-64.36,-105.38,1.58),(-46,-101.7,4.24),19.3),
        ('Rockery','溪院转角',(-46.91,-38.8,1.57),(-42.9,-23.91,3.89),17.95),
        ('WestSkin','西侧退台与讲堂',(-129.9,-123.2,48.11),(-52.65,-52.35,7.15),31),
        ('EastAir','东区综合体',(181,-222,146),(-2,-27,6),37),
        ('Crown','山脊屋面',(78,-151,74),(-4,-68,11),39),
        ('Studio','教学楼五层',(-99,-84,45),(-27,-51,9),28),
        ('RidgeWest','坡顶 · 西翼与折面',(-1.15,-118.7,ridge.height(118.7)+1.66),(-2.,-71.,12.18),22),
        ('RidgeSouth','南坡 · 连桥与侧院',(-3.9,-134.25,ridge.height(134.25)+1.66),(-2.8,-95.3,10.45),25),
        ('WalkLink','北连桥 · 西向复廊',(8.95,-31.,15.46),(-15.5,-30.21,15.27),22),
        ('SkyLink','南连桥 · 中庭俯瞰',(-7.7,-102.27,15.46),(8.8,-94.75,12.06),22),
        ('WestLift','西翼 · 竖向交通',(-16.04,-47.03,1.63),(-24.03,-43.28,1.94),22),
        ('LiftLobby','无台阶路线 · 西廊电梯',(-20.22,-46.12,1.63),(-23.63,-46.12,1.36),19.8),
        ('GardenLobby','无台阶路线 · 花园梯厅',(23.77,-109.24,6.88),(20.57,-109.24,6.76),19.8),
        ('WellLobby','无台阶路线 · 下沉庭院梯厅',(11.68,-86.22,1.63),(8.22,-86.22,1.51),20.6),
        ('HalfLanding','西翼 · 折返平台',(-27.81,-36.22,1.63),(-28.26,-43.91,2.67),23),
        ('HalfStair','西翼 · 重叠梯段',(-29.21,-44.46,4.26),(-27.24,-39.77,5.3),20),
        ('GreenLink','南侧露台 · 花园接口',(20.98,-132.45,6.9),(7.28,-130.56,7.59),24),
        ('UpperTurn','弧形梯 · 三层平台',(8.9,-59.69,11.15),(18.8,-59.91,11.11),23),
        ('WellLift','下沉庭院 · 南端平台',(14.36,-80.96,-3.28),(13.44,-86.42,-3.25),21.5),
        ('WellBench','下沉庭院 · 树场与檐廊',(14.08,-85.03,-3.28),(8.41,-84.64,-2.89),18.85),
        ('CoreTurn','西北梯间 · 休息平台',(-29.27,-47.96,4.28),(-27.31,-42.26,5.32),22.8),
        ('Terrace','东侧教学楼 · 三层过街廊',(40.25,-92.91,11.15),(39.52,-73.15,10.93),24),
        ('RidgeCorner','东南角 · 屋脊与端墙',(3.04,-153.6,3.22),(20.12,-135.2,10.46),22.4),
        ('ForumAir','元和楼 · 露天广场',(-2.62,93.67,39.3),(-39.14,146.,5.89),30.5),
        ('ForumStep','元和楼 · 屏墙与台地',(-46.75,136.75,1.68),(-28.18,149.92,5.01),19.6),
        ('Sixteen','十六食堂 · 弧形窗',(-60.2,139.71,7.86),(-60.91,156.81,7.93),22),
        ('EastGate','东门 · 来校步道',(82.32,47.1,1.75),(-12.4,48.5,8.22),31.4),
    ]
    for key,label,here,there,lens in views:
        s.camera(key,label,point(*here),point(*there),lens)
    s.camera('EastOrtho','东区正射',point(0,-21,470),point(0,-21,0),35,664)
    s.camera('WestElevation','西侧折面与教室',point(-275,-68,11.1),point(-45,-68,11.1),35,150)
    s.camera('FieldFacade','南侧草坡与看台',point(-3.4,-361,11.),point(-3.4,-115,11.),35,163)
    s.camera('NorthFacade','沿河北翼',point(-3.4,348,11.),point(-3.4,47,11.),35,163)
    s.camera('Elevation','东立面',point(252,47,10),point(-8,47,10),35,144)


def create(which='all'):
    s=Scene()
    park=plants.Park(s)
    if which in ('east','east_zone','district','dry','all'):
        nanyong.entry(s)
        nanyong.wings(s)
        ridge.build(s)
        courts.garden(s,park)
        courts.field_canopy(s,park)
        cameras(s)
    if which in ('east_zone','district','dry','all'):
        import housing, sport, southeast
        housing.build_east(s,park)
        sport.east(s,park)
        southeast.build(s,park)
    if which in ("west","district","dry","all"):
        import west
        west.build(s,park)
    if which in ('district','dry','all'):
        import gates
        gates.build(s,park)
    if which=='lakes':
        import landmarks
        landmarks.build(s,park)
    if which in ('dry','all','lakes'):
        import landscape
        landscape.build(s,park,which=='all')
        if which=='all':
            import travel
            travel.build(s)
    else:
        pad=s.part("00_study","sample_base","试装底板",theta=AXIS)
        # The temporary test ground has physical openings for both basements.
        for column in [(-1400,-13.03,-1400,1400),(16.5,1400,-1400,1400),
                       (-13.03,16.5,-1400,-164.),(-13.03,16.5,-129.7,-88.),
                       (-13.03,16.5,-70,1400),(-13.03,6.,-88.,-70),(13.1,16.5,-164.,-129.7)]:
            x,X,y,Y=column
            pad.slab('moss',x,y,X,Y,-6.5,-.194)
    park.finish()
    return s


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("out",type=Path)
    ap.add_argument("--part",default="all",choices=["east","east_zone","west","district","dry","all","lakes"])
    args=ap.parse_args()
    create(args.part).save(args.out)
