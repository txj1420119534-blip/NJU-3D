"""Lake auditorium. Roof in campus grid, west wall in its own frame."""
from civic import OFFICE, station, xyz

CENTRE=(634.358764,761.799928)
WIDTH,DEPTH,HEIGHT=51.25654,50.9626,19.76277
# In the west-facing facade frame x runs south and y east. All fit
# parameters below are estimates. Keep the world-oriented roof unrotated.
WALL=(78.2869187,3.049867,331.1702336,16.6231545,-28.2739409,17.1421384,
      11.3893884,-27.7079591,16.27021,9.5271115,7.9000047,-40.0097944,
      4.8870917,1.8129816,16.392949,-37.128103,6.8770654)
DIST,EYE,CY,AW,AY,AZ,GW,GY,GZ,GB,RW,RY,RZ,RB,BW,BY,BZ=WALL
WING=(28.1080108,-17.6240184,17.6973492,17.0341889,27.0109712,-16.8271149,
      17.0937018,5.0856754,8.8366547,34.0172575,-21.8649322,22.1603564)
WX,WY,WV,WZ,FX,FY,FV,DECK,LEDGE,HX,HY,HV=WING
PLINTH=1.246
OUTER=.041
INSET=3.127
RUN=3.392

def curve(x):
    """Front face of the free-standing, bowed memorial screen."""
    return RY+(BY-RY)*(x*x-RW*RW)/(BW*BW-RW*RW)

def foot(x):
    return curve(x)-INSET-RUN

PROFILES=[(WIDTH,DEPTH,HEIGHT),(36.63111,36.26743,HEIGHT+1.59823),
          (14.50117,14.0605,HEIGHT+3.70846)]
FLIGHTS=[
    ('V124','HallFlight',(1080,608),
     (-586.319,-754.401,345.396,50.069,-20.944,4739.257,538.409,304.108)),
    ('V125','WestFlight',(1920,1080),
     (-66.296,-1379.563,395.733,98.716,-17.896,4106.027,961.,540.218))]


def point(x,y,z):
    return xyz(CENTRE,x,y,z)


def panel(x,y,z):
    # Facing east along the direction of G02. Image right points south.
    return point(y,-x,z)


def cameras(s):
    screen_views(s)
    for _,key,gate,pose in FLIGHTS:
        station(s,OFFICE,key,'西区 · '+('礼堂屋面与前院' if key=='HallFlight' else '南门中轴航拍'),
                gate,pose)
    s.camera('HallLens','临湖大礼堂 · 西侧展墙',panel(0,-DIST,EYE),panel(0,0,EYE),
             28.,offset=(-3/672,(CY-224)/672))
    for key,title,a,b,lens in [
        ('HallPyramid','西南方向 · 主檐与采光顶',(-92.47,-81.5,63.37),(-.9,1.3,9.34),38.4),
        ('HallGarden','侧廊 · 绿化屋面',(-56.84,-43.21,21.48),(-22.47,2.13,8.67),27.7),
        ('HallDeck','侧廊 · 下层开间',(-24.411,26.144,1.659),(-24.62,-11.46,1.622),21.4),
        ('HallPortal','东面 · 门厅与台阶',(-19.54,42.66,1.654),(1.,19.89,5.94),17.88),
        ('HallBalcony','南侧 · 临水露台',(30.28,13.94,6.34),(24.92,-15.,7.98),18.4),
        ('HallFromGlass','室内 · 回望东门',(-4.3,17.32,1.655),(2.78,47.72,2.65),20.8),
        ('HallLobby','室内 · 主楼梯',(10.75,21.64,1.673),(19.,13.84,3.17),19.2),
        ('HallFascia','主檐 · 层次',(-23.32,-38.92,17.06),(-12.94,-22.46,16.72),22.31)]:
        place=point if key in ('HallPyramid','HallGarden') else panel
        s.camera(key,title,place(*a),place(*b),lens)
    for key,label,a,b,span in [
        ('HallFace','临湖西立面',(0.,-54.92,11.12),(0.,0.,11.12),77.2),
        ('HallBack','东立面',(0.,40.08,11.12),(0.,0.,11.12),78.84),
        ('HallPlan','屋面控制',(0.,-2.36,192.),(0.,-2.36,0.),166.)]:
        place=point if key=='HallPlan' else panel
        s.camera(key,label,place(*a),place(*b),36.,span)


# Approximate line of sight of V271. The live view was rectified to 1200 x 900.
# These are probes, not seven alternative sites for the lookout.
PHONES=[
    ('PinePhone','亭心遮挡',(951.,828.,46.881),
     (357.990959836,-74.84504424,46.881,168.74974026,-5.250257314,3966.250044545,
      600.144489527,450.031956051,-.032870503)),
    ('CrestPhone','南脊林下',(874.,920.,42.67),
     (270.935640524,-178.859191989,42.67,146.568198006,-5.170681285,3514.798619358,
      600.164368727,450.018927701,.004562447)),
    ('BankPhone','西侧坡肩',(866.,914.6,40.642),
     (261.890932024,-172.754013752,40.642,146.590976683,-4.973767984,3398.151805673,
      600.194707947,450.028614638,.005030723)),
    ('HillPhone','树冠内',(874.,920.,50.88),
     (270.935640524,-178.859191989,50.88,146.565552457,-6.667822167,3507.45274083,
      600.172756781,449.96585947,.000389801)),
    ('High52','树梢边界',(874.,920.,52.41),
     (270.935640524,-178.859191989,52.41,146.564531955,-6.94720715,3505.429367289,
      600.174072339,449.955723533,-.000310855)),
    ('High54','南脊上空',(874.,920.,54.29),
     (270.935640524,-178.859191989,54.29,146.563456928,-7.288906211,3503.477398521,
      600.174982185,449.943960745,-.001119571)),
    ('High56','越过树冠复查',(874.,920.,56.32),
     (270.935640524,-178.859191989,56.32,146.562633651,-7.65532834,3502.237581736,
      600.175204231,449.932292973,-.001949831))]


def screen_views(s,trials=False):
    for key,label,_,pose in PHONES if trials else PHONES[-2:]:
        station(s,CENTRE,key,'礼堂 · V271 '+label,(1200.,675.),
                (*pose[:7],pose[7]-112.5),roll=pose[8])
    for key,title,a,b,lens in [
            ('ScreenDeck','南廊折角',(37.764,28.763,9.341),(29.776,11.617,6.71),32.8),
            ('ScreenFlank','南廊通窗',(55.126,-.038,14.551),(23.371,.01,13.552),25.47),
            ('ScreenTop','檐下通气窗',(45.668,25.535,21.332),(20.611,6.171,15.322),45.27),
            ('ScreenEast','东排高窗',(2.41,48.119,14.211),(1.273,26.33,13.987),26.59),
            ('ScreenCorner','东南角远眺',(30.756,20.33,6.73),(25.185,-18.995,10.224),21.86),
            ('ScreenStep','下层转角',(39.763,32.954,1.708),(30.214,18.285,3.793),24.939)]:
        s.camera(key,'礼堂 · '+title,panel(*a),panel(*b),lens)
