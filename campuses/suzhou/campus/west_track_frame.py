"""West athletics. Values in field metres, x eastward in the map frame."""
from civic import xyz
from stand_frame import FIELD,frame,AIR,ORIGIN
from west_court_frame import FLIGHT

BEACON=(-54.2527719,43.49867875,-78.15318587,73.01431204,
        -77.36433824,77.85512479,32.42441848)
W,E,U,V,A,B,Z=BEACON
POLES=[(W,U),(W,V),(E,A),(E,B)]
GOALS=[(33.992,y) for y in (25.061,-29.512)]+[(-33.999,y) for y in (25.362,-29.024)]
INNER=36.5
SEMI=42.195
ROAD=56.03


def views(s):
    frame(s,FIELD,'WestOval','西运动场 · 航拍全场',FLIGHT,2160,1215,(823.,334.))
    frame(s,ORIGIN,'WestOvalAir','西运动场 · 另一侧航拍',AIR,822.,462.375,(1374.,209.))
    for key,title,eye,target,lens in [
            ('WestFinish','直道终点',(-43.173,71.582,1.61),(-35.68,42.41,.13),26.38),
            ('WestThrow','北弯道',(18.547,72.319,1.711),(8.727,61.99,.109),19.39),
            ('WestBench','东侧起跳线',(49.042,22.838,1.671),(49.869,37.89,1.675),25.23),
            ('WestFlags','沿直道', (46.019,-22.641,1.623),(52.816,-1.381,4.671),21.619),
            ('WestPlay','小球门',(36.895,21.177,1.564),(33.981,25.081,1.2),20.53),
            ('WestStart','南弯道',(-20.887,-81.014,1.64),(-49.17,-44.63,6.83),25.97),
            ('WestLamp','南端灯盘',(-61.992,-92.01,31.452),(-51.812,-75.622,30.907),32.142)]:
        s.camera(key,'西运动场 · '+title,xyz(FIELD,*eye),xyz(FIELD,*target),lens)
