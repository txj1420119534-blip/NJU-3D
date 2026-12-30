"""Nanyong mountain drive in local metres. See survey/roadfit.py."""
from math import hypot
from link_frame import gates,point

A12=(-88.10097,-112.17954,1.32491,43.81174,-.00009,546.20485,544.90658,560.21679)
GATES=[('A12','RoadA12',(1080,742),A12)]
X108,T,HALF,SIDE=-85.66439,.12812,3.14785,2.33108
OUT=-52.96
RETURN=(-67.009453,-111.582358)
WING=(-70.265640,-113.855536)


def line(d,dx=0):
    """Signed distance to centreline in the straight section, d=16..130.401."""
    return X108-T*(d-108)+dx*hypot(1,T),-d


def views(s):
    import slope_frame
    slope_frame.views(s)
    gates(s,GATES)
    for key,label,p,q,lens in [
            ('RoadKerb','沿山路 · 白线与树列',(-82.71,-109.84,1.603),(-75.34,-37,3.07),27.51),
            ('RoadRise','沿山路 · 自北向南',(-76.29,-29.642,1.614),(-69.12,-94.33,6.37),28.27),
            ('RoadGable','观山教室 · 西窗与山墙',(-80.42,-96.737,5.81),(-48.52,-87.,13.56),22.15),
            ('RoadCanopy','观山教室 · 玻璃与金属折面',(-79.48,-97.64,1.65),(-64.41,-90.31,3.14),17.22),
            ('RoadGarden','沿山路 · 铺地与入口',(-80.72,-106.26,1.62),(-48.21,-103.98,4.453),20.63),
            ('RoadPass','沿山路 · 向运动场',(-72.01,-102.49,1.622),(-82.919,-141.62,4.36),19.63),
            ('RoadCrest','沿山路 · 丘陵上方',(-143.72,-86.35,69.479),(-53.28,-85.11,4.),27.87),
            ('RoadTrack','沿山路 · 跑道分叉',(-85.74,-188.116,1.62),(-83.748,-131.611,3.031),25.614),
            ('RoadReturn','观山教室 · 沿阳台',(-50.51,-93.21,15.43),(-52.32,-78.93,15.17),20.76)]:
        s.camera(key,label,point(*p),point(*q),lens)
