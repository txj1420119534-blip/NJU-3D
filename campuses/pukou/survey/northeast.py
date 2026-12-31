"""Localised ground and skyline controls. Working metres along the avenue.

The northeast gate on the property map is not an access instruction.
All walks remain on the campus side. See notes/northeast.md.
"""
import crown as g


def windows():
    return {
        "RiseGarden":("1-07","f",g.GARDEN,3041,0,1843,1475,1198),
        "RiseWall":("1-07","f",g.GARDEN,6674,1412,4223,1163,771),
        "RiseFir":("1-07","f",g.GARDEN,6252,1137,4547,1516,1137),
        "RiseHill":("1-07","f",g.GARDEN,5745,155,4887,1188,857),
        "RiseMast":("1-07","f",g.GARDEN,6674,88,3242,826,1198),
        "RiseField":("3-05","r",g.MUSIC,5576,3152,3555,1230,736),
        "RiseTop":("3-05","r",g.MUSIC,8448,5457,5314,939,903),
        "RiseWest":("1-09","r",g.LIBRARY,4815,0,1751,1078,1459),
        "RiseCold":("3-12","r",g.WINTER,7398,2731,3958,982,739),
        "RiseCrowd":("3-13","r",g.HOLD,7659,3154,4055,1206,901),
    }

# All coordinates are in the unrotated avenue frame, in metres. The lane
# through the first gate and the short transverse hall route end in this tile.
KEY="hallGrove"
POLE=(-28.754286,89.098512,45.609780)
RING=40.153582
MAST_RADIUS=1.68
BASE=1.036
BRANCH=((-15.4,-35.52),(14.,-35.52),(34.01,-35.52),(37.94,-34.809),(40.328,-32.725),
        (41.635,-29.58),(49.727,2.782),(52.566,13.617),(55.574,23.36),
        (58.173,34.33),(59.464,43.705),(60.066,60.61),(60.677,83.816),
        (61.134,85.571),(62.141,86.385),(63.487,86.441),(67.273,85.444),
        (72.68,84.69),(84.996,82.181),(101.314,78.722),(130.684,73.046))
WIDTH=4.986
DRAIN=((63.26,90.221),(68.991,88.482),(71.014,87.977),(75.265,87.153),(82.271,85.894))
HALL_BAND=((-23.77,92.816),(-15.,92.816),(15.,92.816),(36.614,92.816),
           (39.774,92.476),(40.897,93.131),(42.122,95.141))
REAR_W=3.313
NORTH_W=3.32
# West path to the music stage. Only the final stretch is in the field of
# view. Keep the earlier control at the bend and clear the new mast.
NORTH=((-125.,53.),(-109.,70.),(-104.,121.),(-41.,113.),(-32.259,110.673),
       (-28.917,108.082),(-27.577,104.573),(-26.998,99.556),(-26.223,95.267),
       (-25.291,93.707),(-24.22,92.982),(-22.93,92.812))
CUT=((-95.4982,149.6171),(-17.697415,115.68431),(38.767609,98.183339),(71.01338,88.712),
     (94.37316,84.454),(113.036,80.754),(130.3907,78.4934))
# Inferred position of paired leaves on the third span.
GATE_X=42.728
GATE_W=4.396
GATE_BASE=-2.591
GATE_T=1.986
ASPHALT=.095
TRACK=.112
LEGACY={
  "会堂北侧暂定通道":(4.51,((-16,93.67),(34,93.67),(49,92.68),(55,91.1),(55,85))),
  "会堂前横道":(6.8,((-15.4,-35.52),(14,-35.52),(38,-35.52),(57,7),(60,85))),
  "东北门":(3.32,((-125,53),(-109,70),(-104,121),(-41,113),(-27,110.6),
                    (43,94),(52,92.4),(55,90.8),(55,85),(56,79))),
}
PROFILES={
  "会堂北侧暂定通道":("会堂北侧步道",REAR_W,HALL_BAND),
  "会堂前横道":("会堂前横道",WIDTH,BRANCH),
  "东北门":("音乐台至会堂背坡",NORTH_W,NORTH),
}


def centre(x):
    for (a,b),(u,v) in zip(CUT,CUT[1:]):
        if a<=x<=u:return b+(v-b)*(x-a)/(u-a)
    raise ValueError(x)


def gate_frame():
    from math import atan2
    y=centre(GATE_X)
    return GATE_X,y,atan2(centre(GATE_X+1.)-y,1.)


def apron():
    from math import cos,sin
    x,y,theta=gate_frame()
    c,s=cos(theta),sin(theta)
    return [(x+c*u-s*v,y+s*u+c*v)
            for u,v in ((-1.685,-3.331),(1.689,-3.331),(2.062,-.862),(2.062,-.224),
                        (-2.062,-.224),(-2.062,-.862))]


def segment(a,b):
    # Only replace the five original spans of w89782182.
    return (a[1]>75. and b[1]>75. and min(a[0],b[0])> -95.51
            and max(a[0],b[0])<130.41)


def renew(x,y):
    # Replace the illustrative garden between the hall road and the wood.
    return ((40.12<x<69.417 and -5.44<y<97.86) or
            (25.86<x<70.02 and 88.311<y<107.158) or
            (64.<x<132. and 66.82<y<96.) or
            (-54.34<x<-23. and 85.2<y<115.3))


def grade(s):
    """Retain an even, gentle rise from the hall across the outer road.

    The old DSM surface included tree crowns. For the piece beyond the
    white wall, preserve the existing field away from the adjoining road.
    """
    import numpy as np
    x,y=s.xx,s.yy
    def smooth(q):
        t=np.clip(q,0.,1.)
        return t*t*(3-2*t)
    band=smooth((x-44)/8)*smooth((y+36)/31)*smooth((117-y)/16)*smooth((83-x)/15)
    z=-2.69+smooth((x-52)/10)*(.035+.697*smooth((y+23)/61)*smooth((87-y)/37))
    s.zz+=(z-s.zz)*band
    # A common level for the north path and gate. Stop before the outer
    # road. Keep P18 and P69 walking surfaces on their original datum.
    q=smooth((x-29)/7)*smooth((72-x)/10)*smooth((y-68)/17)*smooth((108-y)/9)
    s.zz+=(-2.69-s.zz)*q
    # Eastbound part of the outer lane runs next to the city road.
    z=-2.67+.040*np.clip(x-66.,0.,46.)
    q=smooth((x-63.)/14)*smooth((152.-x)/22)
    d=y-(85.832-.193*(x-66.))
    s.zz+=(z-s.zz)*q*smooth((d+17.)/12)*smooth((22.-d)/11)
    # The western return had two short climbs caused by the edge of the
    # DEM crown. Maintain the path and its roadside verge above the bench.
    z=-.907-1.783*smooth((x+103.)/63.)
    q=smooth((x+124.)/15.)*smooth((61.-x)/17.)
    rise=np.minimum(56.+np.maximum(0.,x+109.)*.926,81.)
    s.zz+=(z-s.zz)*q*smooth((y-rise)/12.)*smooth((157.-y)/22.)
    q=smooth((x+133.)/12.)*smooth((-94.-x)/9.)*smooth((y-46.)/11.)*smooth((93.-y)/17.)
    s.zz+=(-.907-s.zz)*q
    # The outer margin of the grass bank ends at x=51.94. Start the
    # crossfall beyond that seam to retain the full edge of the lawn.
    z=-2.69+.34*smooth((x-52.)/4.)*smooth((y-18.)/26.)*smooth((82.-y)/25.)
    # Ease the crossfall to zero at the path edges.
    q=smooth((x-44)/4)*smooth((77.-x)/9)*smooth((y+8.)/20.)*smooth((108.-y)/14.)
    s.zz+=(z-s.zz)*q
    # Beyond the wall a planted strip and both traffic lanes share a grade.
    yc=np.interp(x,[-140,-66.212,39.188,71.013,131.909,210],
                     [177.656,145.454,107.395,95.018,82.13,73.718])
    q=smooth((x+143.)/22)*smooth((157-x)/26.)
    band=smooth((y-yc+33.)/17)*smooth((yc+53.-y)/25.)
    z=-.907-1.783*smooth((x+103.)/63.)+1.872*smooth((x-64.)/60.)
    s.zz+=(z-s.zz)*q*band

def infill(s,road,edge,width,way):
    from shapely import box
    missing=road.intersection(edge).intersection(box(67.,82.,111.,102.))
    if missing.geom_type!="LineString" or not 29.<missing.length<34.:
        raise ValueError("Check the east portion of Lanshan Road")
    strip=missing.buffer(width/2,quad_segs=2)
    s.lanshan_join=(dict(name="兰山路",width=width,points=list(missing.coords),way=way),strip)


def old_reservations(s):
    """Keep the seeded positions elsewhere on campus stable.

    Only the nursery sees these masks. They produce no barriers, footings,
    tower, gates or lanes in the exported scene.
    """
    s.free(55.,87.,28.,18.)
    s.free(-34.1,106.5,3.78,3.78)
    s.free(-34.1,106.5,3.46,3.46,margin=2.95)
    s.free(45.84,86.48,5.23,4.39,margin=2.95)
    for d in (-1,1):
        s.free(55.+d*5.16,87.,1.17,1.29,margin=2.95)
        s.free(55.+d*3.48,87.,2.11,.14,margin=2.95)


def seed(s,k):
    from shapely import LineString
    w,old=LEGACY[k]
    s.c.lanes.append(dict(name=k,width=w,points=old))
    s.reserve.append(LineString(old).buffer(.5*w+1.15))
    s.routes.append(LineString(PROFILES[k][2]))


def finalise(c,s):
    # Switch from the reproducible nursery to the actual traffic and
    # collision curves before projecting marks, siting and exporting.
    seeded=set()
    for row in c.lanes:
        k=row["name"]
        if k in PROFILES:
            if k in seeded:raise ValueError("Duplicate entry for "+k)
            seeded.add(k)
            name,width,route=PROFILES[k]
            row.update(name=name,width=width,points=route)
    # The axis and blocks layouts omit the old nursery in features.gardens.
    # Their hall still has the paved northern approach and needs a map line.
    if "东北门" not in seeded:
        name,width,route=PROFILES["东北门"]
        c.lanes.append(dict(name=name,width=width,points=route))
    if hasattr(s,"lanshan_join"):c.lanes.append(s.lanshan_join[0])


def metadata():
    return dict(pole=POLE,ring=RING,gate=(GATE_X,centre(GATE_X),GATE_W,GATE_T),
                status="2024 guide position. Gate is closed in the model. Operation unverified.",
                wall=CUT,branch=BRANCH,outer=WIDTH,rear=HALL_BAND,width=REAR_W,
                north=NORTH,northWidth=NORTH_W,apron=apron(),
                surface=ASPHALT,cross=TRACK)

TREES="hallPines"
# Working heights to visible tips, not species determinations. The extra
# sapling in the foreground and the broadleaf behind it are not conifers.
APICES=((44.668,13.246,11.36),(53.061,40.057,10.50),
        (56.137,44.442,7.19),(54.501,60.691,12.70),
        (63.116,52.118,11.98),(62.877,45.532,9.13),
        (64.751,46.045,7.92),(69.271,47.117,5.05),
        (51.527,21.612,4.65),(49.01,88.005,11.52))
# The last and third image readings are the same feature in two crops.
CIRCLES=((43.435,22.417),(47.865,20.964),(43.76,37.001),
         (44.522,45.687),(46.39,46.052),(44.387,48.702),
         (46.367,48.605),(44.618,54.149),(44.383,61.931))


def grass(s,x,y):
    datum=s.z(x,y)
    cross=g.at(1,y)
    if not cross or not 23.761<=y<=90.34:return datum
    u,h=cross
    d=x-(g.EAST+u+(g.OUTER-g.INNER)*.5)
    if 0.<=d<=g.BANK:
        return max(datum,h-.028+(g.TURF+.028-h)*(d/g.BANK))
    return datum

# One continuous pair at the gate, with a separate, longer look along the
# curved road. Add tangent controls on the long straight parts of each curve.
REACH=(42.151,95.064)
EAST_LINE=[(16.311,-35.52),(22.9,-35.52),(29.201,-35.52),*BRANCH[2:6],
           (43.078,-23.808),(45.223,-15.229),(47.72,-5.247),*BRANCH[6:12],
           (60.303,69.621),(60.53,78.17),(60.602,81.07),*BRANCH[12:16],
           BRANCH[16],(69.604,85.105),*BRANCH[17:19],(109.257,77.321)]
AROUND=[(-101.774,120.631),(-94.241,119.761),(-89.446,119.152),
        (-82.224,118.235),(-72.426,116.991),(-62.89,115.78),(-54.472,114.711),
        (-47.338,113.804),*NORTH[3:],(-20.882,92.816),(-18.614,92.816),
        (-12.05,92.816),(-6.607,92.816),(2.779,92.816),(9.149,92.816),
        (15.54,92.816),(20.153,92.816),(26.12,92.816),(33.015,92.816),
        *HALL_BAND[3:-1],REACH]


def return_path():
    route=[REACH,(41.554,93.817),(40.846,92.971),(39.621,92.073),(38.596,91.167)]
    for y in (90.318,89.221,87.231,84.077,81.13,78.176,75.,71.14,66.32,
              62.31,58.271,52.816,49.26,43.991,38.741,32.879,26.971,
              19.83,13.71,8.011,6.145,2.862,.679,-2.305,-5.423,-7.194):
        route.append((g.EAST+g.at(1,y)[0],y))
    return route+[(43.357,-11.76),(43.36,-16.125)]


WALKS=[
    ("RiseLane","会堂东坡 · 中央大道到林缘弯道",1.568,EAST_LINE),
    ("RiseNorth","会堂后场 · 从音乐台方向到东北门内",1.61,AROUND),
    ("RiseReturn","会堂东坡 · 从门内沿楼返回前庭",1.48,return_path()),
]
KEYS={p[0] for p in WALKS}


def sequence():
    from shapely import LineString,Point
    lanes=(LineString(BRANCH),LineString([*NORTH,*HALL_BAND[1:]]))
    for (key,_,_,route),lane in zip(WALKS,lanes):
        s=[lane.project(Point(p)) for p in route]
        if any(t<=u for t,u in zip(s[1:],s)):
            raise ValueError("Check waypoint order on "+key)


def view(key,eye,ahead,level,blend):
    from math import atan2,cos,sin
    x,y,z=eye
    theta=atan2(ahead[0]-x,ahead[1]-y)
    h=max(-.367,min(.322,level-z-.183))
    if key=="RiseLane":
        turn=blend(x,43.,51.)*blend(y,78.,61.)*blend(x,68.,60.)
        theta-=.812*turn
        h+=.633*turn
    elif key=="RiseNorth":
        u=blend(x,-63.,-41.)*blend(x,-24.,-35.)
        v=blend(x,-15.,1.)*blend(x,32.,19.)
        theta+=.472*u+.882*v
        h+=1.373*u+.928*v
    else:
        t=blend(y,90.,80.)*blend(y,7.,23.)
        theta-=.674*t
        h+=.526*t
    return x+3*sin(theta),y+3*cos(theta),z+h


def cameras(c,s):
    def eye(key,label,x,y,at,lens=21,dh=ASPHALT):
        c.camera("Rise"+key,label,(x,y,s.z(x,y)+dh+1.66),at,lens)
    c.camera("RiseBend","会堂东坡 · 两条步道",(90.56,-19.056,45.3),(42.738,45.186,.71),30)
    c.camera("RiseJudge","会堂东北角 · 白墙与校内道路",(68.22,138.491,48.71),(43.252,78.002,-.646),34)
    c.camera("RiseFrame","会堂后场 · 环架与单杆",(-57.1,83.246,37.86),(-27.445,88.517,32.873),37)
    eye("Aisle","会堂东坡 · 针叶树夹道",58.642,38.92,(59.664,55.721,1.072),24)
    eye("Trees","会堂东坡 · 弯道回望",59.927,58.435,(47.349,43.412,3.79),24)
    eye("Wall","会堂东坡 · 排水口",60.508,81.073,(67.339,88.097,-1.421),18)
    eye("Along","兰山路内侧 · 沿墙西望",82.195,82.758,(61.668,86.021,.697),24)
    eye("Door","东北门 · 示意闭合",39.125,90.978,(GATE_X,centre(GATE_X),-1.47),23,TRACK)
    grade=centre(GATE_X+1.)-centre(GATE_X)
    along=5./(1.+grade*grade)**.5
    eye("GateAxis","东北门 · 门内法线试行",GATE_X+along*grade,centre(GATE_X)-along,
        (GATE_X,centre(GATE_X),-1.312),21,TRACK)
    eye("Side","东北门 · 门柱与压顶",36.242,93.082,(43.052,centre(GATE_X),-1.48),23,TRACK)
    eye("Blind","东北门 · 沿路望会堂",41.717,94.187,(29.682,85.104,2.919),22,TRACK)
    eye("Grass","会堂东坡 · 井盖与高窗",46.142,41.152,(43.861,47.842,-1.732),23,
        grass(s,46.142,41.152)-s.z(46.142,41.152))
    eye("Stem","会堂后场 · 西侧塔座", -26.625,95.786,(-28.41,89.136,.018),21,TRACK)
    eye("FromWest","会堂后场 · 背坡入口",-47.338,113.804,(-26.207,91.417,7.161),22,TRACK)
    eye("Music","会堂后场 · 从东北门向音乐台",33.272,92.813,(-16.18,92.726,1.27),25,TRACK)
    if hasattr(s,"lanshan_join"):
        c.camera("RiseCross","兰山路 · 过街段估位",(-65.181,132.436,19.831),
                 (-26.781,137.418,-1.328),35)
        c.camera("RiseStreet","兰山路 · 沿墙过弯",(13.354,93.781,22.412),
                 (43.18,104.512,-1.74),26)
