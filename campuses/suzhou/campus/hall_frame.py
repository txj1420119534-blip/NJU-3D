"""Edition 2 of the lake auditorium control. See survey/auditoriumfit.py."""
from civic import OFFICE, station, xyz

CENTRE=(634.358764,761.799928)
WIDTH,DEPTH,HEIGHT=51.25654,50.9626,19.76277
SX,SY,SZ=WIDTH/57.66,.86742,HEIGHT/22.5
EYE=3.18931
DIST=77.75272
CY=331.74221
PROFILES=[(WIDTH,DEPTH,HEIGHT),(36.63111,36.26743,HEIGHT+1.59823),
          (14.50117,14.0605,HEIGHT+3.70846)]
FLIGHTS=[
    ('V124','HallFlight',(1080,608),
     (-586.319,-754.401,345.396,50.069,-20.944,4739.257,538.409,304.108)),
    ('V125','WestFlight',(1920,1080),
     (-66.296,-1379.563,395.733,98.716,-17.896,4106.027,961.,540.218))]


def front_y(y):
    return (y+32.56)*SY-DEPTH/2


def south(x,y,z):
    return x*SX,front_y(y),z*SZ


def point(x,y,z):
    return xyz(CENTRE,x,y,z)


def cameras(s):
    for _,key,gate,pose in FLIGHTS:
        station(s,OFFICE,key,'西区 · '+('礼堂屋面与前院' if key=='HallFlight' else '南门中轴航拍'),
                gate,pose)
    s.camera('HallLens','临湖大礼堂 · 联合标定',point(0,-DIST,EYE),point(0,0,EYE),
             28.,offset=(-3/672,(CY-224)/672))
    for key,title,a,b,lens in [
        ('HallPyramid','西南方向 · 主檐与采光顶',(-92.47,-81.5,63.37),(-.9,1.3,9.34),38.4),
        ('HallGarden','侧廊 · 绿化屋面',(-56.84,-43.21,21.48),(-22.47,2.13,8.67),27.7),
        ('HallDeck','侧廊 · 下层开间',(-25.01,28.12,1.659),(-27.71,-11.46,1.622),21.4),
        ('HallPortal','北面 · 门厅与台阶',(-19.54,42.66,1.654),(1.,19.89,5.94),17.88),
        ('HallBalcony','西侧 · 临水露台',(-30.28,13.94,6.34),(-24.92,-15.,7.98),18.4),
        ('HallFromGlass','室内 · 回望行政楼',(-4.3,17.32,1.655),(2.78,47.72,2.65),20.8),
        ('HallLobby','室内 · 主楼梯',(10.75,21.64,1.673),(19.,13.84,3.17),19.2),
        ('HallFascia','主檐 · 层次',(-23.32,-38.92,17.06),(-12.94,-22.46,16.72),22.31)]:
        s.camera(key,title,point(*a),point(*b),lens)
    for key,label,a,b,span in [
        ('HallFace','临湖正立面',(0.,-33.92,11.12),(0.,0.,11.12),64.2),
        ('HallBack','北立面',(0.,40.08,11.12),(0.,0.,11.12),71.84),
        ('HallPlan','屋面控制',(0.,-2.36,192.),(0.,-2.36,0.),166.)]:
        s.camera(key,label,point(*a),point(*b),36.,span)
