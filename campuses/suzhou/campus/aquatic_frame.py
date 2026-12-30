"""#29. Barrel and entry canopy in guide axes. See survey/vaultfit.py."""
from math import sqrt
from civic import xyz
from geometry import SCALE
from stand_frame import ORIGIN,frame,AIR

VAULT=(-28.45395515,4.60112392,-97.68003473,21.1670642,9.48243857,13.64887279)
WEST,STEP,CY,D,HEEL,TOP=VAULT
CX=WEST+7*STEP
W=7*STEP
BASE=(ORIGIN[0]+CX/SCALE,ORIGIN[1]-CY/SCALE)
RADIUS=(D**2+(TOP-HEEL)**2)/(2*(TOP-HEEL))


def arch(y):
    return TOP-RADIUS+sqrt(RADIUS**2-y**2)


def views(s):
    frame(s,ORIGIN,'PoolFlight','游泳馆 · 航拍 V125',AIR,478,269,(902.,441.))
    for key,label,p,q,f in [
            ('PoolHigh','弧形前厅',(-22.32,-53.41,36.67),(0.,-5.,2.671),20.24),
            ('PoolEast','东山墙',(59.712,-9.006,14.314),(22.003,0.,5.93),17.49),
            ('PoolSouth','入口近景',(-15.93,-47.18,1.617),(-1.,-33.372,4.24),15.98),
            ('PoolSky','筒拱顶',(39.788,17.45,35.917),(4.31,.317,7.421),19.63),
            ('PoolCourt','北侧场院',(29.331,31.16,1.621),(-8.87,20.31,7.114),21.537),
            ('PoolLink','体育馆接廊',(-33.04,24.839,1.614),(-32.,15.103,2.262),14.48),
            ('PoolGate','门厅入口',(-1.04,-39.38,1.658),(.31,-25.517,2.414),17.256),
            ('PoolLane','出发区',(-27.388,1.271,1.621),(5.31,1.603,1.372),21.433),
            ('PoolCross','浅池岸',(27.31,-14.875,1.696),(-6.,1.36,3.276),15.12),
            ('PoolRoof','内拱',(-18.,-13.91,1.617),(.84,1.633,9.313),15.852),
            ('PoolFront','入馆',(.214,-22.11,1.639),(-2.42,1.33,3.59),17.413),
            ('PoolRib','屋脊',(-13.32,-4.59,14.937),(3.6,2.37,13.212),20.117)]:
        s.camera(key,'游泳馆 · '+label,xyz(BASE,*p),xyz(BASE,*q),f)

# Lower podium on M2, deck, door and pool positions inferred.
HALL=W-.334
NORTH=18.471
SOUTH=-18.611
FLOOR=.034
WATER=-.073
PIT=-1.962
CROWN=6.356
FAN=(45.413,-13.095,21.164)
HATCH=-4.63
NENTRY=-29.224
LOBE=(-21.309,8.421,15.517)


def part(s,key,label):
    return s.site('06_sport',key,'游泳馆 | '+label,*BASE,tags=(29,))


def deckworld(x,y):
    return xyz(BASE,x,y,0.)[:2]
