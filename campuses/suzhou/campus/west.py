"""West site assembly and observation stations."""
from geometry import mapxy
import landmarks
import research
import housing
import sport


def point(u,v,z):
    return (*mapxy(u,v),z)


def cameras(s):
    stations=[
        ('Library','中轴草坪望图书馆',(424,992,1.61),(424,838,21.1),31),
        ('LibrarySide','图书馆东南',(451,956,1.68),(419,839,21),25),
        ('LibraryPorch','架空底层',(424,886,1.68),(424,825,5.51),25),
        ('Office','行政楼南面',(636,687.2,1.65),(636,616,14.5),24),
        ('AdminCorner','行政楼塔楼',(661.4,667,1.61),(631,619,12.83),22),
        ('Hall','丽泽湖望大礼堂',(636,851,1.68),(636,753,12.6),28),
        ('HallFront','大礼堂临水立面',(636,832,1.64),(636,752,13.5),21),
        ('Lecture','紫园弧厅',(579,656,1.64),(514,646,11),21),
        ('LabThree','科研综合体三',(523,1042,1.62),(534,947,17.1),22),
        ('LabOne','科研走廊',(315,733,1.64),(312,637,14.71),29),
        ('Laboratories','南院北轴',(625,1140,144),(420,788,13),28),
        ('Dining','十八食堂',(466,592,1.61),(466,530,13),21),
        ('Village','学生社区',(542,506,1.61),(542,470,8.5),21),
        ('WaterSt','商业水街',(428,467,1.61),(438,411,10.4),23),
        ('Gym','文体中心红肋',(145,447,1.64),(250,447,14.65),20),
        ('WestField','体育场中线',(406,450,1.62),(256,448,7.9),28),
        ('WestSports','体育片区',(232,672,141),(350,410,5),26),
        ('Lize','湖畔综合体',(748,911,64),(615,699,7),35),
        ('SouthAir','西区科研组团',(428,1264,233),(424,652,2),32),
        ('WestAir','西区航拍',(115,1230,476),(430,604,12),33),
    ]
    for k,title,p,q,lens in stations:
        s.camera(k,title,point(*p),point(*q),lens)
    s.camera('WestOrtho','西区落位',point(461,624,1200),point(461,624,0),35,2020)
    s.camera('LibraryElevation','图书馆立面',point(424,991,20),point(424,837,20),35,115)


def build(s,park):
    landmarks.build(s,park)
    research.build(s,park)
    housing.build_west(s,park)
    sport.west(s,park)
    cameras(s)
