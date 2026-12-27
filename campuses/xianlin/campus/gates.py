"""Xianlin gate assemblies and the two historic stones, in the shared survey frame."""
from math import cos, sin, pi, radians, tau
from pathlib import Path
import random
import sys

import numpy as np
import shapely as sh

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ground import Site, SOUTH, WEST, EAST, parser, read, rect
from mesh import Mesh, pose, xy, script


def light(m, x, y, z, sign=1):
    """Folded safety-lamp bracket and diffusing tube."""
    m.tube('post', (x, y, z), (x, y, z+6.32), .091, .056, 10)
    m.tube('steel', (x, y, z), (x, y, z+.4), .135, .132)
    m.bar('post', (x, y, z+6.08), (x+1.4*sign, y, z+6.08), .063, .072)
    m.bar('post', (x, y, z+5.86), (x+.51*sign, y, z+6.08), .036)
    m.box('post', x+sign*1.44, y, z+5.98, .63, .29, .128, taper=(.82, .91))
    m.box('bulb', x+sign*1.44, y, z+5.945, .55, .228, .05)


def entrance(m, x, y, direction, wide, back=False):
    """Vehicle counter, numbered stripes on a raised boom, loop and speed bump."""
    sign = 1 if direction else -1
    offset = sign*(wide/2-.18)
    roll = -1. if back else 1.
    x0 = x + offset
    m.box('paint', x0, y, -.22, .48, 1.02, .32, taper=(.9, .9))
    m.box('ochre', x0, y, .08, .34, .43, .91)
    m.box('rubber', x0, y-.14*roll, .7, .358, .21, .24)
    m.box('steel', x0, y, .99, .365, .452, .061)
    m.box('signal', x0+.015, y-.261*roll, .76, .175, .02, .075)
    p = (x0-.19*sign, y, .91)
    q = (x0-.36*sign, y, .91+wide*.82)
    m.bar('paint', p, q, .068, .084)
    for i in range(5):
        h, dh = (i+.4)/5., .073
        a, b = np.array(p), np.array(q)
        m.bar('ruby', a+h*(b-a), a+(h+dh)*(b-a), .069, .086)
    x1 = x0-.04*sign
    m.tube('steel', (x1, y+roll*.34, .01), (x1, y+roll*.34, 1.19), .045, .037)
    m.box('rubber', x1, y+roll*.34, 1.185, .225, .179, .16)
    m.tube('glass', (x1, y+.25*roll, 1.26), (x1, y+.19*roll, 1.26), .054)
    n = round(wide/.22)
    for i in range(n):
        m.box(('caution', 'rubber')[i % 2], x+(i+.5-n/2)*(wide-.32)/n, y-roll*3.2,
              -.01, (wide-.32)/n-.008, .285, .055, taper=(.97, .65))


def wickets(m, x, y, n=4):
    for i in range(n):
        u = x+(i-(n-1)*.5)*.961
        m.box('alum', u, y, .006, .207, 1.24, .911)
        m.box('rubber', u, y, .917, .217, 1.25, .054)
        m.box('signal', u, y-.42, .973, .117, .168, .012)
        m.tube('steel', (u, y, .967), (u, y-.14, 1.28), .021)
        m.box('rubber', u, y-.157, 1.272, .16, .08, .155)
        if i+1 < n:
            m.box('ice', u+.274, y, .174, .315, .033, .52)
    m.box('navy', x, y, 2.62, n+1., 2.15, .178)
    for i in (-1, 1):
        for j in (-1, 1):
            m.tube('alum', (x+i*n*.53, y+j*.97, -.18), (x+i*n*.53, y+j*.97, 2.64), .05)
        m.poly('sky', [(x-(n+1)*.5, y, 3.11), (x-(n+1)*.5, y+i*1.085, 2.78),
                       (x+(n+1)*.5, y+i*1.085, 2.78), (x+(n+1)*.5, y, 3.11)])
        m.poly('sky', [(x+i*(n+1)*.5, y-1.085, 2.78), (x+i*(n+1)*.5, y+1.085, 2.78),
                       (x+i*(n+1)*.5, y, 3.11)])


def portal(m, x0, sign, scale, south=False):
    """Layered wings. Backlit milky clerestory behind two offset masonry blades."""
    length = 51.1 if south else 23.5
    x = lambda u: x0+sign*u
    h = 5.32*scale
    m.box('gate_wall', x(length*.5), .36, -.63, length, 1.18, h+.14)
    m.box('gate_wall', x(length*.5+.74), -1.06, -.63, length-1.56, .78, h-.53)
    m.box('gate_wall', x(length*.5+1.12), -1.96, -.63, length-2.25, .53, h-1.08)
    m.box('joint', x(length*.5+1.12), -1.935, h-1.718, length-2.18, .593, .059)
    m.box('gate_wall', x(length*.5+1.12), -1.935, h-1.659, length-2.18, .608, .104)
    for i in range(2, int(length)):
        m.box('reveal', x(i+.48), -2.228, 0, .014, .012, h-1.65)
    for layer in (.78, 1.58, 2.38, 3.18):
        if layer >= h-1.7:
            break
        m.box('reveal', x(length*.5+1.12), -2.228, layer, length-2.25, .012, .011)
    n = 15 if south else 9
    w = .89
    m.box('ice', x(n*w*.5), .12, h-.56, w*n, 1.66, .99)
    m.box('ice', x(.54), -.04, -.21, 1.08, 1.69, h+.59)
    for j in range(n+1):
        m.box('alum', x(j*w), -.71, h-.59, .052, .071, 1.055)
        m.box('alum', x(j*w), .1, h+.42, .052, 1.72, .043)
    for j in range(6):
        m.box('alum', x(.515), -.912, (h-.47)*j/5, 1.105, .062, .048)
    for j in (-.01, 1.045):
        m.box('alum', x(j), -.913, -.17, .044, .075, h-.145)
    m.box('alum', x(n*w*.5), -.725, h+.415, n*w+.085, .137, .074)
    if south:
        # Gate room / post counter on the campus side of each long wing.
        m.box('stone', x(27), 1.96, -.4, 45.8, 2.17, 3.83)
        m.box('lip', x(27), 2., 3.42, 46.27, 2.53, .126)
        m.box('glass', x(27), 3.052, .81, 45.6, .075, 1.81)
        for i in range(39):
            m.box('frame', x(4.21+1.2*i), 3.132, .75, .082, .16, 1.97)
        for i in (10., 23., 39.):
            m.box('frame', x(i), 3.15, -.16, 1.96, .17, 2.87)
            for d in (-1, 1):
                m.box('glass', x(i+.456*d), 3.257, .13, .847, .08, 2.39)
                m.tube('alum', (x(i+.148*d), 3.36, .8), (x(i+.148*d), 3.36, 1.48), .026)
            m.box('steel', x(i), 3.63, 2.8, 3.38, 1.27, .161)


def flower_patch(m, rng, x, y, rx, ry, z, colour, amount):
    for _ in range(amount):
        ang, r = rng.random()*tau, rng.random()**.5
        m.instance(colour, x+rx*r*cos(ang), y+ry*r*sin(ang), z-.013,
                   rng.uniform(-pi, pi), rng.uniform(.72, 1.27))


def south(site, marks, dst):
    z = site.level['gate_south']
    slab, names, street, bed = [Mesh(SOUTH, z) for _ in range(4)]
    rng = random.Random(1902)
    # Aerial 20211219_01: 35.9 m grass island, pitches 6.5 m. The verticals
    # on the tilted stone faces visibly converge in the street-level capture.
    for i in range(15):
        slab.box('gate_wall', (i-7)*2.392, .39, -.19, 2.383, 1.12, 1.624)
        slab.box('granite', (i-7)*2.392, .39, 1.433, 2.383, 1.123, .039)
    for i in range(4):
        u, h = (i-1.5)*6.51, 2.475
        tilt = .212
        front, back = -1.61, 1.19
        verts = [(u+a*1.281, b, t)
                 for t in (.04, h) for a, b in [(-1, front+tilt*t), (1, front+tilt*t),
                                                  (1, back), (-1, back)]]
        slab.poly('granite', verts, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4),
                                     (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
        y0 = front+tilt*1.395
        # Clearance and studs keep lettering separate from the stone even in close-up.
        script(names, marks, 'nju', i, (u, y0-.079, 1.395), 1.918, .086, tilt)
    # Beds are on the raised lawn. The real reference uses massed flowers,
    # low red-green hedging, two sweeps and a small band of groundcover.
    for i in range(77):
        u = (i-38)*.431
        bed.instance(('hedge_copper' if abs(u)<5.8 else 'hedge_ruby'), u,
                     -1.06-.75*cos(u*.24), .125, rng.random()*tau, (.79, .86, .71+rng.random()*.19))
    for i, (x, y, a, b, name) in enumerate([
        (-10.2,-2.48,4.35,1.15,'scarlet'), (10.2,-2.48,4.35,1.15,'scarlet'),
        (0,-3.19,6.1,1.31,'silver'), (-3.8,-7.93,3.6,.93,'scarlet'),
        (3.8,-7.93,3.6,.93,'scarlet'), (0,-6.8,3.13,.59,'silver'),
        (15.6,-6.9,1.55,.94,'marigold'), (-15.6,-6.9,1.55,.94,'marigold')]):
        flower_patch(bed, rng, x, y, a, b, .16, name, int(a*b*24))
    for x in np.arange(-14.5, 14.55, 2.9):
        bed.tube('dark', (x, -1.94, .157), (x, -1.94, .33), .024)
        bed.box('steel', x, -1.945, .296, .207, .103, .092)
        bed.box('bulb', x, -1.936, .382, .179, .073, .016)
    for direction in (-1, 1):
        portal(street, 30.81*direction, direction, 1., True)
        wickets(street, direction*28.39, -.01, 4)
        light(street, 31.35*direction, -9., .04, -direction)
        for j in range(2):
            entrance(street, (20.1+3.89*j)*direction, 1.1, (j > 0) == (direction > 0),
                     3.84, direction < 0)
        # Real, separate concrete planters guide vehicles on Xianlin Avenue.
        for j in range(9):
            x, y = direction*(17.46-.12*j), -11.6-1.96*j
            street.tube('ivory', (x, y, -.11), (x, y, .114), .258, .186, 12)
            street.tube('ivory', (x, y, .11), (x, y, .527), .166, .123, 12)
            street.tube('ivory', (x, y, .51), (x, y, .662), .146, .47, 18)
            street.tube('ivory', (x, y, .66), (x, y, .753), .47, .486, 18)
            flower_patch(bed, rng, x, y, .34, .34, .742, 'ruby_flower' if j%3 else 'silver', 11)
    slab.save(dst, 'SouthGranite', 'South', .017)
    names.save(dst, 'NanjingUniversity', 'South', .004, note='Office standard, individually spaced to match the tilted plinths')
    street.save(dst, 'SouthGatehouse', 'South')
    bed.save(dst, 'EntranceBorders', 'South')


def west(site, marks, dst):
    z = site.level['gate_west']
    # The old gate stands on a grass island in front of the actual barriers.
    arch = pose(WEST, .56, -5.42)
    m, a = Mesh(arch, z), Mesh(arch, z)
    for i, x in enumerate((-7.05, -3.64, 3.64, 7.05)):
        m.box('gate_wall', x, 0, -.42, 1.31, 1.69, 2.49)
        m.box('granite', x, 0, 2.062, 1.33, 1.72, .144)
        m.box('granite', x, 0, 2.18, 1.16, 1.55, 5.59)
        for k in range(7):
            for side in (-1, 1):
                m.box('joint', x+(k-3)*.153, side*.779, 2.214, .025, .027, 5.46)
        m.box('stone', x, 0, 7.594, 1.27, 1.67, .116)
        m.box('lip', x, 0, 7.702, 1.39, 1.78, .147)
        m.box('granite', x, 0, 7.817, 1.47, 1.86, .176)
        script(a, marks, 'nju', i, ((i-1.5)*1.98, -.989, 8.89), 1.305, .079)
    for y in [-.73, .73]:
        m.box('granite', 0, y, 7.965, 15.78, .38, 1.884)
    for side in (-1, 1):
        m.box('gate_wall', side*7.742, 0, 7.96, .297, 1.56, 1.89)
    m.box('gate_wall', 0, 0, 7.883, 15.88, 1.861, .161)
    for h, w, d, t, key in [(9.779, 16.11, 2.03, .124, 'joint'), (9.895, 16.36, 2.212, .176, 'granite'),
                             (10.046, 16.53, 2.365, .137, 'slate'), (10.179, 16.75, 2.52, .13, 'granite')]:
        m.box(key, 0, 0, h, w, d, t)
    m.save(dst, 'WestLintel', 'West', .016)
    a.save(dst, 'WestNJU', 'West', .003)
    inner = Mesh(pose(arch, angle=180), z)
    for i in range(6):
        script(inner, marks, 'west', i, ((i-2.5)*1.395, -.988, 8.885), .936, .071)
    inner.save(dst, 'CentralUniversity', 'West', .0025)
    side = Mesh(WEST, z)
    for direction in (-1, 1):
        u = direction*15.
        side.box('gate_wall', u, 3.91, -.6, 5.72, 2.23, 5.23)
        side.box('lip', u, 3.91, 4.606, 5.83, 2.34, .171)
        side.box('ice', u-2.65*direction, 3.75, -.23, .765, 2.91, 4.551)
        for j in range(4):
            x = direction*(19.12+j*3.41)
            side.box('granite', x, 1.22-.91*j, -.48, 3.16, .62, 3.39)
            side.instance('hedge', x, .419-.91*j, .006, 0, (5.2, 2.04, 1.44))
        entrance(side, direction*8.1, 5.93, direction>0, 4.42, direction<0)
    side.box('gate_wall', 0, 4.93, -.05, 5.86, .95, 1.83)
    side.save(dst, 'WestBoundary', 'West', .008)


def minor(site, dst):
    z = site.level['gate_east']
    m = Mesh(EAST, z)
    for s in (-1, 1):
        portal(m, 12.*s, s, .98)
        entrance(m, s*4.78, .32, s>0, 3.94, s<0)
        wickets(m, s*9.09, .84)
        light(m, 12.*s, -6.4, 0, -s)
    m.box('granite', 0, .23, -.19, 5.43, .83, 1.52)
    m.box('granite', 0, -5.61, -.2, .919, .671, 3.1)
    m.box('steel', 0, -5.61, 2.83, .955, .731, .13)
    m.box('gate_wall', -1.86, 3.84, -.16, 1.38, 1.68, 1.1)
    m.box('glass', -1.86, 3.84, .91, 1.34, 1.65, 1.44)
    m.box('steel', -1.86, 3.84, 2.34, 1.56, 1.85, .147)
    m.save(dst, 'EastPortals', 'East', .005)
    for k, heading in [('n5769473477', 103.), ('n5770514574', 191.)]:
        x, y = site.geo[k].coords[0]
        b = Mesh((x, y, heading), site.point(x, y))
        for d in (-1, 1):
            b.box('gate_wall', d*5., .2, -.64, .94, 1.46, 3.01)
            b.box('granite', d*5., .2, 2.32, 1.07, 1.56, .164)
            entrance(b, d*1.89, .1, d>0, 3.65)
        b.save(dst, 'Approach_'+k, 'North', note='Access point only. Architectural form provisional.')


def du(site, marks, dst):
    """Five individual metal letters on the east tangent of the southern screen."""
    x, y, z = site.library['plaque']
    frame = (x, y, site.library['projected_azimuth_deg'])
    a = Mesh(frame, z)
    for j in range(5):
        u = (j-2)*1.97
        script(a, marks, 'du', j, (u, -.215, -.06), 1.56, .144, mat='inlay')
        for k in (-1, 1):
            a.tube('steel', (u, -.056, k*.28), (u, .54, k*.28), .022, n=8)
    a.save(dst, 'DuXiaInscription', 'LibrarySigns', .0025)


def build():
    p = parser(__doc__)
    p.add_argument('signs', type=Path)
    p.add_argument('output', type=Path)
    args = p.parse_args()
    site = Site(args.vectors, args.library, args.landmarks, args.base)
    marks = None if str(args.signs)=='-' else read(args.signs)
    south(site, marks, args.output)
    west(site, marks, args.output)
    minor(site, args.output)
    if marks is not None:
        du(site, marks, args.output)


if __name__ == '__main__':
    build()
