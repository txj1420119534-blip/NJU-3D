"""Timber, lattice, limewashed plaster and stonework of the northern garden."""
from math import atan2, cos, degrees, hypot, pi, sin, tan
import numpy as np

from mesh import Mesh, script
from tiles import hipped, saddle, pointed, ROOF, WOOD, CAP, EDGE, LIME, path

LACQUER = 'paint_633833'
TRIM = 'tint_724340'
WALL = 'stone_e3dfd6'
ASHTRIM = 'stone_b1ac9e'
PALE = 'stone_d2ccc3'
SLAB = 'quay'
BASALT = 'stone_767375'
BLACK = 'grit_303137'


def frame(a, b, z=0.):
    x, y = a
    u, v = b
    return Mesh(((x+u)*.5, (y+v)*.5, degrees(atan2(v-y, u-x))), z), hypot(v-y, u-x)


def post(g, x, y, h, r=.109):
    for i, (a, b, u, v) in enumerate([(0., .08, 1.52, 1.5), (.08, .13, 1.55, 1.46),
                                      (.13, .21, 1.4, 1.17), (.21, .235, 1.19, 1.08)]):
        g.tube(ASHTRIM if i%2==0 else 'stone', (x, y, a), (x, y, b), r*u, r*v, n=12)
    g.tube(LACQUER, (x, y, .235), (x, y, h), r, .949*r, 12)
    g.tube('bronze', (x, y, .23), (x, y, .267), 1.027*r, n=12)
    for i in [0, 1]:
        g.box(WOOD, x, y, h-.36+i*.13, .44+i*.29, .264, .12, i*90, taper=(1.32, 1.1))
    g.box(TRIM, x, y, h-.12, .38, .38, .21)


def rail(g, a, b, z, ornate=False, bays=None, *, open_bays=False):
    """One run of pale inset stone panels or red balusters."""
    f, w = frame(a, b, z)
    n = bays or max(1, round(w/1.5))
    d = w/n
    if ornate:
        f.box(WOOD, 0, 0, .13, w, .12, .077)
        f.box(TRIM, 0, 0, .51, w, .13, .049)
        f.box(LACQUER, 0, 0, .82, w, .093, .074)
        f.box(TRIM, 0, 0, .88, w, .113, .036, taper=(.998, .89))
        # Crossed key. The pattern remains open, casting the shadows seen
        # through the covered bridge in the inauguration flight.
        k = max(2, round(w/.315))
        for j in range(k):
            x = w*((j+.5)/k-.5)
            step = w/k
            f.box(TRIM, x, 0., .198, .037, .049, .154)
            f.box(WOOD, x+step*.24, 0., .331, step*.57, .046, .042)
            f.box(TRIM, x+step*.48, 0., .343, .036, .047, .18)
        f.box(TRIM, 0., 0., .691, w, .044, .045)
        for j in range(max(1, k//2)):
            x = w*((j+.5)/max(1, k//2)-.5)
            f.box(TRIM, x, 0., .545, .033, .057, .143)
    elif open_bays:
        f.box(ASHTRIM, 0., 0., .086, w, .101, .106)
        f.box(PALE, 0., 0., .433, w, .118, .083)
        for x in np.linspace(-w/2, w/2, n+1):
            f.box('stone_cac5bf', x, 0., -.026, .134, .131, .611)
            f.box(PALE, x, 0., .583, .133, .131, .028, taper=(.73, .73))
    else:
        f.box(ASHTRIM, 0., 0., .032, w, .162, .082)
        f.box(PALE, 0., 0., .676, w, .153, .091)
        for j in range(n):
            x = -w*.5+d*(j+.5)
            f.box('stone_bbb9bb', x, 0., .15, d-.258, .076, .534)
            for side in (-1, 1):
                f.box('stone_bdbfc0', x, side*.044, .214, d-.372, .023, .413)
                f.box(PALE, x+side*(d/2-.103), 0., .209, .087, .123, .492)
                for sign in (-1, 1):
                    a = x+side*(d/2-.201)
                    f.box('stone_babecc', a, sign*.043, .139, .199, .047, .067,
                          taper=(.564, 1.))
        for j,x in enumerate(np.linspace(-w/2, w/2, n+1)):
            if j%2 and j!=n:
                f.box(PALE, x, 0., .092, .093, .11, .61)
                continue
            f.box('stone_c6c6c4', x, 0, 0, .196, .194, .923)
            f.box(ASHTRIM, x, 0, .913, .207, .21, .019, taper=(.927, .927))
            f.box(PALE, x, 0, .929, .192, .191, .023, taper=(.813, .813))
    g.merge(f)


def deck(g, x, y, w, d, upper=0., *, along=False, piles=None):
    """Granite footing carried to the bottom of the water, slightly projecting cap."""
    if piles:
        nx, ny, edge = piles
        g.box('granite', x, y, upper-.443, w-.139, d-.148, .303)
        g.box(BASALT, x, y, upper-.254, w-.122, d-.128, .033)
        for u in np.linspace(x-w/2+edge, x+w/2-edge, nx):
            for v in np.linspace(y-d/2+edge, y+d/2-edge, ny):
                g.box('stone_918f89', u, v, upper-3.521, .258, .258, 3.16)
                g.box('stone', u, v, upper-1.436, .46, .46, .189, taper=(.812, .812))
    else:
        g.box('granite', x, y, upper-3.52, w-.116, d-.116, 3.4)
    g.box(ASHTRIM, x, y, upper-.24, w-.055, d-.055, .126)
    g.box(PALE, x, y, upper-.115, w, d, .091)
    nx, ny = max(1, round(w/(.45 if along else .92))), max(1, round(d/(.92 if along else .45)))
    for i in range(nx):
        for j in range(ny):
            u = x+w*((i+.5)/nx-.5)
            v = y+d*((j+.5)/ny-.5)
            mat = ['stone_b6ada1', 'stone_a69e95', 'stone_bbb0a4'][(i*i+j*5+j**2+4*i+j*i)%3]
            g.box(mat, u, v, upper-.029, w/nx-.005, d/ny-.005, .029)


def screen(g, x, y, z, width, height, *, detailed=False, shutter=False):
    """Glazed rectangular opening with stepped fretwork looped around the light."""
    h, w = height, width
    mat = 'glass_green' if detailed else 'glass_dark'
    g.box(mat, x, y, z+.015, w-.013, .026, h-.03)
    for i in (-1, 1):
        g.box(WOOD, x+i*(w/2-.021), y, z, .052, .071, h)
        g.box(TRIM, x, y, z+h/2+i*(h/2-.027)-.027, w, .076, .054)
    n = 2 if w<.78 else 3
    for j in range(1, n):
        g.box(WOOD, x+w*(j/n-.5), y, z+.04, .026, .051, h-.08)
    if not detailed:
        for j in range(1, 4):
            g.box(TRIM, x, y, z+h*j/4, w-.05, .052, .028)
        if shutter:
            g.box('tint_393536', x, y+.05, z, w, .018, h)
        return
    # Relay of right angles forms a broken key border instead of a bitmap.
    for j in range(2):
        bh = (h-.089)/2
        z0 = z+.04+j*bh
        g.box(LACQUER, x, y, z0, w, .072, .028)
        for side in [-1, 1]:
            px = x+side*(w/2-.087)
            g.box(TRIM, px, y-.023, z0+.011, .018, .034, bh-.02)
            for k in [-1, 1]:
                pz = z0+bh*.5+k*(bh*.5-.09)
                g.box(TRIM, px-side*.02, y-.025, pz, .117, .035, .018)
                g.box(WOOD, px-side*.078, y-.023, pz-(.061 if k>0 else 0.), .016, .035, .061)
                g.box(TRIM, px-side*.05, y-.024, pz-k*.061, .065, .038, .015)
        for k in [-1, 1]:
            g.box(WOOD, x, y-.024, z0+bh*.5+k*(bh*.5-.051), w-.107, .033, .017)


def flush_board(g, data, mark, w, h, x, y, base, slope, ink, field, edge):
    """The optional local sidecar supplies the measured lettering."""
    depth = .062
    g.box(field, x, y+depth*.5, base, w, depth, h, lean=(0, slope*h))
    for side in [-1, 1]:
        g.box(edge, x+side*(w/2-.012), y, base, .021, .014, h, lean=(0., slope*h))
        z = base if side<0 else base+h-.022
        g.box(edge, x, y+slope*(z-base), z, w, .017, .022, lean=(0., slope*.022))
    script(g, data, mark, 0, (x, y-.009, base), h, .011, slope=slope, mat=ink)


def hall(g, data, *, close_up=False):
    if close_up:
        import joinery
    # Origin at the primary ridge's plan projection; south is the long facade.
    deck(g, .03, -.74, 9.61, 8.75, -.16, piles=(4, 4, .432))
    deck(g, 0, 0, 6.2, 4.38, piles=(3, 3, .418))
    g.box('stone', 0., -2.34, -.16, 4.12, .321, .082)
    g.box(ASHTRIM, 0., -2.195, -.08, 3.69, .16, .08)
    rail(g, (-4.69, -5.03), (4.75, -5.03), -.16, bays=8)
    rail(g, (-4.68, -4.88), (-4.68, -1.04), -.16, bays=3)
    rail(g, (4.75, -4.88), (4.75, -1.04), -.16, bays=3)
    rail(g, (-4.67, 3.49), (4.75, 3.49), -.16)
    g.box(WALL, 0., 1.954, 0., 5.74, .25, 2.98)
    g.box(WOOD, 0., 1.812, .455, 5.12, .04, 1.9)
    for j in range(5):
        screen(g, (j-2)*.96, 1.76, .51, .893, 1.746)
    g.box('teak', 0., .428, .02, 2.75, .75, .038)
    g.box('teak', 0., .428, .754, 2.81, .78, .067)
    for x in [-1.26, 1.26]:
        for y in [.196, .658]:
            g.box(WOOD, x, y, .0, .079, .075, .76)
    # Interior timber purlins and a flat soffit. Real door leaves are closed in the source.
    g.box(WOOD, 0, 0, 2.845, 5.94, 4.24, .098)
    for x in np.linspace(-2.75, 2.75, 9):
        g.box(TRIM, x, 0, 2.752, .128, 4.68, .11)
    for side in [-1, 1]:
        sx = 2.78*side
        for dy in [-1.58, 1.58]:
            g.box(WALL, sx, dy, 0., .31, .918, 2.972)
        g.box(WALL, sx, 0., 2.314, .31, 2.321, .662)
        g.box('stone', sx, 0., 0., .575, 2.32, .065)
        g.box(WOOD, sx, 0., 2.266, .335, 2.34, .076)
        if close_up:
            # Leave 3.34 m clear between the faces of the outer doorway.
            g.box(WALL, 2.291*side, -1.938, 0., 1.242, .228, .681)
            g.box(ASHTRIM, 2.31*side, -1.97, .664, 1.305, .33, .063)
        else:
            g.box(WALL, 2.263*side, -1.938, 0., 1.359, .228, .681)
            g.box(ASHTRIM, 2.263*side, -1.97, .664, 1.392, .33, .063)
        for x in [2.069, 2.541]:
            g.box(BASALT, x*side, -2.058, .158, .406, .026, .298)
        g.box('stone_bcaba6', 2.315*side, -2.064, .148, .862, .023, .021)
        for x in [1.803 if close_up else 1.784, 2.816]:
            g.box(WALL, x*side, -1.943, .71, .253, .235, 2.199)
        for j in [-1, 1]:
            sx = side*2.302+j*.199
            if close_up:
                joinery.sash(g, sx, .398, depth=-2.027)
            else:
                screen(g, sx, -1.995, .963, .39, 1.751, detailed=True)
            g.box(TRIM, sx, -1.97, .727, .39, .121, .233)
            g.box(WOOD, sx, -2.036, .762, .298, .014, .164)
        g.box(LACQUER, (1.724 if close_up else 1.675)*side, -2., 0., .103 if close_up else .176, .21, 2.85)
        flush_board(g, data, 'right' if side>0 else 'left', .222, 1.777,
                    1.815*side, -2.146, .826, 0., WOOD, 'ivory', 'satin')
    if close_up:
        joinery.doors(g)
    else:
        for i in range(6):
            x = .521*(i-2.5)
            g.box(LACQUER, x, -1.964, .06, .515, .089, .637)
            g.box(TRIM, x, -2.016, .131, .399, .029, .489, taper=(.97, 1.))
            g.box(TRIM, x, -1.968, .689, .519, .076, .271)
            g.box(WOOD, x, -2.016, .767, .421, .025, .165)
            g.box(LACQUER, x, -2.031, .779, .382, .021, .136)
            screen(g, x, -1.99, .963, .519, 1.747, detailed=True)
            if 0<i<5:
                g.tube('brass_old', (x-.241, -2.034, .805), (x-.241, -2.034, .94), .014)
        g.box(WOOD, 0., -1.967, .01, 3.22, .2, .107)
        # Brass pull plates, key block and bolts at the meeting rails.
        for x in [-1.03, -.081, .081, 1.03]:
            g.box('brass_old', x, -2.058, .794, .056, .013, .124)
            g.sphere('bronze', (x, -2.078, .876), (.014, .018, .014), 8, 4)
            g.tube('brass_old', (x, -2.087, .802), (x, -2.092, .87), .011, n=8)
    g.box(WOOD, 0., -1.976, 2.703, 5.73, .246, .216)
    flush_board(g, data, 'plaque', 2.017, .525, 0., -2.302, 2.523, -.445,
                'leaf_gold', 'tint_1c2748', 'brass_old')
    for t in (-1, 1):
        g.bar('bronze', (t*.852, -2.494, 2.993), (t*.852, -2.024, 3.216), .036)
    hipped(g, 3.058, 4.034, 3.264, 1.509, 1.055, 1.841, fancy=True, close_up=close_up)


def pavilion(g, corners=5, radius=3.157, theta=.442, h=3.8, lift=1.34, *, crane=False):
    """Eastern pentagonal finial, western square turn and the southern plum bower."""
    if corners>=5:
        g.tube(ASHTRIM, (0, 0, -3.51), (0, 0, -.086), radius*.84, n=18)
        g.tube(PALE, (0, 0, -.089), (0, 0, 0.), radius*.866, n=18)
        g.tube('stone', (0, 0, -.022), (0, 0, .025), radius*.808, n=15)
    else:
        deck(g, 0., 0., 3.699, 3.7)
    ring = [(radius*.621*cos(theta+i*2*pi/corners), radius*.621*sin(theta+i*2*pi/corners))
            for i in range(corners)]
    for i, (a, b) in enumerate(zip(ring, ring[1:]+ring[:1])):
        post(g, *a, h-.053, .118)
        g.bar(WOOD, (*a, h-.252), (*b, h-.252), .192, .241)
        g.bar(TRIM, (*a, h-.412), (*b, h-.412), .218, .069)
        g.bar(WOOD, (*a, h-.215), (.0, .0, h+1.056), .207, .181)
        if (corners==4 and i in (2, 3)) or (corners==5 and i in (2, 3, 4)) or (corners==6 and i in (0,2,4)):
            rail(g, a, b, .022, True)
    pointed(g, corners, radius, h, 2.45 if corners>=5 else 1.934, lift, theta, crane=crane, fancy=crane)


def bridge(g):
    """The narrow covered link has an axial ridge and a broken stone walkway."""
    deck(g, 0., 0., 3.26, 3.237, piles=(2, 2, .333))
    for i in (-1, 1):
        for j in (-1, 1):
            post(g, i*1.268, j*1.236, 2.726)
            g.bar(WOOD, (i*1.268, j*1.236, 2.496), (0., 0., 3.35), .146, .19)
        g.box(WOOD, i*1.268, 0, 2.464, .16, 3.358, .211)
        g.box(TRIM, 0, i*1.234, 2.386, 3.427, .16, .213)
        g.box(WALL, i*1.498, 0., -.262, .174, 3.207, .616)
        g.box(TRIM, i*1.46, 0., .351, .231, 3.023, .069)
        rail(g, (i*1.362, -1.236), (i*1.362, 1.236), .06, True)
        pathxy = [(0., i*1.584), (0., i*2.962), (-i*.772, i*3.93), (-i*.772, i*6.19)]
        for a, b in zip(pathxy, pathxy[1:]):
            f, length = frame(a, b)
            f.box(ASHTRIM, 0., 0., -.293, length+.12, 1.398, .245)
            f.box('stone', 0., 0., -.074, length+.069, 1.362, .074)
            for side in (-1, 1):
                rail(f, (-length/2, side*.585), (length/2, side*.585), 0., bays=1, open_bays=True)
            g.merge(f)
            g.box(SLAB, *b, -3.372, .434, .525, 3.184)
            if b!=pathxy[-1]:
                g.tube(ASHTRIM, (*b, -.258), (*b, -.013), .714, n=10)
                for sign in (-1, 1):
                    g.box(PALE, b[0]+sign*.549, b[1], -.03, .143, .165, .58)
    roof = Mesh()
    for x in [-1.002, 1.002]:
        for i in range(6):
            a = i*pi/3
            roof.bar(BASALT, (x*1.006, 0., 3.402),
                     (x*1.006, .149*cos(a), 3.402+.151*sin(a)), .031)
        roof.tube('stone_676661', (x, 0., 3.402), (x*1.016, 0., 3.402), .081)
    hipped(roof, 2.74, 2.57, 2.348, 1.141, 1.24, 1.001, fancy=True)
    g.merge(roof)


def parapet(g, width, h, x=0., y=0.):
    """A short ridge lifted over the two portal openings."""
    for s in [-1., 1.]:
        ridge = []
        for u in np.linspace(-1, 1, 21):
            ridge.append((x+u*width*.5, y+s*.312, h+.293*u**4))
        path(g, CAP, ridge, .097)
        path(g, LIME, np.array(ridge)+(0., 0., .106), .021)
    for x0 in np.linspace(-1, 1, max(8, round(width/.189))):
        ax = x+width*x0*.5
        z = h+.28*x0**4
        g.box(ROOF, ax, y, z-.094, .205, .591, .189)
        g.tube(EDGE, (ax, y-.35, z+.092), (ax, y+.35, z+.092), .047, n=8)


def portal(g, width, diameter, height, *, round_gate=False):
    """An open circular gate or a walk-through plaster frame, cut through the wall."""
    r = diameter/2
    if round_gate:
        xc = np.linspace(0, pi, 29)
        # Radiating blocks over the opening; continuation below the spring.
        p = [(r*cos(t), r+r*sin(t)) for t in xc]
        for a, b in zip(p, p[1:]):
            v = [(x, y, z) for y in [-.159, .159]
                 for x, z in [a, b, (b[0], height), (a[0], height)]]
            g.poly(WALL, v, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4)])
        for side in [-1., 1.]:
            for i in range(8):
                a, b = (pi/2-.379)*i/8, (pi/2-.379)*(i+1)/8
                one = (r*cos(a)*side, r*(1-sin(a)))
                two = (r*cos(b)*side, r*(1-sin(b)))
                v = [(x, y, z) for y in [-.159, .159] for x, z in
                     [one, (one[0], 0.), (two[0], 0.), two]]
                if i == 0:
                    v[0] = (v[0][0]-.0007*side, v[0][1], v[0][2])
                    v[4] = (v[4][0]-.0007*side, v[4][1], v[4][2])
                g.poly(WALL, v, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 3, 7, 4)])
            t = np.linspace(-pi*.377, pi*1.377, 48)
            path(g, BASALT, [(r*cos(a), side*.161, r+r*sin(a)) for a in t], .048)
    else:
        g.box(WALL, 0., 0., 2.29, diameter, .318, height-2.29)
        g.box(WOOD, 0., 0., 2.246, diameter, .363, .129)
        for side in [-1, 1]:
            g.box(WOOD, side*r, 0., 0., .123, .36, 2.31)
    for side in [-1, 1]:
        w = width/2-r
        g.box(WALL, side*(r+w/2), 0., -.036, w, .32, height+.036)
        g.box('stone', side*(r+w/2), 0., -.089, w+.063, .431, .259)
    g.box(WALL, 0., 0., height-.078, width+.087, .403, .182)
    parapet(g, width+.337, height+.15)


def lantern(g, x, y, base, height=.38, width=.12):
    """Shallow hanging lantern with six turned stiles."""
    g.tube('bulb', (x, y, base+.044), (x, y, base+height-.032), width*.856, n=6)
    for z in [base, base+height-.047]:
        g.tube('bronze', (x, y, z), (x, y, z+.056), width*1.14, n=6)
    for a in np.arange(6)*pi/3:
        u, v = x+width*.852*cos(a), y+width*.852*sin(a)
        g.tube(TRIM, (u, v, base), (u, v, base+height), .009, n=4)
    g.tube('brass_old', (x, y, base+height), (x, y, base+height+.34), .019)
    g.tube(LACQUER, (x, y, base-.143), (x, y, base), .028, .011)


def hang(g, x, y, width, z):
    """Open key-pattern valance from the covered bridge."""
    count = max(2, round(width/.35))
    step = width/count
    g.box(WOOD, x, y, z-.018, width, .061, .04)
    for i in range(count):
        u = x+width*((i+.5)/count-.5)
        g.box(TRIM, u, y, z-.157, .024, .038, .162)
        g.box(TRIM, u, y, z-.16, step*.59, .037, .027)
        for s in [-1, 1]:
            g.box(TRIM, u+s*.307*step, y, z-.193, .022, .029, .123)
            g.box(TRIM, u+s*.398*step, y, z-.088, step*.211, .038, .023)
            g.box(WOOD, u+s*.46*step, y, z-.233, .022, .032, .17)
            g.box(WOOD, u+s*.37*step, y, z-.234, step*.225, .032, .024)


def rainbow(g, w, left, right, data):
    """小飞虹. Three bays rise across the water, landing on the enclosed gallery."""
    for i in range(3):
        a = w*(i/3-.5)
        b = a+w/3
        dy = (1-i)*.422
        span = b-a
        shift = 0. if i==0 else .422
        f = Mesh()
        saddle(f, span*.5, 1.288, left if i==0 else 0., right if i==2 else 0., 2.899)
        for s in [-1, 1]:
            y = .928*s
            x0 = -span/2+(left*y if i==0 else 0.)
            x1 = span/2+(right*y if i==2 else 0.)
            centre = (x0+x1)*.5
            for z, width, height in [(2.552, .148, .232), (2.747, .201, .131)]:
                f.box(WOOD, centre, y, z, x1-x0, width, height)
            hang(f, centre, y, x1-x0, 2.584)
            rail(f, (x0, y), (x1, y), .0, True)
            if i<2:
                post(f, x1, y, 2.783, .082)
                f.box('granite', x1, y, -3.65, .243, .285, 3.439)
        if i==1:
            flush_board(f, data if data and 'rainbow' in data else None, 'rainbow',
                        1.156, .391, 0., -1.141, 2.292, -.214, 'satin', WOOD, 'bronze')
        f.box(WOOD, 0., 0., 2.674, .156, 2.266, .227)
        for j in range(11):
            x = span*(j/11-.5)
            for side in [-1., 1.]:
                f.bar(TRIM, (x, 0., 3.364), (x, side*1.247, 2.674), .066, .078)
        corners = [(x+(left if x<0 and i==0 else right if x>0 and i==2 else 0.)*y, y, z)
                   for z in [-.263, 0.] for x, y in
                   [(-span/2, -1.126), (span/2, -1.126), (span/2, 1.126), (-span/2, 1.126)]]
        f.poly(ASHTRIM, corners, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
                                 (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
        # Keep both mitred joints at the reference heights. The fascia and
        # balustrade follow the ramp, not a stair-stepped set of free panels.
        v, fce, mat, smooth = f.arrays()
        v[:, 0] += (a+b)*.5
        v[:, 2] += shift+dy*np.clip((v[:, 0]-a)/span, 0., 1.)
        remap = np.array([g.id(tag) for tag in f.mats])
        g.batch(remap[mat], v, fce, smooth)
        lantern(g, (a+b)*.5, .0, 2.405+shift+dy*.5)


def tracery(g, x, y, z, w):
    """A square ceramic grille with octagonal centre and diagonal spandrels."""
    g.box('tint_584f45', x, y, z, w, .071, w)
    for s in [-1., 1.]:
        g.box(BASALT, x+s*w*.5, y-.024, z, .052, .136, w)
        g.box(BASALT, x, y-.024, z+(.5+s*.5)*w-.022, w, .137, .044)
        for k in [-1., 1.]:
            for a in [.147, .312, .476]:
                g.bar('stone_9c8e76', (x+s*w*.48, y-.062, z+w*(.5+k*a)),
                      (x+s*w*a, y-.062, z+w*(.5+k*.48)), .026)
    centre = np.array((x, y-.071, z+w*.5))
    for a in np.arange(8)*pi*.25:
        b = a+pi*.25
        u = np.array([cos(a), 0., sin(a)])
        v = np.array([cos(b), 0., sin(b)])
        p, q = centre+.244*w*u, centre+.244*w*v
        g.bar('stone_b7ab96', p, q, .032)
        g.bar('stone_b7ab96', p, centre+.402*w*u, .026)
        g.bar('stone_a59c88', p, centre+.089*w*v, .024)


def gallery_bay(g, w, left, right, mode, *, mirror=False):
    """Variable eave offsets keep the parapets joined at bends."""
    saddle(g, w/2, 1.288, left, right, 2.899)
    n = max(1, round(w/2.84))
    for i in [-1, 1]:
        y = i*.928
        x0, x1 = -w/2+left*y, w/2+right*y
        a = (x1+x0)/2
        span = x1-x0
        pitch = span/n
        g.box(WOOD, a, y, 2.55, span+.038, .148, .25)
        g.box(TRIM, a, y, 2.79, span+.046, .197, .105)
        facing = i<0 and mode in ('closed', 'gate', 'tracery')
        if mode!='balcony' and (i==1 or facing):
            if mode=='gate' and i==1:
                g.box(WALL, a, y, 2.29, span, .194, .337)
                for side in [-1., 1.]:
                    d = (span-1.52)/2
                    g.box(WALL, a+side*(span-d)/2, y, 0, d, .194, 2.31)
                    g.box(LACQUER, a+side*.741, y, 0., .086, .215, 2.29)
                g.box(LACQUER, a, y, .05, 1.431, .079, 2.207)
                for k in range(6):
                    g.box(WOOD, a+(k-2.5)*.234, y-.047, .085, .012, .034, 2.134)
                for z in [.335, 1.97]:
                    g.box(TRIM, a, y-.089, z, 1.47, .083, .121)
            elif facing and mode=='gate':
                pass
            else:
                g.box(WALL, a, y, 0., span+.055, .185, 2.618)
                g.box('stone', a, y, 0., span+.075, .214, .142)
                for j in range(n):
                    x = x0+pitch*(j+.5)
                    if mode=='tracery' and facing and j==(n-1 if mirror else 0):
                        tracery(g, x, y-.126, 1.01, .835)
                        continue
                    for sign in [-1, 1]:
                        count = 2 if pitch>2.1 else 1
                        for k in range(count):
                            delta = (k-(count-1)/2)*.937
                            screen(g, x+delta, y+sign*.119, .963,
                                   min(.712, pitch*.56), 1.082)
                            g.box(BASALT, x+delta, y+sign*.105, .92, .793, .148, .05)
        elif mode=='balcony':
            rail(g, (x0, y), (x1, y), 0., True)
        for j in range(n):
            x = x0+j*pitch
            post(g, x, y, 2.759, .078)
            if mode=='balcony':
                g.box(PALE, x, y, -3.5, .271, .294, 3.182)
            else:
                g.box('granite', x+pitch*.5, y, -3.5, pitch+.07, .257, 3.247)
        if mode in ('closed', 'gate', 'tracery'):
            g.box(ASHTRIM, a, y, -.217, span+.035, .28, .136)
        if i==-1 and mode in ('open', 'tracery', 'gate'):
            hang(g, a, y-.146, span, 2.591)
    for j in range(n+1):
        x = -w/2+w*j/n
        g.box(TRIM, x, 0., 2.519, .127, 1.976, .171)
    pts = [(u/2+off*v, v, z) for z in [-.247, 0.]
           for u, off, v in [(-w, left, -1.125), (w, right, -1.125),
                             (w, right, 1.125), (-w, left, 1.125)]]
    g.poly(ASHTRIM, pts, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
                         (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    for x in np.linspace(-w/2+.28, w/2-.28, max(3, round(w/.62))):
        if -w/2+abs(left)<x<w/2-abs(right):
            g.box(BASALT, x, 0., .001, .011, 1.852, .002)


WEST = (-20.08, -.42)
EAST = (22.65, 11.37)
HALL = (.37, 13.794)
BRIDGE = (16.36, -8.87, -57.31)
CHAIN = [(-25.82, -17.22), (-25.29, -.71), WEST, (-19.91, 6.12), (-17.36, 9.79),
         (-12.07, 13.794), (-10.23, 13.794), (-7.37, 13.794), HALL,
         (8.585, 13.794), (11.732, 17.161), (17.125, 17.161), EAST]


def gallery(g, data=None):
    """Fold south-west gate, return court, three-pier bridge and lake room into one chain."""
    angles = [atan2(v-y, u-x) for (x, y), (u, v) in zip(CHAIN, CHAIN[1:])]
    for i, (a, b) in enumerate(zip(CHAIN, CHAIN[1:])):
        angle = angles[i]
        start, stop = 0., 0.
        if i>0:
            start = tan((angle-angles[i-1])/2)
        if i<len(angles)-1:
            stop = -tan((angles[i+1]-angle)/2)
        for end, point in enumerate((a, b)):
            cut = {WEST: .82, EAST: 1.65, HALL: 2.55}.get(point)
            if cut:
                dx, dy = cut*cos(angle), cut*sin(angle)
                if end==0:
                    a = a[0]+dx, a[1]+dy
                    start = 0.
                else:
                    b = b[0]-dx, b[1]-dy
                    stop = 0.
        f, d = frame(a, b)
        mode = ['closed', 'open', 'open', 'closed', 'balcony', 'closed',
                'gate', 'tracery', 'tracery', 'closed', 'closed', 'open'][i]
        if mode=='balcony':
            rainbow(f, d, start, stop, data)
        else:
            gallery_bay(f, d, start, stop, mode, mirror=i==7)
        if mode=='gate':
            f.box(WALL, 0., .03, 3.21, 3.16, 3.532, .417)
            gable = Mesh((0., .06, 90.), 3.482)
            saddle(gable, 1.872, 1.663, 0., 0., .034, .535)
            f.merge(gable)
        if i==11:
            # The eastern gallery meets a raised pavilion.
            element = Mesh(f.frame, f.z0)
            f.frame = (0., 0., 0.)
            pts, ids, mats, smooth = f.arrays()
            pts[:, 2] += .309*np.clip(pts[:, 0]/d+.5, 0., 1.)
            remap = np.array([element.id(tag) for tag in f.mats])
            element.batch(remap[mats], pts, ids, smooth)
            f = element
        g.merge(f)
    entry = Mesh((-25.83, -17.08, -2.04), -.036)
    portal(entry, 4.446, 1.649, 3.57)
    g.merge(entry)


def hut(g):
    """Small, freestanding white house behind the covered walk."""
    g.box(WALL, 0., 0., -1.93, 6.09, 3.963, 4.932)
    g.box('granite', 0., 0., -.08, 6.184, 4.102, .229)
    for i in [-1, 1]:
        screen(g, 1.943*i, -2.016, .982, 1.154, 1.221, shutter=True)
        g.box('granite', 1.943*i, -2.027, .911, 1.328, .16, .081)
        p = Mesh((3.091*i, 0., 90.*i))
        screen(p, 0., 0., .935, 1.377, 1.263)
        g.merge(p)
        g.patch(WALL, [(i*3.044, -1.98, 2.98), (i*3.044, 0, 3.913), (i*3.044, 1.98, 2.98)])
    g.box(WOOD, 0., -2.016, 0., 1.307, .081, 2.374)
    g.box(TRIM, 0., -2.078, .092, 1.037, .059, 2.16)
    g.box(BASALT, 0., -2.197, -.192, 1.698, .43, .206)
    saddle(g, 3.29, 2.298, 0., 0., 3.026, .862)


def south_house(g, data=None, landing=3.941):
    """香舟. A framed axial view, open east lattice and western landing."""
    deck(g, 0., 0., 2.753, 7.49, along=True)
    g.box(WALL, 1.273, 1.229, 0., .185, .754, 3.257)
    g.box(WALL, 1.273, 3.324, 0., .185, .752, 3.257)
    g.box(WALL, 1.273, 2.277, 0., .185, 1.356, .829)
    g.box(WALL, 1.273, 2.277, 2.166, .185, 1.356, 1.093)
    # Genuine through-opening in the side wall. Four mitred spandrels
    # join the octagonal screen to the rectangular void.
    f = Mesh((1.273, 2.277, 90.))
    ring = []
    for j in range(8):
        a = (j+.5)*pi/4
        ring.append((.609*cos(a), -.118, 1.493+.609*sin(a)))
    for side in [-1., 1.]:
        f.box(WALL, 0., 0., 1.435+.617*side, 1.348, .185, .119)
        f.box(WALL, .618*side, 0., .906, .119, .185, 1.169)
        for sign in [-1., 1.]:
            v = [(u*sign, y, 1.493+side*z) for y in [-.095, .095] for u, z in
                 [(.562, .562), (.562, .221), (.221, .562)]]
            f.poly(WALL, v, [(0, 1, 2), (3, 5, 4), (1, 4, 5, 2)])
    for v, u in zip(ring, ring[1:]+ring[:1]):
        f.bar(WOOD, v, u, .096, .19)
        f.bar(TRIM, v, (0., -.116, 1.493), .036)
    g.merge(f)
    for y in [1.199, 3.348]:
        g.box(WALL, -1.273, y, 0., .185, .813, 3.257)
    for y in [1.612, 2.933]:
        g.box(WOOD, -1.273, y, .0, .235, .091, 2.27)
    g.box(WALL, -1.273, 2.272, 2.243, .185, 1.343, 1.013)
    g.box(WOOD, -1.273, 2.272, 2.215, .221, 1.438, .136)
    g.box(WOOD, -1.273, 2.272, .0, .208, 1.438, .084)
    for side in [-1., 1.]:
        g.box(TRIM, side*1.082, 3.403, 0., .108, .119, 2.732)
        g.box(WALL, side*.955, 3.623, 0., .719, .19, 3.276)
        g.box(WOOD, side*.589, 3.623, 1.026, .091, .299, 1.051)
        g.box(WOOD, side*.682, 3.881, 1.049, .052, .585, .996, -14.*side)
    g.box(WALL, 0., 3.623, 0., 1.198, .19, 1.046)
    g.box(WALL, 0., 3.623, 2.059, 1.198, .19, 1.229)
    for z in (1.022, 2.016):
        g.box(WOOD, 0., 3.623, z, 1.279, .301, .075)
    g.box(WOOD, 0., 2.249, 3.086, 2.453, 2.878, .214)
    g.box(WOOD, 0., .824, 2.697, 2.591, .198, .436)
    f = Mesh((0., 2.162, 0.))
    hipped(f, 3.215, 2.479, 2.551, 1.132, 1.171, 1.104, fancy=True)
    g.merge(f)
    f = Mesh((0., -.443, 90.))
    saddle(f, 1.537, 1.521, 0., 0., 2.83)
    g.merge(f)
    for side in [-1., 1.]:
        for y0, y1 in [(-2.928, -1.71), (-1.707, -.423), (-.421, .842)]:
            y = (y0+y1)/2
            w = y1-y0
            g.box(WALL, side*1.153, y, 0., .185, w, .486)
            g.box(WOOD, side*1.108, y, .482, .396, w, .064)
            g.box(TRIM, side*1.384, y, 1.022, .102, w, .081)
            for v in np.linspace(y0+.064, y1-.067, max(4, int(w/.173))):
                path(g, LACQUER, [(side*x, v, z) for x, z in
                     [(1.26, .506), (1.447, .791), (1.475, .92), (1.384, 1.073)]], .026, n=5)
        for y0 in [-1.703, -.421, .82]:
            post(g, side*1.056, y0, 2.747, .079)
        g.box(TRIM, side*1.08, -.982, 2.477, .192, 3.952, .176)
        g.box(WOOD, side*1.067, -.418, 1.839, .044, 2.577, .068)
        for v in np.linspace(-1.668, .79, 13):
            g.box(TRIM, side*1.067, v, 1.839, .051, .032, .657)
    f = Mesh((0., -2.532, 0.))
    saddle(f, 1.487, .99, 0., 0., 2.726, .531, fancy=True)
    g.merge(f)
    for z, w in [(2.389, .168), (2.588, .209)]:
        g.box(WOOD, 0., -3.016, z, 2.693, w, .211)
    hang(g, 0., -3.016, 2.172, 2.423)
    for v in [-1.709, .071]:
        lantern(g, 0., v, 2.357)
    flush_board(g, data if data and 'boat' in data else None, 'boat', .967, .342,
                0., -3.241, 2.251, -.264, WOOD, 'stone_cad5c9', TRIM)
    rail(g, (-1.212, -3.592), (1.212, -3.592), 0., bays=2, open_bays=True)
    for x in [-1.039, 1.039]:
        post(g, x, -3.014, 2.616, .089)
        g.box(WOOD, x, -3.123, .518, .166, .056, 1.655)
    x0, x1 = -landing, -1.323
    g.box(ASHTRIM, (x0+x1)/2, 2.272, -.21, x1-x0, 1.512, .21)
    for y in [1.585, 2.959]:
        rail(g, (x0, y), (x1, y), 0., open_bays=True)
    g.box(PALE, x0, 2.272, -3.6, .362, 1.392, 3.413)
    for i in range(3):
        g.box(ASHTRIM, x0-.31*i-.156, 2.272, -.831, .316, 1.512, .754-.082*i)


def wall_walk(g, width, inset=False):
    """The new wrap at the foot of the chemistry auditorium visible in raw011."""
    g.box('stone', 0., .43, -.651, width, 1.986, .651)
    g.box('teak_old', 0., .362, -.067, width-.077, 1.397, .078)
    g.box(WOOD, 0., .428, 3.114, width+.121, 1.895, .151)
    n = max(4, round(width/2.69))
    for i in range(n):
        x = width*((i+.5)/n-.5)
        post(g, x, -.257, 3.16, .11)
        if not (inset and abs(x)<2.87):
            rail(g, (x, -.279), (x+width/n, -.279), 0., True)
    for j in range(round(width/.178)+1):
        x = (j/round(width/.178)-.5)*width
        g.bar(ROOF, (x, -.53, 3.212), (x, 1.416, 3.598), .186, .119)
        g.tube(CAP, (x, -.591, 3.264), (x, 1.418, 3.64), .079, n=7)
    if inset:
        arch = Mesh((0., -.229, 0.))
        portal(arch, 4.468, 2.459, 3.317, round_gate=True)
        g.merge(arch)
        roof = Mesh((0., .02, 0.))
        hipped(roof, 3.608, 2.682, 1.813, 1.027, .721, 1.019)
        g.merge(roof)


def auditorium(g):
    along = Mesh((-11.709, -26.252, 179.58))
    wall_walk(along, 25.676, True)
    g.merge(along)
    east = Mesh((2.47, -45.443, 89.417))
    wall_walk(east, 36.184)
    g.merge(east)
    end = Mesh((2.582, -27.101, 180.))
    portal(end, 2.36, 1.328, 3.617)
    g.merge(end)
    # Restored slim black tile crest over the red volume. It is a parapet,
    # not an alternate building roof intersecting rooftop equipment.
    for x, y, w, a in [(-8.716, -27.23, 20.54, -.639), (1.633, -37.61, 20.831, 89.42)]:
        f = Mesh((x, y, a), 17.283)
        parapet(f, w, .133)
        g.merge(f)


def lecture_entry(g, data):
    """South porch of the red lecture block. Axes follow its actual return wall.

    X follows the south edge of the chemistry rise; local negative Y looks
    into the plum forecourt. The upper bays belong to the science library.
    """
    deck(g, .0, -1.075, 8.471, 2.934, .194)
    for side in [-1., 1.]:
        g.box(BASALT, side*4.123, -2.631, .017, .198, .723, .208)
        g.box('stone', side*4.123, -2.642, .219, .201, .738, .036)
    g.box(ASHTRIM, 0., -2.717, .004, 8.092, .39, .091)
    g.box('stone', 0., -2.463, .095, 8.092, .291, .099)
    # Door surround and panelled leaves behind the principal hung sign.
    g.box(WOOD, 0., -.481, .194, 7.683, .248, 3.472)
    for j in range(10):
        x = (j-4.5)*.692
        g.box(TRIM, x, -.657, .236, .665, .109, .638)
        g.box(WOOD, x, -.714, .312, .548, .038, .471)
        screen(g, x, -.659, .905, .684, 1.872, detailed=(2<=j<8))
        screen(g, x, -.653, 2.783, .684, .479)
        if j in (4,5):
            u = x-.272*(j*2-9)
            g.box('brass_old', u, -.722, .941, .051, .021, .545)
            g.tube('brass_old', (u,-.779,1.072), (u,-.779,1.384), .014)
            for z in (1.072,1.384):
                g.tube('bronze', (u,-.715,z), (u,-.789,z), .018)
    for side in [-1.,1.]:
        for x in [1.889,3.621]:
            post(g, x*side, -2.037, 3.568, .147)
            g.box(WOOD, x*side, -2.197, .667, .217, .056, 2.359)
        lantern(g, 1.258*side, -1.482, 2.626, .421, .208)
        g.box(LACQUER, 2.748*side, -2.032, 2.976, 1.779, .211, .258)
        hang(g, 2.741*side, -2.047, 1.521, 3.01)
        f = Mesh((side*8.101, -1.134, .0))
        f.box('stone', .0, .0, -1.787, 8.57, 2.317, 1.879)
        for j in range(4):
            u = (j-1.5)*2.068
            f.box(WALL, u, .367, .062, 2.082, .29, 3.024)
            f.box(BASALT, u, .323, .061, 2.083, .47, .219)
            screen(f, u, .174, .831, 1.108, 1.648, shutter=True)
            f.box(ASHTRIM, u, .106, .754, 1.27, .527, .081)
            post(f, u+side*1.034, -.708, 3.089, .094)
        f.box(LACQUER, .0, -.711, 2.839, 8.579, .252, .246)
        hang(f, .0, -.715, 8.372, 2.85)
        saddle(f, 4.513, 1.441, .0, .0, 3.124, .751, fancy=True)
        g.merge(f)
    for h, depth, w in [(3.074,.257,7.627), (3.309,.283,7.911), (3.517,.327,8.249)]:
        g.box(WOOD, .0, -2.011, h, w, depth, .221)
    hang(g, .0, -2.059, 3.766, 3.117)
    flush_board(g, data if data and 'books' in data else None, 'books', 1.917, .63,
                .0, -2.297, 2.882, -.324, WOOD, 'satin', 'brass_old')
    g.box(WOOD, 0., -1.429, 3.562, 7.954, 2.767, .114)
    f = Mesh((.0, -1.122, 0.))
    hipped(f, 3.669, 4.513, 2.068, .936, .934, 2.591, fancy=True)
    g.merge(f)
