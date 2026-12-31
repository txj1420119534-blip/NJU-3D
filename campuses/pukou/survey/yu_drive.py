"""The turn between the south block of Yuhui Tower and the grass field.

Coordinates are in the local Yuhui frame, except for the final tie on
the East Ring Road. The fork, short bay and paving edges can be seen
from 1-05. The line behind the trees is an estimate based on w89782139.
"""
import yu

# Kerb-to-kerb width at the entry, and the clear running lane through
# the parked rows. The latter is offset to the south on the hardstand.
PAVED=4.962
WIDTH=3.614
DRIVE="玉辉楼南侧便道"
END="玉辉楼南侧便道东接东环路（推定）"
LEVEL=.082
ROAD=-3.55+LEVEL
LOW=-16.74
LEFT,RIGHT=131.746,136.708
OUT=139.434
JOIN=134.227
TURN=-45.661
FIRST=129.654
LAST=174.154
NORTH,SOUTH=-41.773,-47.693
TIE=(119.,-321.558)
LIP=yu.Z+yu.CARPET
META=[LEFT,RIGHT,LOW,yu.EDGE,ROAD,LIP]
# Continue the first part of w89782139 across the existing west apron.
# The northern block remains open between the last two grounded piers.
SPINE=((95.482,.568),(111.682,.521),(123.464,.498),(128.946,-.102),
       (131.816,-2.074),(133.014,-5.222),(133.958,-9.473),(JOIN,-28.),
       (JOIN,-40.35),(134.665,-42.897),(135.337,-44.377),(136.911,-45.339),
       (139.144,TURN),(154.32,TURN),(LAST,TURN))
TAIL=((LAST,TURN),(183.921,-45.546),(193.481,-46.514),(198.713,-47.824),
      (202.52,-49.659),yu.local(*TIE))
WEST_BAY=(136.902,139.226,-37.806,-20.016)
LIGHTS=((141.786,-39.474,0.),(162.211,-40.687,1.),(128.604,-46.778,0.))
PALMS=((119.712,-32.214),(123.272,-30.686),(118.512,-36.227),(122.31,-35.07))
SHADE=((142.831,-29.015),(148.816,-29.584),(154.014,-29.327),
       (159.839,-29.463),(165.786,-29.628),(172.253,-29.714),
       (179.24,-29.641),(185.931,-29.545))
BICYCLES=tuple((138.044,-21.132-.793*i,1) for i in range(20) if i!=4)+tuple(
        (146.18+.693*i,-42.821,0) for i in (0,2,3,6,7,8,9,10,11,12,13,14))


def weight(v):
    return min(1.,max(0.,(v-LOW)/(yu.EDGE-LOW)))


def ground(base,x,y):
    u,v=yu.local(x,y)
    if v>=yu.EDGE:
        h=yu.height(x,y)
        return base+LEVEL if h is None else h
    k=weight(v)
    return (1-k)*(base+LEVEL)+k*LIP


def lanes():
    return [dict(name=name,width=WIDTH,points=[yu.world(*p) for p in pts])
            for name,pts in ((DRIVE,SPINE),(END,TAIL))]


def walks():
    # Start on the open apron, take the bend at walking speed and
    # stop short of the estimated segment hidden behind the canopies.
    return (("YuPark","玉辉楼 · 南侧自行车停放带至草坪",1.275,
             [(101.233,1.836),(109.145,1.383),(119.713,.422),*SPINE[3:-1],
              (162.52,-45.74),(169.93,-45.752),(172.25,-45.641)]),
            ("YuParkBack","玉辉楼 · 由南翼沿草坪转回中央大道",1.382,
             [(172.19,-44.88),(160.42,-45.231),(149.77,-45.229),
              (140.153,-45.128),(137.282,-44.743),(135.27,-43.137),
              (134.014,-41.613),(133.753,-39.532),(133.706,-34.552),
              (134.026,-25.677),(134.436,-18.774),(134.067,-9.317),
              (133.728,-5.622),(132.674,-2.854),(129.173,-.817),
              (121.184,.475),(108.049,.928),(96.29,.924),(88.04,.881)]))
