"""Tianshu, the two-sided portico and the eastern gate.

X,Y below are east-wing coordinates in metres. See survey/portal.py for
photo stations, withheld outlines and the gate axis on the two floor plans.
Elements behind the glass, section heights and most finishes are inferred.
"""
from math import cos, sin, pi

from geometry import rect
from facade import glazed
import signs

Y = 57.
EAST = -20.3
WEST = -46.4
PITCH = 2.12
ROOF = 23.17
SILL = 12.12
DECK = 10.89
LOW = 5.21
IX = -30.22
SPAN = 14*PITCH


def forecourt(s, park):
    p = s.east('east_forecourt', '东门 | 羲和广场和礼仪草坪')
    p.slab('walk', -53, 6, 43, 107, -.183, -.011)
    p.slab('lawn', -8.62, 24.16, 14.13, 89.84, -.061, .006)
    p.slab('step', -73., Y-4., -8.61, Y+4., -.117, .006)
    for k in (-1, 1):
        y = Y+k*35.77
        p.box('fern', 8.45, y, .002, 34.1, 4.36, .081)
        p.box('limestone', 8.45, y+2.26*k, .075, 34.24, .19, .263)
        for i in range(6):
            x = -5.92+5.76*i
            p.box('stone', x, y, .082, 2.01, 2.01, .164)
            p.box('earth', x, y, .174, 1.79, 1.79, .052)
            park.local(p, 'tree', x, y, .18, .86*i+k, k=.82, conf=i%3, mode='spec')
            for j in range(3):
                park.local(p, 'shrub', x-2.14+1.74*j, y-k*1.59, .041,
                           .54*j+k, k=.9, conf=(i+j)%3)
        for j in range(4):
            y = Y+k*(13.23+j*5.91)
            park.local(p, 'light', -9.06, y, -.01, pi*.5)
    # Water, coping and stone base terminate independently, with a clear
    # sightline along the long edges to the raised motto on the far side.
    p.slab('slate', 13.68, 36.8, 26.14, 77.2, -.13, .055)
    p.slab('pond', 13.83, 36.97, 25.99, 77.03, .058, .108)
    p.path('charcoal', rect(19.91, Y, 12.31, 40.24), .14, .13, .117, closed=True)
    for k in (-1, 1):
        p.box('iron', 19.94, Y+20.42*k, .004, 12.58, .148, .069)
        for j in range(60):
            p.box('alum', 13.78+j*.21, Y+20.42*k, .041, .026, .148, .015)
    for j in range(6):
        park.local(p, 'bike', -11.45, 21.63+.91*j, -.011, .27)
    for j in range(6):
        park.local(p, 'human', 4.1+3.98*j, 30.22+.46*sin(3.7*j), -.01, .13, conf=j)
    s.avoid(p, rect(4., Y, 78, 98))
    signs.waterline(s, Y)


def guardhouses(s, park):
    p = s.east('east_gate', '东门 | 门岗与分车岛', tags=(44,))
    p.slab('step', 28., 34., 61.2, 80., -.191, .008)
    p.slab('step', 45.4, Y-10., 71.7, Y+10., -.16, .04)
    p.slab('lawn', 36.87, Y-4.48, 58.76, Y+4.48, .039, .094)
    p.slab('stone', 36.63, Y-4.72, 58.94, Y+4.72, -.01, .075)
    for side in (-1, 1):
        y = Y+side*12.39
        # Two opposing glazed control rooms with a brick return at the back.
        p.box('base', 42.6, y, .077, 12.28, 5.61, .181)
        p.box('box', 42.6, y, .203, 11.89, 5.23, .127)
        p.box('stone', 42.6, y, .24, 9.04, 4.62, .229)
        p.box('roof', 42.6, y, 3.83, 9.42, 4.84, .237)
        p.box('tar', 42.6, y, 4.013, 9.11, 4.59, .146)
        for k in (-1, 1):
            glazed(p, (38.3, y+2.13*k), (46.9, y+2.13*k), .33, 3.72,
                   1.46, 'jade', 'charcoal', cross=1)
            for i in range(6):
                p.box('lightbrick', 38.57+i*.797, y+2.19*k, 2.096,
                      .33, .581, 3.57)
            glazed(p, (42.6+k*4.3, y-2.12), (42.6+k*4.3, y+2.12), .34, 3.81,
                   1.43, 'graphite', 'anodized', cross=1)
        for i in range(5):
            park.local(p, 'shrub', 37.45, y-1.76+.88*i, .23, 2*i, k=.62, conf=i)
        lane = Y+side*7.23
        p.box('grey_tile', 46.28, lane, .017, 21.1, 4.78, .055)
        for j in (-1, 1):
            p.box('line', 46.19, lane+j*2.28, .048, 20.48, .086, .011)
        p.box('charcoal', 46.68, lane+side*2.08, .67, .46, .36, 1.31)
        p.box('pearl', 46.68, lane, 1.086, .069, 4.1, .098)
        for j in range(6):
            p.box('scarlet', 46.72, lane-1.72+.64*j, 1.086, .035, .21, .101)
        # Accessible pedestrian lane on the outside of each booth.
        for j in range(5):
            t = y+side*(3.31+1.35*j)
            p.cylinder('iron', 41., t, .008, .686, .114, 10)
            p.cylinder('alum', 41., t, .57, .647, .123, 10)
        for x in (38.4, 48.31):
            park.local(p, 'tree', x, y+side*8.56, .004, side, k=.81, mode='spec')
    signs.boulder(s, Y)
    s.avoid(p, rect(48., Y, 39.2, 45.))


def arcades(s, park):
    p = s.east('east_arcade', '天枢楼 | 青砖列柱与检修天窗')
    for side in (-1, 1):
        # South and north service passages. The outer pier line is continuous
        # with the footways to the neighbouring wings.
        yc = Y+side*43.86
        # A29 and the frontal image G08 show a footpath south of the pond.
        # The single low gallery stops at the return to the high colonnade.
        length=81.11 if side>0 else 33.16
        cx=-52.725+length*.5
        p.box('roof', cx, yc, 5.03, length, 5.06, .38)
        p.box('pearl', cx, yc, 4.784, length-.25, 4.86, .148)
        p.box('slate', cx, yc, 5.31, length+.18, 5.1, .245)
        for j in range(19 if side>0 else 8):
            x = -52.1+4.44*j
            for k in (-1, 1):
                p.box('bluebrick', x, yc+2.11*k, 2.366, .566, .854, 4.79)
                p.box('limestone', x, yc+2.11*k, .185, .62, .9, .431)
        # Flat metal soffit and a line of roof lights along the rear wall.
        ym = Y+side*27.24
        p.box('anodized', -19.56, ym, 9.61, 5.19, 29.47, .155)
        p.box('tar', -19.56, ym, 9.79, 5.39, 29.54, .23)
        p.box('iron', -16.85, ym, 9.81, .129, 29.65, .357)
        p.box('pearl', -16.759, ym, 9.83, .068, 29.69, .218)
        p.box('slate', -23.88, ym, 9.78, 1.49, 29.66, .46)
        p.box('clear', -22.68, ym, 9.73, 1.03, 29.52, .063)
        for j in range(14):
            y = Y+side*(12.76+2.21*j)
            p.box('steel', -22.68, y, 9.733, 1.26, .126, .331)
            p.box('iron', -19.58, y, 9.52, 4.98, .029, .044)
            if j%2 == 0:
                p.box('light', -20.54, y+.31, 9.52, 1.92, .063, .02)
        for j in range(7):
            y = Y+side*(12.95+4.44*j)
            # Brick blades sit on a stone foot with a vermilion reveal.
            for x in ((-17.65, -52.07) if j >= 2 else (-17.65,)):
                p.box('lightbrick', x, y, 5.049, 1.49, 1.054, 9.132)
                p.box('limestone', x, y, .307, 1.56, 1.1, .649)
                p.box('vermilion', x, y, .648, 1.58, 1.124, .047)
                for k in (-1, 1):
                    p.box('scarlet', x+k*.759, y-side*.282, 8.989, .054, .128, 1.03)
        p.box('fern', -22.041, ym, .081, 1.31, 27.31, .171)
        p.box('box', -21.887, ym, .222, .66, 26.74, .247)
        for j in range(12):
            park.local(p, 'shrub', -22.11, Y+side*(15.04+2.12*j), .114,
                       2.2*j, k=.55, conf=j%4, mode='spec')
        p.box('walk', -19.936, ym, -.019, 2.94, 29.61, .062)
        p.box('roof', -49.17, ym, 9.72, 7.86, 29.62, .381)
        p.box('base', -53.08, ym, 9.72, .136, 29.64, .441)
        for j in range(3):
            park.local(p, 'human', -15.55+.92*sin(j*3.4), Y+side*(16.2+9.78*j),
                       -.011, .69+side*j, conf=j)
    # Inset central bay. The edge folds back towards the foyer, matching
    # the underside visible between the innermost piers.
    p.slab('iron', -24.62, Y-12.59, -20.64, Y+12.59, 9.03, 9.43)
    p.box('alum', -20.576, Y, 9.23, .188, 24.73, .241)
    for i in (-1, 1):
        p.wall('iron', (-20.66, Y+12.56*i), (-16.8, Y+12.56*i), 9.03, 9.91, .175)
        p.wall('pearl', (-20.63, Y+12.56*i), (-16.8, Y+12.56*i), 9.39, 9.75, .21)
    # Deep returns leave the exact centre open between the two courts.
    for side in (-1, 1):
        p.box('coalbrick', -25.1, Y+side*9.882, 4.544, 4.51, 5.91, 9.14)
        p.box('bluebrick', -23.76, Y+side*9.072, 4.433, 2.02, 3.916, 8.89)
        p.box('vermilion', -31.05, Y+side*9.19, 2.43, 7.41, 1.23, 4.96)
    p.box('slate', -33.53, Y, 8.549, 17.97, 26.41, .43)
    p.box('steel', -34.3, Y, 8.762, 16.8, 26.41, .082)
    for j in range(14):
        p.box('alum', -24.91-j*1.18, Y, 8.296, .115, 14.14, .178)
    for j in (-1, 1):
        p.box('light', -33.6, Y+5.68*j, 8.183, 16.41, .083, .054)
    glazed(p, (-23., Y-13.22), (-23., Y+13.22), 8.69, SILL,
           2., 'sky', 'anodized', cross=1, splits=13)
    p.slab('step', -49., Y-6.5, -8.71, Y+6.5, -.079, .018)
    s.avoid(p, rect(-34., Y, 42.1, 91.7))


def west_garden(s, park):
    p = s.east('gate_garden', '天枢楼 | 西侧雨棚与中庭')
    p.slab('walk', -74., 15.5, -46.9, 97., -.175, -.049)
    p.slab('step', -75.9, Y-5.36, -48.85, Y+5.36, -.107, .002)
    p.slab('fern', -72.3, Y-2.75, -56.7, Y+2.75, .003, .058)
    p.slab('slate', -53.84, Y-22.22, -39.84, Y+22.22, 4.43, 5.11)
    p.slab('base', -53.93, Y-22.3, -39.73, Y+22.3, 5.11, 5.263)
    p.box('limestone', -53.957, Y, 4.856, .129, 44.61, .884)
    p.box('steel', -54.02, Y, 5.32, .12, 44.61, .099)
    for j in range(13):
        p.box('iron', -46.9, Y+(j-6)*3.52, 4.422, 13.4, .019, .053)
    for side in (-1, 1):
        p.box('lawn', -61.01, Y+side*22.01, -.023, 22.1, 33.3, .088)
        p.box('walk', -50.1, Y+side*10.83, -.012, 13.1, 12.94, .078)
        p.box('lightbrick', -50.53, Y+side*15.79, 2.23, 5.63, 5.85, 4.3)
        p.box('sand', -50.53, Y+side*15.79, .247, 5.73, 5.97, .558)
        p.box('vermilion', -50.53, Y+side*15.79, 4.402, 5.75, 5.968, .057)
        p.box('scarlet', -44.04, Y+side*10.31, 3.147, 5.14, 4.77, 6.387)
        p.box('vermilion', -40.93, Y+side*9.21, 4.31, 5.27, 5.59, 8.67)
        p.box('lawn', -48.13, Y+side*15.4, 5.306, 8.13, 13.39, .121)
        p.rail((-53.62, Y+side*12.09, 5.276), (-53.62, Y+side*22.14, 5.276),
               h=1.13, glass=True)
        p.rail((-53.62, Y+side*22.14, 5.276), (-46.05, Y+side*22.14, 5.276),
               h=1.13, glass=True)
        # Paired raised circular tree beds below the opening in the canopy.
        x, y = -54.91, Y+side*7.02
        p.cylinder('limestone', x, y, -.03, .38, 1.965, 32)
        p.cylinder('earth', x, y, .379, .398, 1.81, 32)
        park.local(p, 'tree', x, y, .392, side, k=.946, conf=1, mode='spec')
        for i in range(6):
            x = -70.03+i*2.31
            park.local(p, 'shrub', x, Y+side*2.04, .046, .83*i, k=.492, conf=(i+1)%5)
        for j in range(5):
            park.local(p, 'tree', -64.11-3.1*sin(j), Y+side*(25.96+3.18*j),
                       .018, .42*j, k=.822, conf=j, mode=0)
    for j in range(9):
        park.local(p, 'shrub', -71.39+j*1.69, Y+.72*sin(j*2.31), .049, 1.4*j,
                   k=.649, conf=(j+3)%5, mode='spec')
    glazed(p, (-44.08, Y-13.15), (-44.08, Y+13.15), 6.31, 12.41,
           2.12, 'sky', 'anodized', cross=2)
    p.box('iron', -44.15, Y, 6.21, .72, 25.28, .36)
    # A full-depth return over the driveway carries the sill of the glazing.
    p.slab('steel', -44.19, Y-12.9, -40.98, Y+12.9, 5.08, 6.32)
    for j in range(15):
        p.box('iron', -44.31, Y-12.63+j*1.81, 9.43, .157, .06, 6.13)
    p.box('anodized', -41., Y, 5.782, 4.51, 25.11, .87)
    p.slab('walk', -47.99, Y-13.07, -37., Y+13.07, -.11, .034)
    s.avoid(p, rect(-58., Y, 30., 83.))


def folds(s):
    wall = s.east('tianshu_pleats', '天枢楼 | 双面折板幕墙')
    f = s.east('tianshu_fins', '天枢楼 | 百叶、侧肋与底部折边', tags=(9,))
    # 28 complete folds. The open end of each V is closed at roof and sill.
    # On the western side only the central teeth are glazed.
    for side, x in ((1, EAST), (-1, WEST)):
        root = x-side*1.51
        for j in range(28):
            a = (root, Y-SPAN+j*PITCH)
            b = (x, a[1]+PITCH*.5)
            c = (root, a[1]+PITCH)
            use = side == 1 or 12 <= j < 16
            for k, (start, end) in enumerate(((a, b), (b, c))):
                if use:
                    pane = ('vision', 'ink')[k]
                    if 8 <= j < 20 and side == 1 and k == 0:
                        pane = 'clear'
                    if side == -1:
                        pane = 'vision' if (j+k)%3 else 'sky'
                    wall.wall(pane, start, end, SILL, ROOF-.063, .042)
                    for h in (SILL+.35, 14.93, 15.47, 20.92, 21.44):
                        f.wall('anodized', start, end, h, h+.055, .061)
                    if side == -1:
                        for h in (SILL+.19, 14.95, 17.61, 20.27):
                            f.beam('steel', (*start, h), (*end, h+1.29), .06)
                            f.beam('steel', (*end, h+1.29), (*start, h+2.58), .06)
                else:
                    mat = 'limestone' if k else 'alabaster'
                    wall.wall(mat, start, end, SILL, ROOF-.031, .094)
                    # Split into ceramic courses instead of a flat back panel.
                    for i in range(34):
                        h = SILL+.15+i*.321
                        f.wall('steel', start, end, h, h+.024, .112)
                    for h in (13.26, 16.49, 19.68):
                        f.wall('alum', start, end, h, h+.024, .114)
                f.box('anodized' if use else 'steel', *start, (SILL+ROOF)*.5,
                      .129, .085, ROOF-SILL+.061)
                f.wall('charcoal', start, end, ROOF-.072, ROOF+.018, .139)
                f.wall('iron', start, end, SILL-.086, SILL+.071, .151)
            f.prism('steel', (a, b, c), ROOF-.21, ROOF-.068)
            f.prism('anodized', (a, b, c), SILL-.069, SILL+.04)
            f.box('charcoal', root, b[1], 11.651, .311, .138, 1.474)
            f.beam('iron', (root, b[1], 11.27), (x, b[1], SILL), .108, .158)
        if side == -1:
            # The outer screen ends above the dark supporting brackets.
            f.box('graphite', root+.31, Y, 11.98, .14, SPAN*2, .72)
        f.box('charcoal', root, Y+SPAN, (SILL+ROOF)*.5, .13, .1, ROOF-SILL)
    for side in (-1, 1):
        y = Y+side*SPAN
        for a, b, sill in ((WEST+1.51, IX-3., SILL), (IX-3., IX+3., 14.54),
                           (IX+3., EAST-1.51, SILL)):
            glazed(wall, (a, y), (b, y), sill, ROOF-.02,
                   1.63, ('ink', 'vision', 'graphite'), 'anodized', cross=3)
        for j in range(15):
            x = WEST+1.51+(EAST-WEST-3.02)*j/14
            f.box('anodized', x, y+side*.086, 17.59, .105, .279, 11.09)
    # Glazed neck, lower than the overhanging ceramic screen on the west.
    for x in (WEST+2.63, EAST-2.67):
        glazed(wall, (x, Y-SPAN), (x, Y+SPAN), 9.69, SILL,
               PITCH, 'graphite', 'anodized', cross=0)


def chair(m, x, y, z, angle=0):
    m.box('oak', x, y, z+.466, .476, .471, .063, angle)
    dx, dy = -.203*sin(angle), .203*cos(angle)
    m.box('teak', x+dx, y+dy, z+.704, .45, .053, .352, angle)
    for a in (-1, 1):
        for b in (-1, 1):
            X = x+.188*(cos(angle)*a-sin(angle)*b)
            U = y+.188*(sin(angle)*a+cos(angle)*b)
            m.box('steel', X, U, z+.231, .041, .041, .468, angle)


def library(m, x, y, z, tall=False):
    for k in (-1, 1):
        chair(m, x-.68, y+.97*k, z, pi*(k < 0))
        chair(m, x+.68, y+.97*k, z, pi*(k < 0))
        m.box('anodized', x+k*1.12, y, z+.361, .112, 1.02, .723)
    m.box('oak', x, y, z+.75, 2.97, 1.29, .08)
    m.box('iron', x, y, z+.815, 2.98, .044, .061)
    m.box('paper', x-.68, y+.39, z+.816, .39, .25, .047, .145)
    m.box('rouge', x+.68, y-.32, z+.804, .29, .218, .024, -.19)
    if tall:
        m.box('light', x, y, z+3.17, 3.12, .11, .113)
        for k in (-1, 1):
            m.box('iron', x+k*1.22, y, z+5.876, .022, .022, 5.38)


def stair_points(side, level):
    """Treads on two straight approaches and a continuous half-round return."""
    off = 8 if level == 0 else 9
    y = Y+side*28.38
    cy = y+side*2.85
    path = [(IX+1.87, y+side*2.85*j/off, 1., 0.) for j in range(off)]
    for j in range(16):
        a = pi*j/16
        path.append((IX+1.87*cos(a), cy+side*1.87*sin(a), cos(a), side*sin(a)))
    path += [(IX-1.87, cy-side*2.85*j/off, -1., 0.) for j in range(off+1)]
    return path


def turn_stair(m, side):
    for level, (z, h) in enumerate(((.031, LOW), (LOW, DECK))):
        path = stair_points(side, level)
        for i, (a, b) in enumerate(zip(path, path[1:])):
            def at(q, r):
                x, y, u, v = q
                return x+r*u, y+r*v
            top = z+(h-z)*(i+1)/(len(path)-1)
            m.prism('alabaster', [at(a, -.78), at(a, .78), at(b, .78), at(b, -.78)],
                    top-.328, top)
            for edge in (-.573, .573):
                m.beam('base', (*at(a, edge), top-.367), (*at(b, edge), top-.367+(h-z)/(len(path)-1)), .142, .24)
            m.wall('steel', at(a, -.752), at(a, .752), top-.054, top-.018, .024)
            for k in (-1, 1):
                A, B = at(a, k*.758), at(b, k*.758)
                if i%2 == 0:
                    m.box('anodized', *A, top+.45, .045, .045, 1.16)
                m.beam('teak', (*A, top+.964), (*B, top+.964+(h-z)/(len(path)-1)), .071)
                for r in (.32, .66):
                    m.beam('iron', (*A, top+r), (*B, top+r+(h-z)/(len(path)-1)), .028)
    for z in (LOW, DECK):
        y = Y+side*28.38
        m.rail((IX-1.05, y, z), (IX+1.05, y, z), 1.09, glass=True)
        m.rail((IX-2.755, y+side*5.608, z), (IX+2.755, y+side*5.608, z), 1.1, glass=True)
        for k in (-1, 1):
            x = IX+k*2.755
            m.rail((x, y, z), (x, y+side*5.608, z), 1.1, glass=True)


def wing_floor(m, side, z):
    a, b, c, d = [Y+side*t for t in (13.61, 28.38, 34.01, 39.84)]
    for y, v in ((a, b), (c, d)):
        m.slab('step', -47.92, y, -22.94, v, z-.34, z)
    for x, u in ((-47.92, IX-2.709), (IX+2.709, -22.94)):
        m.slab('step', x, b, u, c, z-.34, z)


def returns(s, park):
    p = s.east('tianshu', '天枢楼 | 两翼与通高门厅')
    t = s.east('tianshu_return', '天枢楼 | 回旋梯井与玻璃梯罩', tags=(9,))
    m = s.east('tianshu_read', '天枢楼 | 共享桌、书架和室内照明', tags=(9,))
    for side in (-1, 1):
        a, b = Y+13.61*side, Y+39.84*side
        p.slab('step', -47.92, a, -22.94, b, -.147, .031)
        wing_floor(p, side, LOW)
        wing_floor(p, side, DECK)
        turn_stair(t, side)
        for z, top in ((.031, LOW-.34), (LOW, DECK-.34)):
            # A real gap and transom between the wings and the cross passage.
            for x, u in ((-47.92, -36.12), (-32.59, -22.94)):
                glazed(p, (x, a), (u, a), z, top, 1.4, 'clear', 'anodized', cross=1)
            glazed(p, (-36.12, a), (-32.59, a), z+2.69, top, 1.75, 'sky', 'iron')
            for x in (-36.1, -32.6):
                p.box('pearl', x, a, z+1.36, .131, .23, 2.72)
            glazed(p, (-47.91, a), (-47.91, b), z, top, 1.54, 'clear', 'anodized')
            glazed(p, (-22.97, b), (-22.97, a), z, top, 1.49, 'clear', 'anodized')
            glazed(p, (-47.91, b), (-22.97, b), z, top, 1.42, 'graphite', 'anodized')
            for d in (13.93, 22.31, 31.5, 39.49):
                for x in (-47.56, -39.81, -23.39):
                    p.box('lightbrick', x, Y+side*d, (z+top)*.5, .61, .67, top-z)
            # One side serves as a reading room, the other as a quiet study.
            for x in (-43.58, -30.19):
                for j in range(3):
                    y = Y+side*(16.22+4.52*j)
                    library(m, x, y, z)
                    m.box('light', x, y, top-.266, 3.78, .14, .123)
                    for k in (-1, 1):
                        m.box('steel', x+1.31*k, y, top-.13, .03, .03, .26)
            for i in range(2):
                x = -38.05+i*1.28
                y = Y+side*32.08
                for j in range(5):
                    m.box('oak', x, y, z+.166+j*.417, .463, 7.7, .057)
                for j in range(5):
                    m.box('teak', x, y-3.78+1.89*j, z+.977, .459, .063, 1.91)
                for j in range(16):
                    m.box(('denim', 'ink', 'rouge', 'paper')[j%4],
                          x, y-3.33+j*.43, z+.34+(j%4)*.418, .292, .36, .292)
        # Light wells over the upper stair head interrupt the two end walls.
        y, v = Y+side*SPAN, Y+side*34.44
        for x in (IX-3., IX+3.):
            glazed(t, (x, y), (x, v), DECK, 14.48, 1.56, 'clear', 'charcoal')
        glazed(t, (IX-3., v), (IX+3., v), DECK, 14.48, 1.39, 'clear', 'charcoal')
        t.slab('steel', IX-3.06, v, IX+3.06, y, 14.48, 14.691)
        for x in (-42.5, -26.24):
            p.box('moss', x, Y+side*34.94, DECK+.071, 5.26 if x < -34 else 1.39, 9.5, .155)
        for j in range(5):
            u = Y+side*(30.86+j*1.68)
            p.box('alum', -42.12, u, 11.49, 4.06, 1.48, .945)
            for k in (-1, 1):
                p.cylinder('anodized', -42.12+1.07*k, u, 11.93, 12.041, .624, 16)
        # Clear walk on both sides of the narrow passages at grade.
        for i in range(2):
            park.local(m, 'seated', -43.63+.68*(1-2*i), Y+side*17.12,
                       .031, pi*(side>0), conf=i)
    # The suspended room bridges the open path. Leave both stair throats clear.
    p.slab('step', -47.91, Y-13.61, -22.94, Y+13.61, DECK-.39, DECK)
    p.slab('roof', WEST+1.4, Y-SPAN-.07, EAST-1.39, Y+SPAN+.07, ROOF-.381, ROOF-.098)
    p.slab('tar', WEST+1.53, Y-SPAN+.06, EAST-1.52, Y+SPAN-.06, ROOF-.108, ROOF-.07)
    for x in (WEST+1.52, EAST-1.52):
        p.box('slate', x, Y, ROOF-.085, .169, 2*SPAN, .28)
    for j in range(-6, 7):
        y = Y+2*PITCH*j
        for x in (-42.67, -24.22):
            p.box('pearl', x, y, 16.84, .287, .274, 12.02)
        p.box('anodized', -33.55, y, ROOF-.556, 20.24, .19, .58)
        p.box('steel', -33.55, y, 21.49, 20.24, .129, .129)
        for k in range(10):
            x = -43.61+k*2.01
            p.beam('steel', (x, y, 21.49), (x+1.016, y, 22.69), .114)
            p.beam('steel', (x+1.016, y, 22.69), (x+2.01, y, 21.49), .114)
    for j in range(-4, 5):
        for x in (-39.95, -27.02):
            library(m, x, Y+j*4.91, DECK, tall=True)
    for j in range(-2, 3):
        x = -33.23
        y = Y+j*8.62
        m.cylinder('base', x, y, DECK, DECK+.411, 1.48, 24)
        m.cylinder('oak', x, y, DECK+.411, DECK+.48, 1.52, 24)
        m.cylinder('alabaster', x, y, DECK+.48, DECK+.69, .857, 22)
        m.cylinder('earth', x, y, DECK+.69, DECK+.735, .79, 22)
        park.local(m, 'tree', x, y, DECK+.732, j*.652, k=.59, conf=j+2, mode='sapling')
    s.avoid(p, rect(-34.8, Y, 28.42, 80.))


def build(s, park):
    forecourt(s, park)
    guardhouses(s, park)
    arcades(s, park)
    west_garden(s, park)
    folds(s)
    returns(s, park)
    s.meta['forecourt'] = dict(axis=Y, east_pleat=EAST, west_pleat=WEST, pitch=PITCH,
                               count=28, sill=SILL, roof=ROOF, pool=[13.83, 36.97, 25.99, 77.03])
