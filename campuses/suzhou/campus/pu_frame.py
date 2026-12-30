"""Residence flight and court frames. Metres in #30 local axes.
See survey/pufit.py for the joint estimate and held rows.
"""
from stand_frame import ORIGIN,FIELD,AIR,frame
from west_court_frame import FLIGHT
from civic import xyz

GROUND=(329.1831517,-48.7168367,1.6637792,155.2375612,19.9046567,
        581.2928879,439.9799232,298.38383,-.0000054)
EST=(223.5344668,285.5222001,40.3078358,-32.3740759,29.9626142,40.1416334,
     3.6061236,5.3302285,.5127015,7.4160219)
W,E,YI,JIA,DEPTH,TOP,STEP,CAP,SPOT,POST=EST
FIRST=TOP-CAP-8.5*STEP
GATE=(299.50431,-44.84932,7.21485,3.54081,5.29604,1.22469,6.82788,7.32528,2.61756)


def cameras(s):
    s.camera('PuSquare','朴园 · 甲栋南立面',xyz(ORIGIN,254.51,-54.0,20.55),
             xyz(ORIGIN,254.51,-32.,20.55),35,ortho=79.)
    frame(s,ORIGIN,'PuPhoto','朴园甲栋 · 社区前庭 G12',GROUND,900,600)
    frame(s,ORIGIN,'PuFlights','朴园与勤园 · V125',AIR,723,482,(2250.,90.))
    frame(s,FIELD,'PuColumns','朴园与水街 · V272.70',FLIGHT,1512,1134,(2328.,0.))
    for key,title,a,b,f in [
            ('PuStack','朴园 · 甲栋北侧内院',(264.,23.,23.),(255.,-32.,23.),28.08),
            ('PuEastEnd','朴园 · 甲栋东端',(326.,-13.95,25.),(285.,-16.4,19.),25.34),
            ('PuNorth','朴园 · 乙栋北院',(268.,98.,14.),(255.,57.,15.),19.61),
            ('PuEntry','朴园 · 南门雨棚',(248.,26.27,1.68),(245.4,38.,3.56),18.37),
            ('PuScreens','朴园 · 水街一侧',(189.,-53.18,23.),(227.,-23.,23.),22.33),
            ('PuFoyer','朴园 · 门厅',(245.46,42.47,1.68),(249.,52.,1.93),16.96),
            ('PuGround','朴园 · 院前路径',(282.,-43.,1.65),(239.,-34.,8.51),18.19),
            ('PuTops','朴园 · 屋面',(297.,-5.,88.),(255.,53.,32.),22.13),
            ('PuGateEast','一站式学生社区 · 门亭东面',(319.,-46.91,1.6),(295.,-46.91,3.26),26.48)]:
        s.camera(key,title,xyz(ORIGIN,*a),xyz(ORIGIN,*b),f)
