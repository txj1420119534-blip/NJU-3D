"""NJU Xianlin. Unbranded, reusable road transport prototypes.

Metres. +X forward, +Y left. Mesh origin is the plan centre at tyre contact.
The integrated campus decides parking bays and traffic, not this file.
"""
from math import pi, tau, sin, cos, sqrt
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'campus'))
from mesh import Mesh


def revolve(m, tag, x, y, z, profile, n, start=0., stop=tau, smooth=True):
    """Revolve a closed radial/axial section around Y, with optional end caps."""
    k = len(profile)
    loop = stop-start >= tau-1e-6
    bias = (stop-start)/n
    v = [(x+r*cos(start+i*bias), y+a, z+r*sin(start+i*bias))
         for i in range(n+int(not loop)) for r, a in profile]
    faces = []
    for i in range(n):
        h = (i+1)%n if loop else i+1
        for j in range(k):
            l = (j+1)%k
            faces.append((i*k+j, i*k+l, h*k+l, h*k+j))
    if not loop:
        faces.extend((tuple(reversed(range(k))), tuple(n*k+i for i in range(k))))
    m.poly(tag, v, faces, smooth=smooth)


def band(m, tag, x, y, z, r, rim, width, n, **opts):
    d = width*.5
    revolve(m, tag, x, y, z, ((r, -d), (r, d), (rim, d), (rim, -d)), n, **opts)


def cycle_wheel(m, x, radius, colour, electric):
    r = radius
    rim = r-(.062 if electric else .035)
    profile = [(r, -.034), (r, .034), (r-.019, .048), (rim, .039),
               (rim, -.039), (r-.019, -.048)] if electric else [
               (r, -.009), (r, .009), (r-.015, .021), (rim, .016),
               (rim, -.016), (r-.015, -.021)]
    revolve(m, 'rubber', x, 0, r, profile, 24)
    band(m, colour, x, 0, r, rim+.003, rim-.017, .068 if electric else .034, 24)
    m.tube('steel', (x, -.077, r), (x, .077, r), .039 if electric else .022, n=8)
    m.tube('alum', (x, -.027, r), (x, .027, r), .087 if electric else .035, n=12)
    for i in range(8 if electric else 14):
        a = tau*i/(8 if electric else 14)
        d = .033 if electric else .021
        m.bar('alum' if electric else 'steel',
              (x+cos(a+.46)*d, .016*(-1)**i, r+sin(a+.46)*d),
              (x+cos(a)*(rim-.011), 0, r+sin(a)*(rim-.011)),
              .021 if electric else .004, .031 if electric else .004)
    if electric:
        m.tube('dark', (x, -.043, r), (x, .043, r), .066, n=12)
    else:
        m.box('ochre', x, .001, r+rim-.102, .048, .017, .041)
    # Rear carrier mudguards cover a little over half the wheel.
    start = .45 if x < 0 else .81
    stop = pi+.29 if x < 0 else pi-.318
    band(m, colour, x, 0, r, r+.032, r+.021, .128 if electric else .067, 12,
         start=start, stop=stop)


def basket(m, x, z, w=.32):
    # Open welded wire basket with a slightly wider rim.
    m.box('dark', x, 0, z, .208, w*.79, .018)
    # Use the four thin edges instead of filling the top.
    for s in (-1, 1):
        m.bar('dark', (x-.137, s*w*.5, z+.194), (x+.137, s*w*.5, z+.194), .013)
        m.bar('dark', (x+.137*s, -w*.5, z+.194), (x+.137*s, w*.5, z+.194), .013)
        for i in (-1, -.5, 0, .5, 1):
            m.bar('frame', (x+s*.1, w*i*.39, z+.008), (x+s*.137, w*i*.5, z+.19), .008)
        for i in (-.5, 0, .5):
            m.bar('frame', (x+i*.1, w*s*.39, z+.008), (x+i*.137, w*s*.5, z+.19), .008)


def handlebars(m, stem, electric):
    x, _, z = stem
    m.tube('steel', (x, -.071, z), (x, .071, z), .021, n=6)
    for s in (-1, 1):
        m.tube('steel', (x, s*.065, z), (x-.062, .192*s, z+.082), .016, n=6)
        m.tube('rubber', (x-.062, .192*s, z+.082), (x-.092, .311*s, z+.082), .021, n=8)
        m.bar('steel', (x-.057, .179*s, z+.062), (x-.029, .277*s, z+.057), .014)
        m.bar('dark', (x-.06, .162*s, z+.065), (x-.067, .064*s, z-.117), .009)
        m.bar('dark', (x-.067, .064*s, z-.117), (x+.014, .013*s, z-.181), .009)
        if electric:
            m.tube('steel', (x-.035, .17*s, z+.071), (x, .317*s, z+.247), .009, n=6)
            m.sphere('frame', (x, .321*s, z+.25), (.028, .057, .046), 8, 4)
            m.sphere('glass_soft', (x-.019, .321*s, z+.251), (.014, .049, .039), 8, 4)


def cycle(m, style, *, wheel=cycle_wheel):
    shared = style > 1
    paint = ('paint_364b56', 'paint_e8aa28', 'paint_4fa5c5')[style-1]
    w = .528 if shared else .55
    r = .309 if shared else .331
    for x in (-w, w):
        wheel(m, x, r, paint if shared else 'alum', False)
    bb = (-.081, 0, .281)
    seat = (-.19, 0, .741)
    stem = (.307, 0, .959)
    head = (.368, 0, .722)
    for s in (-1, 1):
        rear = (-w, s*.051, r)
        m.tube(paint, bb, rear, .012, n=6)
        m.tube(paint, rear, seat, .011, n=6)
        m.tube(paint, (w, s*.052, r), (.39, s*.05, .69), .019, .021, n=6)
        m.tube(paint, (.39, s*.05, .69), head, .018, n=6)
        if not shared:
            m.bar('steel', rear, (-.639, .063*s, .761), .012)
            m.bar('steel', (-.695, .066*s, .761), (-.2, .066*s, .761), .012)
        # Opposed crank arms and their horizontal pedals.
        ped = (bb[0]+.143*s, .085*s, bb[2]+.064*s)
        m.bar('alum', (bb[0], .085*s, bb[2]), ped, .024)
        m.box('black', ped[0], .131*s, ped[2]-.012, .079, .115, .023)
    m.tube(paint, bb, seat, .022)
    m.tube('alum', seat, (-.223, 0, .878), .015, n=6)
    m.sphere('black', (-.202, 0, .867), (.136, .075, .033), 10, 5)
    m.tube(paint, (.39, 0, .666), (.334, 0, .85), .03)
    m.tube('alum', (.334, 0, .85), stem, .018, n=6)
    if shared:
        m.tube(paint, bb, (.063, 0, .326), .047, n=8)
        m.tube(paint, (.063, 0, .326), head, .047, .036)
        m.bar(paint, (-.147, 0, .639), (.187, 0, .487), .037)
        m.bar('dark', head, (.516, 0, .728), .028)
        m.box('black', -.462, 0, .637, .128, .125, .073)
        basket(m, .545, .723)
    else:
        m.tube(paint, bb, head, .023)
        m.tube(paint, seat, head, .016)
        m.box('steel', -.519, 0, .756, .381, .149, .017)
        for i in range(4):
            m.box('alum', -.66+.091*i, 0, .774, .011, .144, .008)
    m.tube('steel', (-.081, -.095, .281), (-.081, .095, .281), .03, n=8)
    m.tube('frame', (-.081, -.078, .281), (-.081, -.061, .281), .089, n=14)
    for i in (-1, 1):
        m.bar('black', (-w, -.068, r+i*.035), (-.081, -.068, .281+i*.084), .009)
    m.bar('dark', (-.24, .022, .305), (-.355, .189, .012), .019)
    m.bar('frame', (-.544, 0, 2*r+.024), (-.682, 0, .661), .017)
    m.box('ruby', -.684, 0, .66, .034, .051, .044)
    handlebars(m, stem, False)


def scooter(m, style, *, wheel=cycle_wheel):
    paint = 'paint_838e90' if style == 1 else 'paint_dddace'
    w = .551 if style == 1 else .484
    r = .231 if style == 1 else .206
    for x in (-w, w):
        wheel(m, x, r, 'frame', True)
        m.bar('dark', (x, 0, r), (x*.58, 0, r+.162), .109, .079)
    for s in (-1, 1):
        m.tube('alum', (w, .083*s, r), (.399, .073*s, .57), .026)
        m.tube('steel', (-w, s*.092, r), (-w+.078, s*.116, .551), .026)
        for i in range(6):
            a, b = i*.112+.06, (i+1)*.112+.047
            m.tube('dark', (-w+.078*a, s*(.092+.024*a), r+a*(.551-r)),
                   (-w+.078*b, s*(.092+.024*b), r+b*(.551-r)), .032, n=6)
        m.bar('dark', (-.264, .12*s, .261), (-.31, .154*s, .013), .023)
        m.box('rubber', -.312, .158*s, .004, .086, .061, .027)
        m.box('alum', -.21, .176*s, .305, .102, .093, .029)
        m.box('ochre', .462, .121*s, .642, .044, .057, .059)
    m.box('frame', .019, 0, .132, .673, .312, .12)
    m.box(paint, 0, 0, .149, .71, .341, .068, taper=(.94, .93))
    m.box('rubber', .047, 0, .249, .529, .308, .031)
    for i in range(8):
        m.box('frame', -.13+.05*i, 0, .279, .017, .298, .006)
    m.tube(paint, (.271, 0, .224), (.442, 0, .623), .088, .062)
    m.box(paint, .432, 0, .552, .119, .268, .283, lean=(-.069, 0), taper=(1.2, 1.27))
    m.tube('steel', (.39, 0, .691), (.309, 0, .933), .041)
    m.sphere(paint, (.31, 0, .943), (.106, .151, .084), 10, 6)
    m.tube('alum', (.37, 0, .943), (.417, 0, .943), .071, n=12)
    m.tube('ice', (.417, 0, .943), (.434, 0, .943), .063, n=12)
    m.sphere('glass_dark', (.227, 0, .959), (.029, .073, .063), 8, 4)
    handlebars(m, (.305, 0, .94), True)
    m.box(paint, -.28, 0, .24, .279, .306, .379, lean=(-.039, 0), taper=(1.37, 1))
    m.sphere(paint, (-.38, 0, .549), (.343, .169, .121), 12, 6)
    m.box('frame', -.329, 0, .608, .37, .283, .057)
    m.sphere('black', (-.321, 0, .692), (.213, .162, .059), 12, 6)
    m.box('ruby', -.666, 0, .548, .065, .136, .063)
    if style == 1:
        m.sphere('rubber', (-.594, 0, .676), (.167, .149, .056), 12, 5)
        m.box(paint, -.718, 0, .694, .047, .218, .168, lean=(-.031, 0))
        m.sphere('black', (-.747, 0, .873), (.061, .133, .083))
    else:
        m.bar('steel', (.357, 0, .592), (.539, 0, .592), .059)
        basket(m, .539, .591, .365)
        m.box('alum', -.592, 0, .624, .213, .221, .041)


def tyre(m, x, side, center, r, width, coach=False):
    """Sidewall and tread around a separate rim, brake disc and hub."""
    y = side*center
    w = width/2
    d = r*(.57 if coach else .66)
    section = [(r, -.72*w), (r, .72*w), (r*.956, w), (d*1.23, 1.045*w),
               (d, .94*w), (d, -.94*w), (1.23*d, -1.045*w), (.956*r, -w)]
    revolve(m, 'rubber', x, y, r, section, 24)
    band(m, 'steel', x, y, r, d+.004, d*.91, width*1.017, 20)
    face = y+side*w*.98
    m.tube('dark', (x, y-.042, r), (x, y+.042, r), d*.95, n=16)
    m.tube('steel', (x, y, r), (x, face, r), d*(.63 if coach else .39), n=12)
    m.tube('alum', (x, face, r), (x, face+.014*side, r), d*.314, n=12)
    for i in range(8 if coach else 5):
        a = i*tau/(8 if coach else 5)
        if coach:
            x1, z1 = x+cos(a)*d*.45, r+sin(a)*d*.45
            m.tube('dark', (x1, face, z1), (x1, face+.011*side, z1), .018, n=5)
        else:
            for b in (-.135, .135):
                m.bar('alum', (x+cos(a)*d*.23, face, r+sin(a)*d*.23),
                      (x+cos(a+b)*d*.95, face-.011*side, r+sin(a+b)*d*.95), .021, .029)


def loft(m, tag, layers, smooth=True):
    """Connect convex YZ profiles in increasing X order."""
    k = len(layers[0])
    last = (len(layers)-1)*k
    faces = [tuple(reversed(range(k))), tuple(range(last, last+k))]
    for j in range(len(layers)-1):
        for i in range(k):
            v, u = j*k+i, j*k+(i+1)%k
            faces.append((v, u, u+k, v+k))
    m.poly(tag, [point for layer in layers for point in layer], faces, smooth=smooth)


def shoulder(x, w, lo, hi, q=.063):
    """Chamfered outer shell, including the lower skirt and roof crown."""
    return [(x, a, z) for a, z in ((-w+q, lo), (w-q, lo), (w, lo+q), (w, hi-q),
                                    (w-q, hi), (0, hi+.016), (-w+q, hi), (-w, hi-q),
                                    (-w, lo+q))]


def mirrors(m, x, width, z, tag, bus=False):
    for s in (-1, 1):
        d = width+(.154 if bus else .085)
        r = (.071, .075, .141) if bus else (.081, .126, .055)
        m.bar('dark', (x-.08, width*s*.89, z+(.23 if bus else -.054)),
              (x, d*s, z+.021), .043)
        m.sphere(tag, (x, d*s, z), r, 8, 5)
        m.sphere('glass_soft', (x-r[0]*.66, d*s, z), (.021, r[1]*.83, r[2]*.76), 8, 4)


def car(m, style):
    # Typical full-size saloon, short city hatchback and family crossover.
    length, w, top, wheel, r, tag = (
        (4.71, .906, 1.48, 2.766, .329, 'paint_d6dad8'),
        (4.08, .872, 1.532, 2.53, .31, 'paint_49778c'),
        (4.81, .945, 1.697, 2.831, .36, 'paint_4f5357'))[style-1]
    high = style == 3
    tail, nose = -.5*length, .5*length
    low, belt = (.201, 1.018) if high else (.145, .911)
    rear, front = -.5*wheel, .5*wheel
    centers = [rear, front]
    m.box('dark', 0, 0, low, length-.41, w*1.29, .25)
    clearance = r+.063
    skirt = [(tail, .82*w, low+.17, belt-.071), (tail+.116, .939*w, low+.083, belt-.014)]
    for x in centers:
        skirt.extend([(x-clearance-.088, w*.984, low, belt-.017),
                      (x-clearance, w*.988, r, belt-.012)])
        for i in range(1, 12):
            a = pi*(1-i/12)
            skirt.append((x+clearance*cos(a), w, r+clearance*sin(a), belt))
        skirt.extend([(x+clearance, w*.988, r, belt-.017),
                      (x+clearance+.088, w*.984, low, belt-.02)])
        for s in (-1, 1):
            tyre(m, x, s, w-.163, r, .225 if high else .202)
            band(m, 'frame' if high else tag, x, s*(w-.029), r,
                 clearance+.024, clearance-.005, .083, 16, start=-.22, stop=pi+.22)
    skirt.extend([(nose-.139, w*.92, low+.055, belt-.143),
                  (nose-.036, w*.841, low+.111, belt-.189)])
    loft(m, tag, [shoulder(x, d, lo, hi, .037) for x, d, lo, hi in skirt])
    # Tapered glasshouse, two different windscreen slopes, moulded roof.
    a = tail+(.572 if style == 1 else .208)
    b = a+(.777 if style == 1 else .421)
    c = .394 if high else .325
    d = 1.245 if high else 1.097
    roof = top-.057
    def wind(x, rise, width):
        m0, m1 = .918*w, width*w
        return [(x, y, z) for y, z in ((-m0, belt-.04), (m0, belt-.04),
                                        (m1, rise-.031), (m1*.94, rise),
                                        (0, rise+.037), (-m1*.94, rise), (-m1, rise-.031))]
    loft(m, 'glass_dark', [wind(a, belt+.055, .914), wind(b, roof-.021, .738),
                           wind((b+c)*.5, roof, .737), wind(c, roof-.041, .744),
                           wind(d, belt+.046, .912)])
    loft(m, tag, [shoulder(x, w*.724, z-.064, z-.016, .021)
                  for x, z in ((b-.06, top-.043), (b+.06, top-.017),
                               ((b+c)*.5, top), (c-.043, top-.034), (c+.048, top-.061))])
    for s in (-1, 1):
        y = s*.928*w
        trim = 'dark' if high else 'alum'
        m.bar(tag, (a, y, belt), (b, s*.736*w, roof-.04), .113, .103)
        m.bar(tag, (d, y, belt), (c, s*.731*w, roof-.048), .081, .093)
        m.bar('black', (-.315, y, belt), (-.381, s*.732*w, roof), .107, .125)
        m.bar(trim, (a, y, belt+.01), (d, y, belt+.01), .022)
        m.bar(trim, (b, s*.731*w, roof-.04), (c, s*.734*w, roof-.07), .024)
        m.box('dark' if high else 'alum', 0, s*.969*w, low+.019, wheel-.804, .057, .059)
        for x in (-.272, .765):
            m.box(trim, x-.137, s*.989*w, belt-.169, .137, .029, .024)
            m.bar('frame', (x, s*.985*w, low+.093), (x-.037, s*.986*w, belt-.052), .009)
        if high:
            m.bar('alum', (b+.036, s*.583, top-.017), (c-.061, s*.583, top-.007), .035)
        m.bar('ice', (nose-.043, s*.442, belt-.251), (nose-.226, s*.838, belt-.201),
              .137, .124)
        m.bar('ruby', (tail+.031, s*.445, belt-.144), (tail+.153, s*.832, belt-.127),
              .102, .129)
        m.bar('ruby', (tail+.189, s*.837, belt-.131), (tail+.483, s*.887, belt-.093),
              .073, .069)
    mirrors(m, d-.313, w, belt+.108, tag)
    for s in (-1, 1):
        m.box('black', nose-.016, s*.551, belt-.309, .086, .342, .143)
        m.box('ice', nose+.022, s*.551, belt-.281, .039, .311, .094)
        m.box('white', nose+.043, s*.551, belt-.218, .016, .324, .014)
        m.box('ochre', nose+.032, s*.738, belt-.294, .018, .045, .093)
        m.bar('alum', (nose-.342, s*.744, belt-.511), (nose-.044, s*.691, belt-.589), .064, .039)
        m.box('glass_dark', nose-.011, s*.703, belt-.57, .096, .176, .118)
        m.box('alum', nose+.044, s*.708, belt-.534, .016, .152, .021)
        m.bar('ruby', (tail-.011, .26*s, belt-.176), (tail-.011, .659*s, belt-.156), .086, .132)
    # Contrasting bumpers, shallow grille, daytime strips. No licence numbers.
    m.box('dark', nose-.061, 0, low+.117, .122, 1.214, .226, taper=(.92, .76))
    for i in range(5):
        m.box('frame', nose+.001, 0, low+.141+.037*i, .016, 1.102-.04*i, .013)
    if high:
        m.box('black', nose-.008, 0, belt-.43, .089, .864, .244)
        for i in range(7):
            m.box('steel', nose+.039, (i-3)*.106, belt-.419, .03, .044, .211)
    else:
        m.box('dark', nose-.005, 0, belt-.291, .069, .861, .115)
        m.box('alum', nose+.032, 0, belt-.258, .021, .852, .029)
    m.box('rubber', tail+.071, 0, low+.077, .159, 1.293, .161)
    for j in (-1, 1):
        m.tube('steel', (tail-.023, .486*j, low+.188), (tail+.07, .486*j, low+.188), .049)
    if high or style == 2:
        m.box(tag, b-.112, 0, roof-.014, .268, 1.216, .043)
        m.box('ruby', b-.238, 0, roof-.033, .024, .492, .029)


def bus(m, shuttle):
    # September 2025 ZCC fleet photograph. Sealed windows, light shell,
    # violet waist, a violet roof rim and a narrow red dot-matrix board.
    length, width, h, r, tint = (
        (5.206, 1.816, 2.106, .237, 'paint_93467e') if shuttle else
        (10.49, 2.49, 3.14, .474, 'paint_465981'))
    body = 'paint_e3e3de'
    tire_w = .155 if shuttle else .278
    w, x = width/2, length/2
    low = .183 if shuttle else .239
    sill = .952 if shuttle else 1.43
    deck = .413 if shuttle else .861
    rail = x-.112
    axles = [-1.861, 1.142] if shuttle else [-2.87, 2.71]
    m.box('dark', 0, 0, low, length-.29, width-.79, deck-low)
    m.box('rubber', 0, 0, deck-.062, length-.15, width-.13, .063)
    # Wheel wells offset the skirts rather than covering the tyre walls.
    sections = [(-x+.041, .937*w, low+.08, sill), (-x+.138, .985*w, low, sill)]
    for a in axles:
        cut = r+.047
        sections.extend([(a-cut-.046, w, low, sill), (a-cut, w, r, sill)])
        for j in range(1, 10):
            q = pi*(1-j/10)
            sections.append((a+cut*cos(q), w, r+cut*sin(q), sill))
        sections.extend([(a+cut, w, r, sill), (a+cut+.046, w, low, sill)])
        for s in (-1, 1):
            tyre(m, a, s, w-tire_w*.57, r, tire_w, True)
            band(m, 'frame', a, s*(w-.013), r, cut+.033, cut-.011, .056, 16,
                 start=-.27, stop=pi+.27)
    sections.extend([(x-.153, .983*w, low, sill), (x-.032, .94*w, low+.081, sill)])
    loft(m, body, [shoulder(*args, .037) for args in sections], False)
    # Recessed handrails, paired seats and a forward dashboard.
    count = 4 if shuttle else 8
    for j in range(count):
        b = -x+.59+j*(length-2.03)/(count-1)
        for s in (-1, 1):
            if s == -1 and j in (1 if shuttle else 3, count-1):
                continue
            y = s*w*.571
            m.box('frame', b, y, deck+.09, .15, .36, .41)
            m.box('navy', b, y, deck+.372, .423, w*.675, .107)
            m.box('navy', b-.197, y, deck+.421, .113, w*.675, .583, lean=(-.087, 0))
            m.box('cool', b-.273, y, deck+.926, .137, w*.68, .086)
            m.bar('steel', (b-.28, s*w*.211, deck+.73), (b-.28, s*w*.22, deck+1.073), .026)
    m.box('frame', x-.388, 0, sill-.023, .57, width-.26, .171)
    m.tube('dark', (x-.61, .421, sill+.077), (x-.791, .421, sill+.201), .033)
    m.tube('rubber', (x-.784, .421, sill+.198), (x-.81, .421, sill+.223), .184, n=12)
    glazing = 'glass_green' if shuttle else 'glass_dark'
    win_count = 5 if shuttle else 8
    pane = 2*rail/win_count
    for s in (-1, 1):
        for j in range(win_count):
            a = -rail+(j+.5)*pane
            door = s == -1 and j in (1 if shuttle else 3, win_count-1)
            # Rails run down onto the front bumper and wrap the roof edge.
            m.box('black', a, s*(w-.028), sill, pane+.014, .073, .071)
            m.box('black', a, s*(w-.028), h-.187, pane+.014, .075, .107)
            m.box('frame', a-pane/2, s*(w-.029), sill, .052, .071, h-sill-.079)
            if door:
                for sign in (-1, 1):
                    u = a+.25*pane*sign
                    m.box('black', u, s*w, low, pane*.5-.013, .073, h-low-.103)
                    m.box('glass', u, s*(w+.044), deck+.013, pane*.5-.095, .024, h-deck-.29)
                    m.box('alum', u, s*(w+.059), sill-.086, pane*.5-.089, .033, .069)
                    m.box('satin', u-.13*sign, s*(w+.073), sill+.078, .017, .031, .227)
            else:
                m.box(glazing, a, s*(w-.028), sill+.036, pane-.036, .021, h-sill-.185)
                m.box('steel', a, s*(w-.029), h-.4, pane-.017, .056, .029)
                m.box('frame', a, s*(w-.026), h-.38, .03, .047, .237)
                m.box(tint, a, s*(w+.007), sill-.173, pane, .016, .092)
                m.box('paint_9ac2cb' if shuttle else 'ice', a, s*(w+.004),
                      sill-.258, pane, .011, .081)
        for p in (-1, 1):
            m.box('frame', p*rail, s*(w-.059), sill, .119, .117, h-sill-.12)
            m.box(body, p*(rail+.034), s*(w-.038), low+.181, .094, .074, sill-low-.18)
        for j in range(4):
            u = -x+.249+j*(length-.5)/3
            m.box('ochre', u, s*(w+.017), sill-.084, .091, .034, .042)
        y = w*.734*s
        m.tube('alum', (x-.092, y, sill*.663), (x+.017, y, sill*.663), .101, n=12)
        m.tube('ice', (x+.018, y, sill*.663), (x+.041, y, sill*.663), .076, n=12)
        m.box('ochre', x+.016, y, sill*.79, .034, .14, .041)
        m.box('ruby', -x+.011, y, sill*.573, .077, .18, .291)
        m.box('ochre', -x-.035, y, sill*.68, .035, .155, .056)
        m.box('paint_b3a6b4' if shuttle else 'steel', s*(x-.029), 0, low+.137, .129, width-.106, .076)
        m.box(tint, s*(x-.015), 0, low-.019, .119, width-.061, .152)
    mirrors(m, x-.093, w, h-.497, 'dark', True)
    # Gently raked front screen and two independent wiping arms.
    z0 = sill+.026
    amount = .109 if shuttle else .223
    m.box('glass', x-.042, 0, z0, .041, width-.198, h-z0-.126, lean=(-amount, 0))
    m.box('glass_dark', -x+.057, 0, z0, .037, width-.213, h-z0-.126)
    m.box('frame', -x+.012, 0, h-.227, .089, width-.19, .145)
    m.box('dark', x-.021-amount, 0, h-.337, .087, width-.176, .207)
    for j in range(16):
        m.box('ruby', x+.031-amount, (j-7.5)*.061, h-.289, .016, .039, .084)
    for sign in (-1, 1):
        y = sign*w*.463
        m.bar('dark', (x+.016, y-.169, sill-.05), (x-.021, y+.026, sill+.32), .021)
        m.bar('black', (x-.012, y-.298, sill+.348), (x-.011, y+.32, sill+.297), .027)
        m.box('black', x-.032, sign*(w-.084), sill, .097, .091, h-sill-.136, lean=(-amount, 0))
    m.box('alum', x-.024, 0, sill-.087, .091, width-.15, .15)
    for j in range(4):
        m.box('steel', x+.024, 0, sill-.149+.032*j, .052, width*.38, .015)
    m.box(tint, 0, 0, h-.136, length+.009, width+.046, .112, taper=(.988, .976))
    m.box(body, 0, 0, h-.025, length-.084, width-.061, .046)
    if not shuttle:
        m.box('alum', -.471, 0, h+.021, 3.83, width-.38, .239, taper=(.91, .88))
        for j in range(9):
            m.box('steel', -1.69+j*.216, 0, h+.261, .113, width-.661, .016)
    for p in (-1, 1):
        m.box('frame', p*(x-.91), 0, h+.023, .642, .791, .029)
        m.box('alum', p*(x-.91), 0, h+.051, .617, .762, .047)


def bogie(m, a):
    for k in (-1, 1):
        x = a+1.176*k
        m.tube('dark', (x, -1.09, .416), (x, 1.09, .416), .091, n=12)
        for s in (-1, 1):
            # Rail centre is gauge half-width plus half the 70 mm rail head.
            y = .7525*s
            m.tube('steel', (x, y-.068, .416), (x, y+.068, .416), .416, n=20)
            m.tube('frame', (x, y-.086, .416), (x, y+.086, .416), .321, n=16)
            m.tube('dark', (x, y, .416), (x, 1.212*s, .416), .135, n=10)
            m.box('frame', x, .981*s, .334, .491, .254, .233)
            m.tube('steel', (x, 1.211*s, .416), (x, 1.233*s, .416), .096, n=10)
    for s in (-1, 1):
        m.box('dark', a, 1.002*s, .456, 3.293, .232, .214)
        for k in (-1, 1):
            x = a+.416*k
            m.tube('rubber', (x, .997*s, .629), (x, .997*s, 1.063), .261, n=10)
            for i in range(4):
                m.tube('frame', (x, .997*s, .686+.093*i), (x, .997*s, .714+.093*i), .287, n=10)


def pantograph(m):
    # Single arm, bow and two sliding graphite strips at wire height +5.12 m.
    for s in (-1, 1):
        for x in (5.68, 7.34):
            m.tube('cool', (x, .316*s, 3.868), (x, .316*s, 4.174), .136)
            for i in range(4):
                m.tube('frame', (x, .316*s, 3.925+.064*i), (x, .316*s, 3.958+.064*i), .151)
        m.bar('steel', (5.44, s*.315, 4.167), (7.67, s*.315, 4.167), .071)
        m.bar('dark', (7.41, s*.315, 4.15), (5.75, s*.127, 4.661), .061)
        m.bar('frame', (5.75, s*.127, 4.661), (7.21, s*.214, 4.987), .047)
        m.bar('steel', (5.81, s*.124, 4.603), (7.19, s*.217, 4.871), .029)
        m.bar('steel', (7.193, s*.207, 4.853), (7.193, s*.207, 5.063), .037)
        m.bar('frame', (7.19, s*.592, 5.053), (7.19, s*.953, 4.866), .046)
        m.bar('black', (7.19+s*.127, -.673, 5.091), (7.19+s*.127, .673, 5.091), .061, .058)
    m.box('steel', 7.19, 0, 5.024, .318, 1.27, .041)


def cab(m, red, cream):
    # Broad two-part black windscreen with white centre, red shoulders,
    # twin flush beam housings and an open central coupling recess.
    loft(m, cream, [shoulder(*a, .135) for a in ((9.69, 1.465, .827, 3.783),
                                                (10.77, 1.442, .819, 3.72),
                                                (11.17, 1.353, .89, 3.46))])
    for s in (-1, 1):
        y = 1.426*s
        m.box(red, 10.27, y, 1.036, 1.22, .117, 2.419, lean=(-.123, -.056*s))
        m.box('glass_dark', 10.267, y+.064*s, 1.956, .814, .043, 1.114, taper=(.84, 1))
        # Wrap the painted shoulder continuously around the two windscreen
        # corners. A separate red ribbon avoids a break over the chamfer.
        m.box(red, 10.966, 1.364*s, 1.897, .549, .164, 1.369,
              lean=(-.054, -.025*s), taper=(.97, .91))
        m.box(red, 10.838, 1.411*s, 1.319, .483, .118, .681)
        m.box(cream, 10.815, 1.429*s, 1.324, .463, .137, .366)
        m.box(red, 10.723, 1.411*s, 3.054, .439, .143, .351)
        m.box(cream, 10.19, y+.066*s, 1.32, 1.078, .043, .37)
        m.box('glass_dark', 11.183, .487*s, 2.018, .127, .953, 1.288, lean=(-.087, 0))
        m.box('frame', 11.268, .484*s, 3.14, .102, 1.016, .404, lean=(-.167, 0))
        m.box(red, 11.182, s*.785, 1.201, .091, .442, .884, lean=(0, .058*s), taper=(1, .75))
        m.box(red, 11.187, s*1.116, 1.745, .119, .346, 1.527, lean=(-.021, .024*s))
        m.box(cream, 11.19, s*1.157, 1.349, .128, .319, .398)
        for z, r, tag in ((1.758, .071, 'black'), (1.43, .123, 'ice')):
            m.tube('steel', (11.21, .811*s, z), (11.262, .811*s, z), r+.016, n=12)
            m.tube(tag, (11.26, .811*s, z), (11.275, .811*s, z), r, n=12)
        m.bar('black', (11.286, .462*s, 1.883), (11.237, .745*s, 2.624), .032)
        m.bar('dark', (11.278, .537*s, 2.238), (11.262, .817*s, 2.981), .026)
        m.box(cream, 10.911, s*.895, .231, .484, .834, .756, taper=(1.14, 1.08))
        for j in range(5):
            m.box('frame', 11.199, .936*s, .491+.049*j, .043, .447, .027)
    m.box('frame', 11.008, 0, 3.425, .514, 1.868, .251, lean=(-.176, 0))
    m.box(red, 11.152, 0, .859, .173, 2.517, .356)
    m.box('dark', 10.462, 0, .433, 1.493, .68, .521)
    m.box('steel', 11.207, 0, .461, .354, .425, .316)
    m.box('black', 11.381, 0, .569, .028, .216, .155)


def metro(m, kind, *, trucks=True):
    driver = kind == 'end'
    cream = 'paint_e1dfdb'
    red = 'paint_b5242a'
    rear, front = -11.157, 9.769 if driver else 11.157
    length = front-rear
    centre = (front+rear)/2
    m.box('frame', centre, 0, .892, length, 2.806, .244)
    if trucks:
        for x in (-7.916, 7.916):
            bogie(m, x)
    for j in range(7):
        x = -5.367+j*1.789
        m.box('steel' if j%3 else 'dark', x, 0, .304, 1.728, 2.254, .611)
        for s in (-1, 1):
            for k in range(4):
                m.box('frame', x, s*1.139, .385+k*.109, 1.278, .049, .062)
    loft(m, cream, [shoulder(x, 1.48, 3.276, 3.874, .164) for x in (rear, front)])
    for j in range(9):
        m.box('steel', centre, (j-4)*.239, 3.876, length, .021, .029)
    for x in (-3.75, 3.75):
        m.box('alum', x, 0, 3.885, 2.931, 1.681, .231, taper=(.94, .917))
        for k in range(9):
            m.box('frame', x-1.09+k*.263, 0, 4.117, .167, 1.383, .021)
    for s in (-1, 1):
        m.box(red, centre, s*1.427, .945, length, .135, .477)
        m.box(cream, centre, s*1.426, 1.421, length, .131, .399)
        m.box(red, centre, s*1.429, 1.819, length, .127, .129)
        m.box(red, centre, s*1.424, 3.257, length, .135, .195)
        m.box('black', centre, s*1.412, 1.941, length, .086, 1.321)
        door_x = [-9.011+i*4.166 for i in range(5)] if driver else [4.369*(i-2) for i in range(5)]
        stop = rear
        for x in door_x+[front+.826]:
            space = x-.826-stop
            mid = stop+space/2
            m.box('glass', mid, s*1.466, 1.981, space-.071, .046, 1.243)
            m.box('frame', mid, s*1.481, 2.09, .037, .028, 1.181)
            m.box('frame', mid, s*1.474, 3.003, space, .028, .043)
            if x < front:
                m.box('black', x, s*1.468, 1.105, 1.625, .064, 2.18)
                m.box('alum', x, s*1.478, 1.106, 1.703, .106, .058)
                for sign in (-1, 1):
                    w = x+sign*.396
                    m.box(red, w, s*1.492, 1.162, .772, .047, .823)
                    m.box(cream, w, s*1.512, 1.42, .771, .029, .399)
                    m.box('glass_dark', w, s*1.489, 2.025, .632, .049, 1.099)
                    m.box('alum', x+sign*.799, s*1.488, 1.181, .026, .041, 2.061)
            stop = x+.826
    for s in ((-1,) if driver else (-1, 1)):
        m.box('alum', 11.073*s, 0, 1.109, .169, 2.841, 2.312)
        m.box('black', 11.218*s, 0, 1.114, .311, 2.131, 2.232)
        for j in range(3):
            m.box('frame', (11.186+j*.087)*s, 0, 1.116, .052, 2.223, 2.32)
    if driver:
        cab(m, red, cream)
    if kind == 'power':
        pantograph(m)


def cap(m):
    # Station-end extension solely for trains in this 6A formation.
    m.box('cement', 0, 0, -2.33, 4.20, 11.87, 3.44)
    for s in (-1, 1):
        m.box('caution', 0, 5.17*s, 1.11, 4.2, .27, .022)
        m.box('glass_dark', 0, 5.67*s, 1.11, 4.19, .052, 1.64)
        m.box('steel', 0, 5.67*s, 2.70, 4.2, .17, .11)
        m.box('paint_b5242a', 0, 5.67*s, 2.18, 4.2, .059, .104)
        for x in (-2.04, 0, 2.04):
            m.box('alum', x, 5.67*s, 1.11, .093, .11, 2.07)
    for x in (-1.9, 0, 1.9):
        for s in (-1, 1):
            m.box('steel', 2.06, 2.823*s+x, 1.11, .068, .068, 1.17)
    for z in (1.55, 1.87, 2.23):
        m.box('steel', 2.06, 0, z, .066, 11.36, .059)


def build(dst):
    """Save reusable geometry only. Return JSON-compatible size and mesh costs."""
    specs = {'bike_1': (cycle, 1), 'bike_2': (cycle, 2), 'bike_3': (cycle, 3),
             'ebike_1': (scooter, 1), 'ebike_2': (scooter, 2),
             'car_1': (car, 1), 'car_2': (car, 2), 'car_3': (car, 3),
             'shuttle_1': (bus, True), 'bus_1': (bus, False),
             'metro_end': (metro, 'end'), 'metro_power': (metro, 'power'),
             'metro_car': (metro, 'car'), 'metro_cap': (cap,)}
    report = {}
    for key, (fn, *args) in specs.items():
        m = Mesh()
        fn(m, *args)
        pts, f, _, _ = m.arrays()
        if not key.startswith('metro_'):
            # Include mirrors and fenders when centring the parking envelope.
            x, y = (pts[:, :2].max(axis=0)+pts[:, :2].min(axis=0))*.5
            m.frame = (-float(x), -float(y), 0.)
            pts, f, _, _ = m.arrays()
        area = np.linalg.norm(np.cross(pts[f[:, 1]]-pts[f[:, 0]], pts[f[:, 2]]-pts[f[:, 0]]), axis=1)*.5
        # Every component has two oppositely directed uses per shared edge.
        edges = np.vstack((f[:, (0, 1)], f[:, (1, 2)], f[:, (2, 0)]))
        _, incidence = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
        if (incidence != 2).any() or len(np.unique(edges, axis=0)) != len(edges):
            raise ValueError((key, 'unexpected edge incidence or winding'))
        if (area <= 0).any() or (key != 'metro_cap' and abs(float(pts[:, 2].min())) > .0001):
            raise ValueError((key, 'unexpected ground contact or degenerate face'))
        dims = np.ptp(pts, axis=0)
        report[key] = {'size_m': [round(float(v), 4) for v in dims],
                       'vertices': len(pts), 'triangles': len(f)}
        note = 'Rail Z=0, platform top Z=1.11' if key == 'metro_cap' else 'Metres, +X forward, +Y left, wheel contact at Z=0'
        m.save(dst, key, 'Transit', prototype=True, note=note)
    return report


if __name__ == '__main__':
    import json
    print(json.dumps(build(Path(sys.argv[1])), indent=2))
