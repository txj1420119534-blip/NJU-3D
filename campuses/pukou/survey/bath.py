"""3-09, the passage between former Dining Hall 8 and Yuying Road.

Avenue coordinates before grid rotation, heights relative to the
auditorium threshold. Values are optical estimates and can be revised.
"""
import upper
import gables
import laneway

# Shared solution from bath_fit.solve()[0], with the four existing
# airborne stations fixed, including their original rotations.
W,E,N,S,H,J=-408.7804855,-396.3313107,-70.0165605,-94.5633831,16.8330341,2.9976224
TW,TE,TN,TS,TZ=-404.7076677,-400.4386757,-79.351217,-82.7247306,18.4501172
A,B,LINTEL,BANNER,SILL=-85.6086019,-79.9411489,9.3566458,11.3494142,6.2198991
BACK,LOW=-413.6995545,12.2686034
EYE=(-391.2467726,64.2816079,6.9723442,178.4937964,.5113561,.5758493)


def dimensions():
    return (W,E,N,S,H,J,TW,TE,TN,TS,TZ,A,B,LINTEL,BANNER,SILL,BACK,LOW,*EYE)


def windows():
    return {
        "bathRoof":("3-13","d",upper.AIR,4352,768,2048,1280,1536),
        "bathRear":("2-17","b",gables.BAMBOO,6200,4012,5470,1096,730),
        "bathTank":("3-12","l",gables.WINTER,5222,2119,3561,860,785),
        "bathEast":("2-08","l",gables.LANE,6000,4735,3998,1024,724),
        "bathSouth":("3-09","f",EYE,830,0,0,830,830),
        "bathShop":("3-09","f",EYE,1612,645,180,967,1030),
        "bathNorth":("3-09","b",EYE,746,0,0,746,746),
        "bathPalms":("3-09","b",EYE,3174,873,1136,1020,591),
        "bathDorm":("3-09","l",EYE,720,0,0,720,720),
        "bathWing":("3-09","r",EYE,740,0,0,740,740),
        "bathCrown":("3-09","u",EYE,816,0,0,816,816),
        "bathJunction":("2-10","b",laneway.JUNCTION,2150,860,645,1290,645),
        "bathSlope":("3-09","f",EYE,4812,2101,2230,808,448),
    }


KEY="bath"
GARDEN="bathRow"
TITLE="浴室 · 全景时期生活巷"
LANE="浴室东巷"
SOUTH="宿舍环道南段"
WIDTH=3.594
LEVEL=.088
X=-391.22
TOE=-385.832
PROFILE=((-128.,6.795),(-120.,6.728),(-116.,6.66),(-112.,6.598),
         (-108.,6.552),(-104.,6.445),(-100.,6.139),(-96.,5.79),(-87.,5.618),
         (-76.,5.543),(-68.,5.46),(-64.,5.293),(-60.,5.014),
         (-52.,4.42),(-44.,3.826),(-36.,3.23),(-28.,2.697))
# Shared junction with Yuying Road. Keep the straight barrel in the
# 3-09 front and the lateral bend where the forecourt meets lane n6.
TRACE=((-390.97,-22.165),(-391.09,-38.49),(-391.127,-48.197),
       (-391.218,-64.271),(-391.365,-83.627),(-391.628,-96.29),
       (-391.783,-102.917),(-391.944,-105.564),(-392.531,-107.287),
       (-393.872,-108.289),(-396.533,-109.117),(-398.707,-110.029),
       (-401.138,-112.315),(-403.521,-114.738))
TAIL=(TRACE[-1],(-414.,-138.),(-417.52,-195.),(-417.68,-237.),
      (-417.71,-294.),(-417.43,-322.04))


def centre(y):
    import numpy as np
    a,b=zip(*reversed(TRACE))
    return float(np.interp(y,b,a))


def grade(s):
    # Bound the shoulder on the dormitory side. At 4 m retain the two
    # eastern grid lines supporting n4, w5 and the tested side entries.
    import numpy as np
    take=(s.xx>=-424.)&(s.xx<=-384.)&(s.yy>=-128.)&(s.yy<=-28.)
    x,y,z=s.xx[take],s.yy[take],s.zz[take]
    t,h=zip(*PROFILE)
    v=np.interp(y,t,h)
    def smooth(a):
        b=np.clip(a,0.,1.)
        return b*b*(3.-2.*b)
    w=smooth((x+424.)/12.)*smooth((-x-384.)/4.)
    w*=smooth((-y-22.)/6.)*smooth((y+128.)/8.)
    # On the far side of the forecourt keep the old slope towards
    # Dining Hall 7 and the south-west bend of the campus road.
    w*=np.maximum(smooth((x+419.)/10.),smooth((y+110.)/10.))
    w*=np.maximum(smooth((x+404.)/9.),smooth((-y-38.)/22.))
    s.zz[take]=z+w*(v-z)
    # Blend the two side shoulders into the original terrain. A short
    # blend at the T had left a steep lip on the descending south arm.
    take=(s.xx>=-434.)&(s.xx<=-388.)&(s.yy>=-160.)&(s.yy<=-82.)
    x,y,z=s.xx[take],s.yy[take],s.zz[take]
    ax,ay=TRACE[-1]
    dx,dy=x-ax,y-ay
    t=-.41073*dx-.911757*dy
    u=.911757*dx-.41073*dy
    side=u-np.clip(t-25.5,0.,14.)*.331
    drop=np.interp(t,[0.,3.,10.,22.,28.,34.,39.],[6.63,6.617,6.089,5.128,4.666,4.446,4.35])
    w=smooth((t-1.)/4.)*smooth((42.-t)/9.)*smooth((11.-np.abs(side))/5.)
    z+=w*(drop-z)
    t=-.68496*dx+.728579*dy
    u=.728579*dx+.68496*dy
    ramp=np.interp(t,[0.,4.,13.,23.,31.,37.],[6.666,6.543,5.997,5.263,4.781,4.414])
    w=smooth((t-.7)/4.)*smooth((37.-t)/7.)*smooth((9.28-np.abs(u))/4.31)
    s.zz[take]=z+w*(ramp-z)
    # The drum at Dining Hall 7 and the raised apron of the former
    # Dining Hall 8 are separated by a through road. Fit along that
    # centre line, rather than across the rectangular building pads.
    import shapely as sh
    import verge
    take=(s.xx>=-503.)&(s.xx<=-395.)&(s.yy>=-121.)&(s.yy<=-20.)
    x,y,z=s.xx[take],s.yy[take],s.zz[take]
    road=verge.axis()
    points=sh.points(x,y)
    t=sh.line_locate_point(road,points)
    d=sh.distance(road,points)
    section=np.interp(t,[0.,7.,20.,32.,51.,68.,81.,95.,101.,107.],
                      [5.84,5.99,6.61,6.654,6.099,5.843,5.972,6.293,6.519,6.634])
    west=np.interp(y,[-104.,-88.,-75.,-62.,-53.,-45.,-33.,-21.],
                   [5.874,6.13,6.07,5.94,5.84,5.64,5.212,4.94])
    w=smooth((13.-np.abs(x+489.))/6.11)*smooth((y+102.)/14.)*smooth((-y-21.)/11.)
    z+=w*(west-z)
    blend=smooth((13.21-d)/6.82)*smooth((105.-t)/7.)
    s.zz[take]=z+blend*(section-z)


def within(x,y):
    return (-417.1<x<-383.46 and -101.917<y<-60.21 or
            -400.01<x<-383.46 and -60.21<=y<-30.74 or
            -408.721<x<-385.117 and -123.371<y<=-101.917)


def old_ring(ring):
    return [*ring,(-402.,-111.),*TAIL[1:]]


def seeds(lanes):
    # Preserve random stream of roadside planting on the rest of the
    # campus. No synthetic row here enters scene.json or the walk graph.
    split=any(row["name"]==LANE for row in lanes)
    for row in lanes:
        k=row["name"]
        if split and k in (SOUTH,LANE):continue
        if split and k=="宿舍环道":
            yield dict(row,points=old_ring(row["points"]))
        elif k=="百年亭西弯道":
            import verge
            yield dict(row,points=list(verge.axis(legacy=True).coords))
        else:
            yield row


def feather(xy,z):
    # Ease the 11 mm road level difference over the southern approach.
    # Keep the topmost 3 mm for the continuous asphalt, avoiding z-fighting.
    import numpy as np
    return z+.008*np.clip((xy[:,1]+132.)/9.,0.,1.)


def divide(s,ring,openings):
    """Keep the north ring and take the service passage to the eastern side."""
    from shapely import LineString,Point
    from ribbons import cover
    n=len(s.reserve)
    s.road("宿舍环道",ring,7.3,offset=.083,openings=openings)
    s.road(SOUTH,TAIL,7.3,offset=.083,openings=Point(*TAIL[0]).buffer(6.))
    line=LineString(TRACE)
    s.c.lanes.append(dict(name=LANE,width=WIDTH,points=list(TRACE)))
    s.routes.append(line)
    mask=line.buffer(.5*WIDTH,cap_style="flat")
    cover(s,s.paths,mask,"concrete",LEVEL)
    # The seeded nursery uses the original corridor for sampling and
    # siting.place removes those candidates within the new courtyard.
    # Full road meshes and collisions use only the new alignments.
    s.reserve[n:]=[LineString(old_ring(ring)).buffer(4.8)]

# Three signposts. Heights are the mounting points at left and right,
# then sill, head and LED crown heights above these mounting points.
BOARD=(-398.323068,-114.417349,-392.118014,-120.523369,6.943506,-.061432,
       .815456,2.756704,3.871739)
