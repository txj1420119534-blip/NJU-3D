"""Build a deterministic array scene in the GIS environment."""
import argparse
from pathlib import Path
import shutil
import sys
import time

ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/"models"),str(ROOT/"survey")]
from frame import ANGLE,ORIGIN,shapes
from forecourt import FLIGHTS
from service import EXITS
import crown
import northeast
import star_lane
import yu_drive
from aster import X as SX,Y as SY,Z as SZ,TIP,COLLAR,RINGS,LAWN,DRONE,EYE_HALF
import vault
import fields
import exercise
import press
from forms import Campus
from axis import hall,star,gate,GATE,LOW,ENTRY
from ground import Site
from quads import humanities
from yuhui import yuhui,cameras as yuhui_views
import yu
import dining
import refectory_east
import residence
import rear_lane
import trail
import xiping
import xinghu
import minghu
import atelier
import orchard
import twin
import arcade
import shuangting
import four_wings
import hill
import hillside
import century_road
import kongzi_road
import great_lawn
import lawn
import lixing
import upper
import garden_stone
import refectory
from academy import teaching,cameras as teaching_views
from atrium import octagon as west_atrium,cameras as atrium_views
import octagon
from lecture_site import world as in109
import lecture_site
import plaza
import hoarding
from library import library
import siyuan


def cameras(c):
    cam=c.camera
    four_wings.cameras(c)
    cam("Whole","全校 · 西南鸟瞰",(-741,-1264,759),(-303,-18,0),40)
    cam("Nadir","正射 · 建筑与水体",(-302,-20,1080),(-302,-20,0),ortho=1636)
    cam("Avenue","中央大道 · 序曲",(43,-526,88),(-14,-167,0),40)
    cam("Gate","学府路 · 南一门",(-8.06,-438.6,ENTRY+1.68),(0,GATE,ENTRY+4.9),22)
    cam("Stone","三面校名石",(-.77,-440.7,ENTRY+1.55),(0,GATE-3,ENTRY+2.42),19)
    cam("IslandBack","环岛北向刻文 · 内容未核",(.51,-418.73,ENTRY+1.65),(0,-431,ENTRY+1.4),25)
    cam("GatePiers","南一门 · 门内侧",(-13.84,-384.55,ENTRY+1.72),(-8.71,-394,ENTRY+4.45),18)
    cam("GateElevation","南一门 · 正立面",(0,-484,ENTRY+6.344),(0,GATE,ENTRY+6.344),ortho=83)
    cam("GateArch","门楼 · 门洞近看",(-4.3,-410,ENTRY+1.69),(8,-393,ENTRY+5.15),24)
    cam("MainGate","两座门楼",(-.22,-416,ENTRY+1.67),(-.27,-393,ENTRY+3.68),20)
    cam("South","入校北望",(2.3,-381.5,ENTRY+1.79),(0,-218,3.8),31)
    cam("Cross","大平台与玉辉楼",(0,-287,20),(0,-185,1),26)
    yuhui_views(c)
    teaching_views(c)
    atrium_views(c)
    cam("Lake","明湖 · 北岸教学楼",(-87.6,-374.271,-3.446),(-106,-305,2.61),30)
    cam("HallPhoto","科学会堂 · 校方照片试配",(7.02,-46.6,12.61),(7.41,.1,3.73),27.5)
    cam("StarPhoto","星 · 校方航拍近似",(DRONE[0],-DRONE[1],DRONE[2]),(2.218,-73.9,7.212),DRONE[6]*36/1280)
    cam("District","校区与周边 · 城市衔接",(-1344,-2049,1426),(-310,-24,4),29)
    cam("Xuefu","学府路 · 门前东望",(-267,-497,52),(-20,-449,1),28)
    cam("Qiaokang","侨康路 · 北界",(-549,593,149),(-364,289,5.62),32)
    cam("Yonggu","永固路 · 公寓西侧",(-958,-382,112),(-764,-65,8.12),31)
    cam("Axis","草坪 · 南京大学星",(LAWN[0],-LAWN[1],LAWN[2]),(SX,SY,SZ+COLLAR),49.)
    cam("Orbit","星与会堂 · 鸟瞰",(-10.5,SY-41,14.87),(SX,SY+8,4),31)
    cam("Star","南京大学星 · 3901",(-9.25,SY-22,SZ+1.66),(SX,SY,SZ+6.97),29)
    cam("StarBack","星 · 会堂回望",(SX+2.3,SY+29.7,SZ+1.73),(SX,SY,SZ+COLLAR),34.)
    cam("StarRib","星 · 拱下看会堂",(SX+.23,SY+3.02,SZ+2.16),(.6,0,3.94),18)
    cam("StarRelief","星 · 暂拟浅浮雕",(SX-1.14,SY-5.942,SZ+1.87),(SX,SY,SZ+3.687),17)
    cam("StarSide","星 · 东侧道",(SX+19.46,SY-5.17,SZ+1.69),(SX,SY,SZ+6.824),22)
    cam("Hall","科学会堂 · 双阶",(3.4,-42,5.34),(6,-.65,5.1),26)
    crown.cameras(cam)
    cam("HallEye","科学会堂 · 仰望",(4.75,-29.6,LOW+1.72),(6.91,.5,5.49),18)
    cam("HallThreshold","会堂 · 平台登阶",(-1.27,-13.36,.221),(.18,-.14,4.15),22)
    cam("Canopy","周亦卿楼 · 门楣",(5.727,-5.492,1.097),(-2,-.059,2.837),19)
    cam("HallOut","门厅 · 向校门回望",(.56,7.47,1.661),(-.08,-12.62,1.742),21)
    cam("HallEast","会堂东侧 · 前厅深窗",(44.66,1.392,-.93),(34.1,11.31,2.821),19)
    cam("HallWest","会堂西侧 · 前厅凸框",(-30,2,1.3),(-16,11,4.2),20)
    cam("HallNorth","会堂北侧 · 后场推定",(-12.3,96.5,-.9),(0,84,2.7),18)
    cam("HallNorthStep","会堂北侧 · 登阶推定",(24.354,95.31,-.93),(26.694,83.215,2.57),21)
    cam("HallCorner","东北门与会堂步道 · 推定",(35.6,74.52,9.53),(45.818,87.65,-1.322),24)
    cam("HallCornerEye","会堂东北角 · 草坡北望",(43.34,76.5,
        crown.terrace(43.34,76.5)+1.66),(41.185,88,-.679),21)
    cam("HallEastOrtho","会堂东立面 · 高窗与玻璃廊",(78,30.59,8.45),(0,30.59,8.45),ortho=135.)
    cam("HallBackOrtho","会堂北立面 · 局部推定",(8.1,132,8.45),(8.1,41,8.45),ortho=85.)
    cam("PlazaReturn","台阶下回望星雕塑",(3.17,-28.62,LOW+1.81),(.13,-70,1.53),27)
    cam("HallOrtho","科学会堂 · 南立面",(8.1,-52,8.45),(8.1,0,8.45),ortho=85.)
    cam("Inside","会堂门厅 · 方案推定",(.9,2.83,1.54),(-1.16,14.2,3.3),21)
    cam("Seats","观众席 · 方案推定",(5,21,1.95),(7.5,64,4.6),22)
    from jinling import cameras as residences
    residences(c)
    import west_court,south_two,ballpark
    for group in (west_court,south_two,ballpark):group.cameras(c)
    cam("Sport","运动区 · 北望",(-269,76,63),(-331,220,3),29)
    refectory.cameras(c)
    refectory_east.cameras(c)
    cam("Gym","左涤江运动馆 · 南侧",(-394.55,186.473,1.055),(-394.55,217.68,11.631),16.42)
    cam("SportsEye","环形跑道 · 看台",(-311,148,1.013),(-281,241,5.4),26)
    cam("Pitch","足球场 · 中线",(-284.68,206.34,1.011),(-285,276.34,1.443),24)
    cam("Oval","田径场 · 南弯",(-300.14,125.24,.999),(-341.04,180.7,3.42),23)
    cam("OvalHigh","田径场 · 全场",(-224.,36.,153.),(-295.,204.,.104),28)
    cam("Bleacher","田径场 · 主席台内望向球场",
        press.world(-1.042,.481,press.YARD+1.66),(-278.647,209.1,.375),27)
    cam("WingGoal","田径场 · 西侧球门",(-328.35,180.52,1.015),(-316.4,182.11,1.32),26)
    cam("Hoops","篮球场 · 场地南看",(-237.91,78.81,.971),(-238.63,67.7,1.47),23)
    cam("HoopsEast","篮球场 · 图书馆北侧",(-274.43,88.72,1.0),(-230,79.25,.9),24)
    cam("CourtsWest","西侧篮球场",(-452.14,171.57,5.481),(-448,140,6.124),22)
    cam("NorthGames","北场 · 网排球区",(-422.46,269.33,65.37),(-486,332,2.77),32)
    for (name,_,e,v,lens),label,title in zip(atelier.views(),("ArtMoon","Arts","ArtGate","ArtSalon"),
             ("月洞门","原道为美廊","门楼内侧","艺术沙龙")):
        cam(label,"艺术楼 · "+title,e,v,lens)
    cam("ArtInside","艺术楼 · 门内推定",(-241,-339.046,.448),(-241,-335.31,.31),17)
    cam("ArtSill","艺术楼 · 圆门向外",(-241,-337.223,.448),(-240.98,-355.2,.074),17)
    cam("ArtSalDoor","艺术沙龙 · 三级门台推定",(-221.88,-370.236,-.287),(-218.64,-370.21,-.297),21)
    cam("ArtRamp","艺术楼 · 东侧坡道",(-227.597,atelier.RAMP,-.27),(-241,atelier.RAMP,.207),23)
    cam("ArtSteps","艺术楼 · 石狮与三阶",(-249.634,-354.253,-.317),(-254.59,-353.866,.448),17)
    cam("ArtPass","艺术楼 · 门廊下",(-255.06,-353.85,.124),(-283,-353.87,.69),19)
    cam("ArtWest","艺术楼 · 红廊背向推定",(-276.47,-353.319,-.284),(-259,-353.87,1.34),22)
    cam("ArtNorth","艺术楼 · 后墙与山墙",(-326.3,-323.95,7.42),(-297.86,-354.13,1.91),21)
    cam("ArtRear","艺术楼 · 孔子路侧看山墙",(-326.24,-325.89,2.022),(-302.491,-350.98,2.927),22.5)
    cam("ArtGalleryOrtho","艺术楼 · 红廊东立面",(-198,-354.312,2.501),(-258,-354.312,2.501),ortho=26.38)
    cam("ArtReverseOrtho","艺术楼 · 红廊西立面",(-315,-354.312,2.501),(-258,-354.312,2.501),ortho=26.38)
    cam("ArtMoonOrtho","艺术楼 · 门廊与坡道",(-236.62,-376.41,.511),(-236.62,-338,.511),ortho=22.2)
    cam("ArtSalonOrtho","艺术沙龙 · 西山墙",(-254,-370.21,3.252),(-218,-370.21,3.252),ortho=27.33)
    cam("ArtGateOrtho","艺术院 · 南门楼",(-241,-413,.485),(-241,-373,.485),ortho=30.8)
    cam("ArtRoof","艺术区 · 鸟瞰",(-256,-428,41),(-259,-355,.03),28)
    cam("ArtLane","艺术区 · 门楼",(-241,-382.07,-.264),(-241,-371,.66),22)
    cam("ArtKiln","陶艺工作室",(-325.74,-348.54,-.21),(-352.27,-363,1.93),23)
    cam("Music","音乐台 · 三拱",(-143,72,4.9),(-129,103,.85),26)
    cam("Willow","明湖 · 荷塘",(-86,-376,-3.49),(-123,-331,-1.16),28)
    hillside.cameras(c)
    century_road.cameras(c)
    kongzi_road.cameras(c)
    great_lawn.cameras(c)
    garden_stone.cameras(c)
    cam("West","西侧生活区",(-813,-503,153),(-586,-89,7),32)
    cam("Rear","会堂北面与东北门",(42,147,29),(-2,39,5),40)
    cam("AuditoriumEast","科学会堂 · 东立面",(53.1,40.1,16.78),(33,42,5.78),15)
    cam("Roof","科学会堂 · 屋面",(-43,-38,47.72),(8,29,10.22),30)
    cam("Bamboo","竹山北坡 · 石径",(-534.5,-40.25,9.62),(-531.87,-18.2,9.36),23)
    cam("Flag","教学院落 · 旗杆与林带",(-36,-282,-1.63),(-57.3,-300.28,.2),21)
    cam("Dorm15","公寓南区 · 15 幢",(-425,-238,9.44),(-455,-216,11.1),21)
    cam("GymRoad","体育馆入口 · 道路与绿岛",(-365.483,156.194,.90456),(-394.55,217.68,7.421),27)
    cam("GymAir","运动馆 · 拱顶与场地",(-353.74,119.6,73.32),(-401.35,229.9,4.6),37)
    cam("GymEntry","运动馆 · 雨棚下",(-395.95,211.06,1.046),(-394.55,217.68,1.975),18)
    cam("GymWest","运动馆 · 西翼与短斜板",(-404.21,207.66,.914),(-396.91,215.68,1.012),21)
    cam("GymAisle","运动馆 · 羽毛球区推定",(-394.55,223.6,1.328),(-393.39,254.33,5.049),18)
    cam("GymNet","运动馆 · 地胶与球网",(-390.99,231.49,1.331),(-385.85,233.74,1.08),23)
    cam("GymNorth","运动馆 · 北侧推定",(-410.41,296.4,3.284),(-393.41,278.26,8.88),16.1)
    cam("GymEast","运动馆 · 东檐",(-363.12,233.16,1.14),(-370.34,262.31,4.84),23)
    cam("GymTables","运动馆 · 乒乓球区推定",(-394.11,263.27,1.344),(-405.04,271.28,1.88),21)
    cam("GymFitness","运动馆 · 健身空间推定",(-384.06,215.19,1.337),(-377.39,215.52,1.062),20)
    cam("GymReverse","运动馆 · 由内望南",(-394.39,226.33,1.329),(-394.55,214.22,1.562),23)
    cam("GymSquare","运动器材区 · 训练地坪",(-382.998,113.142,26.286),(-403.21,139.21,.814),19.36)
    cam("GateOrtho","南一门 · 双塔立面",(0,-417,1.17),(0,-394,1.17),ortho=34.)
    mid=SZ+TIP/2
    cam("StarOrtho","南京大学星 · 东立面",(SX+26,SY,mid),(SX,SY,mid),ortho=30.5)
    cam("StarFrontOrtho","南京大学星 · 南立面",(SX,SY-26,mid),(SX,SY,mid),ortho=30.5)
    cam("StarBackOrtho","南京大学星 · 北立面",(SX,SY+26,mid),(SX,SY,mid),ortho=30.5)
    cam("GymOrtho","左涤江运动馆 · 南立面",(-394.55,142,11.21),(-394.55,235,11.21),ortho=65.)
    cam("GymBackOrtho","左涤江运动馆 · 北立面推定",(-394.55,334,11.21),(-394.55,235,11.21),ortho=65.)
    cam("GymEastOrtho","左涤江运动馆 · 东立面推定",(-310,248.66,11.21),(-390,248.66,11.21),ortho=86.)
    cam("Dorm15Ortho","十五幢 · 南立面",(-454.42,-265,13.53),(-454.42,-215,13.53),ortho=67.)
    cam("FrontRow","109 "+("候选" if getattr(c,"lecture","vr")=="review" else "旧景")+" · 后排",in109(-3.424,6.936,1.68),in109(-.31,-8.926,2.748),19)
    cam("Study","明湖畔 · 课间",(-97.67,-337.672,-3.147),(-98.13,-332.471,-3.91),32)
    cam("Grove","竹山 · 林下",(-535,-57.8,9.23),(-544,12,6.28),23)


def main(out,layout,step,lecture,gate_era="review",gym_era="review",west_era="review",
         ming_season="late",garden_era="map",north_fields=False):
    if north_fields and layout!="north":raise ValueError("--north-fields requires --layout north")
    started=time.time()
    partial=layout in ("art","orchard","gables","north")
    vec=shapes()
    c=Campus()
    c.lecture=lecture
    c.gate_era=gate_era
    c.gym_era=gym_era
    c.west_era=west_era
    c.xinghu=layout in ("blocks","campus")
    c.gables=layout in ("gables","blocks","campus","north")
    c.stadium=layout in ("blocks","campus") or north_fields
    c.north_tile=north_fields or layout=="blocks"
    c.minghu=layout in ("blocks","campus")
    c.ming_season=ming_season
    c.garden_era=garden_era
    c.northeast=not partial
    terrain=Site(c,vec,step=step)
    terrain.mesh()
    terrain.paths_main()
    if c.gables:
        import dormcourt
        import lixing_hall
        import eighth
        if layout=="north":
            for number in (7,8,9,10,11):dormcourt.body(c,terrain,number)
            dormcourt.cameras(c)
        else:dormcourt.build(c,terrain)
        lixing_hall.build(c,terrain)
        eighth.build(c,terrain)
        import palm_walk,palm_garden,palm_station
        palm_walk.build(c,terrain)
        import ridge_green
        ridge_green.prepare(c,terrain)
        palm_garden.build(c,terrain)
        palm_station.build(c,terrain)
        import terrace_walk
        terrace_walk.build(c,terrain)
        import ridge_yard
        ridge_yard.build(c,terrain)
        if c.stadium:
            import bay_walk
            bay_walk.build(c,terrain)
        ridge_green.plant(c,terrain)
        if layout=="gables":
            # Keep the actual tree row and bicycle bays across from
            # building 4, even without the full Shuangtingyuan set.
            import bike_street
            import tree_lane
            bike_street.build(c,terrain)
            tree_lane.build(c,terrain)
        if layout in ("gables","blocks"):
            import court_green
            court_green.build(c,terrain)
    if c.minghu:
        import lotus_garden
        lotus_garden.build(c,terrain)
        lotus_garden.cameras(c)
    if not partial:
        for build in (hall,star,gate):build(c)
        import hall_grove
        hall_grove.build(c,terrain)
        import gate_square
        gate_square.footprint(c)
        gate_square.trees(c)
        import xuefu
        import xuefu_green
        xuefu.traffic(c,terrain)
        xuefu_green.build(c,terrain)
        teaching(c,terrain)
        from west_road import verge
        verge(c,terrain)
        import lion
        lion.build(c,terrain)
        for build in (west_atrium,yuhui,humanities):build(c)
        library(c,terrain)
    if layout in ("blocks","campus"):
        from neighborhoods import neighborhoods
        neighborhoods(c,terrain)
    if layout in ("blocks","campus") or north_fields:
        from sport import stadium
        stadium(c,terrain)
        if c.north_tile:
            from features import perimeter
            perimeter(c,terrain)
        c.camera("BankPress","西看台 · 从球场正对主席台",
                 (-312.454,209.43,.97),(-349.017,209.52,3.384),31.)
        c.camera("BankSouthWing","西看台 · 从南侧望主席台",
                 (-341.13,169.72,.97),(-348.112,206.715,3.812),29.)
        c.camera("BankPressBack","西看台 · 从运动馆回望背墙",
                 (-372.69,208.542,5.345),(-353.23,209.183,5.253),21.)
        c.camera("BankPressRoof","西看台 · 折顶与边路",
                 (-316.24,169.569,38.151),(-349.395,210.31,3.751),26.33)
        c.camera("BankSouthRow","西看台 · 从直道北看",
                 (-342.455,131.34,.978),(-351.196,164.913,3.517),33.)
        c.camera("BankNorthStep","西看台 · 从北端望向直道",
                 (-342.856,285.05,1.018),(-349.131,265.262,2.654),31.)
        c.camera("BankNorthAxis","北门 · 从金陵大道望兰山路",
                 (-263.87,345.83,4.706),(-211.63,349.12,4.87),32)
        c.camera("BankNorthAir","北门 · 体育场与北侧路网",
                 (-327.44,193.083,131.18),(-299.14,346.3,1.9),27.1)
        c.camera("BankNorthBack","北门 · 兰山路回望",
                 (-188.82,352.056,6.179),(-223.61,348.15,4.87),22.1)
        c.camera("BankEastRim","东侧 · 林带及弧形看台",
                 (-297.3,252.4,7.039),(-244.29,299.11,2.496),31)
        c.camera("BankStone","越过北弯看台 · 草坡与石边",
                 (-261.61,282.792,1.018),(-242.07,311.027,3.817),23.5)
        c.camera("BankMound","东北角 · 土坡背侧",
                 (-220.035,334.257,11.015),(-248.035,309.218,2.01),27.5)
    if layout in ("blocks","campus"):
        import lake_edges
        lake_edges.build(c,terrain)
        lake_edges.cameras(c)
    counts={}
    if layout=="orchard":
        four_wings.build(c,terrain)
    if layout in ("orchard","blocks","campus"):
        hillside.build(c,terrain)
        century_road.build(c,terrain)
        garden_stone.build(c,terrain)
        great_lawn.build(c,terrain)
        shuangting.build(c,terrain)
    if layout in ("orchard","art","blocks","campus"):
        kongzi_road.build(c,terrain)
    if layout in ("art","orchard"):
        from artcourt import precinct,plant
        from landscape import Nursery
        from siting import place
        precinct(c,terrain)
        plant(Nursery(c,terrain))
        counts=place(c,terrain)
    if c.minghu:
        import hill_paths
        hill_paths.build(c,terrain)
        import hill_thicket,hill_edge,hill_floor
        hill_thicket.build(c,terrain)
        hill_edge.build(c,terrain)
        hill_floor.build(c,terrain)
        trail.cameras(c)
        import pergola,vine_walk
        pergola.build(c,terrain)
        c.vine_walk=vine_walk.metadata()
    if layout=="campus":
        from features import gardens
        from landscape import plants
        from life import populate,fallen
        from paving import paving
        gardens(c,terrain)
        plants(c,terrain)
        # Place the calibrated court rows after the random nursery, so
        # the tree distribution elsewhere retains its original seed.
        import court_green
        court_green.build(c,terrain)
        populate(c,terrain)
        fallen(c,terrain)
        paving(c,terrain)
    if c.stadium:
        import woodland
        woodland.build(c,terrain)
        import ridge_steps,wood_floor
        wood_floor.build(c,terrain,ridge_steps.KEY)
    if c.northeast:
        import star_verge
        star_lane.finish(c)
        import quad_site
        quad_site.finish(c)
        import quad_green
        quad_green.build(c,terrain)
        import quad_curb
        quad_curb.build(c,terrain)
        star_verge.posts(c,terrain)
        star_verge.cars(c,terrain)
        import star_green
        star_green.build(c,terrain)
        import park_turn
        park_turn.build(c,terrain)
        import south_grass
        south_grass.build(c,terrain)
        import avenue_garden
        avenue_garden.substrate(c,terrain)
        avenue_garden.planting(c,terrain)
        import avenue_fixtures
        avenue_fixtures.build(c,terrain)
    if layout=="campus":
        from siting import place
        northeast.finalise(c,terrain)
        counts=place(c,terrain)
        hall_grove.wood(c,terrain)
        print("Siting",counts,flush=True)
    elif c.northeast:
        northeast.finalise(c,terrain)
    from markings import project
    painted=project(terrain)
    cameras(c)
    if c.northeast:northeast.cameras(c,terrain)
    import fieldhouse
    fieldhouse.cameras(c)
    label="109 候选" if lecture=="review" else "109 旧景"
    c.camera("LectureSeats",label+" · 观众席",in109(.175,-3.278,1.622),in109(0.,6.17,2.61),17)
    c.camera("LectureStage",label+" · 讲台",in109(.07,-2.639,1.604),in109(-.126,-8.834,2.153),16)
    c.camera("LectureFront",label+" · 讲台远景",in109(.021,9.453,1.632),in109(0.,-8.802,2.624),26.7)
    c.camera("LectureCross",label+" · 侧阶",in109(5.313,-3.537,1.623),in109(-5.472,-.209,2.583),17.4)
    c.camera("AuditoriumView","科学会堂 · 观众区推定",(-5.61,31.92,.987),(8.97,65.28,4.34),24)
    c.camera("StageStair","科学会堂 · 登台推定",(6.31,52.97,-.50),(7.5,59.62,.827),21)
    c.camera("StageBack","科学会堂 · 台口回望推定",(5.44,61.75,.69),(6.81,29.18,2.74),21)
    c.camera("LectureLight",label+" · 天花",in109(.525,-3.321,1.68),in109(.117,.641,7.175),17)
    c.camera("LectureSide",label+" · 楼梯",in109(.175,-3.278,1.171),in109(-8.171,-2.769,2.179),17)
    c.camera("LectureUpper",label+" · 挑廊",in109(2.521,9.258,5.799),in109(-.64,-6.21,2.527),20.5)
    c.camera("LectureFlight",label+" · 上行",in109(8.127,-4.317,1.66),in109(8.131,3.348,5.17),19.8)
    c.camera("LectureEntry",label+" · 门厅高差推定",plaza.world(22.672,-32.016,1.246),plaza.world(26.415,-32.676,.114),17)
    c.camera("LectureDoor",label+" · 西南侧门",in109(11.914,-6.831,1.657),in109(8.771,-5.716,1.623),18)
    c.camera("LectureRamp",label+" · 转角",in109(7.544,-5.232,1.654),in109(7.855,-2.874,1.793),18)
    c.camera("LecturePodium",label+" · 台上",in109(-1.076,-6.85,2.006),in109(.635,6.743,2.901),19)
    c.camera("LectureArcade",label+" · 东南架空口",plaza.world(15.88,-62.616,.31),plaza.world(22.,-54.,1.471),19)
    if layout=="art":
        c.cameras={k:v for k,v in c.cameras.items() if k.startswith("Art")}
    if layout=="gables":
        c.cameras={k:v for k,v in c.cameras.items() if k.startswith(("Gable","Lixing","Eighth","Palm","Ridge"))}
    if layout=="north":
        extra=("CourtsWest","Gym","Hoops","Oval","Pitch","Bank","Poly","Nets","Xishan",
               "SportsEye","WingGoal","Bleacher","Wood","Pole") if north_fields else ()
        c.cameras={k:v for k,v in c.cameras.items() if k.startswith(extra+(
            "Lixing","Eighth","Palm","Ridge","Gable7","Gable8","Gable9","Gable10","Gable11","GableTen","GableStep","GableBack","GableRoof"))}
    if layout=="orchard":
        c.cameras={k:v for k,v in c.cameras.items() if k.startswith(("Orchard","Dorm15","Temple","Hillside","Garden","Meadow","Twin","Bend"))}
    metadata={"gate_era":gate_era,"west_era":west_era,"gym_era":gym_era,"lecture":lecture,"context":getattr(terrain,"context_stats",{}),"siting":counts,
              "atelier":atelier.META if layout in ("art","orchard","blocks","campus") else None,
              "twin":twin.guide() if "twin" in c.groups else None,
              "westmarket":arcade.guide() if "westmarket" in c.groups else None,
              "student_walk":getattr(terrain,"student_walk",None),
              "lixing":lixing.guide() if "lixing" in c.groups else None,
              "eighth":upper.guide() if upper.KEY in c.groups else None,
              "orchard":orchard.META if layout in ("orchard","blocks","campus") else None,
              "hill":dict(**hill.guide(),ground=terrain.hill_grid,
                          shoulder=terrain.wood_grid) if hasattr(terrain,"hill_grid") else None,
              "garden":lawn.metadata(garden_era) if hasattr(terrain,"hill_grid") else None,
              "siyuan":siyuan.META if not partial else None,
              "plaza":plaza.META if not partial else None,
              "teaching_bank":plaza.BANK if not partial else None,
              "auditorium109":lecture_site.guide() if "room109" in c.groups else None,
              "octagon":octagon.plate() if octagon.KEY in c.groups else None,
              "notice_gallery":getattr(terrain,"notice",None),
              "bend_steps":getattr(terrain,"bend_steps",None),
              "porters":getattr(c,"porters",None),
              "clinic":getattr(c,"clinic",None),
              "vine_walk":getattr(c,"vine_walk",None),
              "bath":getattr(c,"bath",None),
              "seven_rise":getattr(c,"seven_rise",None),
              "seven":getattr(c,"seven",None),
              "yun_water":getattr(terrain,"yun_water",None),
              "yun":getattr(c,"yun",None),
              "end_path":getattr(c,"end_path",None) if "home25" in c.groups else None,
              "wood_steps":getattr(c,"wood_steps",None),
              "crosswalk":getattr(c,"crosswalk",None),
              "yu":yu.META if not partial else None,
              "yu_turn":yu_drive.META if not partial else None,
              "yu_floor":getattr(c,"yu_floor",None),
              "avenue_road":getattr(c,"avenue_road",None),
              "avenue_paths":getattr(c,"avenue_paths",None),
              "dining":dining.META if layout in ("campus","blocks") else None,
              "supply":refectory_east.PROFILES if layout in ("campus","blocks") else None,
              "supply_yard":getattr(c,"supply_yard",None),
              "xiping":xiping.META if layout in ("campus","blocks") else None,
              "xinghu":xinghu.META if c.xinghu else None,
              "minghu":dict(minghu.META,season=ming_season) if c.minghu else None,
              "rear_lane":rear_lane.META if c.minghu else None,
              "hill_paths":getattr(c,"hill_guide",None),
              "residence":residence.META if layout in ("campus","blocks") else None,
              "works":hoarding.views(c) if not partial else None,
              "gym":vault.SPORTS_BASE if "gym" in c.groups else None,
              "gym_scale":vault.SCALE if "gym" in c.groups else None,
              "track":fields.TRACK_META if "track" in c.groups else None,
              "north_opening":c.groups.get("northGate",{}).get("xy"),
              "outline":list(terrain.boundary.exterior.coords),
              "banks":exercise.guide(terrain) if exercise.KEY in c.groups else None,
              "star":(SX,SY,SZ,RINGS,EYE_HALF) if not partial else None,
              "star_crossing":getattr(c,"star_crossing",None),
              "humanities":getattr(c,"quad",None),
              "hall_walk":crown.metadata() if not partial else None,
              "hall_grove":northeast.metadata() if c.northeast else None,
              "markings":painted,"flights":FLIGHTS,"service_exits":EXITS if not partial else [],
              "crs":"EPSG:32650","origin":ORIGIN,"angle":ANGLE,
              "ground":"Science hall threshold = 0 m","variant":layout,
              "terrain_nodes":int(terrain.zz.size),"terrain_step":step,
              "sources":"survey/README.md","notice":(ROOT/"survey"/"NOTICE.txt").read_text()}
    c.write(out,metadata)
    if metadata["works"]:hoarding.build(out)
    shutil.copyfile(ROOT/"survey"/"NOTICE.txt",out/"NOTICE.txt")
    print(f"Geometry prepared in {time.time()-started:.2f}s",flush=True)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("output",type=Path)
    ap.add_argument("--layout",choices=["axis","blocks","campus","art","orchard","gables","north"],default="campus")
    ap.add_argument("--step",type=int,choices=[4,8],default=4)
    ap.add_argument("--north-fields",action="store_true",
                    help="Include sports grounds and approaches in the north review")
    ap.add_argument("--lecture",choices=("vr","review"),default="review",
                    help="Room study based on VR 1-22 or the provisional April 2025 match")
    ap.add_argument("--gate-era",choices=["review","vr"],default="review")
    ap.add_argument("--gym-era",choices=["review","vr"],default="review",
                    help="Estimated recent light roof or orange cladding in 3_f")
    ap.add_argument("--west-era",choices=["review","vr"],default="review",
                    help="Provisional sparse ground or the baseball lines, quilts and temporary gate shelter in VR")
    ap.add_argument("--ming-season",choices=["late","june"],default="late",
                    help="Ming Lake only. Late-season cube or June flowering study")
    ap.add_argument("--garden-era",choices=["map","covered","2012","2018"],default="map",
                    help="One lawn bust (map, 2-17), a covered patch (2 and 2-04), 2012 pavilion, or 2018 rock")
    a=ap.parse_args()
    main(a.output,a.layout,a.step,a.lecture,a.gate_era,a.gym_era,a.west_era,a.ming_season,a.garden_era,
         a.north_fields)
