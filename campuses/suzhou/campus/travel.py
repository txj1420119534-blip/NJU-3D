"""One 24 fps camera track for the Blender timeline, WebGL tour and film.

No duplicated image frames. Cuts are discrete; every shot is a moving 3D rig.
"""
from math import pi,sin,cos,hypot
from geometry import wing,mapxy,lerp
from ridge import height,trail

FPS=24


def east(x,y,z):return (*wing(x,y),z)


def west(u,v,z):return (*mapxy(u,v),z)


def cut(s,key,title,duration,pose,mode):
    n=round(duration*FPS)
    first=len(s.route)+1
    scenes=s.meta.setdefault('chapters',[])
    scenes.append(dict(key=key,title=title,first=first,last=first+n-1,kind=mode))
    for i in range(n):
        raw=i/(n-1)
        # Slight ramp at either end helps connect moving shots.
        t=.53*raw+.47*raw**2*(3-2*raw)
        eye,target,lens=pose(t)
        frame=dict(eye=eye,target=target,lens=lens)
        if i==0:frame['title']=title
        s.route.append(frame)


def build(s):
    s.meta['fps']=FPS
    def shot(key,title,duration,space,eye0,eye1,target0,target1,lens,last=None,mode='步行'):
        last=last or lens
        cut(s,key,title,duration,lambda t:(
            space(*lerp(eye0,eye1,t)),space(*lerp(target0,target1,t)),
            lens+(last-lens)*t),mode)

    shot('campus','两区与庄里山',5,west,
         (665,1781,1091),(819,1687,978),(731,689,4),(763,665,4),26.3,26.5,'航拍')
    shot('watercourt','羲和广场与天枢楼',4.5,east,
         (29.41,52.6,1.62),(27.02,58.13,1.54),(-16.,56.7,5.41),(-16.,57.44,4.36),18.2,16.6)
    shot('brick','青砖柱廊',4,east,
         (-19.91,18.67,1.65),(-19.98,25.46,1.65),(-19.28,46.7,5.86),(-19.53,52.41,5.4),23)
    shot('foyer','南雍楼入口',4.5,east,
         (.62,1.91,1.61),(-1.36,-5.89,1.61),(-.27,-21,3.21),(-3.14,-19.94,2.61),25,24)
    shot('atrium','采光廊与月门',4,east,
         (.39,-113.27,1.63),(.61,-106.41,1.63),(6.88,-85,4.13),(6.52,-80.31,4.45),24,23)
    shot('stair','下沉庭院与弧形木梯',3.5,east,
         (2.31,-88.,7.11),(2.84,-83.,8.8),(9.61,-72.,4.18),(9.43,-74.28,2.5),21,19,'中庭高位')
    def ascent(t):
        x=64.44-10.2*t
        z=max(0,60.2-x)*4.05/20.9
        return east(x,-85.01,1.69+z),east(14,-85.3,10.81+z*.62),21.9
    cut(s,'summer','东阶与架空连廊',5,ascent,'步行')
    def roof(t):
        d=104.91-9.16*t
        return (east(trail(d),-d,height(d)+1.73),
                east(trail(d-9),-d+26,height(d-26)+1.49),23.2)
    cut(s,'ridge','覆土坡屋顶',5.5,roof,'步行')
    def apex(t):
        d=80.1-7.1*t
        return (east(trail(d),-d,height(d)+1.71),
                east(.63,-d+22.62,height(d-22.62)+1.81),22.)
    cut(s,'garden','空中花园',4.5,apex,'步行')
    shot('playing','东区运动场与南雍楼',4.5,east,
         (147,-262,99),(91,-249,82),(-4,-68,6),(-9,-65,6),29.5,31,'航拍')
    shot('lab','科创四院',4,west,
         (1189,873,4.36),(1187,862.14,5.61),(1187,750,19.11),(1187,747,16.61),29,28,'低空')
    shot('forum','国际学术交流中心',4,west,
         (1203,997,1.67),(1197,993,1.68),(1254,933,27.),(1250,933,26.71),19.5,19.)
    shot('summit','山脊望湖',4,west,
         (964,855,60.7),(962,795,75.21),(1128,867,21.81),(1195,816,19.77),32,30,'航拍')
    shot('lake','丽泽湖与大礼堂',4,west,
         (650,854,1.76),(640,850,1.63),(636,755,11.41),(636,753,11.72),28.4,27.3,'水面')
    shot('office','行政楼',4,west,
         (638.21,664.85,6.63),(632.57,663.9,6.63),(636.21,625,18.26),(637.04,625,18.26),17.9,17.9)
    shot('student','学生社区',4,west,
         (520.81,491.61,1.63),(525.31,493.42,1.63),(555,493.4,7.63),(555,493.51,7.16),22.1)
    shot('sports','西区运动场与文体中心',4,west,
         (386.45,454.36,1.73),(385.25,449.61,1.765),(253,452.13,27.2),(253,451.95,27.57),22.15)
    shot('books','南草坪与图书馆',4.5,west,
         (427,965,1.65),(420,957,1.65),(423,837,19.78),(425,837,18.39),28.5,28)
    shot('return','科研、教学与生活组团',5,west,
         (418,1195,123),(454,1345,274),(429,767,4),(430,653,4),34,32,'航拍')
