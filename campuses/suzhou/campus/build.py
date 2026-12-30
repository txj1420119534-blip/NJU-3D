"""Generate local mesh buffers. Run with the repository's GIS Python."""
from pathlib import Path
import argparse
import sys
from math import pi, radians, cos, sin, tan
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


def north_views(s):
    # Camera and principal point in the source image gate. 3:2 photographs
    # are cropped vertically in the film, with the same horizontal framing.
    for name,label,gate,eye,angles,focal,u,v in [
        ('ForumPhoto','元和楼 · 露天广场南望',(799,533),(-30.965,172.582,1.708),
         (-94.121,17.946),397.941,401.129,267.786),
        ('ForumFlight','元和楼 · 穿越机北望',(947,533),(-25.829,135.66,22.561),
         (97.705,-11.215),467.223,474.196,267.)]:
        x,y,z=eye
        az,el=map(radians,angles)
        width,height=gate
        s.camera(name,label,point(*eye),point(x+25*cos(az),y+25*sin(az),z+25*tan(el)),
                 36*focal/width,offset=(u/width-.5,(v-height/2)/width))
    for key,label,here,there,lens in [
        ('ForumAir','元和楼 · 露天广场',(-2.62,93.67,39.3),(-39.14,146.,5.89),30.5),
        ('ForumStep','元和楼 · 屏墙与台地',(-46.75,136.75,1.68),(-28.18,149.92,5.01),19.6),
        ('Sixteen','十六食堂 · 弧形窗',(-60.2,139.71,7.86),(-60.91,156.81,7.93),22),
        ('YuanheRoof','元和楼 · 两片曲面屋盖',(-34.37,100.18,36.12),(-26.92,164.4,4.13),23.5),
        ('ForumSeats','中央露天广场 · 向东看座阶',(-39.62,161.75,1.69),(-18.,155.,2.16),21.6),
        ('ForumScreen','中央露天广场 · 屏墙',(-19.53,155.8,3.09),(-41.5,158.,7.92),21.6),
        ('DineArc','十六食堂 · 窗边餐厅',(-56.71,132.24,6.89),(-58.84,150.36,6.52),19.6),
        ('YuanheWest','元和楼 · 弧形幕墙',(-72.4,94.19,16.28),(-48.31,146.,7.52),27.),
        ('Wenzheng','文正楼 · 廊下',(-18.81,111.68,1.65),(19.74,111.76,3.23),19.3),
        ('WenzhengNorth','文正楼 · 北面',(21.53,154.51,5.68),(1.24,131.41,6.82),19.25),
        ('ForumCanopy','元和楼 · 跨路雨廊',(-7.1,207.46,1.66),(-18.63,189.22,2.4),23.8),
        ('DineLobby','十六食堂 · 扶梯口',(-46.62,119.41,1.681),(-54.72,125.67,3.46),20.),
        ('DineBooth','十六食堂 · 窗边卡座',(-58.27,146.19,6.905),(-56.58,167.14,6.66),20.1),
        ('DineOrder','十六食堂 · 候餐区',(-53.4,136.84,6.89),(-50.2,150.7,7.04),21.8),
        ('WenzhengHall','文正楼 · 内廊',(-17.45,121.48,1.665),(23.88,121.19,1.94),22.3),
        ('WenzhengCorner','文正楼 · 北翼转角',(32.62,146.72,5.63),(3.32,126.4,5.85),24.2)]:
        s.camera(key,label,point(*here),point(*there),lens)


def cameras(s):
    import gate_frame
    gate_frame.views(s)
    import bamboo_frame
    bamboo_frame.cameras(s)
    import moon_frame,arc_frame,link_frame,field_frame,oval,report_frame
    report_frame.views(s)
    import garage_frame
    garage_frame.views(s)
    oval.views(s)
    link_frame.views(s)
    field_frame.views(s)
    moon_frame.views(s)
    arc_frame.views(s)
    north_views(s)
    views=[
        ('Court','东门镜池',(29.36,57,1.63),(-16,57,4.26),17.2),
        ('Facade','天枢楼折板',(34.06,57,1.72),(-15,57,9.56),24),
        ('Arcade','青砖柱廊',(-19.79,18.85,1.64),(-20.01,51.19,6.34),22),
        ('Threshold','南雍楼北入口',(0,29.8,2.15),(0,-22,6.9),31),
        ('Bridge','山脊看台',(-2.3,-248,1.64),(.2,-71,12.93),46),
        ('Steps','东中院 · 主径与过街廊',(67,-85.36,1.65),(12,-85.36,10.61),22),
        ('Roof','覆土天街',(-8.2,-98.4,ridge.height(98.4)+1.72),(-1.1,-69,15.7),23),
        ('Garden','空中光庭',(-7.8,-87,ridge.height(87)+1.71),(12,-52,18.1),25),
        ('LightCourt','西侧采光狭院',(-9.71,-114.,ridge.height(114.)+1.58),(-7.5,-75.22,11.7),19.6),
        ('CrestWalk','坡顶回望',(-4.56,-111.4,ridge.height(111.4)+1.69),(-1.77,-75.16,13.57),21.6),
        ('Foyer','入口序列',(0,1.8,1.57),(0,-24,3.16),25),
        ('Portal','视听教室悬挑',(3.41,-11.32,1.64),(5.09,-40.48,3.96),27),
        ('AVRoom','视听教室',(-1.19,-49.58,6.88),(11.44,-49.84,6.07),18.2),
        ('Seat','光廊阅览角',(1.07,-35.3,1.61),(-4.28,-41.09,1.95),20),
        ('Moon','前厅西侧 · 院口与座榻',(-7.35,-23.66,1.56),(-5.49,-31.1,1.84),27),
        ('Light','光廊与悬梯',(1.28,-103.53,1.64),(5.55,-78,4.46),21.83),
        ('Stair','弧形悬梯',(2.57,-91.2,4.117),(9.61,-82.31,5.22),19.71),
        ('Subcourt','下沉庭院',(14.48,-83.78,-3.28),(8.24,-78.36,.09),19.7),
        ('Gallery','二层短桥',(-11.97,-49.86,6.85),(-1.98,-49.66,6.62),19.6),
        ('Sunken','报告厅',(-3.156,-132.05,1.34),(0,-158,-2.85),29),
        ('WestOne','西北院',(-47.27,-31.51,1.58),(-31.4,-29.72,4.68),19.1),
        ('Brook','西北院 · 砂石带',(-46.68,-29.78,1.39),(-34.57,-27.17,2.73),21.8),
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
        ('Rockery','西北院 · 侧廊转角',(-46.91,-38.8,1.57),(-42.9,-23.91,3.89),17.95),
        ('WestSkin','西侧退台与讲堂',(-129.9,-123.2,48.11),(-52.65,-52.35,7.15),31),
        ('EastAir','东区综合体',(181,-222,146),(-2,-27,6),37),
        ('Crown','山脊屋面',(78,-151,74),(-4,-68,11),39),
        ('Studio','教学楼五层',(-99,-84,45),(-27,-51,9),28),
        ('RidgeWest','坡顶 · 西翼与折面',(-1.15,-118.7,ridge.height(118.7)+1.66),(-2.,-71.,12.18),22),
        ('RidgeSouth','南坡 · 连桥与侧院',(-3.9,-134.25,ridge.height(134.25)+1.66),(-2.8,-95.3,10.45),25),
        ('WalkLink','北连桥 · 西向复廊',(7.18,-40.78,15.46),(-15.5,-40.29,15.27),22),
        ('SkyLink','南连桥 · 中庭俯瞰',(-7.7,-111.69,15.46),(8.8,-104.71,12.06),22),
        ('WestLift','西翼 · 竖向交通',(-16.04,-47.03,1.63),(-24.03,-43.28,1.94),22),
        ('LiftLobby','无台阶路线 · 西廊电梯',(-20.22,-46.12,1.63),(-23.63,-46.12,1.36),19.8),
        ('GardenLobby','无台阶路线 · 花园梯厅',(23.77,-109.24,6.88),(20.57,-109.24,6.76),19.8),
        ('WellLobby','无台阶路线 · 下沉庭院梯厅',(16.115,-86.34,1.63),(12.45,-86.22,1.25),16.46),
        ('HalfLanding','西翼 · 折返平台',(-27.81,-36.22,1.63),(-28.26,-43.91,2.67),23),
        ('HalfStair','西翼 · 重叠梯段',(-29.21,-44.46,4.26),(-27.24,-39.77,5.3),20),
        ('GreenLink','南侧露台 · 花园接口',(20.98,-132.45,6.9),(7.28,-130.56,7.59),24),
        ('UpperTurn','弧形梯 · 三层平台',(9.56,-73.89,11.15),(18.8,-73.96,10.74),23),
        ('WellLift','下沉庭院 · 南端平台',(15.611,-84.094,-3.28),(13.56,-86.53,-3.69),17.47),
        ('WellBench','下沉庭院 · 墙边木座',(10.186,-84.117,-3.28),(7.96,-87.467,-4.124),19.24),
        ('CoreTurn','西北梯间 · 休息平台',(-29.27,-47.96,4.28),(-27.31,-42.26,5.32),22.8),
        ('Terrace','东侧教学楼 · 三层过街廊',(49.287,-92.91,11.15),(48.557,-73.15,10.93),24),
        ('RidgeCorner','东南角 · 屋脊与端墙',(3.04,-153.6,3.22),(20.12,-135.2,10.46),22.4),
        ('EastGate','东门 · 来校步道',(82.32,60.725,1.672),(-12.4,56.17,8.22),31.4),
        ('WaterAxis','天枢楼 · 水面中轴',(26.64,57,.68),(-20.4,57,3.08),16),
        ('WaterNorth','羲和广场 · 镜池北端',(27.86,79.25,1.62),(-8.85,55.82,5.73),21),
        ('WestPortal','天枢楼 · 西面双院',(-82.1,57.,1.6),(-42.9,57.,9.01),19.1),
        ('GateRoad','东门 · 临河门岗',(75.47,60.84,3.64),(13.5,56.47,5.87),23.7),
        ('GateEye','东门 · 入口石与校名',(58.4,52.5,1.64),(42.12,57.,3.31),26),
        ('GateWalk','东门 · 桥头分流',(63.728,60.802,1.672),(44.36,57.,3.37),26.43),
        ('GateBrick','东门 · 错缝岗亭',(49.98,49.27,1.73),(42.12,45.42,1.88),22.15),
        ('GateInside','东门 · 广场回望',(30.13,51.44,1.62),(45.86,56.91,2.77),19.21),
        ('ColumnWalk','天枢楼 · 青砖檐下',(-21.6,20.72,1.67),(-19.7,47.87,6.39),23.9),
        ('GlassSide','天枢楼 · 侧面折角',(3.8,-1.52,24.11),(-31.32,55.13,10.61),32.7),
        ('TianshuPass','天枢楼 · 穿堂望山',(-15.35,57.,1.63),(-45.88,57.,3.26),24.5),
        ('GateGarden','天枢楼 · 西侧庭园',(-60.22,39.16,1.61),(-39.5,55.48,4.38),22),
        ('TianshuRead','天枢楼 · 共享阅览空间',(-26.98,33.69,1.66),(-31.7,44.13,1.84),20.7),
        ('TianshuHall','天枢楼 · 折窗高厅',(-27.54,35.52,12.53),(-30.17,58.7,15.7),20.7),
        ('TianshuStair','天枢楼 · 回旋梯',(-32.32,29.85,1.67),(-30.11,22.69,4.08),20.1),
    ]
    for key,label,here,there,lens in views:
        s.camera(key,label,point(*here),point(*there),lens)
    s.camera('WaterShift','移轴 · 天枢楼镜池',point(26.4,57.,.66),point(-20.3,57.,.66),
             16,offset=(3/1160,29/1160))
    s.camera('WestShift','移轴 · 天枢楼西立面',point(-80.,57.,1.46),point(-46.4,57.,1.46),
             36*542/1080,offset=(-4/1080,130/1080))
    s.camera('EastOrtho','东区正射',point(0,-21,470),point(0,-21,0),35,664)
    s.camera('WestElevation','西侧折面与教室',point(-275,-68,11.1),point(-45,-68,11.1),35,150)
    s.camera('FieldFacade','南侧草坡与看台',point(-3.4,-361,11.),point(-3.4,-115,11.),35,163)
    s.camera('NorthFacade','沿河北翼',point(-3.4,348,11.),point(-3.4,47,11.),35,163)
    s.camera('Elevation','东立面',point(252,47,10),point(-8,47,10),35,144)


def create(which='all'):
    s=Scene()
    park=plants.Park(s)
    if which=='grove_event':
        from scholar_event import example
        example(s,park)
        park.finish()
        return s
    if which in ('axis','avenue','library'):
        import landmarks,library_frame
        landmarks.library(s,park)
        library_frame.cameras(s)
        if which!='library':
            import research,platform_frame
            from terrain import Terrain
            from transport import Network
            research.public_platforms(s,park)
            platform_frame.views(s)
            if which=='avenue':
                import gates
                gates.gate(s,park,46,424,1036,0,30.8)
                research.labs_south(s,park)
            net=Network(s,Terrain(),park)
            net.roads()
            if which=='avenue':
                from ring_road import junctions
                junctions(s,net)
            net.paint()
        s.meta['study']=which
    if which=='lobby':
        import school_lounge,civic
        school_lounge.build(s,park)
        civic.lobby_cameras(s)
        s.meta['study']=which
    if which=='hall':
        import auditorium
        auditorium.build(s,park)
        s.meta['study']=which
    if which in ('civic','teaching','avenue'):
        import research,civic
        if which!='teaching':
            import office,auditorium
            from transport import Network
            from terrain import Terrain
            office.build(s,park)
            civic.office_cameras(s)
            auditorium.build(s,park)
            if which=='civic':
                net=Network(s,Terrain(),park)
                net.roads()
        research.teaching(s,park)
        if which!='teaching':civic.civic_cameras(s)
        else:civic.teaching_cameras(s)
        s.meta['study']=which
    if which=='office':
        import landmarks,civic
        landmarks.tower(s,park)
        civic.office_cameras(s)
        civic.approach_cameras(s)
        s.meta['study']=which
    if which in ('north','ren','east','east_zone','district','dry','all'):
        import entrance
        entrance.build(s, park)
        nanyong.entry(s,park)
    if which in ('north','ren'):
        north_views(s)
        s.meta['study']=which
    if which in ('ren','east_zone','district','dry','all'):
        import ren_frame
        ren_frame.views(s)
    if which=='ren':
        import housing, sport
        housing.northern(s,park)
        sport.ren_court(s,park)
    if which in ('east','east_zone','district','dry','all'):
        nanyong.wings(s)
        ridge.build(s)
        courts.garden(s,park)
        import portico,stand
        portico.build(s,park)
        stand.garden(s,park)
        stand.display(s)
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
            import footing
            footing.place(s)
            import travel
            travel.build(s)
            import arrivals
            arrivals.build(s)
    else:
        pad=s.part("00_study","sample_base","试装底板",theta=AXIS)
        # The temporary test ground has physical openings for both basements.
        for column in [(-1400,-13.03,-1400,1400),(16.5,1400,-1400,1400),
                       (-13.03,16.5,-1400,-164.),(-13.03,16.5,-118.3,-88.),
                       (-13.03,16.5,-70,1400),(-13.03,6.,-88.,-70),(13.1,16.5,-164.,-118.3)]:
            x,X,y,Y=column
            if x==-1400 and ('west_drive' in s.meta or 'swimming' in s.meta):
                from terrain import fill
                import shapely as sh
                from geometry import rotate
                area=sh.box(x,y,X,Y)
                if 'west_drive' in s.meta:
                    area=area.difference(sh.Polygon(s.meta['west_drive']['opening']))
                if 'swimming' in s.meta:
                    area=area.difference(sh.Polygon([rotate(*q,-AXIS)
                                        for q in s.meta['swimming']['opening']]))
                fill(pad,'moss',area,-.194)
            else:
                pad.slab('moss',x,y,X,Y,-.358,-.194)
    if 'west_drive' in s.meta:
        from garage_drive import verge
        verge(park)
    if any(p.key=='east_gate' for p in s.parts):
        from gate_island import inventory
        inventory(s,park)
    park.finish()
    return s


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("out",type=Path)
    ap.add_argument("--part",default="all",choices=["north","ren","office","civic","teaching","hall","lobby","library","axis",
                    "avenue","east","east_zone","west","district","dry","all","lakes","grove_event"])
    args=ap.parse_args()
    create(args.part).save(args.out)
