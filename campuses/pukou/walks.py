"""Continuous, eye-level ground tours. Each track is a single uninterrupted shot."""
import argparse
from pathlib import Path
import json
import sys
from math import cos,hypot,sin
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d

sys.path.insert(0,str(Path(__file__).resolve().parent))
from route import terrain_height, threshold, audit
from service import landing
import aster
import meridian
import star_lane
import humanities
import vault
import fields
import exercise
import siyuan
import plaza
import lecture_site
import octagon
import yu
import yu_drive
import dining
import residence
import xiping
import west_routes
import rear_lane
import trail
import vine_walk
import meal_walk
import crown_walk
import northeast
import lake_routes
import xinghu
import minghu
import ming_walks
import atelier
import orchard
import gables
import lixing
import palm
import terraces
import upper
import student_entries
import twin
import backcourt
import laneway
import arcade
import kongzi
import gate_house
import clinic
import bath
import seven_rise
import seven_walk
import seven_yard
import seven_east
import end_path
import yun_steps
import ridge_steps
import crosswalk
import meadow
import hill
import lion_site
import gallery_site
import bend_site
import scholar


def entrance(i,reverse=False):
    pts=[residence.centre(i,u,0.) for u in (32.871,27.577,22.47,17.796,13.774,10.812,8.189,6.273,
                                   5.243,4.326,3.018,1.019,-.784,-2.06,-3.614,-5.682)]
    return pts[::-1] if reverse else pts


def common(side):
    # The short stretch across the doorway is straight. Bend before
    # entering the aisle so the eye and shoulders clear both jambs.
    points=entrance(19)[:-3]
    points.extend(residence.centre(19,x,side*y) for x,y in ((-1.619,.127),(-2.495,.439),(-3.123,.937),
                  (-3.516,1.617),(-3.649,2.329),(-3.664,3.571),(-3.639,4.992),(-3.66,6.428),
                  (-3.713,7.36),(-3.744,8.159),(-3.706,9.091)))
    return points


def street():
    from east_grid import AXIS
    return [(AXIS+.384*sin(k*.72),-152.784+k*11.68) for k in range(28)]


def lap():
    """Closed counterclockwise lap along the centre of lane one."""
    r,b=fields.LANE_ONE,fields.SPAN
    q=[]
    for side in (1,-1):
        q.extend(fields.oval(side*r,side*t)for t in np.linspace(-b,b,17,endpoint=False))
        q.extend(fields.oval(side*r*np.cos(t),side*(b+r*np.sin(t)))
                 for t in np.linspace(0,np.pi,37,endpoint=False))
    return q+[q[0]]


def star_path():
    """Enter from the paved south walk. Round the shaft under all four ribs."""
    x,y=aster.X,aster.Y
    pts=[(x,y-r) for r in (21.18,14.18,10.,7.8,6.4,5.32,4.46,3.8)]
    pts.extend([(x+.147,y-3.35),(x+.45,y-3.053)])
    pts.extend((x+2.906*np.sin(a),y-2.906*np.cos(a)) for a in np.linspace(.302,6.316,35))
    return pts

# Plan controls are in working metres. Each route has a well-defined finish.
# Do not join distinct walks across buildings in a single cubic spline.
WALKS=[
 ("AvenueWalk","南一门至科学会堂观众席",1.83,[
   (-5.5,-441),(-8.45,-435),(-9.14,-428.5),(-7.81,-421),
   (-4.04,-411.2),(-2.21,-402.2),(-1.94,-393),(-1.86,-373),
   (-1.46,-338),(-1.12,-299),(-1.49,-256),(-1.27,-213),(-.63,-197),
   (1.54,-184),(6.01,-172.21),(9.69,-163.16),(10.33,-154.32),
   (11.46,-149),(13.28,-140),(13.09,-125),*star_lane.SWEEP,
   (8.1,-31.41),(4.11,-28.1),(1.95,-25.13),
   (.45,-20.4),(.21,-11.07),(.2,-1.77),
   (-.31,6.32),(-1.86,10.6),(-2.29,14.31),(-2.15,16.85),
   (-.38,19.19),(2.37,19.68),(5.57,19.88),(7.29,21.16),(7.5,23.45),
   (7.51,27.1),(7.49,33.1),(7.5,42.31)]),
 *gate_house.walks(),
 *clinic.walks(),
 *bath.walks(),
 *seven_rise.walks(),
 *seven_walk.walks(),
 *seven_yard.walks(),
 *seven_east.walks(),
 *end_path.walks(),
 *yun_steps.walks(),
 *ridge_steps.walks(),
 *crosswalk.walks(),
 ("StageWalk","科学会堂登台与回望 · 推定",1.106,[
   (7.5,42.31),(7.5,45.73),(7.5,50.32),(7.5,54.73),
   (7.5,57.19),(7.5,59.6),(7.39,60.77),(6.659,62.46),
   (5.72,63.83),(4.68,64.39),(3.19,64.36),(2.04,63.56),
   (1.68,62.17),(1.68,61.16)]),
 ("CourtWalk","中央大道经教学楼大平台至内院",1.37,[
   (0.,-77.03),(0.,-68.),(0.,-57.),(0.,-53.),(0.,-44.),(0.,-40.),(0.,-32.13),
   (0.,-19.),(0.,-12.),(0.,-6.),(0.,-2.),(0.,-.31),(.29,1.24),(1.36,2.27),
   (3.6,2.71),(7.16,2.64),(10.66,2.691),(12.78,2.91),(14.06,3.92),
   (14.296,5.884),(14.29,9.31),(14.31,12.793),(14.29,15.151),(14.07,18.87),
   (13.383,21.19),(12.212,24.8),(10.39,26.387),(7.1,26.61),(3.912,26.631),
   (1.412,27.018),(.243,28.427),(0.,31.043)]),
 scholar.tour(),
 ("CourtSouth","内院南侧下行口回望中央大道",1.31,[
   (-6.053,26.59),(-9.686,26.641),(-11.707,26.05),(-12.534,24.361),
   (-12.61,21.587),(-13.526,19.122),(-14.071,16.861),(-14.185,13.417),
   (-14.178,9.55),(-14.16,6.021),(-13.782,3.939),(-12.52,2.911),
   (-10.28,2.674),(-7.25,2.673),(-3.73,2.66),(-1.615,2.47),(-.294,1.428),
   (0.,-.419),(0.,-3.32),(0.,-7.11),(0.,-11.58),(0.,-16.),(0.,-22.),(0.,-32.)]),
 ("CourtNorth","大平台经北侧旁梯至 A 区",1.227,[
   (-4.109,-32.201),(.0,-32.1),(5.41,-32.028),(7.29,-32.028),(9.21,-32.028),
   (11.603,-32.028),(16.38,-32.028),(19.421,-32.028),(21.06,-32.028),(21.83,-32.028),
   (22.26,-31.98),(22.54,-31.75),(22.626,-31.411),(22.64,-30.79),(22.59,-30.13)]),
 ("LectureLoop","大平台经 A 区入 109 · 登挑廊再回讲台（推定）",.923,lecture_site.journey()),
 ("OctagonAscent","八角楼 · 南廊入厅、折返登楼、绕天井原路下楼（推定）",.932,octagon.walk()),
 ("CourtLane","中央大道经石球和侧巷至 A 区",1.212,[
   (15.273,-78.31),(15.286,-74.12),(15.295,-70.711),(15.301,-64.991),
   (15.423,-56.79),(15.576,-45.313),(15.481,-36.47),(15.663,-34.467),
   (16.315,-32.936),(17.524,-32.243),(19.214,-32.029),(21.2,-32.021),(22.694,-32.028)]),
 ("CourtEdge","教学楼 · 东南架空口转向中央大道",1.06,[
   (22.55,-54.242),(22.55,-55.83),(22.683,-56.592),(23.057,-57.163),
   (23.839,-57.487),(25.087,-57.55),(29.233,-57.507),(32.663,-57.492),
   (34.652,-57.759),(36.29,-58.623),(37.078,-60.031),(37.519,-62.748),
   (37.76,-67.52),(37.824,-71.74),(37.777,-75.106)]),
 ("CourtLinks","教学楼 · 从 B 区经内院折返 C 区（后场推定）",1.08,[
   (44.289,-76.358),(44.436,-65.473),(44.659,-58.729),(44.862,-55.011),
   (44.979,-51.42),(45.021,-48.157),(45.02,-40.161),(45.02,-34.798),
   (45.078,-32.415),(45.611,-31.19),(46.624,-30.246),(48.152,-29.809),
   (52.217,-29.768),(59.39,-29.762),(66.574,-29.769),(69.832,-29.927),
   (71.257,-30.451),(72.103,-31.313),(72.386,-32.536),(72.442,-34.835),
   (72.434,-41.337),(72.409,-49.45),(72.406,-53.265),(72.417,-59.497),
   (72.381,-66.812),(72.374,-73.493),(72.102,-75.84)]),
 ("CourtSpine","教学楼 · 从 B 区花园经连廊下方至西院（推定）",1.162,[
   (44.984,-38.861),(44.966,-35.832),(44.826,-33.247),(44.387,-31.981),
   (43.245,-31.055),(41.177,-30.476),(39.37,-30.302),(37.572,-29.914),
   (36.889,-28.98),(36.414,-27.477),(36.217,-25.319),(36.201,-18.227),
   (36.337,-14.921),(36.691,-12.865),(37.279,-11.335),(37.518,-9.614),
   (37.532,-8.114),(37.491,-5.574),(37.454,-1.034),(37.506,2.047),
   (37.939,2.985),(38.917,3.671),(40.236,3.882),(42.333,3.902),
   (45.186,3.896),(52.164,3.861),(60.361,3.885),(62.666,4.213),
   (64.024,5.149),(64.911,6.744),(65.128,8.518),(65.28,11.038),
   (65.32,14.104),(65.272,23.674),(65.124,35.346),(65.04,38.145),
   (64.587,39.785),(63.569,40.791),(62.048,41.238),(59.444,41.29),
   (50.315,41.37),(43.321,41.326),(40.851,41.083),(39.383,40.277),
   (38.621,38.791),(38.502,36.402),(38.461,31.67),(38.549,22.61),
   (38.542,14.111),(38.424,8.75),(38.014,4.713),(37.506,2.047)]),
 ("CourtLantern","教学楼 · 经西院南径进入八角楼",1.149,[
   (37.454,-1.034),(37.506,2.047),(38.014,4.713),(38.424,8.75),
   (38.542,14.111),(38.549,22.61),(38.461,31.67),(38.502,36.402),
   (38.537,41.43),(38.488,50.347),(38.518,54.64),(38.946,56.242),
   (39.826,57.229),(40.671,58.148),(41.061,59.406),(41.463,60.64),
   (42.231,61.274),(43.257,61.472),(44.142,61.478),(45.802,61.455),
   (49.021,61.598),(50.915,61.745),(53.615,62.382),(55.027,62.966),
   (56.706,63.881),(58.629,64.561),(60.231,64.888),(62.792,64.991),
   (64.027,64.953),(66.185,64.916)]),
 ("CourtElm","教学楼 · 八角楼背后至南门外",1.223,[
   (73.513,81.083),(70.422,81.126),(62.848,81.087),(55.282,81.135),
   (46.268,81.166),(43.809,81.09),(41.434,80.933),(40.091,80.448),
   (39.183,79.571),(38.841,77.711),(38.771,74.944),(38.808,69.659),
   (38.868,67.303),(39.213,66.15),(40.287,64.972),(40.786,64.107),
   (41.091,63.219),(41.331,62.343),(42.105,61.698),(43.141,61.497)]),
 ("CourtWest","行知路 · 经教学楼南侧底层通道下庭院，穿北口进八角楼（推定）",1.219,[
   (-31.325,80.841),(-26.47,80.826),(-21.728,80.853),(-18.073,80.479),
   (-15.758,79.134),(-14.776,77.176),(-14.494,73.607),(-14.494,66.163),(-14.459,62.622),(-13.878,60.294),
   (-13.866,55.257),(-13.522,53.561),(-12.296,52.663),(-10.88,52.432),
   (-7.94,52.416),(-1.308,52.45),(7.067,52.433),(11.312,52.461),
   (13.009,52.855),(14.12,54.285),(14.382,57.884),(14.423,62.991),(14.445,66.64),(14.47,74.352),
   (14.673,77.38),(15.656,79.738),(18.082,80.738),(21.151,81.079),
   (28.423,81.136),(34.71,81.027),(37.197,80.242),(38.518,78.189),
   (38.815,75.143),(38.83,69.652),(38.895,67.327),(39.196,66.116),
   (40.303,64.997),(40.778,64.177),(41.115,63.176),(41.417,62.315),
   (42.132,61.711),(43.234,61.489),(44.473,61.493),(46.291,61.491),
   (49.574,61.782),(52.637,62.556),(55.199,63.191),(57.902,64.51)]),
 ("CourtRoad","行知路 · 自孔子路经教学楼西侧至育英路（推定）",1.624,[
   (-56.492,97.603),(-52.218,96.703),(-48.782,95.418),(-45.63,93.188),
   (-42.31,89.436),(-38.502,85.332),(-35.13,83.643),(-31.119,83.287),
   (-21.853,83.203),(-12.08,83.183),(.506,83.219),(15.6,83.171),
   (23.273,83.211),(32.512,83.199),(44.18,83.226),(62.751,83.177),
   (80.924,83.118),(94.526,83.183),(100.18,83.111),(104.202,82.085),
   (107.326,79.128),(108.956,74.912),(108.614,62.671),(108.43,52.329)]),
 ("CourtFlag","旗台小径与南侧两组短梯",1.278,[
   (-7.01,-38.754),(-11.681,-38.774),(-14.5,-38.781),(-15.74,-38.487),
   (-16.481,-37.103),(-16.56,-34.502),(-16.532,-31.39),(-16.551,-28.84),
   (-16.578,-24.483),(-16.384,-21.179),(-15.245,-19.94),(-13.691,-19.691),
   (-11.788,-19.651),(-7.95,-19.632),(-4.11,-19.587)]),
 ("BookWalk","思源广场经 35 级台阶至阅览区",1.39,[
   (-26.85,-30.98),(-25.93,-21.84),(-25.01,-10.53),(-24.96,-4.58),
   (-24.97,2.66),(-25.,9.51),(-25.01,15.13),(-25.04,21.74),(-25.,28.11),
   (-24.97,31.29),(-24.98,34.86),(-25.19,36.8),(-27.3,39.38),(-30.95,39.866),
   (-34.9,39.91),(-36.41,40.88),(-36.62,42.68),(-36.56,46.74),(-36.565,50.38),
   (-36.58,55.57),(-36.39,57.66),(-35.41,58.41),(-32.11,58.57),(-28.11,58.54),(-26.26,58.54)]),
 ("LibraryClass","阅览区至改造教室推定",1.26,[
   (-26.26,58.54),(-25.14,57.),(-25.08,54.),(-25.,49.5),(-24.38,47.43),
   (-22.126,46.77),(-20.67,46.72),(-20.04,47.86),(-20.04,50.53),
   (-20.04,54.97),(-19.99,57.31),(-18.924,58.126),(-16.,58.113),
   (-14.74,57.95),(-14.335,56.91),(-14.335,55.23),(-14.335,51.91),
   (-14.335,47.71),(-14.335,44.76),(-14.34,42.81)]),
 ("BambooWalk","竹山石径",1.29,[
   (-535,-57.8),(-534.75,-51),(-534.28,-41),(-534.01,-34),
   (-534,-27),(-534,-19),(-534,-13.75)]),
 *west_routes.WALKS,
 *rear_lane.WALKS,
 *trail.WALKS,
 *vine_walk.WALKS,
 *meal_walk.WALKS,
 *lake_routes.WALKS,
 *ming_walks.WALKS,
 ("ResidenceCross","宿舍区 · 从西圆厅经金陵大道进入东圆厅",1.086,
  entrance(23,True)[:-1]+entrance(20)[1:]),
 ("ResidenceSouth","南侧公寓 · 穿过 16 与 17 幢门厅",1.12,entrance(16,True)),
 ("ResidenceGarden","南侧公寓 · 17 与 18 幢弧形门廊",1.131,entrance(17)),
 ("ResidenceWest","公寓西院 · 从大道到 22 与 23 幢连廊",1.109,entrance(22)),
 ("ResidenceStudy","19 幢 · 经公寓门厅前往自习室示意",1.06,common(1)),
 ("ResidenceWash","19 幢 · 从洗衣房示意走向金陵大道",1.073,common(-1)[::-1]),
 ("ResidenceAvenue","金陵大道 · 从南院经食堂走至北院",1.451,street()),
 ("ResidenceNotice","金陵大道 · 从林下公告栏到餐厅北侧路口",1.183,[
     (-32.976,-4.832),(-34.659,-3.495),(-36.16,-2.143),(-36.943,-.947),
     (-37.14,.394),(-36.821,1.771),(-35.927,3.397),(-33.789,5.792),
     (-30.23,8.307),(-27.036,11.664),(-25.537,15.675),(-25.319,19.465),
     (-25.695,23.982),(-26.87,29.163),(-27.772,33.785)]),
 ("DiningWalk","金陵大道至学生餐厅一楼档口 · 室内推定",1.298,[
   (-36.267,1.185),(-32.1,1.079),(-26.84,.801),(-19.81,.467),
   (-14.852,.366),(-11.01,.15),(-8.91,.103),(-5.44,.028),(-3.06,-.02),
   (-1.12,0.),(2.48,.047),(5.88,.033),(9.79,.089),(13.21,.071),
   (16.68,-.138),(18.71,-.51),(20.006,-.934),(21.23,-1.286)]),
 ("DiningNorth","学生餐厅 · 沿餐窗走向教育超市位置推定",1.163,[
   (19.411,-18.698),(19.796,-15.577),(20.197,-11.869),(20.413,-6.118),
   (20.396,-2.736),(20.109,1.25),(19.842,4.928),(19.838,10.777),
   (19.837,14.33),(19.643,15.861),(19.003,17.229),(18.281,18.202),
   (17.059,18.514),(15.469,18.512),(14.274,18.346),(13.722,18.312)]),
 ("DiningTables","第十五食堂 · 用餐区穿行推定",1.177,[
   (10.71,20.878),(10.477,17.641),(10.42,13.45),(10.473,10.011),
   (10.516,6.576),(10.463,1.66),(10.405,-2.751),(10.548,-7.931),
   (10.559,-11.106),(10.389,-15.084),(10.366,-17.488),(10.467,-18.763)]),
 ("DiningReturn","从餐厅经北侧梯段回到金陵大道",1.101,[
   (20.154,-.697),(16.951,-.489),(13.58,-.42),(7.179,-.309),(2.614,-.089),
   (-.67,.031),(-2.26,.117),(-3.192,.482),(-3.64,1.132),(-3.808,2.105),
   (-3.717,3.873),(-3.706,4.612),(-3.789,5.937),(-4.28,7.12),
   (-5.087,7.914),(-6.251,8.311),(-8.048,8.383),(-10.681,8.431),
   (-14.691,8.353),(-19.885,8.201),(-23.74,7.849),(-29.705,7.347),(-35.047,6.951)]),
 ("DiningSouth","学生餐厅 · 南侧梯段至门廊",1.041,[
   (-32.617,-9.063),(-26.782,-8.777),(-20.113,-8.409),(-14.61,-8.559),
   (-11.184,-8.693),(-8.561,-8.719),(-6.167,-8.609),(-5.016,-8.274),
   (-4.166,-7.294),(-3.875,-6.336),(-3.83,-4.82),(-3.835,-4.16),
   (-3.812,-2.864),(-3.681,-1.582),(-3.213,-.75),(-2.317,-.171),
   (-1.146,-.031),(1.457,.073),(4.167,.031),(8.712,.0)]),
 *atelier.WALKS,
 *orchard.WALKS,
 *gables.WALKS,
 *lixing.walks(),
 *palm.walks(),
 *terraces.walks(),
 *upper.walks(),
 *student_entries.walks(),
 *twin.WALKS,
 *backcourt.WALKS,
 *laneway.WALKS,
 bend_site.walk(),
 bend_site.visit(),
 *arcade.WALKS,
 *kongzi.walks(),
 *meadow.walks(),
 *hill.walks(),
 ("GymWalk","器材区经绿岛入运动馆 · 馆内推定",1.51,[
   (-381.61,157.44),(-374.21,157.57),(-367.86,157.93),(-364.63,158.84),
   (-362.37,161.65),(-361.97,168.49),(-361.91,184.45),(-361.94,194.37),
   (-362.23,202.4),(-363.54,205.91),(-366.44,208.19),(-370.82,208.81),
   (-377.47,209.01),(-385.1,209.04),(-391.21,209.23),(-393.32,209.92),
   (-394.35,211.18),(-394.55,212.69),(-394.55,215.3),(-394.55,217.16),
   (-394.55,219.43),(-394.55,222.68),(-394.47,227.73),(-394.32,233.06),
   (-394.65,240.14),(-394.76,246.32),(-394.44,253.36),(-394.52,259.48),
   (-394.63,264.6),(-394.47,269.03),(-394.42,273.82)]),
 ("GymWing","西侧斜板经门廊至健身房 · 推定",1.13,[
   (-402.01,206.94),(-401.86,209.76),(-401.83,212.03),(-401.83,213.28),
   (-401.48,214.32),(-400.47,214.99),(-398.71,215.23),(-394.55,215.13),
   (-389.15,215.1),(-385.06,215.22),(-383.94,215.18),(-383.1,214.87),
   (-382.24,214.28),(-380.76,214.06),(-377.09,214.1),(-372.58,214.07),
   (-369.27,214.19)]),
 *crown_walk.WALKS,
 *northeast.WALKS,
 *humanities.WALKS,
 ("HallLoading","会堂北侧登阶 · 推定",1.218,[
   (37.83,93.601),(32.14,93.41),(29.83,93.112),(27.642,92.244),
   (27.03,90.883),(27.01,88.337),(27.01,85.751),(27.01,84.014)]),
 ("StarWalk","南京大学星 · 高台跨越与拱下环绕（模型检查）",1.04,star_path()),
 ("StarReturn","会堂横道 · 从西侧绕过南京大学星返回花带",1.382,star_lane.RETURN),
 ("YuPortal","玉辉楼 · 穿过两道廊桥至南院东端",1.344,[
   (87.42,-.35),(91.05,.003),(96.754,.55),(104.3,.767),(111.629,.819),(117.07,.881),
   (125.428,.882),(130.197,.878),(135.09,.86),(138.14,.873),(142.57,.859),
   (145.578,.815),(147.41,.612),(150.218,-.244),(153.061,-1.529),(156.55,-1.978),
   (159.546,-1.966),(163.578,-1.123),(166.343,.031),(169.568,.686),(171.26,.815),
   (174.27,.874),(177.483,.853),(180.542,.88),(181.88,1.011),(182.53,1.585),(182.61,2.317)]),
 ("YuReturn","玉辉楼 · 由南院沿北侧绿地回大道",1.312,[
   (181.734,1.799),(178.442,1.652),(175.095,1.539),(171.67,1.447),(168.742,1.521),
   (165.863,2.388),(162.541,3.288),(157.751,3.63),(154.473,3.453),(151.883,2.845),
   (149.526,1.91),(147.98,1.434),(146.16,1.336),(142.501,1.245),(138.24,1.154),
   (135.458,1.009),(129.775,.91),(122.13,.71),(113.609,.821),(104.36,.79),(89.866,.72)]),
 *yu_drive.walks(),
 ("YuShade","玉辉楼 · 西端架空区",1.187,[
   (104.194,1.541),(109.874,1.739),(115.512,3.211),(119.321,6.328),
   (121.193,9.168),(121.557,11.31),(122.069,13.692),(123.957,14.807),
   (126.617,14.894),(129.027,14.617),(130.311,13.409),(130.786,11.339),
   (130.814,7.573),(131.137,5.314),(132.338,3.373),(133.789,2.562)]),
 ("YuLab","实验大楼 · 穿过前场上十五级台阶",1.212,[
   (90.655,47.287),(94.169,47.129),(99.93,46.971),(106.671,46.909),
   (114.556,46.852),(118.701,46.822),(121.871,46.822),(124.211,46.811),
   (126.011,46.855),(126.85,46.945),(127.213,47.21),(127.337,47.822),
   (127.324,48.573),(127.171,49.198)]),
 ("YuLabDown","实验大楼 · 从门厅外下行至大道",1.116,[
   (127.281,45.267),(126.617,45.291),(125.432,45.351),(124.291,45.39),
   (121.86,45.36),(118.89,45.282),(112.58,45.212),(106.26,45.454),
   (98.211,46.14),(90.736,46.78)]),
 ("TrackLap","田径场 · 第一道中心完整一圈",1.72,lap()),
 *exercise.walks(),
 *lion_site.walks(),
 *gallery_site.walks(),
 ("HoopsWalk","图书馆北侧五片篮球场",1.37,[
     fields.rotate(fields.CX,fields.CY,fields.CA,u,1.14*np.cos(u*.171))
     for u in np.linspace(-42.11,42.11,18)]),
]


def terrain(root,scene):
    with np.load(root/"meshes.npz",allow_pickle=False) as file:
        land=next(p["key"] for p in scene["parts"] if p["name"]=="land_terrain")
        v=file[land+"v"][:scene["metadata"].get("terrain_nodes")]
        x,y,_=v[0];step=v[1,0]-x
        return dict(x=float(x),y=float(y),step=float(step),z=v[:,2].reshape((-1,len(np.unique(v[:,0])))),
                    student=scene["metadata"].get("student_walk"),
                    hill_paths=trail.prepare(scene["metadata"].get("hill_paths")),
                    bath=scene["metadata"].get("bath"),
                    end_path=end_path.prepare(scene["metadata"].get("end_path")),
                    yun=yun_steps.prepare(scene["metadata"].get("yun")),
                    wood=ridge_steps.prepare(scene["metadata"].get("wood_steps")),
                    yard=ridge_steps.prepare(scene["metadata"].get("supply_yard")),
                    terrace=seven_east.prepare((scene["metadata"].get("seven") or {}).get("terrace")),
                    notice=scene["metadata"].get("notice_gallery"),
                    turn=(scene["metadata"].get("banks") or {}).get("turn"))


def elevation(grid,key,x,y):
    def ramp(x,a,b):
        return float(np.clip((x-a)/(b-a),0,1))
    base=terrain_height(grid,x,y)+.073
    if key in ("YuPark","YuParkBack"):
        return yu_drive.ground(base-.073,x,y)
    if key in humanities.KEYS:return humanities.level(x,y,base-.073)
    if key in end_path.KEYS:return end_path.level(grid["end_path"],x,y,base-.073)
    if key in yun_steps.KEYS:return yun_steps.level(grid["yun"],x,y,base-.073)
    if key in ridge_steps.KEYS:return ridge_steps.level(grid["wood"],x,y,base-.073)
    if key in gate_house.KEYS:return gate_house.level(x,y,base)
    if key in clinic.KEYS:return clinic.level(x,y,base)
    if key in bath.KEYS:return bath.level(grid["bath"],x,y,base)
    if key in seven_east.ROUTE:return seven_east.height(grid["terrace"],x,y,base-.073)
    if key in seven_yard.ROUTE:return seven_yard.level(x,y,base-.073)
    if key in seven_walk.KEYS:return seven_walk.level(key,x,y,base)
    if key in seven_rise.RISE_KEYS:return seven_rise.height(x,y,base-.073)
    if key in crosswalk.KEYS:return crosswalk.level(x,y,base)
    if key=="StonePosters":return gallery_site.level(x,y,base,grid["notice"])
    if key=="TwinLanding":return bend_site.level(x,y,base)
    if key.startswith("Bank"):return exercise.level(x,y,base,grid.get("student"),grid.get("turn"))
    if key.startswith("Eighth"):return upper.height(key,x,y,base)
    if key.startswith("Ridge"):return terraces.height(grid.get("student"),x,y,base)
    if key.startswith("Palm"):return palm.height(grid.get("student"),x,y,base)
    if key.startswith("Lixing"):
        if key in ("LixingLoop","LixingMat"):return base+.012
        level=lixing.height(*lixing.local(x,y))
        if level is not None:return level
    if key.startswith("Gable"):
        if key in student_entries.ENTRANCES and grid.get("student"):
            top=student_entries.height(grid["student"],x,y)
            if top is not None:return top
        return base+.021
    if key.startswith("Hillside"):
        level=hill.height(x,y)
        if level is not None:return level
    if key=="TwinLoop":
        z=twin.well.grade(*twin.local(x,y),twin.DECK)
        # The gaze extends beyond the final point and reaches the main flight.
        if z is not None:return z
    if key=="TwinService":return base+backcourt.DEPTH-.073
    if key in ("TwinLane","TwinRide","TwinBend"):return base+.021
    if key in arcade.KEYS:return arcade.height(x,y,base+.021)
    if key.startswith("Twin"):
        level=twin.height(x,y)
        if level is not None:return level
    if key.startswith("Orchard"):
        level=orchard.height(x,y)
        if level is not None:return level
    if key in ("TrackLap","HoopsWalk"):
        level=fields.ground(x,y)
        if level is not None:return level
    if key=="StarWalk":
        top=aster.ground(x,y)
        return base+.011 if top is None else top
    if key in northeast.KEYS:
        if key=="RiseReturn":
            z=landing(x,y)
            if z is not None:return z
        return base-.073+(northeast.ASPHALT if key=="RiseLane" else northeast.TRACK)
    if key in crown_walk.KEYS or key=="HallLoading":
        z=landing(x,y)
        return base+.03 if z is None else z
    if key=="StarReturn":
        return star_lane.level(x,y,base-.073,northeast.ASPHALT,True)
    if key=="AvenueWalk":
        if -17.1<=y<0:return threshold(y)
        if y>=0:return -.12*float(np.clip((y-22.88)/1.57,0,18))
        if y>star_lane.CROSS[3]:return threshold(y)+.012*ramp(y,-17.1,-19.)
        if y> -148:return star_lane.level(x,y,base-.073,northeast.ASPHALT,False)
    if key=="StageWalk":
        return -.12*float(np.clip((y-22.88)/1.57,0,18))+1.22*ramp(y,57.19,59.59)
    if key=="LectureLoop":
        level=lecture_site.height(x,y)
        if level is not None:return level
    if key.startswith("Court"):
        if key in ("CourtLantern","CourtElm","CourtWest"):
            a,b=octagon.local(x,y)
            if -15.916<a<11.529 and -octagon.M<=b<2.736:
                if a>=-octagon.MOUTH or b<=octagon.STEPS[0].right:
                    return octagon.height(x,y)
        level=plaza.height(x,y)
        if level is not None:return level
    if key.startswith("Yu"):
        level=yu.height(x,y)
        if level is not None:return level
    if key in ("BookWalk","LibraryClass"):
        _,v=siyuan.local(x,y)
        return siyuan.Z+siyuan.rise(v)+.012*ramp(v,siyuan.DOOR-.28,siyuan.DOOR+.14)
    if key in vine_walk.KEYS:return vine_walk.level(key,x,y,base)
    if key in meal_walk.KEYS:return meal_walk.level(grid["yard"],x,y,base)
    if key in trail.KEYS:return trail.level(grid["hill_paths"],x,y,base-.073)
    if key in rear_lane.KEYS:return rear_lane.level(x,y,base-.073)
    if key=="BambooWalk":return base+.05
    if key.startswith("Art"):
        level=atelier.height(x,y)
        if level is not None:return level
    if key.startswith("Xinghu"):
        level=xinghu.height(x,y)
        if level is not None:return level
    if key.startswith("Minghu"):
        level=minghu.height(x,y)
        if level is not None:return level
    if key.startswith("Xiping"):
        level=xiping.height(x,y)
        if level is not None:return level
    if key.startswith("Residence"):
        level=residence.height(x,y)
        if level is not None:return level
    if key.startswith("Dining"):
        level=dining.height(x,y)
        if level is not None:return level
    if key in ("GymWalk","GymWing"):
        level=vault.ground(x,y)
        if level is not None:return level
    return base


LONG_TURNS={
    "QuadThrough":.69,"QuadReverse":1.007,"QuadRampIn":.958,"QuadRear":1.113,
    **{k:.88 for k in meal_walk.KEYS},
    **{k:1.036 for k in crown_walk.KEYS},
    **{k:1.455 for k in northeast.KEYS},
    # Ease the turn back towards the crossing after looking into the well.
    "SupplyCurve":1.72,
    "TrailCircuit":.836,
    "VineWard":1.121,"VineDown":1.1,"Vine21":1.054,"VineBack":1.081,"VineBed":.924,
    "XipingFence":1.117,"XipingLane":.797,
    "LectureLoop":1.131,"GableLane":.885,"MeadowWalk":.947,"MeadowStone":.918,
    "MeadowEast":.836,"ClinicGarden":.882,"HallLoading":.644,"GymWalk":.353,
    "SevenPorch":.737,"EighthUp":.525,"TwinLanding":.657,
    "HillsideEast":.52,"OctagonAscent":1.411,"SevenLateral":.451,
}


def settle(motion,key,fps):
    """Ease fast changes of heading over the same section of the path.

    Yaw is unwrapped independently of pitch. Keep the view vector at a
    fixed horizontal length, so the viewer's linear in-between samples
    rotate evenly through a turn.
    """
    if key not in LONG_TURNS:return
    eye=motion[:,:3]
    direction=motion[:,3:6]-eye
    a,b,h=direction.T
    yaw=np.unwrap(np.arctan2(a,b))
    pitch=np.arctan2(h,np.hypot(a,b))
    raw=yaw
    yaw=gaussian_filter1d(raw,LONG_TURNS[key]*fps,mode="nearest")
    if key=="LectureLoop":
        # A wider filter helps the return to the stage, but lets the
        # door sweep in too early when entering from the plaza.
        s=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(eye[:,:2],axis=0),axis=1))]
        x=np.clip((s-37.)/12.,0.,1.)
        enter=gaussian_filter1d(raw,.697*fps,mode="nearest")
        yaw=enter+x*x*(3.-2.*x)*(yaw-enter)
    pitch=gaussian_filter1d(pitch,min(LONG_TURNS[key],.667)*fps,mode="nearest")
    motion[:,3:6]=eye+3.*np.c_[np.sin(yaw),np.cos(yaw),np.tan(pitch)]


def compose(scene,root,fps=8,*,only=None,pace=None,ease=0.):
    if scene["metadata"].get("hall_grove"):northeast.sequence()
    grid=terrain(root,scene)
    records=[];cuts=[]
    for key,title,speed,control in WALKS:
        if only and only!=key:continue
        if key in end_path.KEYS and grid["end_path"] is None:continue
        if key in yun_steps.KEYS and grid["yun"] is None:continue
        if key in ridge_steps.KEYS and grid["wood"] is None:continue
        if key in vine_walk.KEYS and not scene["metadata"].get("vine_walk"):continue
        if key in meal_walk.KEYS and not scene["metadata"].get("supply"):continue
        if (key in crown_walk.KEYS or key=="HallLoading") and not scene["metadata"].get("hall_walk"):continue
        if key in northeast.KEYS and not scene["metadata"].get("hall_grove"):continue
        if key in humanities.KEYS and not scene["metadata"].get("humanities"):continue
        if key in {"YuPark","YuParkBack"} and not scene["metadata"].get("yu_turn"):continue
        if key in trail.KEYS and grid["hill_paths"] is None:continue
        if key in clinic.KEYS and not scene["metadata"].get("clinic"):continue
        if key in bath.KEYS and not grid["bath"]:continue
        if key in seven_east.ROUTE and grid["terrace"] is None:continue
        if key in seven_yard.ROUTE and not (scene["metadata"].get("seven") or {}).get("courts"):continue
        if key in seven_walk.KEYS and not scene["metadata"].get("seven"):continue
        if key in seven_rise.RISE_KEYS and not scene["metadata"].get("seven_rise"):continue
        if key in crosswalk.KEYS and not scene["metadata"].get("crosswalk"):continue
        if key=="OctagonAscent" and not scene["metadata"].get("octagon"):continue
        if key=="LectureLoop" and (not scene["metadata"].get("auditorium109") or
                                   scene["metadata"]["lecture"]!="review"):continue
        if pace is not None:speed=pace
        # The axis build includes the contours across campus but only these
        # buildings and furnished routes. Do not offer stairs on bare terrain.
        if scene["metadata"]["variant"]=="axis" and not key.startswith((
                "Avenue","Gate","Star","Hall","Stage","Court","Lecture","Octagon","Rise",
                "Yu","Book","Library","Stone","Quad")):continue
        if scene["metadata"]["variant"]=="art" and not key.startswith("Art"):continue
        if scene["metadata"]["variant"]=="gables" and not key.startswith(("Gable","Lixing","Eighth","Palm","Ridge")):continue
        if scene["metadata"]["variant"]=="north" and not key.startswith(("Lixing","Eighth","Palm","Ridge","Bank","Wood")):
            if "gym" not in scene["assets"] or key not in ("GymWalk","GymWing","HoopsWalk","TrackLap"):continue
        if key.startswith("Ridge") and terraces.KEY not in scene["assets"]:continue
        if key.startswith("Palm") and palm.KEY not in scene["assets"]:continue
        if key.startswith("Eighth") and upper.KEY not in scene["assets"]:continue
        if key.startswith("Lixing") and "lixing" not in scene["assets"]:continue
        if key=="LixingMat" and "sportAnnex" not in scene["assets"]:continue
        if key.startswith("Stone") and "lion" not in scene["assets"]:continue
        if key=="StonePosters" and gallery_site.KEY not in scene["assets"]:continue
        if key in ("TwinBend","TwinLanding") and bend_site.KEY not in scene["assets"]:continue
        if key.startswith("Bank") and exercise.KEY not in scene["assets"]:continue
        if key.startswith("Gable") and "home01" not in scene["assets"]:continue
        if key in student_entries.ENTRANCES and not grid["student"]:continue
        if scene["metadata"]["variant"]=="orchard" and not key.startswith(("Orchard","Hillside","Art","Meadow","Twin")):continue
        if key in ("GymWalk","GymWing"):
            control=[vault.place(*point) for point in control]
        if key in ("BookWalk","LibraryClass"):
            control=[siyuan.world(*point) for point in control]
        if key.startswith("Court"):
            control=[plaza.world(*point) for point in control]
        if key.startswith("Yu"):
            control=[yu.world(*point) for point in control]
        if key.startswith("Dining") or key in meal_walk.KEYS:
            control=[dining.meal_world(*point) for point in control]
        if key.startswith(("Residence","West","Xiping","Xinghu","Rear","Trail")):
            control=[dining.world(*point) for point in control]
        control=np.asarray(control)
        knots=np.r_[0,np.linalg.norm(np.diff(control,axis=0),axis=1).cumsum()]
        path=CubicSpline(knots,control,bc_type="natural")
        u=np.linspace(0,knots[-1],int(knots[-1]*21)+1)
        length=np.r_[0,np.linalg.norm(np.diff(path(u),axis=0),axis=1).cumsum()]
        # Optional cosine ramps at both ends. Integrating the speed analytically
        # keeps the route and every corner in the same place at any frame rate.
        duration=length[-1]/speed+ease
        n=round(fps*duration)+1
        cuts.append(dict(key=key,title=title,first=len(records),count=n,
                         distance=round(float(length[-1]),2),duration=round(n/fps,3)))
        s=np.linspace(0,length[-1],n)
        if ease:
            if ease<0 or 2*ease>=duration:raise ValueError("Invalid ramp duration")
            time=np.linspace(0,duration,n)
            local=np.minimum(time,duration-time)
            x=np.clip(local/ease,0,1)
            d=speed*(np.maximum(local-ease,0)+ease*.5*(x-np.sin(np.pi*x)/np.pi))
            s=np.where(time<duration/2,d,length[-1]-d)
        if key in ("CourtNorth","YuPortal","YuLab","ResidenceGarden",
                   "ResidenceWest","ResidenceCross","ResidenceStudy","BathThreshold","BathSalon",
                   "JinlingExit","JinlingWest","JinlingPorch","Jinling25Way","VineWard",
                   *meal_walk.LANDINGS):
            # Slow the final four metres as we step onto the landing.
            # Retiming the same arc preserves both feet on the last step.
            t=np.arange(len(s))/fps+.25*np.maximum(0.,s-length[-1]+4.13)**2
            n=round(t[-1]*fps)+1
            s=np.interp(np.linspace(0,t[-1],n),t,s)
            cuts[-1].update(count=n,duration=round(n/fps,3))
        u=np.interp(s,length,u)
        pos=path(u)
        forward=path(u,1)
        forward/=np.linalg.norm(forward,axis=1)[:,None]
        def blend(value,lo,hi):
            t=max(0.,min(1.,(value-lo)/(hi-lo)))
            return t*t*(3-2*t)
        first=len(records)
        for j,(x,y) in enumerate(pos):
            # Look ahead along the travelled arc, transitioning to the endpoint
            # tangent at the end of the walk. Elevation follows actual grades.
            ahead=min(len(pos)-1,j+round(fps*3.5))
            ahead_xy=pos[ahead]+forward[-1]*max(0.,speed*3.5-(s[ahead]-s[j]))
            z=elevation(grid,key,x,y)+1.66
            u,v=ahead_xy
            h=elevation(grid,key,u,v)+1.89
            if key in ("CourtLantern","CourtWest"):
                a,b=octagon.local(x,y)
                h+=2.61*blend(a,-5.47,-2.631)*blend(a,4.66,.013)
            if key=="OctagonAscent":
                z=octagon.height(x,y,records[-1][2]-1.66 if j else None)+1.66
                a,b=octagon.local(x,y)
                returning=j>len(pos)*.5
                lead=1.643 if a>12.721 else 2.17
                ahead=min(n-1,j+round(fps*lead))
                u,v=pos[ahead]+forward[-1]*max(0.,speed*lead-(s[ahead]-s[j]))
                high=z>octagon.s.Z+octagon.UPPER+1.22
                # Keep the look vector on the approached landing, including
                # the turn between flights. Avoid independent floor picks.
                h=octagon.height(u,v,z-1.66)+1.578
                if high and a<8.056:
                    w=blend(a,8.056,4.719)
                    tx,ty=octagon.world(0.,0.)
                    u+=w*.48*(tx-u)
                    v+=w*.48*(ty-v)
                    h+=w*(z+.387-1.272*blend(-b,-.885,3.321)-h)
                elif a<5.886 and not returning:
                    h+=4.591*blend(a,-5.371,-2.318)*blend(a,3.43,-.543)
                elif a>11.297:
                    h-=.216*blend(a,11.297,14.327)
                if high and returning and b>.54 and -.36<a<8.77:
                    # On the final arc, turn from the well to the windowed
                    # passage before the wall can fill the field of view.
                    t=blend(a,-.36,2.491)*blend(a,8.77,7.573)
                    w=blend(a,.737,5.291)
                    turn=1.458*(1.-w)
                    tx,ty=octagon.world(a+2.573*cos(turn),b-2.573*sin(turn))
                    u+=t*(tx-u)
                    v+=t*(ty-v)
                    h+=t*(z+.415-.495*w-h)
            if key=="BookWalk":
                h+=1.07*blend(s[j],-4.,12.)*blend(s[j],32.,18.)
                h+=.89*blend(s[j],43.,48.)*blend(s[j],59.,52.)
                h-=.43*blend(s[j],62.,66.)
                # Leave the viewer facing the aisle to the converted room.
                b=blend(s[j],length[-1]-6.54,length[-1])
                tx,ty,tz=siyuan.world(-24.31,50.06,siyuan.LEVEL+1.49)
                u+=b*(tx-u)
                v+=b*(ty-v)
                h+=b*(tz-h)
            if key=="LibraryClass":
                h-=.395
                b=1.-blend(s[j],.24,4.01)
                tx,ty,tz=siyuan.world(-24.31,50.06,siyuan.LEVEL+1.49)
                u+=b*(tx-u)
                v+=b*(ty-v)
                h+=b*(tz-h)
                b=blend(s[j],15.14,19.55)*blend(s[j],29.44,25.12)
                tx,ty=siyuan.world(-13.84,53.47)
                u+=b*(tx-u)
                v+=b*(ty-v)
                b=blend(s[j],length[-1]-8.5,length[-1])
                tx,ty,tz=siyuan.world(-11.52,39.34,siyuan.LEVEL+1.927)
                u+=b*(tx-u)
                v+=b*(ty-v)
                h+=b*(tz-h)
            if key=="GateReturn":
                # Look in succession toward the west portico, tower pair
                # and east portico while crossing the avenue.
                v=-394.63
                h+=1.507+2.379*blend(x,-29.,-17.)*blend(x,12.,2.)
                u+=blend(x,-12.6,-6.)*blend(x,15.,6.)*(x+.21-u)
                h-=.611*blend(x,-11.31,-5.)*blend(x,13.,4.)
                u-=15.77*blend(x,17.,37.7)
            if key in crosswalk.KEYS:u,v,h=crosswalk.gaze(x,y,z,u,v,h,blend)
            if key in clinic.KEYS:u,v,h=clinic.gaze(key,x,y,z,u,v,h,s[j],blend)
            if key in bath.KEYS:u,v,h=bath.gaze(key,x,y,z,u,v,h,s[j],blend)
            if key in end_path.KEYS:u,v,h=end_path.gaze(key,x,y,z,u,v,h,blend)
            if key in yun_steps.KEYS:u,v,h=yun_steps.gaze(key,x,y,z,u,v,h,blend)
            if key in ridge_steps.KEYS:u,v,h=ridge_steps.gaze(key,x,y,z,u,v,h,blend)
            if key in seven_east.ROUTE:u,v,h=seven_east.gaze(key,x,y,z,u,v,h,blend)
            if key in seven_yard.ROUTE:u,v,h=seven_yard.gaze(key,x,y,z,u,v,h,blend)
            if key in seven_walk.KEYS:u,v,h=seven_walk.gaze(key,x,y,z,u,v,h,blend)
            if key in seven_rise.RISE_KEYS:u,v,h=seven_rise.gaze(key,x,y,z,u,v,h,blend)
            if key in gate_house.KEYS[:2]:
                lead=1.831
                ahead=min(n-1,j+round(fps*lead))
                u,v=pos[ahead]+forward[-1]*max(0.,speed*lead-(s[ahead]-s[j]))
                h=z+.167
                # Turn towards the glass on the way back down the apron.
                glance=blend(s[j],length[-1]-12.23,length[-1]-7.641)
                v+=1.577*glance
                h+=.347*glance
            if key=="AvenueWalk":
                # The diagonal and the turn across the forecourt share
                # the same head motion as the western return below.
                h+=.23*blend(y,-60,-53)*blend(y,5,-1)
                h+=.24*blend(y,19,23)
            if key=="StarWalk":
                circle=blend(s[j],13.0,19.)
                u=aster.X+(u-aster.X)*circle
                v=aster.Y+(v-aster.Y)*circle
            if key=="StageWalk":
                h+=.12*blend(y,45,52)-.764*blend(y,56,58)
                # On the turn keep looking across the seating rather
                # than down the nearest monitor enclosure.
                k=blend(x,5.991,2.373)
                u+=k*(x+(7.51-x)*.132-u)
                v+=k*(y-7.311-v)
                h+=k*(1.061-h)
            if key=="LectureLoop":
                a,b=lecture_site.local(x,y)
                u,v=pos[min(n-1,j+round(1.56*fps))]
                # Keep looking through the door until clear of the hinge.
                wait=blend(a,10.41,8.81)*blend(a,7.29,8.14)*blend(b,-4.37,-5.77)
                tx,ty,_=lecture_site.world(a-1.411,lecture_site.DOOR)
                u+=.726*wait*(tx-u)
                v+=.726*wait*(ty-v)
                h=elevation(grid,key,u,v)+1.609
                if a>10:
                    h-=.18
                    q,_=plaza.local(x,y)
                    approach=blend(q,17.13,11.462)
                    tx,ty=plaza.world(20.714,plaza.DOCK)
                    u+=approach*(tx-u)
                    v+=approach*(ty-v)
                    h+=approach*(z+.514-h-.939*blend(q,3.4,6.29)*blend(q,15.61,11.23))
                if b>3.6:
                    # Let the fixed parapet track across the foreground.
                    look=blend(b,4.35,9.27)*.74
                    tx,ty,tz=lecture_site.world(a-.816,-6.943,2.213)
                    u+=look*(tx-u)*.24
                    v+=look*(ty-v)*.24
                    h+=look*(z-.878-h)
                turn=blend(s[j],length[-1]-8.17,length[-1]-1.79)
                tx,ty,tz=lecture_site.world(0.,6.347,2.776)
                u+=turn*(tx-u)
                v+=turn*(ty-v)
                h+=turn*(tz-h)
            if key.startswith("Court"):
                h=z+.027
                q,r=plaza.local(x,y)
                if key=="CourtScholar":
                    u,v=plaza.world(scholar.U,scholar.V)
                    h=plaza.Z+plaza.LAWN+3.242+.716*blend(s[j],9.,16.4)*blend(s[j],40.1,33.5)
                elif key=="CourtWalk":
                    h+=.845*blend(r,-64.,-39.)*blend(r,-3.57,-14.)
                    h+=.343*blend(r,-17.,-9.)*blend(r,1.58,-4.)
                    h-=.503*blend(r,6.131,11.014)*blend(r,20.,14.)
                    h+=.84*blend(r,26.,31.)
                elif key=="CourtNorth":
                    h-=.681*blend(q,.0,6.321)*blend(q,14.41,9.987)
                    h+=.311*blend(q,14.,20.)
                    # Turn on the landing instead of looking into the
                    # closed glass at a range of less than one metre.
                    turn=blend((n-1-j)/fps,7.58,.21)
                    # Look across the landing, away from the near jamb.
                    u,v=plaza.world(q+4.2*cos(2.879*turn),r-4.2*sin(2.879*turn))
                    h-=.93*turn
                elif key=="CourtSouth":
                    h+=.161*blend(r,18.,12.)-.985*blend(r,-1.,-7.)*blend(r,-15.,-9.378)
                elif key=="CourtFlag":
                    h+=.526*blend(q,-11.,-16.)
                    flag=blend(s[j],10.029,2.63)
                    tx,ty=plaza.world(-20.77,-31.26)
                    u+=flag*(tx-u)
                    v+=flag*(ty-v)
                    h+=flag*(z+6.92-h)
            if key.startswith("Yu"):
                q,r=yu.local(x,y)
                h=z+.034
                if key in ("YuLab","YuPortal"):
                    # Blend to the reverse axis on level stone. Do not
                    # run through the glass, or back down the cheek wall.
                    turn=blend((n-1-j)/fps,8.43,.31)
                    if key=="YuPortal":
                        h+=.758*blend(q,80.,109.)*blend(q,134.,116.)
                        h-=.538*blend(q,139.,144.)*blend(q,149.,145.5)
                        h+=.641*blend(q,150.,156.)*blend(q,172.,163.)
                        h+=.26*turn
                        if q<173.:turn=None
                    else:
                        h+=.661*blend(q,71.,103.)*blend(q,121.,113.)
                        h+=.854*blend(q,116.,122.)*blend(q,127.49,124.929)
                        h-=.852*turn
                    if turn is not None:
                        u,v=yu.world(q+4.118*cos(2.841*turn),r-4.118*sin(2.841*turn))
                elif key=="YuReturn":
                    h+=.38*blend(q,181.,170.)*blend(q,151.,158.)
                    h-=.381*blend(q,143.,139.)*blend(q,134.,137.)
                elif key=="YuLabDown":
                    h-=1.332*blend(q,116.,123.14)
                    h+=.237*blend(q,116.,103.)
                elif key=="YuShade":
                    h+=.347*blend(q,112.,105.)
            if key=="HoopsWalk":
                v-=3.1*blend(x,-277,-264)*blend(x,-221,-232)
                h+=.297
            if key in crown_walk.KEYS:
                u,v,h=crown_walk.view(key,(x,y,z),(u,v),h,blend)
            if key in northeast.KEYS:
                u,v,h=northeast.view(key,(x,y,z),(u,v),h,blend)
            if key in humanities.KEYS:
                u,v,h=humanities.view(key,x,y,z,u,v,h,blend)
            if key.startswith("Residence"):
                # Keep the stairs in view. Look through the open door
                # before easing into the turn to a representative room.
                a,b=dining.local(x,y)
                h=max(z-.621,min(z+.434,h-.295))
                if key=="ResidenceNotice":
                    arc=(-1.186-.4*blend(b,-4.,.5)+2.394*blend(b,.5,9.)-
                         .53*blend(b,14.,23.)-.282*blend(b,24.,33.))
                    u,v=dining.world(a+6.021*sin(arc),b+6.021*cos(arc))
                    h=z+.56+.446*blend(b,2.,10.)-.703*blend(b,19.,30.)
                elif key=="ResidenceAvenue":
                    arc=(.371*blend(b,-136.,-115.)*blend(b,-37.,-61.)+
                         1.041*blend(b,-39.,-9.)*blend(b,18.,4.)-
                         .847*blend(b,51.,82.)*blend(b,101.,87.)+
                         .979*blend(b,103.,123.)*blend(b,147.,133.))
                    h=z+.457+.468*abs(arc)
                    u,v=dining.world(a+5.247*sin(arc),b+5.247*cos(arc))
                elif key=="ResidenceWash":
                    t=blend(s[j],6.93,.24)
                    tx,ty=dining.world(a-3.23,b-2.711)
                    u+=t*(tx-u)
                    v+=t*(ty-v)
                    h+=t*(z-.905-h)
                elif key in ("ResidenceCross","ResidenceGarden","ResidenceWest","ResidenceStudy"):
                    # Look down the side hall before reaching the notice
                    # board. From the study aisle turn toward the desks.
                    t=blend((n-1-j)/fps,7.12,.24)
                    if key=="ResidenceStudy":
                        tx,ty=dining.world(a-3.54*sin(1.731*t),b-3.54*cos(1.731*t))
                        mix=blend(t,0.,.17)
                        u+=mix*(tx-u)
                        v+=mix*(ty-v)
                        h+=t*(z-.631-h)
                    else:
                        if key=="ResidenceCross":h+=1.372*blend(s[j],18.,34.)*blend(s[j],57.1,42.)
                        if key=="ResidenceWest":h+=1.411*blend(s[j],22.,4.)
                        sign=-1. if key=="ResidenceWest" else 1.
                        if t:u,v=dining.world(a+3.74*sign*cos(1.585*t),b+3.74*sign*sin(1.585*t))
                        h+=t*(z-.167-h)
            if key.startswith("Dining"):
                a,b=dining.meal_local(x,y)
                if key=="DiningWalk":
                    h+=2.64*blend(a,-7.,-23.)
                    h-=.517*blend(a,15.,20.)
                elif key=="DiningNorth":
                    u+=2.365*blend(b,-16.,-8.)*blend(b,15.,7.)
                    h-=.55*blend(b,18.,14.)
                    t=blend(s[j],length[-1]-7.337,length[-1])
                    wx,wy=dining.meal_world(12.27,22.27)
                    u+=t*(wx-u)
                    v+=t*(wy-v)
                    h+=.285*t
                elif key=="DiningTables":
                    # Look past the last row toward the serving area.
                    t=blend(s[j],length[-1]-9.827,length[-1])
                    yaw=.513*sin(b*.314)*(1.-t)-t*1.88
                    u,v=dining.meal_world(a-4.117*sin(yaw),b-4.117*cos(yaw))
                    h-=.681-.524*t
                elif key=="DiningReturn":
                    # Follow the glazing until the corner column clears.
                    wait=blend(b,.37,3.34)*blend(b,6.81,4.361)
                    tx,ty=dining.meal_world(a+.48,b+3.761)
                    u+=wait*(tx-u)
                    v+=wait*(ty-v)
                    h-=.375*blend(a,-1.,-4.)*blend(a,-19.,-11.)
                elif key=="DiningSouth":
                    h+=1.97*blend(a,-8.,-22.)
            if key.startswith(("West","Xiping")):u,v,h=west_routes.gaze(key,x,y,z,u,v,h,s[j],blend)
            if key.startswith("Xinghu"):u,v,h=lake_routes.gaze(key,x,y,z,u,v,h,s[j],blend)
            if key.startswith("Minghu"):u,v,h=ming_walks.gaze(key,x,y,z,u,v,h,s[j],blend)
            if key in vine_walk.KEYS:u,v,h=vine_walk.gaze(key,x,y,z,u,v,h,s[j],blend)
            if key in meal_walk.KEYS:u,v,h=meal_walk.gaze(key,x,y,z,u,v,h,s[j],blend)
            if key in trail.KEYS:u,v,h=trail.gaze(key,x,y,z,u,v,h,s[j],blend)
            if key in rear_lane.KEYS:u,v,h=rear_lane.gaze(key,x,y,z,u,v,h,s[j],blend)
            if key=="BambooWalk":h-=.65
            if key.startswith("Art"):u,v,h=atelier.gaze(key,x,y,z,u,v,h,s[j],blend)
            if key=="TwinService":u,v,h=backcourt.gaze(x,y,z,u,v,h,s[j],blend)
            elif key in ("TwinLane","TwinRide"):u,v,h=laneway.gaze(key,x,y,z,u,v,h,s[j],blend)
            elif key=="TwinBend":u,v,h=bend_site.gaze(x,y,z,u,v,h,s[j],blend)
            elif key=="TwinLanding":u,v,h=bend_site.look(x,y,z,s[j],blend)
            elif key in arcade.KEYS:u,v,h=arcade.gaze(key,x,y,z,u,v,h,s[j],blend)
            elif key.startswith("Twin"):u,v,h=twin.gaze(key,x,y,z,u,v,h,s[j],blend)
            if key.startswith("Orchard"):u,v,h=orchard.gaze(key,x,y,z,u,v,h,s[j],blend)
            if key in student_entries.ENTRANCES:
                h=z-.28+.332*blend(s[j],1.,6.)-.382*blend(s[j],length[-1]-6.,length[-1])
            elif key.startswith("Gable"):u,v,h=gables.gaze(key,x,y,z,u,v,h,s[j],blend)
            elif key.startswith("Lixing"):u,v,h=lixing.gaze(key,x,y,z,u,v,h,s[j],blend)
            elif key.startswith("Ridge"):
                # Follow the hill with a slight downward pitch. Keep the
                # far look point at the landing on the short entrance shot.
                h=z-.208+.52*(h-z-.23)
                if key in ("RidgeRise","RidgeFall"):
                    b=blend(s[j],length[-1]-8.674,length[-1])
                    angle=b*(1.524 if key=="RidgeFall" else 1.467)
                    u,v=x+np.cos(angle)*(u-x)+np.sin(angle)*(v-y),y+np.cos(angle)*(v-y)-np.sin(angle)*(u-x)
                    h+=b*(z+.046-h)
            elif key.startswith("Palm"):u,v,h=palm.gaze(key,x,y,z,u,v,h,s[j],blend)
            elif key.startswith("Eighth"):u,v,h=upper.gaze(key,x,y,z,u,v,h,s[j],blend)
            elif key.startswith("Bank"):
                if key.startswith("BankEight"):
                    # The tangent extends beyond the final step. Do not
                    # sample a lower garden or inside wall behind the door.
                    h=elevation(grid,key,*pos[ahead])+1.89
                u,v,h=exercise.gaze(key,x,y,z,u,v,h,s[j],blend)
            if key.startswith("Meadow"):u,v,h=meadow.gaze(key,x,y,z,u,v,h,s[j],blend)
            if key.startswith("Hillside"):u,v,h=hill.gaze(key,x,y,z,u,v,h,s[j],blend)
            if key=="StonePosters":u,v,h=gallery_site.gaze(x,y,z,u,v,h,s[j],blend)
            elif key.startswith("Stone"):u,v,h=lion_site.gaze(key,x,y,z,u,v,h,s[j],blend)
            if key in ("GymWalk","GymWing"):
                # Guiding landmarks below are in the original block.
                x,y=vault.unplace(x,y)
                u,v=vault.unplace(u,v)
            if key=="GymWalk":
                # Aim beyond the front doors before rotating into the aisle.
                if y<217.68:
                    f=blend(y,208.31,217.37)*blend(x,-385,-394)
                    u,v=-394.55,217.68+9.62*f
                    h=vault.place(x,y,8.21-6.47*blend(y,183.47,209.261)+f*.64)[2]
                else:
                    u+=blend(y,223.11,232.45)*blend(y,246,235)*3.111
                    u-=blend(y,247,253.04)*blend(y,265,257)*2.436
                    u-=blend(y,265,273)*6.41
                    h+=1.44*blend(y,222,233)*blend(y,267,253)
            if key=="GymWing":
                v+=2.23*blend(x,-384,-375)
                # Turn toward the last two racks before reaching the
                # blind end. Stay on the unobstructed south aisle.
                turn=blend(x,-377.1,-369.85)
                u+=turn*(-371.5-u)
                v+=turn*(216.32-v)
                h+=turn*(z-.32-h)
            if key in ("GymWalk","GymWing"):
                x,y=pos[j]
                u,v=vault.place(u,v)
            lens=19.5 if key in ("GateReturn",*crosswalk.KEYS,*clinic.KEYS,*bath.KEYS,*seven_rise.RISE_KEYS,*seven_walk.KEYS,*seven_yard.ROUTE,*seven_east.ROUTE,*yun_steps.KEYS,*end_path.KEYS,*ridge_steps.KEYS,*rear_lane.KEYS,*trail.KEYS,*vine_walk.KEYS,*meal_walk.KEYS,*crown_walk.KEYS,*northeast.KEYS,*humanities.KEYS) else 22.
            records.append([round(float(i),5) for i in (x,y,z,u,v,h,lens)])
        # Smooth vertical changes at the foot and head of flights. Leave the
        # measured path in plan intact. Never smooth across distinct walks.
        motion=np.asarray(records[first:])
        for axis,seconds in ((2,.214),(5,.329)):
            motion[:,axis]=gaussian_filter1d(motion[:,axis],seconds*fps,mode="nearest")
        if key in student_entries.ENTRANCES or key in ("StageWalk","StarWalk","GymWalk","GymWing","LixingLoop","LixingMat","LectureLoop","OctagonAscent") or key.startswith(("Trail","Rear","Jinling","Seven","Bath","Clinic","Gate","Stone","Court","Yu","Dining","Residence","West","Xiping","Xinghu","Minghu","Hillside","Twin","Eighth","Palm","Ridge","Bank","Wood")):
            # At a tight return the look-ahead and the back-wall target
            # change rapidly. Ease yaw through the branch cut, retaining
            # eye positions and the complete vertical sight line.
            axis=motion[:,3:5]-motion[:,:2]
            distance=np.linalg.norm(axis,axis=1)
            yaw=np.unwrap(np.arctan2(axis[:,0],axis[:,1]))
            wide=key in ("StageWalk","TwinCourt","TwinService",*arcade.KEYS)
            yaw=gaussian_filter1d(yaw,(1.025 if wide else .72)*fps,mode="nearest")
            motion[:,3:5]=motion[:,:2]+distance[:,None]*np.c_[np.sin(yaw),np.cos(yaw)]
        settle(motion,key,fps)
        if key=="StarWalk":meridian.look(motion,s)
        if key in ("AvenueWalk","StarReturn"):star_lane.look(motion,s,fps,key=="StarReturn")
        records[first:]=np.round(motion,5).tolist()
    return dict(fps=fps,frames=records,shots=cuts)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path)
    p.add_argument("out",type=Path)
    a=p.parse_args()
    scene=json.loads((a.root/"scene.json").read_text())
    data=compose(scene,a.root)
    conflicts=audit(a.root,scene,data)
    print("walks",[(r["key"],r["distance"],r["duration"]) for r in data["shots"]],"conflicts",conflicts)
    data["obstacleCheck"]=conflicts
    with a.out.open("x") as f:json.dump(data,f,ensure_ascii=False,separators=(",",":"))
    if conflicts:raise SystemExit("Review obstacle report")
