"""NJU Xianlin, Line 2 close passes. Static doors, rolling-stock bodies in metres.

Keep transit.build.metro available for backgrounds. Detailed bodies follow the
same 22.8 m pitch, two 7.916 m pivot offsets, local +X nose and 1.110 m floor.
Exteriors follow the later white, dark-strip and red cars, with cab, window
and running gear profiles reconstructed from photographs, not factory sections.
The interior and equipment arrangement are representative. Both ends share one
model, so its service display has no fixed destination, train number or headlight
state. No motor, door, wheel or light animation is baked into these meshes.
"""
from __future__ import annotations

from functools import lru_cache
import json
from math import cos, degrees, pi, sin
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from transit.build import Mesh, bogie as basic_bogie, pantograph
from epigraphy import encode, mask_geometry
from mesh import indices, script

BODY = "paint_e7e6e3"
RED = "paint_c92b23"
DARK = "paint_171c25"
SEAL = "rub_171a1c"
SILL = "paint_aeb4b2"
LID = "paint_c9cbc7"
HARD = "paint_575c59"
TRIM = "paint_292d2e"
COOL = "paint_c2dadb"
REAR = -11.157
NOSE = 9.769
JOINT = 11.157


def _box(m, mat, x, y, z, width, depth, height, **options):
    """Centred at the design datum, unlike Mesh.box which starts at the base."""
    m.box(mat, x, y, z-.5*height, width, depth, height, **options)


def _round(x, z, width, height, r, n=3):
    """Counterclockwise in the local horizontal/up plane."""
    a, b = width/2, height/2
    if r == 0:
        return [(x-a, z-b), (x+a, z-b), (x+a, z+b), (x-a, z+b)]
    r = min(r, a-.0005, b-.0005)
    ring = []
    for k, (u, w) in enumerate(((a-r, b-r), (r-a, b-r), (r-a, r-b), (a-r, r-b))):
        for i in range(n+1):
            phi = (k+i/n)*pi/2
            ring.append((x+u+r*cos(phi), z+w+r*sin(phi)))
    return ring


def _skin(m, mat, a, b, smooth=False):
    """Loft two corresponding section rings; a outside b for a flat bezel."""
    n = len(a)
    m.poly(mat, a+b, [(j, (j+1) % n, n+(j+1) % n, n+j) for j in range(n)], smooth=smooth)


def _plate(m, mat, surface, x, z, width, height, r=.0, lift=0., bevel=.0, n=3):
    outline = [surface(u, w, lift) for u, w in _round(x, z, width, height, r, n)]
    if bevel:
        rim = [surface(u, w, lift-bevel) for u, w in _round(
            x, z, width+bevel*2, height+bevel*2, r+bevel if r else 0., n)]
        _skin(m, mat, rim, outline)
    size = len(outline)
    m.poly(mat, outline+[surface(x, z, lift)], [(j, (j+1) % size, size) for j in range(size)])


def _side(s, y):
    # Local horizontal axis grows to viewer right on both sides.
    return lambda u, z, d: (-s*u, s*(y+d), z)


def _aperture(m, face, x, z, width, height, r):
    def edge(reduction, lift):
        return [face(u, w, lift) for u, w in _round(
            x, z, width-2*reduction, height-2*reduction, r-reduction)]
    a, b, c = edge(0., .0), edge(.018, .007), edge(.046, -.014)
    _skin(m, DARK, [face(u, w, -.003) for u, w in _round(x, z, width+.003, height+.003, .003)], a)
    _skin(m, SEAL, a, b)
    _skin(m, "rub_272928", b, c)
    m.poly("crystal", c, [tuple(range(len(c)))])
    _skin(m, HARD, c, edge(.035, -.054))


def _door(m, s, x):
    outside = _side(s, 1.497)
    _box(m, SEAL, x, 1.449*s, 3.183, 1.63, .065, .113)
    _box(m, "steel", x, 1.469*s, 1.114, 1.727, .073, .034)
    for dx in (-.81, .0, .81):
        _box(m, SEAL, x+dx, s*1.463, 2.133, .025, .049, 2.029)
    for sign in (-1, 1):
        a = x+sign*.405
        for lo, hi, mat in (
            (1.131, 1.416, RED), (1.416, 1.821, BODY), (1.821, 1.938, RED),
            (1.938, 2.000, DARK), (3.007, 3.143, DARK),
        ):
            _box(m, mat, a, 1.464*s, (lo+hi)/2, .778, .060, hi-lo)
        for d in (-1, 1):
            _box(m, DARK, a+d*.343, s*1.464, 2.5035, .092, .060, 1.007)
        _aperture(m, outside, -s*a, 2.5035, .6, 1.010, .053)
        _box(m, "alum", a-sign*.377, s*1.496, 2.135, .011, .008, 1.986)
        _box(m, "alum", a, s*1.496, 1.183, .722, .006, .037)
        _box(m, "alum", a, s*1.499, 3.233, .763, .019, .017)
        _box(m, RED, a, s*1.499, 3.305, .757, .015, .116)
    for i in range(3):
        _box(m, "steel", x, s*(1.430+i*.018), 1.133, 1.714, .008, .006)
    _box(m, TRIM, x, s*1.501, 3.196, .187, .023, .060)
    _box(m, "paint_9c2f26", x, s*1.515, 3.195, .158, .012, .035)


def _panel(m, s, lo, hi):
    w, x = hi-lo, (hi+lo)/2
    for bottom, top, mat in (
        (1.109, 1.416, RED), (1.416, 1.821, BODY), (1.821, 1.938, RED),
    ):
        _box(m, mat, x, s*1.435, (bottom+top)/2, w, .110, top-bottom)
    if w < 1.5:
        _box(m, DARK, x, 1.435*s, 2.589, w, .11, 1.302)
        return
    for bottom, top in ((1.938, 2.003), (3.077, 3.240)):
        _box(m, DARK, x, s*1.457, (bottom+top)/2, w, .066, top-bottom)
    jamb = .164
    for e in (-1, 1):
        a = x+e*(w-jamb)/2
        _box(m, DARK, a, s*1.457, 2.540, jamb, .066, 1.074)
        _box(m, BODY, a, s*1.400, 2.589, jamb-.012, .048, 1.301)
        _box(m, "steel", a-e*(jamb-.014)/2, s*1.444, 2.542, .015, .073, 1.075)
    face = _side(s, 1.492)
    _aperture(m, face, -s*x, 2.540, w-2*jamb+.003, 1.077, .065)
    _box(m, COOL, x, s*1.404, 1.965, w-.053, .066, .044)
    for sign in (-1, 1):
        d = x+sign*(w*.5-.125)
        _box(m, SEAL, d, s*1.492, 2.179, .009, .006, 2.115)
        m.tube("steel", (d, s*1.488, 3.304), (d, s*1.502, 3.304), .014)
    _box(m, HARD, x, s*1.492, 1.142, w-.051, .009, .037)
    _saloon_bay(m, s, x, w)


def _saloon_bay(m, s, x, w):
    # A doorway on either side, longitudinal seating, stanchions and straps.
    span = w-.346
    _box(m, SILL, x, s*1.243, 1.309, span, .318, .373)
    _box(m, COOL, x, s*1.138, 1.534, span, .471, .079)
    _box(m, "paint_a5c7cb", x, s*1.308, 1.727, span, .065, .356,
          lean=(0, .081*s))
    _box(m, "steel", x, s*.938, 1.568, span, .036, .035)
    for q in (-1, 1):
        a = x+q*(span/2+.038)
        _box(m, COOL, a, s*1.134, 1.552, .04, .458, .773)
        m.tube("steel", (a, s*.871, 1.136), (a, s*.871, 2.953), .022)
        m.tube("steel", (a, s*.869, 2.953), (a, s*1.346, 3.185), .022)
        m.tube("steel", (a, s*.867, 1.884), (a, s*1.259, 1.996), .019)
    m.tube("steel", (x-span/2-.054, s*.866, 2.953), (x+span/2+.054, s*.866, 2.953), .021)
    for i in range(5):
        a = x+(i-2)*span/5
        _box(m, TRIM, a, s*.866, 2.892, .041, .019, .123)
        for q in (-1, 1):
            m.tube(RED, (a, s*.866, 2.856), (a+q*.062, s*.866, 2.751), .012, n=6)
        m.tube(RED, (a-.062, s*.866, 2.751), (a+.062, s*.866, 2.751), .014, n=6)
    for i in range(4):
        _box(m, "paint_719496", x+(i-1.5)*span/5, s*1.127, 1.575, .008, .417, .005)
    _box(m, BODY, x, s*1.375, 3.168, span+.204, .148, .204)
    _box(m, RED, x, s*1.297, 3.162, span*.87, .014, .018)
    for i in range(11):
        _box(m, TRIM, x+span*.075*(i-5), s*1.288, 3.163, .026, .009, .034)


def _gangway(m, x, s):
    _box(m, BODY, x, 0, 2.378, .072, 2.866, 2.470)
    for y in (-1.176, 1.176):
        _box(m, HARD, x+s*.051, y, 2.431, .045, .346, 1.947)
        for z in (1.481, 2.569, 3.319):
            _box(m, "steel", x+s*.075, y, z, .044, .219, .044)
    # Rigid render proxies for the folding diaphragm. Bevel away both
    # corners so two independently yawing bodies clear on the tight curves.
    for i, (inset, extent, width, height) in enumerate((
            (.03, .121, .981, 2.275), (.045, .071, 1.063, 2.402),
            (.081, .103, 1.063, 2.392), (.113, .136, 1.063, 2.377))):
        peak = .224 if i == 3 else extent
        contour = [(inset,-width), (extent,-width)]
        if peak > extent:
            contour.append((peak, .0))
        contour.extend([(extent,width), (inset,width)])
        if s < 0:
            contour.reverse()
        lo, hi = [[(x+s*u, y, 2.266+side*.5*height) for u, y in contour] for side in (-1,1)]
        mat = SEAL if i else TRIM
        _skin(m, mat, lo, hi)
        m.poly(mat, lo[::-1])
        m.poly(mat, hi)
    _box(m, "steel", x+s*.083, 0, .748, .229, .341, .238)
    _box(m, HARD, x+s*.152, 0, .735, .124, .690, .327)


def _roof(m, lo, hi):
    # Integral curved cant rail, replaceable HVAC service panels and fan guards.
    width = hi-lo
    x = (lo+hi)/2
    arc = [(1.49, 3.365), (1.477, 3.478), (1.43, 3.579), (1.331, 3.673),
           (1.202, 3.714), (.83, 3.749), (.421, 3.769), (0., 3.776)]
    cross = arc+[(-y, z) for y, z in arc[:-1][::-1]]
    for (y0, z0), (y1, z1) in zip(cross, cross[1:]):
        m.poly(BODY if min(z0, z1)<3.675 else LID,
               [(lo, y0, z0), (lo, y1, z1), (hi, y1, z1), (hi, y0, z0)],
               [(0, 1, 2, 3)])
    for edge, sign in ((lo, -1), (hi, 1)):
        ids = tuple(range(len(cross)))
        m.poly(BODY, [(edge, y, z) for y, z in cross], [ids if sign>0 else ids[::-1]])
    _box(m, COOL, x, 0, 3.318, width, 2.852, .166)
    for s in (-1, 1):
        _box(m, RED, x, s*1.455, 3.306, width, .070, .132)
        _box(m, "alum", x, s*1.485, 3.393, width, .029, .027)
        _box(m, SILL, x, s*.744, 3.226, width-.319, .247, .027)
        _box(m, "bulb", x, s*.744, 3.209, width-.422, .172, .011)
        _box(m, SILL, x, s*1.129, 3.845, width-.252, .048, .047)
        for a in range(9):
            b = x+(a-4)*width*.106
            _box(m, HARD, b, s*1.129, 3.753, .066, .065, .149)
            _box(m, "alum", b, s*1.126, 3.713, .278, .081, .049)
    for a in (-4.662, 3.224):
        _box(m, HARD, a, 0, 3.772, 3.968, 1.917, .134)
        _box(m, LID, a, 0, 3.948, 3.925, 1.873, .253)
        for s in (-1, 1):
            for j in range(4):
                _box(m, TRIM, a, s*.940, 3.884+.043*j, 3.564, .012, .018)
            _box(m, HARD, a+s*1.427, 0, 4.077, .837, 1.746, .032)
            for j in range(10):
                _box(m, SILL, a+s*(1.094+j*.071), 0, 4.105, .042, 1.678, .032)
            b = a+s*.481
            m.tube(TRIM, (b, 0, 4.072), (b, 0, 4.092), .446, n=24)
            m.tube(HARD, (b, 0, 4.082), (b, 0, 4.106), .094, n=12)
            for i in range(8):
                q = i*pi/8
                m.tube(SILL, (b+.461*cos(q), .461*sin(q), 4.112),
                       (b-.461*cos(q), -.461*sin(q), 4.112), .009, n=5)


def _chassis(m, lo, hi):
    _box(m, TRIM, (lo+hi)/2, 0, .951, hi-lo-.049, 2.641, .203)
    _box(m, "grit_888786", (lo+hi)/2, 0, 1.080, hi-lo, 2.914, .060)
    for s in (-1, 1):
        _box(m, "alum", (lo+hi)/2, s*1.427, .928, hi-lo-.052, .148, .049)
        _box(m, RED, (lo+hi)/2, s*1.407, 1.018, hi-lo, .115, .182)
        _box(m, HARD, (lo+hi)/2, s*1.376, .926, hi-lo-.037, .127, .074)
        m.tube(TRIM, (lo+.614, s*1.22, .813), (hi-.619, s*1.22, .813), .05)
    for x, w in ((-5.16, 1.23), (-3.5, 1.892), (-1.81, 1.375), (-.054, 1.882),
                 (1.96, 1.938), (3.893, 1.579), (5.14, .764)):
        _box(m, TRIM, x, 0, .574, w, 2.207, .512)
        for s in (-1, 1):
            _box(m, HARD, x, s*1.120, .565, w-.083, .068, .457)
            _box(m, TRIM, x, s*1.169, .565, w-.163, .031, .328)
            for i in range(5):
                _box(m, HARD, x, s*1.198, .437+i*.064, w-.184, .033, .024)
            for k in (-1, 1):
                _box(m, "steel", x+k*(w/2-.111), s*1.215, .809, .043, .031, .098)


# Cab datum rows: z, centre x, half front width, gentle bow, side tangent x, side y.
_CAB = (
    (.916, 11.183, 1.107, .131, 10.535, 1.465),
    (1.416, 11.284, 1.125, .141, 10.663, 1.487),
    (1.821, 11.326, 1.127, .128, 10.683, 1.488),
    (1.938, 11.330, 1.123, .122, 10.623, 1.488),
    (2.041, 11.325, 1.116, .121, 10.592, 1.488),
    (3.081, 11.072, 1.064, .124, 10.392, 1.488),
    (3.342, 10.986, 1.031, .126, 10.279, 1.488),
    (3.539, 10.814, .989, .123, 10.186, 1.449),
    (3.691, 10.523, .906, .116, 10.048, 1.277),
    (3.752, 10.263, .724, .089, 9.947, .754),
)


def _cab_face(y, z, lift):
    for a, b in zip(_CAB, _CAB[1:]):
        if z <= b[0]+1e-7:
            t = max(0., (z-a[0])/(b[0]-a[0]))
            x, radius, bow = (a[i]*(1.-t)+b[i]*t for i in range(1, 4))
            return x-bow*(y/radius)**2+lift, y, z
    raise ValueError((y, z))


def _cab_outline(row):
    z, x, r, offset, tangent, width = row
    a = [(NOSE, -width, z)]
    for i in range(5):
        phi = (pi/2)*(1-i/5)
        a.append((tangent+(x-offset-tangent)*cos(phi), -r-(width-r)*sin(phi), z))
    a.extend([_cab_face((i-6)*r/6, z, .0) for i in range(7)])
    return a+[(x, -y, z) for x, y, z in a[:-1][::-1]]


def _skirt(m):
    # Split chin, brake hose loops, coupling pocket and two recessed vents.
    for s in (-1, 1):
        # Swept skirt: broad at the belt, turned under into a rounded chin.
        section = [(9.583,.935,1.428), (11.154,.935,1.446), (11.153,.711,1.437),
                   (11.113,.545,1.404), (11.025,.410,1.345), (10.893,.333,1.301),
                   (10.716,.297,1.271), (10.122,.297,1.271), (9.866,.401,1.341),
                   (9.694,.553,1.419)]
        outside = [(x, s*y, z) for x, z, y in section]
        inside = [(x, s*.579, z) for x, z, _ in section]
        a, b = (outside, inside) if s>0 else (inside, outside)
        _skin(m, BODY, b, a, smooth=True)
        m.poly(BODY, a)
        m.poly(BODY, b[::-1])
        m.box(TRIM, 11.129, s*1.010, .672, .093, .512, .219)
        for i in range(3):
            m.box(HARD, 11.185, s*1.010, .697+i*.076, .063, .477, .023)
        # The damper housing remains well above the rail head.
        m.box(HARD, 10.356, s*.337, .613, 1.423, .154, .261)
        m.tube(SEAL, (11.075, s*.192, .659), (11.110, s*.333, .427), .022)
        m.tube(SEAL, (11.110, s*.333, .427), (10.724, s*.221, .478), .022)
    m.box(TRIM, 11.059, 0, .639, .585, .464, .303)
    m.box(HARD, 11.296, 0, .659, .132, .519, .211)
    for s in (-1, 1):
        m.tube(SEAL, (11.357, .154*s, .766), (11.385, .154*s, .766), .057, n=10)


def _windscreen(m):
    # The separate central door and paired glazing sit inside white cheeks.
    centre = (RED, BODY, BODY, BODY, "crystal", DARK, DARK, DARK, DARK)
    side = (RED, BODY, RED, RED, "crystal", RED, BODY, BODY, BODY)
    courses = [_cab_outline(row) for row in _CAB]
    for k, (a, b) in enumerate(zip(courses, courses[1:])):
        n = len(a)
        for i in range(n-1):
            u = min(i, n-2-i)
            if u >= 6:
                colour = centre[k]
            elif u == 0:
                colour = side[k]
            elif u >= 5 and k >= 2:
                colour = BODY
            elif k == 4:
                colour = RED
            else:
                colour = side[k]
            m.poly(colour, [a[i], a[i+1], b[i+1], b[i]], [(0, 1, 2, 3)])
    m.poly(DARK, courses[-1], [tuple(range(len(courses[-1])))])
    m.poly(TRIM, courses[0], [tuple(reversed(range(len(courses[0]))))])
    for end in (-1, 1):
        # Ring of black frit on the cab side pane.
        panel = [edge[-i-1 if end>0 else i] for edge in courses[4:6] for i in (0, 1)]
        for a, b in ((0, 1), (1, 3), (3, 2), (2, 0)):
            m.bar(SEAL, panel[a], panel[b], .055)
        # Tapered red tower with circular upper marker and LED optics.
        for z, t in ((1.416, 1.821), (1.821, 1.938), (1.938, 2.041)):
            def edge(u, h):
                return _cab_face(end*(u+.183*(h-1.416)), h, .011)
            pts = [edge(.510, z), _cab_face(end*1.093, z, .011),
                   _cab_face(end*1.093, t, .011), edge(.510, t)]
            m.poly(RED, pts if end>0 else pts[::-1])
        for a, b in ((.064, .066), (1.061, 1.023)):
            m.bar(DARK, _cab_face(end*a, 2.032, .018), _cab_face(end*b, 3.093, .016), .090, .051)
        # Blade, pivot cap, arm and linkage are at distinct offsets on the bow.
        a, b = _cab_face(end*.443, 1.893, .046), _cab_face(end*.817, 2.287, .047)
        m.tube(SEAL, a, b, .019)
        m.tube(HARD, a, _cab_face(end*.443, 1.893, .078), .043, n=10)
        m.tube(SEAL, _cab_face(end*.535, 2.020, .069), _cab_face(end*.975, 2.545, .058), .017)
        for z, lens, r in ((1.893, "paint_6b0d14", .068), (1.610, "paint_cecdc0", .128)):
            u = end*.826
            m.tube("steel", _cab_face(u, z, .004), _cab_face(u, z, .039), r, n=20)
            m.tube(SEAL, _cab_face(u, z, .036), _cab_face(u, z, .052), r*.89, n=20)
            m.tube(lens, _cab_face(u, z, .049), _cab_face(u, z, .059), r*.72, n=20)
            if r>.1:
                for k in range(6):
                    v, h = u+.059*cos(k*pi/3), z+.059*sin(k*pi/3)
                    m.tube("alum", _cab_face(v, h, .042), _cab_face(v, h, .074), .018)
        _plate(m, HARD, _cab_face, end*.854, 3.211, .196, .117, .017, .018)
        for i, mat in enumerate((BODY, "ruby")):
            _plate(m, mat, _cab_face, end*(.818+.068*i), 3.211, .049, .052, .024, .038)
    for a, b in zip(_CAB[:5], _CAB[1:5]):
        m.bar(HARD, _cab_face(0, a[0], .007), _cab_face(0, b[0], .007), .009, .008)
    m.bar(DARK, _cab_face(0, 2.041, .0), _cab_face(0, 3.081, .0), .091, .053)
    _plate(m, SEAL, _cab_face, 0, 3.210, 1.179, .223, .048, .025, .013)
    _skirt(m)
    _box(m, COOL, 9.078, 0, 2.213, .103, 2.747, 2.229)
    _box(m, HARD, 10.125, 0, 1.610, 1.689, 2.143, .644)
    _box(m, DARK, 10.344, 0, 1.936, .677, 2.116, .116)
    for y in (-.593, 0., .593):
        _box(m, TRIM, 10.404, y, 2.061, .312, .498, .169)
        _box(m, "paint_658892", 10.574, y, 2.061, .024, .424, .102)
    _box(m, TRIM, 9.668, -.475, 1.696, .481, .522, .177)
    _box(m, SEAL, 9.413, -.475, 2.072, .137, .515, .767, lean=(-.117, 0))


def _crew(m, s, x):
    # Recessed single leaf and side observation pane.
    _box(m, BODY, x, s*1.447, 1.6185, .778, .092, .405)
    _box(m, RED, x, s*1.447, 1.922, .778, .092, .202)
    _box(m, RED, x, s*1.447, 1.259, .778, .092, .314)
    _box(m, DARK, x, s*1.447, 3.135, .778, .092, .210)
    for k in (-1, 1):
        _box(m, DARK, x+k*.351, s*1.447, 2.525, .076, .092, 1.011)
        _box(m, SEAL, x+k*.396, s*1.442, 2.150, .013, .097, 2.19)
    _aperture(m, _side(s, 1.496), -s*x, 2.525, .628, 1.013, .100)
    _box(m, "steel", x-.253, s*1.509, 1.633, .041, .039, .169)
    _box(m, "steel", x, s*1.461, 1.116, .802, .078, .033)


def bogie(m, a):
    """Body pivots remain separate from the axles; keep the validated wheel profile."""
    basic_bogie(m, a)
    for s in (-1, 1):
        y = s*1.005
        _box(m, TRIM, a, y, .519, 1.918, .191, .239)
        _box(m, HARD, a, y, .706, 1.247, .184, .102)
        for k in (-1, 1):
            x = a+k*1.176
            _box(m, TRIM, x, y, .418, .357, .191, .288)
            m.tube(HARD, (x, 1.168*s, .416), (x, 1.234*s, .416), .122, n=14)
            m.tube(TRIM, (x, 1.236*s, .416), (x, 1.246*s, .416), .069, n=10)
            for j in range(5):
                u, z = x+.094*cos(j*2*pi/5), .416+.094*sin(j*2*pi/5)
                m.tube("steel", (u, 1.230*s, z), (u, 1.245*s, z), .014, n=6)
            # Static spring stack and damper. No spoke geometry that would
            # suggest wheel rotation without an axle phase channel in the rig.
            b = x-k*.296
            m.tube(HARD, (b, y, .311), (b, y, .663), .090)
            for j in range(5):
                z = .333+.062*j
                m.tube(TRIM, (b, y, z), (b, y, z+.037), .113, n=10)
            m.tube(TRIM, (x, s*1.103, .429), (a+k*.666, s*1.133, .739), .035)
            m.tube(HARD, (a+k*.831, s*1.133, .633), (a+k*.586, s*1.140, .789), .052)
            m.bar(HARD, (x+k*.297, y, .564), (x+k*.335, y, .323), .085, .141)
            # Axle guides and brake air hose, kept within the running gear envelope.
            m.bar(HARD, (x, s*1.180, .259), (x-k*.397, s*1.180, .304), .058, .067)
            m.tube(TRIM, (x, s*1.134, .258), (x, s*1.217, .258), .041, n=10)
            hose = ((.12,.597), (.33,.613), (.49,.563), (.592,.409), (.816,.384),
                    (1.015,.526), (1.181,.573), (1.427,.586))
            for (i,z),(j,t) in zip(hose,hose[1:]):
                m.tube("rub_53463c", (a+k*i,s*1.213,z), (a+k*j,s*1.213,t), .016, n=6)
        m.tube(TRIM, (a, 1.132*s, .422), (a, 1.132*s, .788), .097, n=12)
        for z in (.506, .583, .660):
            m.tube(HARD, (a, 1.132*s, z), (a, 1.132*s, z+.043), .113, n=10)


def metro(m, kind, *, trucks=True, marks=None):
    """Drop-in detailed body. With trucks=False, instantiate bogie(m,0) separately."""
    if kind not in ("end", "car", "power"):
        raise ValueError(kind)
    driver = kind == "end"
    front = NOSE if driver else JOINT
    _chassis(m, REAR, front)
    _roof(m, REAR, front)
    _gangway(m, REAR, -1)
    doors = [-9.011+i*4.166 for i in range(5)] if driver else [4.369*(i-2) for i in range(5)]
    for s in (-1, 1):
        x = REAR
        for centre in doors:
            _panel(m, s, x, centre-.824)
            _door(m, s, centre)
            x = centre+.824
        if driver:
            _panel(m, s, x, front-.805)
            _crew(m, s, front-.4025)
        else:
            _panel(m, s, x, front)
    if driver:
        _windscreen(m)
    else:
        _gangway(m, JOINT, 1)
    if kind == "power":
        for s in (-1, 1):
            m.box(SILL, 6.503, s*.316, 3.711, 2.053, .217, .157)
            for x in (5.68, 7.34):
                m.box(HARD, x, s*.316, 3.825, .357, .315, .060)
        pantograph(m)
    if trucks:
        for a in (-7.916, 7.916):
            bogie(m, a)
    _insignia(m, driver, marks)


@lru_cache(maxsize=32)
def _glyph(word):
    font = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 156, index=2)
    l, t, r, b = font.getbbox(word)
    image = Image.new("L", (r-l+26, b-t+26))
    ImageDraw.Draw(image).text((13-l, 13-t), word, fill=255, font=font)
    return encode([mask_geometry(np.asarray(image)>127, 4., tol=1.14)])[0]


def _letters(m, word, x, y, z, width, height, tag=TRIM):
    """Very thin printed film. Flat triangulated faces keep the English lines cheap."""
    g = _glyph(word)
    scale = min(width/g["width"], height)
    for shape in g["faces"]:
        xy, faces = indices(np.array(shape["triangles"]))
        m.batch(tag, np.column_stack((x+xy[:, 0]*scale, np.full(len(xy), y), z+xy[:, 1]*scale)), faces)


def _insignia(m, driver, marks):
    if not driver:
        return
    # An intentionally route-only display, shared by the two directions.
    g = _glyph("2 号线")
    for shape in g["faces"]:
        xy, faces = indices(np.array(shape["triangles"]))
        pts = [_cab_face(.112*x, 3.207+.112*z, .043) for x,z in xy]
        m.batch("bulb", pts, faces)
    if marks is None:
        return
    data = json.loads((Path(marks)/"flank.json").read_text())
    for s in (-1, 1):
        p = Mesh((8.706, s*1.491, 180. if s>0 else 0.))
        for j, mat in enumerate(("paint_dc271b", BODY)):
            script(p, data, "flank", j, (0., -.005-.005*j, 2.759), .437, .005, mat=mat)
        m.merge(p)


def _banner(north, outside):
    """Same 8.50 m suspended frame as approaches.metro.station."""
    m = Mesh()
    # Panels on the platform and train faces have separate clearances. The
    # outside face sits beyond the original 135+18 mm raised Chinese letters.
    y = -.174 if outside else -.129
    m.box(RED, 0, y+.026, 2.210, 8.494, .047, .91)
    m.box("inlay", 0, y, 2.350, 8.481, .032, .704)
    m.box(HARD, 0, y, 2.337, 8.479, .036, .015)
    m.box(HARD, 0, y, 3.052, 8.479, .036, .013)
    if not outside:
        m.box(TRIM, -.367, y-.016, 2.35, .012, .011, .709)
    y -= .022
    centre = .0 if outside else -2.201
    _letters(m, "南大仙林校区", centre, y, 2.760, 2.421, .296)
    _letters(m, "NJU XIANLIN CAMPUS", centre, y, 2.523, 2.407, .106)
    if outside:
        return m
    dest = ("鱼嘴", "YUZUI") if north else ("经天路", "JINGTIANLU")
    stop = ("羊山公园", "YANGSHANGONGYUAN") if north else dest
    m.box(TRIM, .043, y, 2.674, .367, .009, .058)
    for s in (-1, 1):
        m.bar(TRIM, (-.143, y, 2.704), (.036, y, 2.704+s*.158), .066, .008)
    m.box(RED, .481, y, 2.507, .234, .009, .397)
    _letters(m, "2", .481, y-.007, 2.702, .196, .307, "white")
    for u, w, text, label in ((.808, .299, ("往", "To"), True),
                              (1.462, .926, dest, False),
                              (2.459, .796, ("下一站", "Next Station"), True),
                              (3.543, 1.210, stop, False)):
        _letters(m, text[0], u, y, 2.731 if label else 2.765, w, .151 if label else .221)
        _letters(m, text[1], u, y, 2.567, w, .071 if label else .087)
    return m


def station(stage, marks=None):
    """Static bilingual signs. Pass the full stage.json or its rail member."""
    rail = stage.get("rail", stage)
    m = Mesh((*rail["anchor"], degrees(rail["yaw"])), rail["station_z"]+1.11)
    back = _banner(False, True)
    for s in (-1, 1):
        inward = _banner(s>0, False)
        # Looking from the island, west is left on the north face. East
        # is left on the south face. Do not invert the characters.
        for outside, panel in ((True, back), (False, inward)):
            for x in (-44, -11, 14, 41):
                panel.frame = x, s*5.49, 180. if (s>0)==outside else .0
                m.merge(panel)
    return m
