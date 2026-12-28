"""Local control points measured on the 2009 NJU Library interior photographs."""
from math import pi

import cases

# Upper floor library bay. The elevation is the third-floor datum plus the
# adopted case height. Positions are a local reconstruction, not survey data.
KX = -38.60
KY = 49.674
KZ = 9.30
PITCH = 1.395
WIDTH = .519
# Pillars read on both 2F and 3F plans. Z=8.35 is the lower gallery reveal.
COLS = (9.7, 18.2, 26.7, 35.2)
ROWS = (17.3, 25.8)
WEST_FACE = 39.38
EAST_WALL = 43.32
SOUTH_FASCIA = 8.8
NORTH_FASCIA = 30.4


def corners(i):
    return [(KX+i*PITCH+s*WIDTH*.5, KY, KZ+z)
            for s,z in [(-1,2.186), (1,2.186), (1,0.), (-1,0.)]]


def row(i):
    pixels = [[(336,110), (442,124), (434,579), (327,592)],
              [(594,145), (670,156), (657,541), (581,554)],
              [(787,174), (839,180), (821,512), (766,524)],
              [(916,194), (963,199), (946,492), (900,499)]]
    return [(*p, *uv) for p,uv in zip(corners(i), pixels[i])]


# 2F periodicals. Height is an assumption. Width and module were estimated
# from the converging edges of the low display cases. The global room position
# is inferred within B, while the camera registers only the local bank.
PX, PY, PZ = -39.5, 6.6, 4.8
CASE_PITCH, CASE_WIDTH, CASE_HEIGHT = 1.474, .635, 1.648


def rack(i, pixels):
    return [(PX-i*CASE_PITCH+side*CASE_WIDTH*.5,PY-.002,PZ+.012+h,u,v)
            for (side,h),(u,v) in zip([(-1,CASE_HEIGHT),(1,CASE_HEIGHT),(1,0),(-1,0)],pixels)]


# 2F C reference room. Coordinates relative to the front left table corner.
RX, RY, RZ = 42.3,37.2,4.824
DESK_WIDTH, DESK_DEPTH, DESK_TOP = 2.255, 1.219, .783
PILLARS = (7.43, 18.61, 27.39)


def study(x,y,z,u,v):
    return RX+x,RY+y,RZ+z,u,v


# IC photo looks west towards the wood-clad partition in the south wing.
ICX, ICY, ICZ = 28.476, -2.63, 4.812


def commons(x,y,h,*uv):
    return ICX-y,ICY+x,ICZ+h,*uv


SHOW_W, SHOW_D, SHOW_H = 3.252, .598, 2.573


def exhibit(x,y,h,*uv):
    return -21.34-y,-5.57+x,4.8+h,*uv


BASE = 'https://lib.nju.edu.cn/images/xianlin/'
INTERIORS = {
    'mezzanine': dict(
        size=[1000,750], url=BASE+'DSCF0795.JPG',
        guess=[28.1,30.41,10.90,2.698,-.363,-.035,28.],
        weights=[0.,135.,46.,0.,0.,28.,6.],
        controls=[(35.2,25.8,4.8,126,607), (35.2,17.3,4.8,478,384),
                  (26.7,17.3,4.8,921,488), (35.2,8.8,4.8,617,295),
                  (35.2,8.8,8.35,621,191), (35.2,8.8,9.83,627,135),
                  (43.3,8.8,8.35,400,167), (43.3,9.,4.8,414,271)],
        check=dict(column_soffit=(26.7,8.8,8.35,935,216), rear_case=(*cases.centres()[4],cases.FLOOR+cases.HEIGHT,761,282),
                   desk_end=(39.38,8.52,5.73,523,269))),
    'lending': dict(
        size=[1000,750], url=BASE+'P9020226.JPG',
        guess=[42.5,7.12,6.45,-.755,.055,-.044,27.],
        weights=[0.,19.,35.,0.,0.,22.,4.],
        controls=[(26.7,17.3,13.27,310,118), (26.7,17.3,4.8,288,472),
                  (26.7,25.8,13.27,555,208), (26.7,25.8,4.8,540,470),
                  (35.2,17.3,4.8,606,516),
                  (35.2,25.8,13.27,837,155), (35.2,25.8,4.8,827,486),
                  (18.2,17.3,13.27,149,177), (18.2,17.3,4.8,133,447),
                  (18.2,25.8,13.27,376,235), (18.2,25.8,4.8,362,452),
                  (39.38,8.52,5.73,15,555), (41.03,8.52,5.73,329,708)],
        check=dict(column_s=(9.7,17.3,13.27,59,219), column_n=(9.7,25.8,13.27,262,261),
                   return_inner=(40.24,9.015,5.73,315,583), return_end=(41.03,9.015,5.73,547,684))),
    'reference': dict(
        size=[1000,669],url=BASE+'DSC_9214.JPG',
        guess=[RX-1.73,RY-2.82,RZ+1.47,.628,.012,.026,27.],
        weights=[0.,0.,34.,0.,0.,123.,6.],
        controls=[study(0,0,DESK_TOP,448,504),study(DESK_WIDTH,0,DESK_TOP,762,449),
                  study(0,DESK_DEPTH,DESK_TOP,341,471),study(DESK_WIDTH,DESK_DEPTH,DESK_TOP,614,429),
                  study(.064,DESK_DEPTH-.064,0,347,618),
                  study(0,3.69,DESK_TOP,212,437),study(0,3.69+DESK_DEPTH,DESK_TOP,172,424),
                  study(9.1,PILLARS[0],3.9,638,215),study(9.1,PILLARS[1],3.9,361,271)],
        check=dict(next_column=study(9.1,PILLARS[2],3.9,240,284),
                   seat=study(.343,-.524,.937,592,473),slit=study(10.24,7.23,3.616,683,232))),
    'commons': dict(
        size=[1000,750],url=BASE+'DSCF0787.JPG',
        guess=[*commons(5.64,-14.34,1.488),-pi/2-.299,-.127,-.038,28.8],
        weights=[0.,0.,24.,0.,0.,51.,5.],
        controls=[commons(-6.44+j*1.296,-.058,2.017,u,v) for j,(u,v) in enumerate([
            (174,235),(216,236),(266,236),(320,239),(375,240),(439,241),
            (508,242),(575,245),(653,247),(736,250),(825,252),(918,255)])]
            +[commons(8.75,0.,3.708,970,154),commons(8.75,0.,0.,945,358)],
        check=dict(leaf=commons(5.56,-12.57,1.063,658,486),
                   front=commons(5.56,-12.57,.755,657,617))),
    'archive': dict(
        size=[1000,669],url=BASE+'DSC_9222.JPG',
        guess=[*exhibit(-1.845,-2.80,1.54),.574-pi/2,0.,-.026,27.85],
        weights=[0.,0.,21.,0.,0.,28.,5.],
        controls=[exhibit(0,0,SHOW_H,518,105),exhibit(SHOW_W,0,SHOW_H,922,192),
                  exhibit(SHOW_W,0,0,916,572),exhibit(0,SHOW_D,SHOW_H,443,114),
                  exhibit(0,SHOW_D,0,429,654),exhibit(0,0,0,498,681)],
        check=dict(title=exhibit(1.959,-.008,2.306,798,207),
                   far_end=exhibit(3.014,-.008,2.155,899,246))),
    'journals': dict(
        size=[1000,669],url=BASE+'DSC_9224.JPG',
        guess=[PX+2.,PY-6.12,PZ+1.36,-.774,-.015,-.02,27.],
        weights=[0.,0.,20.,0.,0.,4.,5.],
        controls=rack(0,[(831,295),(920,295),(912,516),(828,502)])
                 +rack(1,[(668,296),(731,296),(727,484),(667,474)])
                 +rack(2,[(550,298),(601,298)])+rack(3,[(456,299),(496,299)]),
        check=dict(last_left=rack(4,[(382,299)])[0],last_right=rack(4,[(382,299),(412,299)])[1],
                   seat=(PX-1.04,PY-3.784,PZ+.413,398,517))),
    'stack_k': dict(
        size=[1000,669], url=BASE+'DSC_8006.JPG',
        guess=[KX-1.19,KY-3.3,KZ+1.385,.495,-.052,-.028,27.],
        weights=[0.,0.,3.,0.,0.,20.,12.],
        controls=row(0)+row(1)+row(2),
        check=dict(last_top=row(3)[0],last_foot=row(3)[2],
                   marker=(KX-.193,KY-.879,KZ+1.206,419,342)))
}


def feature_cameras():
    from plan import xyz
    return {name: dict(eye=xyz(*eye), aim=xyz(*aim), sensor=36, lens=lens)
            for name,eye,aim,lens in (
                ('periodicals', (PX+.57,PY-2.21,PZ+1.28),(PX-.4,PY,PZ+1.19),33.),
                ('stair_west', (-21.22,-42.85,1.319),(-10.,-20.,11.82),22.6),
                ('landing', (-6.62,-14.68,6.39),(-2.81,-9.78,6.84),24.),
                ('hall', (10.8,12.66,6.43),(35.3,18.2,7.64),22.),
                ('help', (36.3,13.18,6.36),(39.73,16.03,5.97),28.),
                ('spines', (-39.54,51.36,10.43),(-38.77,52.84,10.5),32.),
                ('arcade', (23.19,7.63,10.96),(33.56,16.26,6.0),24.),
                ('foyer', (65.8,21.35,1.54),(62.8,23.58,1.96),22.),
                ('fins', (24.76,-28.82,2.03),(36.6,-17.25,9.08),27.),
                ('courtyard', (-6.26,13.43,1.69),(-1.84,28.13,9.43),23.))}
