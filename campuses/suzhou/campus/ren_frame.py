"""Local grid for the Ren residence court. Derived from the 260825 plan."""
from math import atan2

from geometry import rotate, wing

ANGLE = -atan2(178,284)
ORIGIN = (-36.54,230.96)


def east(x,y):
    a,b=rotate(x,y,ANGLE)
    return ORIGIN[0]+a,ORIGIN[1]+b


def site(x,y):
    return wing(*east(x,y))


# The cross-road canopy makes a dogleg before reaching Yuanhe.
CANOPY = tuple(east(*q) for q in ((45.26,-42.07),(45.26,-25.85),(37.34,-25.85),(37.34,-3.2)))


def views(s):
    from math import radians, cos, sin, tan
    import seventeen_frame
    seventeen_frame.views(s)
    from ren_east import wings
    wings(s)
    from ren_lane import cameras
    cameras(s)
    import ren_service
    ren_service.cameras(s)
    def pt(x,y,z):
        return *site(x,y),z
    for key,name,a,b,lens in [
        ('RenArrival','仁园 · 过路雨廊',(36.07,-19.3,1.74),(37.62,18.2,3.3),21.7),
        ('RenCourt','仁园 · 连廊与内院',(12.61,13.2,1.65),(25.65,39.71,9.28),21.8),
        ('RenSide','仁园 · 凹阳台与玻璃楼梯',(32.16,-32.29,4.73),(-7.6,-3.17,13.02),26.8),
        ('RenWall','仁园 · 甲栋面南',(.3,-30.71,8.32),(-.17,-5.34,13.39),17.),
        ('RenAerial','仁园 · 屋顶北望',(64.69,2.65,42.84),(-17.7,89.56,12.28),24.14),
        ('RenSky','仁园 · 两行高低楼座',(141.17,-34.93,121.84),(-8.65,44.83,9.21),34.),
        ('RenShops','仁园 · 商业街外廊',(-4.6,16.9,1.66),(-19.34,22.6,3.48),24.17),
        ('Seventeen','十七食堂 · 河湾侧',(91.72,38.42,8.17),(52.05,76.59,6.42),25.4),
        ('YongAir','勇园 · 随河湾展开',(-116.18,15.92,71.2),(-67.48,119.6,18.38),28.4),
        ('YongStreet','勇园 · 沿街步行',(-96.37,85.4,1.69),(-63.9,112.68,9.8),22.46),
        ('YongNorth','勇园 · 河岸背面',(-128.12,192.24,62.3),(-82.72,107.13,14.23),27.)]:
        s.camera(key,name,pt(*a),pt(*b),lens)
    x,y,z=44.18,-35.44,22.31
    az,el=radians(107.97),radians(-.28)
    s.camera('RenPhoto','仁园 · 甲乙之间',pt(x,y,z),
             pt(x+42*cos(az),y+42*sin(az),z+42*tan(el)),36*499.77/970)
    x,y,z=33.357,3.138,42.536
    az,el=radians(114.806),radians(-10.301)
    s.camera('RenBend','仁园 · 越屋顶看勇园',pt(x,y,z),
             pt(x+42*cos(az),y+42*sin(az),z+42*tan(el)),36*446.236/1010)
    for key,label,eye,target in [
        ('YongDoor','勇园丙 · 门诊部',(-10.51,118.7,1.61),(-20.4,126.6,2.07)),
        ('YongPost','勇园甲 · 服务点',(-102.04,89.1,1.61),(-113.9,89.83,2.14)),
        ('SeventeenDoor','十七食堂 · 南廊',(55.14,32.73,1.66),(55.18,42.66,2.91))]:
        s.camera(key,label,pt(*eye),pt(*target),22.5)
    s.camera('RenPlan','仁园与勇园 · 鸟瞰平面',pt(-32.1,58.15,380.),pt(-32.1,58.15,0.),35,393.)
