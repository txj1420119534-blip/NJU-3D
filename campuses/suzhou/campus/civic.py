"""Camera gates for the west-campus administration and library precincts."""
from math import sin, cos, radians, tan
from geometry import SCALE, mapxy

OFFICE=(637.54,628.02)


def uv(center,x,y):
    return center[0]+x/SCALE,center[1]-y/SCALE


def xyz(center,x,y,z):
    return (*mapxy(*uv(center,x,y)),z+(PODIUM if center==OFFICE else 0.))


def station(s,center,key,title,gate,pose,*,roll=0.):
    w,h=gate
    x,y,z,a,b,f,u,v=pose
    t=radians(a)
    at=xyz(center,x+60*cos(t),y+60*sin(t),z+60*tan(radians(b)))
    s.camera(key,title,xyz(center,x,y,z),at,36*f/w,roll=roll,
             offset=((u-w/2)/w,(v-h/2)/w))


def office_cameras(s):
    station(s,OFFICE,'OfficeShift','行政楼 · 南阶正面',(922,615),
            (-.149,-104.770,3.636,89.944,1.469,681.340,461.996,412.762))
    station(s,OFFICE,'OfficeOblique','行政楼 · 东南斜视',(799,449),
            (34.493,-55.916,2.631,121.975,5.257,553.562,403.526,294.588))
    for key,title,a,b,lens in [
        ('OfficeStair','行政楼 · 题字与台阶',(-13.18,-89.83,1.625),(.28,-31.54,7.41),23.),
        ('OfficePorch','行政楼 · 门廊东眺',(-11.74,-18.36,2.751),(7.19,-14.61,3.01),21.),
        ('OfficeFoyer','行政楼 · 塔下门厅',(-2.12,-9.43,2.77),(1.72,-1.12,3.18),18.6),
        ('OfficeExit','行政楼 · 回望前院',(.27,-3.9,2.76),(.63,-23.7,2.36),21.),
        ('OfficeTower','行政楼 · 白栏与星徽',(14.88,-31.1,14.47),(.09,-7.95,22.36),27.),
        ('OfficeAir','行政楼 · 西南俯看',(-66.93,-112.76,63.59),(2.18,-30.1,7.04),24.97),
        ('OfficeBack','行政楼 · 北侧',(-34.17,54.42,9.64),(-2.88,9.39,10.02),20.69),
        ('OfficeWalk','行政楼 · 两翼间的连廊',(-32.59,-6.4,2.77),(-53.4,-6.53,2.53),20.46),
        ('OfficeWing','行政楼 · 东翼红窗',(22.4,-74.46,2.776),(49.34,-45.25,6.47),22.),
        ('OfficeWingBack','行政楼 · 东翼与中央塔',(79.,-85.7,32.73),(27.67,-31.21,7.21),24.5)]:
        s.camera(key,title,xyz(OFFICE,*a),xyz(OFFICE,*b),lens)
    for key,label,a,b,span in [
        ('OfficeFront','行政楼 · 主楼正立面',(0,-66.,16.42),(0.,0.,16.42),77.73),
        ('OfficePlate','行政楼 · 无遮挡正投影',(0,-22.71,20.56),(0.,0.,20.56),72.87),
        ('OfficeNorth','行政楼 · 背立面',(0.,45.,15.61),(0.,0.,15.61),80.6),
        ('OfficePlan','行政楼 · 俯视',(0.,-30.,218.),(0.,-30.,0.),209.91)]:
        s.camera(key,label,xyz(OFFICE,*a),xyz(OFFICE,*b),35.,span)

# Survey datum is the south forecourt landing. The road beside the lecture
# buildings is nearly one level lower in the two aerial frames.
PODIUM=3.853
SCHOOL=(542.703,659.122)


def civic_cameras(s):
    station(s,OFFICE,'CivicFlight','西区 · 西南俯拍校准',(1080,608),
            (-510.513,-643.008,283.668,49.112,-20.287,4056.86,539.189,304.088))
    station(s,OFFICE,'CampusFlight','西区 · 中轴航拍校准',(1920,1080),
            (-52.114,-1484.633,432.999,98.655,-18.003,4433.195,960.66,540.114))
    approach_cameras(s)
    teaching_cameras(s)


def approach_cameras(s):
    for key,title,a,b,lens in [
        ('CivicApproach','行政楼 · 低层入口',(-76.42,-104.71,2.01),(-52.,-72.,8.88),23.3),
        ('CivicCirque','行政楼 · 车行环与大礼堂',(-91.31,-127.47,46.31),(-6.71,-71.27,7.4),30.8),
        ('CivicReturn','行政楼 · 西端院阶',(-57.39,-95.43,1.74),(-32.48,-87.46,4.33),22.64),
        ('CivicUpper','行政楼 · 东侧缓坡',(72.3,-99.21,1.94),(49.52,-85.35,3.41),22.2),
        ('CivicLane','西区 · 配楼与弧厅之间',(-70.39,-22.66,1.68),(-70.38,-83.03,3.29),24.5),
        ('CivicCorner','行政楼 · 侧翼正面',(-103.02,-130.56,58.8),(-18.,-49.13,9.13),32.2),
        ('CivicStar','行政楼 · 星徽与屋脊',(-26.21,-40.03,43.51),(0.,-7.16,32.63),38.11)]:
        def absolute(t):return xyz(OFFICE,t[0],t[1],t[2]-PODIUM)
        s.camera(key,title,absolute(a),absolute(b),lens)


def lobby_cameras(s):
    station(s,SCHOOL,'TeachingLobby','教学楼 · 竖格与木亭',(950,515),
            (-72.825,1.495,1.686,-.252,.146,631.832,489.199,336.490))
    for key,title,a,b,lens in [
        ('TeachingRamp','教学楼 · 内街扶梯',(-62.,11.71,1.691),(-54.986,16.24,3.244),20.87),
        ('TeachingLevel','教学楼 · 阅览露台',(-57.1,10.445,6.613),(-57.88,1.4,3.94),22.55),
        ('TeachingRings','教学楼 · 环形座椅',(-66.87,-6.72,1.652),(-63.83,2.48,1.56),23.9),
        ('TeachingScreen','教学楼 · 竖格仰看',(-50.51,-9.56,1.6),(-42.61,-1.26,10.14),17.6)]:
        s.camera(key,title,xyz(SCHOOL,*a),xyz(SCHOOL,*b),lens)


def teaching_cameras(s):
    lobby_cameras(s)
    for key,title,a,b,lens in [
        ('TeachingC','教学楼 C · 玻璃弧廊',(2.53,29.26,1.687),(-10.11,22.67,2.375),20.43),
        ('TeachingD','教学楼 D · 几何讲堂',(-3.9,-35.8,3.52),(-15.2,-26.38,2.731),21.08),
        ('TeachingDais','教学楼 D · 讲台全景',(-15.991,-37.85,4.841),(-6.821,-24.815,3.042),16.3),
        ('TeachingStair','教学楼 C · 弧形梯段',(7.73,31.571,1.681),(-2.,30.584,4.317),17.87),
        ('TeachingUpper','教学楼 C · 上层自习室',(-14.98,29.127,12.237),(.63,39.124,11.728),23.5),
        ('TeachingPorch','教学楼 A · 柱廊',(-111.42,-59.73,1.679),(-72.11,-58.624,1.71),19.11),
        ('TeachingPergola','教学楼 · 弧形花架',(29.83,-17.89,1.67),(25.31,8.77,2.71),23.21)]:
        s.camera(key,title,xyz(SCHOOL,*a),xyz(SCHOOL,*b),lens)
    for key,title,a,b,lens in [
        ('TeachingFan','教学楼 · 东侧双弧厅',(54.36,-33.23,35.53),(-31.63,-6.,8.41),24.5),
        ('TeachingGate','教学楼 · 东门望弧厅',(32.17,.84,1.642),(-15.63,-.13,4.93),19.41),
        ('TeachingCanopy','教学楼 · 斜面天窗',(-5.48,-92.27,2.91),(-39.76,-50.,12.91),21.79),
        ('TeachingEntrance','教学楼 · 内院入口',(-9.08,-8.82,1.62),(-52.63,.86,4.21),19.4),
        ('TeachingArc','教学楼 · 弧面讲堂',(21.18,-61.99,1.643),(-16.27,-40.74,6.),19.9),
        ('TeachingBridge','教学楼 · 环廊',(-35.68,-2.26,1.63),(-48.1,28.89,6.2),22.),
        ('TeachingCourt','教学楼 · 双院间',(-112.47,-3.13,2.18),(-62.27,1.42,8.76),19.21),
        ('TeachingGarden','教学楼 · 弧形花架',(12.21,-3.74,1.666),(-5.34,14.61,3.41),21.06),
        ('TeachingNorth','教学楼 · 北面',(-46.69,92.,10.24),(-81.17,56.97,10.79),20.36),
        ('TeachingSouth','教学楼 · 南面',(-101.29,-106.7,8.31),(-82.47,-58.6,11.47),21.7),
        ('TeachingRoof','教学楼 · 屋顶与连桥',(-123.,-128.,93.),(-53.,-11.,8.),23.3)]:
        s.camera(key,title,xyz(SCHOOL,*a),xyz(SCHOOL,*b),lens)
    for key,title,a,b,span in [
        ('TeachingPlan','教学楼 · 屋顶投影',(-51.,0.,180.),(-51.,0.,0.),252.),
        ('TeachingFacades','教学楼 · 展开方向',(-57.,-91.,12.87),(-57.,0.,12.87),164.)]:
        s.camera(key,title,xyz(SCHOOL,*a),xyz(SCHOOL,*b),36.,span)
