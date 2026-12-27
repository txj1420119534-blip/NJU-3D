"""Two metric 400 m studies with the different infield treatment seen in the NJU panoramas."""
from math import tau, pi, acos, sin, cos
import shapely as sh

from mesh import Mesh
from fittings import arc, stripe, perimeter, soccer_goal, dugout, wear, fence

R = 36.50
LANE = 1.22
STRAIGHT = (400-tau*(R+.30))/2
H = STRAIGHT/2
OUTER = R+8*LANE


def capsule(r):
    return sh.LineString([(0, -H), (0, H)]).buffer(r, quad_segs=56)


def football(m, w, length, tag, alternate, small=False):
    # Ground beyond the sidelines and the longitudinal mowing stripes.
    m.box(tag, 0, 0, -.003, w+2.11, length+5.46, .006)
    strips = 15 if not small else 9
    for i in range(1, strips, 2):
        m.box(alternate, 0, ((i+.5)/strips-.5)*length, .001, w, length/strips, .003)
    paint = .114 if not small else .096
    perimeter(m, w, length, d=paint)
    stripe(m, 'chalk', (-w/2, 0), (w/2, 0), paint)
    arc(m, 0, 0, 9.15 if not small else 6., w=paint, n=94)
    m.tube('chalk', (0, 0, .01), (0, 0, .014), .173, n=16)
    k = 1 if not small else .62
    for sign in (-1, 1):
        g = Mesh((0, sign*length/2, 180 if sign == 1 else 0))
        for d, width in ((16.5*k, 40.32*k), (5.5*k, 18.32*k)):
            for side in (-1, 1):
                stripe(g, 'chalk', (side*width/2, .058), (side*width/2, d), paint)
            stripe(g, 'chalk', (-width/2-paint/2, d), (width/2+paint/2, d), paint, .011)
        a = acos(5.5/9.15)
        arc(g, 0, 11*k, 9.15*k, pi/2-a, pi/2+a, w=paint, n=88)
        g.tube('chalk', (0, 11*k, .01), (0, 11*k, .014), .127, n=14)
        for side in (-1, 1):
            x = w*side/2
            angle = 0 if side < 0 else pi/2
            arc(g, x, 0, k, angle, angle+pi/2, w=paint, n=48)
            g.tube('post', (x, 0, .01), (x, 0, 1.538), .019, n=6)
            # A light tapered corner pennant.
            g.box('paint_cf4733', x+.134, .011, 1.311, .263, .013, .224, 5,
                  lean=(.034, 0), taper=(1.25, 1))
        if small:
            soccer_goal(g, 5., 2., 1.51)
        else:
            soccer_goal(g)
        wear(g, 0, 3.2, 12, 6, 53, 70+sign, ('turf_alt', 'turf', 'court_dark'), .005)
        m.merge(g)


DIGITS = ('', 'bc', 'abged', 'abgcd', 'fgbc', 'afgcd', 'afgecd', 'abc', 'abcdefg')
SEGMENTS = {
    'a': ((-.19, .41), (.19, .41)), 'g': ((-.19, 0), (.19, 0)),
    'd': ((-.19, -.41), (.19, -.41)),
    'b': ((.19, .41), (.19, 0)), 'c': ((.19, 0), (.19, -.41)),
    'f': ((-.19, .41), (-.19, 0)), 'e': ((-.19, 0), (-.19, -.41)),
}


def numbering(m, n, x, y, angle):
    st = Mesh((x, y, angle))
    for j, key in enumerate(DIGITS[n]):
        u, v = SEGMENTS[key]
        stripe(st, 'chalk', u, v, .102, .011+j*.0006)
    m.merge(st)


def start_marks(m):
    # Anti-clockwise direction, finish at the southwest tangent. Stagger
    # each start against its own measurement line, including the first 10 cm.
    for n in range(8):
        centre = R+(n+.5)*LANE
        x = -centre
        numbering(m, n+1, x, -H+1.54, 180)
        numbering(m, n+1, x, 100-H+1.5, 180)
        r = R+n*LANE+(.3 if n == 0 else .2)
        angle = pi+tau*(r-(R+.3))/r
        if n:
            part = Mesh((centre*cos(angle), -H+centre*sin(angle), angle*180/pi))
            part.box('chalk', 0, 0, .011, LANE-.02, .056, .002)
            part.box('yellow', 0, -.383, .01, .074, .38, .002)
            m.merge(part)
        for sign in (-1, 1):
            m.box('chalk', sign*centre, 0, .009, LANE, .046, .002)
            for j in range(10):
                m.box('yellow' if j%3 else 'chalk', sign*centre+.31, -37+j*8, .009,
                      .196, .054, .002)
    for y in (-H, 100-H, 110-H):
        m.box('chalk', -R-4*LANE, y, .012, 8*LANE, .055, .002)


def course(m):
    m.horizontal('track_dark', capsule(OUTER+.337), -.001, bottom=-.028)
    # Straightaways and a west sprint extension long enough for hurdles.
    for s in (-1, 1):
        m.box('track', s*(R+4*LANE), 0, -.031, LANE*8+.64, 136.64 if s == -1 else 123.11, .031)
        m.box('track', s*40.5, 0, -.006, 8.28, STRAIGHT, .008)
    for j in range(8):
        r = R+LANE*(j+.5)
        tag = 'track' if j%3 else 'rub_98483d'
        for s in (-1, 1):
            m.box(tag, s*r, 0, -.004, LANE, STRAIGHT, .01)
            a = 0 if s == 1 else pi
            arc(m, 0, s*H, r, a, a+pi, tag, w=LANE, z=-.005, depth=.011, n=224)
        for sign in (-1, 1):
            # Leave the curved lanes on top of the west sprint extension.
            length = 68.26-H
            m.box(tag, -r, sign*(H+length/2), -.007, LANE, length, .01)
    for j in range(9):
        r = R+j*LANE
        for s in (-1, 1):
            a = 0 if s == 1 else pi
            m.box('chalk', s*r, 0, .009, .052, 136.409 if s == -1 else STRAIGHT, .002)
            arc(m, 0, s*H, r, a, a+pi, w=.052, n=240)
    start_marks(m)
    m.horizontal('track', capsule(R-.049), -.0003, bottom=-.007)
    # Infield kerb with regular slots for stormwater.
    for s in (-1, 1):
        a = 0 if s == 1 else pi
        radius = R-.173
        m.box('alum', s*radius, 0, .001, .139, STRAIGHT, .019)
        arc(m, 0, s*H, radius, a, a+pi, 'alum', w=.139, z=.001, depth=.019, n=224)
        for i in range(96):
            m.box('channel', s*radius, (i+.5)*STRAIGHT/96-H, .021, .067, .324, .009)
        for i in range(128):
            t = a+(i+.5)*pi/128
            m.box('channel', radius*cos(t), s*H+radius*sin(t), .021,
                  .061, .324, .009, t*180/pi)


def throwing(m):
    # The north end of Weihua has two grass sectors and concrete circles.
    for s in (-1, 1):
        p = Mesh((s*23.9, 56.81, 0 if s < 0 else 180))
        p.tube('cement', (0, 0, .003), (0, 0, .024), 1.217, n=40)
        arc(p, 0, 0, 1.0675, tag='white', z=.024, depth=.013, n=40)
        arc(p, 0, 0, 1.106, -.55, .55, 'white', w=.093, z=.031, depth=.089, n=32)
        pts = [(1.31, 0)]+[(19.81*cos(i*.03032), -s*19.81*sin(i*.03032)) for i in range(21)]
        p.horizontal('field', sh.Polygon(pts).buffer(.12), .006, bottom=.002)
        for a in (0, -s*.6064):
            stripe(p, 'chalk', (1.31, 0), (19.81*cos(a), 19.81*sin(a)), .038, .008)
        m.merge(p)


def stadium(m, north):
    course(m)
    football(m, 66.8 if north else 67.16, 102.72 if north else 102.9,
             'turf' if north else 'court', 'turf_alt' if north else 'rub_48715f')
    for s in (-1, 1):
        for y in (-24., 24.):
            g = Mesh((s*33.48, y, s*90))
            soccer_goal(g, 3.11, 1.61, 1.187)
            m.merge(g)
    for y in (-18, 18):
        unit = Mesh((-49.24 if north else -51.33, y, -90))
        dugout(unit, 6.41, 'court_blue' if north else 'ice')
        m.merge(unit)
    for y in (-42, 42):
        # Run-up and rectangular sand pits outside the east straight.
        m.box('track', 48.49, y*.67, -.014, 1.36, 34.4, .018)
        for dx in (-.641, .641):
            m.box('chalk', 48.49+dx, y*.67, .006, .051, 34.4, .003)
        m.box('chalk', 48.49, y*.916, .007, 1.27, .213, .003)
        m.box('border', 48.49, y*1.194, -.021, 3.051, 9.1, .026)
        m.box('sand', 48.49, y*1.194, .005, 2.83, 8.91, .004)
    rail = Mesh((51.38, 0, 90))
    fence(rail, 94.81, height=1.18, entrances=(-32, 0, 32), mesh_size=.191)
    m.merge(rail)
    if north:
        for side in (-1, 1):
            arc(m, 0, side*62.16, 1.0675, tag='white', z=.003, depth=.007, n=48)
    else:
        throwing(m)
    m.box('court_blue', 0, -66.89, .008, 8.02, 3.49, .701)
    m.box('paint_3867a4', 0, -66.87, .71, 8.03, 3.53, .107)
    for s in (-1, 1):
        m.tube('alum', (s*4.27, -67.21, .009), (s*4.27, -67.21, 2.91), .049)
    m.bar('white', (-4.27, -67.21, 1.92), (4.27, -67.21, 1.92), .036)
