"""South gateway, values estimated from V125 and frozen OSM junctions."""
from civic import xyz,uv
from library_frame import CENTER

BASE=(2.8661,-231.6978)
HALF=32.2427
W=13.3321
D=7.4012
TOP=3.8059
FLOOR=.054
MID=16.704
INDEX={44:1597405510,45:1597405511}
JOINS={44:(BASE[0]+21.943,-211.98),45:(BASE[0]-21.943,-211.418)}
PLAN={n:uv(CENTER,*q) for n,q in JOINS.items()}


def field(x,y,z):
    return xyz(CENTER,x+BASE[0],y+BASE[1],z)


def cameras(s):
    for key,title,a,b,lens in [
        ('SouthEntry','南门 · 太湖大道来向',(-1.395,-30.991,1.631),(.475,.381,2.512),14.245),
        ('SouthReturn','南门 · 校内回望',(11.341,32.861,1.672),(.3,2.619,2.41),15.2),
        ('SouthBooth','南门 · 西岗与柱廊',(-17.618,-16.293,1.684),(-32.685,-1.424,1.851),22.393),
        ('SouthWalk','南门 · 东侧步道',(18.673,-18.549,1.684),(19.419,4.213,1.928),25.101),
        ('SouthHigh','南门 · 两进院',(45.237,-56.133,49.664),(2.449,3.89,.315),21.947),
        ('SouthLawn','南门 · 中轴向北',(5.847,12.189,1.687),(-19.632,88.746,6.471),22.31)]:
        s.camera(key,title,field(*a),field(*b),lens)
    s.camera('SouthPlate','南门 · 正投影',field(0.,-22.8,3.441),field(0.,0.,3.441),35.,86.991)
