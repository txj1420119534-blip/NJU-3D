"""Northern laboratory courtyards. Metres in the local grid of #12."""
from math import degrees
from geometry import SCALE,GRID,rotate
from stand_frame import ORIGIN,AIR,frame
from civic import xyz

SCREEN=(2.92813694,-229.05458974,53.33155972,57.29727994,11.18429149,
        21.10740598,18.52343187,16.07389264,18.3330385,29.64681262,24.30077371,.00956265)
CX,CY,W,D,THROAT,SW,SE,NORTH,SOUTH,TOP,EAVE,ANGLE=SCREEN
BASE=(ORIGIN[0]+CX/SCALE,ORIGIN[1]-CY/SCALE)
AX=GRID+ANGLE
EDGE=55.527
OUTER=61.764
CORE=10.114
LEVELS=[.022,4.796,9.496,14.196,18.896,23.596]
DECK=LEVELS[2]


def point(x,y,z):
    return xyz(BASE,*rotate(x,y,ANGLE),z)


def part(s,key,title):
    return s.site('04_science',key,'科研综合体一 | '+title,*BASE,deg=degrees(ANGLE),tags=(12,))


def views(s):
    frame(s,ORIGIN,'LabsFlight','西区科研楼 · 航拍 V125',AIR,1598,899,(475.,312.))
    frame(s,ORIGIN,'QuadFlight','科研一 · V125 局部',AIR,927,521,(466.,535.))
    for key,label,p,q,lens in [
            ('QuadFront','南立面',(-12.11,-105.98,9.92),(1.43,-60.,12.671),19.102),
            ('QuadEast','东侧沿街',(63.31,-84.751,1.67),(51.492,-32.11,13.624),18.91),
            ('QuadAir','南院',(-70.716,-121.93,96.688),(4.38,-8.894,11.17),23.471),
            ('QuadNorth','北侧入口',(-19.51,79.795,1.654),(.37,54.697,7.72),17.153),
            ('QuadSide','西侧连桥',(-60.722,8.704,1.67),(-39.823,0.,6.187),18.913),
            ('QuadTree','院心廊下',(-28.635,-31.17,1.675),(-28.131,-24.369,1.986),16.719),
            ('QuadCourt','内院树池',(-22.119,-33.382,1.653),(-37.891,-38.135,6.172),16.931),
            ('QuadAxial','双层入口',(-2.157,-54.739,1.662),(3.675,-32.68,3.135),18.337),
            ('QuadRise','楼梯平台',(5.467,-37.224,4.023),(5.914,-20.003,10.737),17.489),
            ('QuadUpper','跨街大厅',(-3.327,-14.561,11.137),(15.921,6.12,13.47),19.107),
            ('QuadDown','回看楼梯洞口',(3.034,18.15,11.158),(5.472,32.178,6.73),16.91),
            ('QuadShade','屋檐与联廊',(14.057,-82.235,1.663),(47.012,-77.923,10.693),17.237),
            ('QuadPlant','屏风背面',(-12.442,29.881,33.24),(14.18,59.491,26.16),19.364),
            ('QuadSky','北院上空',(22.433,94.641,82.237),(-10.43,-4.13,16.25),22.584),
            ('QuadWalk','首层穿行',(-24.431,5.369,1.638),(9.313,1.761,3.817),18.524),
            ('QuadThreshold','南门近景',(-6.21,-82.75,1.67),(2.89,-56.43,6.937),16.94)]:
        s.camera(key,'科研一 · '+label,point(*p),point(*q),lens)

INNER=14.278
WELL=(17.57,31.461,41.47,42.98)
PASS=28.191
DOOR=3.664
BRIDGE=17.799
END_NORTH=55.217
END_SOUTH=60.12
STAIR_X=5.476
START=42.68
RUN=4.396
N=14
LAND=1.613
LAST=START-4*RUN-3*LAND
STEP=(DECK-LEVELS[0])/4


def previous():
    """Historical planting masks for #12 only. Preserve candidates elsewhere."""
    from geometry import rect,mapxy
    x,y=mapxy(257.,653.)
    for v in (-1,1):
        bars=[(0.,60.62*v,101.44,17.83)]
        for u in (-1,1):
            bars.extend([((101.44/2-8.71)*u,41.73*v,17.33,19.82),
                        (31.28*u,24.86*v,38.84,15.92)])
        for a,b,w,d in bars:
            yield [(x+i,y+j) for i,j in [rotate(U,V,GRID) for U,V in rect(a,b,w+.7,d+.7)]]
