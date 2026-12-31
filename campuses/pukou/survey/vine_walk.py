"""Garden walk behind the clinic. All dimensions in local avenue metres.

Foot positions are approximated from pergola_fit.py. The inner posts,
the far bend, cross section and clear widths are interpretations.
"""
from math import atan2,cos,sin
import numpy as np

import clinic as h

KEY="vineWalk"
GREEN="vineGarden"
SHED="vineCourt"
FLOOR=h.ROAD+.012
HEAD=2.317
SPAN=2.414
FLOWER=(-562.467,76.644)
EDGE=[
    (-566.225,56.079),(-563.191,55.987),(-560.168,55.891),
    (-558.996,59.817),(-556.022,59.725),(-555.856,62.518),
    (-555.748,65.184),(-555.646,67.851),(-555.171,70.530),
    (-554.065,72.399),(-553.865,74.581),(-553.746,77.161),
    (-554.14,79.744),(-555.018,82.185),(-555.30,84.801),
    (-555.576,87.486),(-555.85,90.17),(-556.11,92.84),
    (-556.402,95.632),(-559.308,95.596),(-562.092,95.563),
    (-564.911,95.532),(-567.66,95.497)]


def offsets():
    # Equal mitres, intersecting the two inner lines at the corner
    # instead of overlapping the horizontal slab of each straight run.
    edge=np.array(EDGE)
    q=np.diff(edge,axis=0)
    normal=np.column_stack([-q[:,1],q[:,0]])/np.linalg.norm(q,axis=1)[:,None]
    e=np.vstack([normal[0],normal])
    f=np.vstack([normal,normal[-1]])
    return (e+f)/(1.+(e*f).sum(1)[:,None])


OUTER=np.asarray(EDGE)
INSET=offsets()
INNER=OUTER+SPAN*INSET
AXIS=(INNER+OUTER)*.5

# The two low roof outlines are legible from 2-17. Inside bays and
# loading type are unknown. Use simple open-sided frames only.
SHELTERS=[(-562.272,108.846,11.222,3.084,-.032,4),
          (-553.746,104.05,9.878,3.428,-1.60959265,3)]
FOREGROUND=[(-560.022,45.93),(-556.84,50.54),(-555.34,48.03),
            (-554.86,49.94),(-553.60,51.38),(-551.93,55.90),(-549.77,54.79)]
# Some mitred inner bays are much shorter. The stops below skip
# duplicate feet and keep one opening facing the little garden.
OMIT={5,17,19}
SEATS=(set(range(22))-{2,9,18},{0,2,5,6,7,12,13,14,15,20,21})


def footprint():
    import shapely as sh
    outline=np.vstack([OUTER-.134*INSET,(INNER+.134*INSET)[::-1]])
    return sh.Polygon(outline).buffer(.066,join_style="mitre")


def seats():
    for side,edge in enumerate((OUTER,INNER)):
        for i in sorted(SEATS[side]):
            a,b=edge[i:i+2]
            length=np.linalg.norm(b-a)
            if length<1.38:continue
            angle=atan2(*(b-a)[::-1])
            step=.105 if side==0 else -.105
            x,y=(a+b)*.5+step*np.array([-sin(angle),cos(angle)])
            yield side,i,x,y,length-.232,angle


def grade(s,level):
    if getattr(s.c,"minghu",False):
        # Lantern, flower bed, pergola and both sheds sit beside the
        # service lane on the clinic plateau. Let the hill resume east
        # of them. There is no reliable surveyed vertical tie here.
        level(-572.,-544.,48.,112.,h.GRADE,8.7)


def renew(x,y):
    return -569.81<x<-547.937 and 42.<y<111.861


def windows():
    import glade
    import rear
    import dining as d
    views=glade.windows()
    lens=d.campus(rear.EYE["3-10"])
    names=("HillGarden","HillWard","HillCorner","HillEastEnd","HillAboveN")
    selected={k:views[k] for k in names}
    selected.update({
        "VineSeats":("3-10","l",lens,5120,1248,2135,1250,476),
        "VineFrame":("3-10","l",lens,5120,1187,2054,1481,811),
        "VineEast":("3-10","l",lens,4250,464,1414,1609,955),
        "VineRoof":("2-17","b",list(h.sensor_cameras())[-1],8704,732,6664,1060,891),
    })
    return selected


def service_windows():
    return {"VineReturn":("3-13","f",list(h.sensor_cameras())[-2],8704,779,5500,890,428)}


# The approach is shared with RearTurn, including the curve above 21.
def join():
    import rear_lane
    import dining as d
    p=next(q[3] for q in rear_lane.WALKS if q[0]=="RearTurn")
    return [d.world(*pt) for pt in p[:-1]]


START=[(-570.878,53.97),(-570.684,55.49),(-570.131,56.6),
       (-569.28,57.134),(-568.111,57.339)]
EXIT=[(-568.461,94.28),(-569.192,94.153),(-569.836,93.74),
      (-570.062,92.896),(-570.174,91.148),(-570.262,88.483),(-570.392,82.82)]
INSIDE=[tuple(pt) for pt in AXIS]
LOOP=START+INSIDE+EXIT
GATE=join()
PORCH=[(-567.761,94.308),(-568.713,94.281),(-569.484,93.977),
       (-570.024,93.163),(-570.27,91.812),(-570.806,90.268),
       (-571.908,89.211),(-573.21,88.765),(-574.878,88.626),(-576.098,88.733),
       (-577.391,89.136),(-578.12,89.851),(-578.504,90.854),
       (h.SIDE,92.24),(h.SIDE,93.821),(h.SIDE,94.869),(h.SIDE,95.762),
       (h.SIDE,96.125),(h.SIDE,96.251)]
WALKS=[
    ("VineWard","廊架北口 · 上行至北翼背门",.751,PORCH),
    ("VineDown","北翼平台 · 下行回院内藤架",.687,PORCH[::-1]+INSIDE[-2:-5:-1]),
    ("Vine21","21 幢东侧 · 绕过北弯走进藤架",.974,GATE+LOOP),
    ("VineBack","藤架下 · 由北向南穿过座凳",.786,LOOP[::-1]+GATE[-1:-4:-1]),
    ("VineBed","校医院东路 · 花池与廊架的内侧",.823,
     [(-570.54,77.9),(-570.485,80.446),(-570.01,81.671),(-568.815,82.44),
      (-566.91,82.896),(-564.54,83.005),(-561.397,82.207),(-559.94,80.816),
      (-558.954,78.778),(-558.794,76.299),(-559.164,73.716),(-560.059,72.134),
      (-561.932,71.121),(-565.138,70.53),(-568.227,70.63),(-569.919,70.169),
      (-570.504,68.96),(-570.659,66.16),(-570.831,59.3)])]
KEYS={k for k,*_ in WALKS}


def level(k,x,y,base):
    if k in ("VineWard","VineDown"):
        if x<-573.:return h.rear_level(x,y)
        if x>-567.66:return FLOOR+.009
        return h.ROAD
    if y<52.:
        import rear_lane
        return rear_lane.level(x,y,base-.073)
    if x<-568.554:return h.ROAD
    if k=="VineBed":return h.GRADE
    return FLOOR


def gaze(k,x,y,z,u,v,vertical,s,blend):
    if k in ("VineWard","VineDown"):
        at=blend(y,91.634,95.311)*blend(x,-573.389,-577.113)
        return u,v,z-.135-at*(.346 if k=="VineWard" else 1.028)
    if k=="VineBed":
        through=blend(s,4.,10.)*blend(s,32.,26.)
        return u+.586*through*(FLOWER[0]-u),v+.586*through*(FLOWER[1]-v),z-.237
    if y<51.:
        import rear_lane
        return rear_lane.gaze("RearTurn",x,y,z,u,v,vertical,s,blend)
    # Look across the flower bed from inside the long concave bay.
    toward=blend(x,-559.3,-555.7)*blend(y,67.,74.)*blend(y,85.,79.)
    return u-1.83*toward,v,z+.031-.215*toward


def metadata():
    return dict(floor=FLOOR,grade=h.GRADE,apron=h.ROAD,head=HEAD,
                axis=AXIS.round(6).tolist(),inset=INSET.round(6).tolist(),
                foot=OUTER.round(6).tolist(),width=SPAN,
                lamp=[-566.74,75.],centre=FLOWER,
                flight=[h.SIDE,h.SIDE_WIDTH,h.SIDE_TOE,h.SIDE_RUN,h.SIDE_RISE,h.NS],
                border=[list(xy) for xy in footprint().exterior.coords])

def cameras(c):
    def shot(k,title,at,to,lens=22.5,ortho=None):
        c.camera("Vine"+k,title,at,to,lens,ortho)
    z=FLOOR+1.66
    shot("Risers","北翼 · 由下向上看平台",(h.SIDE,92.791,h.ROAD+1.66),
         (h.SIDE,h.NS,4.016),21.)
    shot("Porch","北翼 · 由背门望向内院",(h.SIDE,96.531,h.SIDE_Z+1.66),
         (h.SIDE,92.17,3.16),19.)
    shot("EastBay","北翼 · 短雨篷与窗间外机",(-572.991,89.811,h.ROAD+1.66),
         (-581.28,97.,6.587),22.)
    shot("First","东园 · 从支路看廊架",(-569.017,57.24,z),(-560.63,57.021,z-.133))
    shot("Seat","南排 · 藤干、凳面与柱脚",(-562.316,57.213,z),(-564.16,56.057,z-.571),23.)
    shot("Link","东园 · 转角顶架",(-560.423,59.627,z),(-559.71,61.042,z+.342))
    shot("Over","廊下 · 倚柱望向花池",(-555.17,75.063,z),(-563.21,76.686,z-.768))
    shot("Under","廊下 · 向北回看",(-556.765,66.281,z),(-555.404,73.086,z+.038))
    shot("Back","北段 · 反向穿廊",(-563.191,94.411,z),(-557.63,94.418,z-.195))
    shot("Flower","东园 · 低花池",(-565.53,72.05,z),(-560.831,78.614,z-.505))
    shot("Yard","院内 · 望南段",(-564.94,68.57,z),(-560.,57.93,z-.10),21.)
    shot("Open","北院 · 低棚",(-566.821,98.837,z),(-558.265,107.,z+.009))
    shot("Shed","棚内向西",(-553.82,102.011,z),(-568.,104.,z-.016))
    shot("Side","外侧 · 竹坡前的转折",(-550.41,78.512,6.58),(-561.,77.55,4.87),18.)
    shot("Above","全园 · 北在上",(-562.4,79.061,100.),(-562.4,79.062,h.ROAD),35.,116.)
    shot("Roof","园路与北院",(-588.5,39.42,39.),(-560.1,75.406,h.GRADE),25.)

# X of the crown edge as a function of Y. The near end leans into
# the garden. Extents behind this line are interpolated.
BANK=[(22.66,-545.86),(30.24,-543.27),(37.5,-542.75),(46.9,-542.82),
      (53.05,-544.48),(64.62,-548.24),(73.65,-549.31),(78.05,-548.54),
      (87.26,-548.26),(93.32,-547.64),(101.16,-548.48),(110.08,-547.45)]
SLOPE="vineHill"


def belt():
    import shapely as sh
    import bamboo_lane as hill
    import wood_stands as wood
    import glade
    import dining as d
    from random import Random
    from math import hypot,tau
    r=Random(67932)
    curve=np.array(BANK)
    edge=sh.LineString(hill.PAVED)
    # These are existing roots, not mesh bounding boxes. Use the
    # public generators rather than assembly order to find neighbours.
    cells={}
    def store(x,y,radius):
        cells.setdefault((int(x),int(y)),[]).append((x,y,radius))
    for _,x,y,*_ in wood.specimens():store(x,y,1.13)
    for name,u,v,*_ in glade.stands()+glade.TREES:store(*d.world(u,v),.88)
    for x,y in FOREGROUND:store(x,y,.86)
    for j,x0 in enumerate(np.arange(-549.654,-509.38,1.798)):
        for b in np.arange(22.54+.841*(j%2),110.919,1.914):
            x=x0+r.uniform(-.406,.369)
            y=b+r.uniform(-.406,.382)
            west=np.interp(y,*curve.T)
            if x<west-.23 or x> -516. and y>61.9:continue
            if y>82. and x> -526.:continue
            if sh.dwithin(edge,sh.Point(x,y),4.067):continue
            if min((hypot(x-u,y-v)-t for i in range(int(x)-3,int(x)+4)
                    for k in range(int(y)-3,int(y)+4)
                    for u,v,t in cells.get((i,k),())),default=100.)<.781:continue
            store(x,y,.753)
            mode=r.choice(("screen","screen","deep"))
            if x<west+1.92 and 49.7<y<99.:mode=r.choice(("jade","ash"))
            yield mode,x,y,r.uniform(8.124,11.646),r.uniform(0.,tau)
