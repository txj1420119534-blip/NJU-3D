"""Science Hall at the end of the avenue. Metres relative to the sill.

Fully independent of the 2026 proposed addition. The high block is
visible in the original panoramas, rising out of the auditorium roof.
Camera coordinates here are X east, distance south, and height before
the common rotation, the same convention as platform_fit and section.
"""
# West edge, east edge, first and last northing, top of parapet.
LOW=(-9.808252,25.967514,14.253410,67.568535,17.170483)
HIGH=(-6.865371,22.901177,60.497842,84.942731,20.125165)

GARDEN=(99.0565117,54.6633399,62.6963947,.2076954,.848842,.3615093)
WINTER=(-294.473218,48.8450091,75.3345525,-17.1377653,.1984049,.0514856)
LIBRARY=(-129.2062061,35.7854924,23.7096205,-6.9958692,.3720712,-.047071)
MUSIC=(-294.195088,-141.7439664,118.0931611,-10.4735528,-.4760413,-.1938488)
HOLD=(-393.3694873,61.7230213,75.3677935,-16.3549152,.1789408,.0423035)


def windows():
    return {
        "CrownGable":("1-07","l",GARDEN,4393,2929,2929,1331,1331),
        "CrownTooth":("1-07","l",GARDEN,5153,3748,3748,1405,1405),
        "CrownGarden":("1-07","f",GARDEN,4308,0,2611,1240,1567),
        "CrownExit":("1-07","f",GARDEN,5829,1104,3803,808,927),
        "CrownSteps":("1-07","f",GARDEN,8279,766,6315,1215,800),
        "CrownDoor":("1-07","f",GARDEN,7181,6,5984,1125,1082),
        "CrownWinter":("3-12","r",WINTER,5048,1782,2673,1485,594),
        "CrownWest":("1-09","r",LIBRARY,3464,210,1470,1679,629),
        "CrownNorth":("3-05","r",MUSIC,5914,3879,3810,1631,819),
        "CrownHeld":("3-13","r",HOLD,6267,2654,3457,1074,454),
    }


# Heights are relative to the front threshold. These are NOT elevations
# from a measured section. The tall north end closes the stage house.
DECK=12.874
CAP=13.45
WEST,EAST=-17.2,33.4
NORTH=82.6
# Twelve separate inclined covers. Edges and pitches are easier to
# locate in two opposing views than the surface treatment of each half.
FIRST,PITCH=-8.268,2.884
SOUTH_END,NORTH_END=1.927,9.238
PEAK,EAVE=13.736,13.074
TINTS=("dd","dd","ll","ll","ll","ld","dd","ll","ll","dd","dd","dl")
# Visible roof room returns, duct groups and seven wall positions.
RISERS=(19.186,25.213,31.129,37.112,43.256,49.214,55.297)
GROUPS=(19.62,28.708,45.667,58.394,73.168)
SLOTS=(38.357,41.364,44.445,50.931,54.032,56.885,59.929,62.930,69.531,72.925,76.670)
PORTAL=(25.623,35.387)

# Side walks. Local v is positive outwards from the side wall.
# The lower path connects to the P18 front and P16 north lane.
BASE=-2.596
GALLERY=2.821
FIRST_UP,SECOND_UP=32.19854,49.972
RUN,N,RISE=.301551,10,.142436
PEDESTAL=N*RISE
ABSCISSA=1.558
OPEN=1.035
DOORS=(57.933,75.72)
WIDTH=2.708
NARROW=5
SIDE_RUN=.329
LOWER=-.824
INNER=GALLERY+NARROW*SIDE_RUN
OUTER=INNER+3.304
# The verge extends to both sides of the outer row of utility covers.
# At the double door, drop 1.85 m over the lawn, not the width of a path.
BANK=10.77
TURF=-2.702
MIDDLE=(INNER+OUTER)/2
FRONT=-3.99
LAND=82.73
BACK=LAND+2.318
CROSS=82.61
SPAN=4.67
BAYS=((-1,WEST,-10.81),(1,EAST,27.01))
FIRST_EXIT=17
EXIT_RUN=.339
EXIT_LEVEL=-2.584
EXITS=tuple((0,1,x,LAND,SPAN,BACK-LAND,FIRST_EXIT,EXIT_RUN,EXIT_LEVEL,0.) for _,_,x in BAYS)


def track(side):
    # The foot of the west mast is visible between the two bends.
    end=5.021 if side>0 else 6.71
    return ((9.96,-8.344,BASE),(9.96,-6.712,BASE),(9.39,-2.737,BASE),
            (7.171,2.784,BASE),(MIDDLE,6.32,BASE),(MIDDLE,23.761,BASE),
            (MIDDLE,53.821,LOWER),(MIDDLE,77.652,LOWER),
            (end,90.34,BASE),(6.69 if side>0 else end,92.966,BASE))


def at(side,y):
    for (a,b,h),(d,e,z) in zip(track(side),track(side)[1:]):
        if b<=y<=e:
            t=(y-b)/(e-b)
            return a+t*(d-a),h+t*(z-h)
    return None


def up(y):
    return min(PEDESTAL,max(0.,RISE*(.5+min(y-FIRST_UP,SECOND_UP-y)/RUN)))


def terrace(x,y):
    if -17.28<=x<=31.57 and FRONT<=y<.01:return 0.
    if 14.457<=x<=31.57 and -12.566<=y<FRONT:return 0.
    for side,wall,exit_x in BAYS:
        v=(x-wall)*side
        if v>=22.:continue
        if CROSS<=y<=BACK and -abs(wall-exit_x)-SPAN/2<=v<=GALLERY:return 0.
        if FRONT<=y<0 and (-1.86 if side==1 else -.05)<=v<=GALLERY:return 0.
        if 0.<=v<=GALLERY and 0.<=y<CROSS:return up(y)
        if GALLERY<v<=INNER+SIDE_RUN/2 and any(abs(y-t)<WIDTH/2 for t in DOORS):
            return LOWER+(-LOWER)*min(1.,max(0.,(INNER+.5*SIDE_RUN-v)/(NARROW*SIDE_RUN)))
        if v>=0:
            q=at(side,y)
            if not q:continue
            t,z=q
            half=(OUTER-INNER)*.5
            if abs(v-t)<=half:return z
            if 23.761<=y<=90.34:
                if v<t-half:
                    return z if v>=GALLERY else TURF+v/GALLERY*(z-TURF)
                if v<=t+half+BANK:return z+(TURF-z)*((v-t-half)/BANK)
    return None


def metadata():
    return dict(gallery=GALLERY,base=BASE,front=FRONT,cross=CROSS,back=BACK,span=SPAN,
                sides=[(d,x,e,track(d)) for d,x,e in BAYS],
                steps=(FIRST_UP,SECOND_UP,RUN,N,RISE),inner=INNER,outer=OUTER,
                axis=ABSCISSA,opening=OPEN,bank=BANK,turf=TURF,
                stairs=(WIDTH,SIDE_RUN,NARROW,LOWER,*DOORS))


def cameras(cam):
    """Roof and side views. Preserve the earlier axis comparison cameras."""
    a=EAST+ABSCISSA
    b=WEST-ABSCISSA
    x=EAST+MIDDLE
    cam("HallFly","科学会堂 · 东南侧全貌",(88.67,-41.12,52.74),(7.6,37.65,6.848),31)
    cam("HallTwo","科学会堂 · 屋面与舞台高区",(33.05,109.24,43.251),(9.17,54.16,11.833),24)
    cam("HallLouvre","科学会堂 · 前厅上方十二道斜盖",(-13.739,-12.442,21.786),(2.09,8.96,12.735),25)
    cam("HallLift","科学会堂 · 东侧窄梯",(a,28.612,1.66),(a,36.245,2.154),21)
    cam("HallFall","科学会堂 · 东侧回落",(a,43.217,1.66+PEDESTAL),(a,50.792,1.176),20)
    cam("HallWestRise","科学会堂 · 西廊推定",(b,54.268,1.66),(b,45.637,2.64),19)
    cam("HallRibbon","科学会堂 · 东侧深窗与凸框",(44.32,-5.743,1.495),(33.62,12.862,4.597),24)
    cam("HallGarden","科学会堂 · 平台下开口",(x,33.681,1.66+at(1,33.681)[1]),
        (35.411,41.361,.331),20)
    cam("HallGlass","科学会堂 · 东侧玻璃廊",(x,20.48,1.66+BASE),(33.48,29.48,3.177),18)
    cam("HallSide","科学会堂 · 东侧短梯",(x,DOORS[0],1.66+LOWER),(a,DOORS[0],1.436),21)
    cam("HallBlue","科学会堂 · 东侧中段高窗",(44.118,56.487,5.019),(33.421,56.883,5.263),17)
    cam("HallBank","科学会堂 · 北端转向东廊",(28.16,83.895,1.66),(35.315,83.418,1.578),20)
    cam("HallTruck","科学会堂 · 后场门洞推定",(12.306,94.513,-.95),(6.358,84.319,3.741),17)
    cam("HallWestOrtho","科学会堂 · 西立面局部推定",(-78,30.59,8.45),(0,30.59,8.45),ortho=135.)
