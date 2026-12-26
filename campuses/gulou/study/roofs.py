"""Exterior roof study. Heights from published elevations, profiles inferred.

All local frames look north at the south elevation before rotation. Positive
depth goes towards the viewer. Each skin, rib and trim has a closed underside.
Interlocking parts are separate solids, not a fused manufacturing mesh.
"""

from math import cos, pi, sin

import bpy
from mathutils import Vector

HALL_EAVE = 11.28
HALL_END = 34.90
BREAK = 7.08
GABLE = 28.39
TOWER_EAVE = 6.35
TOWER_Y = -6.60


def steps(lo, hi, n):
    return [lo + (hi - lo) * i / n for i in range(n + 1)]


class Face:
    """Batch repeated details by roof face and finish, with a rigid local frame."""

    def __init__(self, body, turn):
        self.prefix = body + "Roof_" + "SENW"[turn] + "_"
        self.y = TOWER_Y if body == "Tower" else 0
        self.turn = turn
        self.parts = {}

    def add(self, mat, coords, faces):
        vertices, indices = self.parts.setdefault(mat, ([], []))
        offset = len(vertices)
        for x, d, z in coords:
            xx, yy = ((x, -d), (d, x), (-x, d), (-d, -x))[self.turn]
            vertices.append((xx, self.y + yy, z))
        indices.extend(tuple(offset + i for i in face) for face in faces)

    def finish(self):
        for mat, (vertices, faces) in self.parts.items():
            name = self.prefix + mat
            mesh = bpy.data.meshes.new(name)
            mesh.from_pydata(vertices, [], faces)
            mesh.materials.append(bpy.data.materials[mat])
            mesh.update()
            obj = bpy.data.objects.new(name, mesh)
            bpy.context.collection.objects.link(obj)

    def slab(self, mat, top, faces, delta):
        # Top faces point out after the depth sign reversal. Side quads
        # connect only boundary edges, never two internal strips.
        n = len(top)
        edges = set()
        polys = list(faces)
        for face in faces:
            polys.append(tuple(i + n for i in reversed(face)))
            for a, b in zip(face, face[1:] + face[:1]):
                if (b, a) in edges:
                    edges.remove((b, a))
                else:
                    edges.add((a, b))
        polys.extend((b, a, a + n, b + n) for a, b in sorted(edges))
        self.add(mat, top + [tuple(a+b for a, b in zip(p, delta)) for p in top], polys)

    def panel(self, mat, corners, depth):
        """Vertical panel. Corners are counterclockwise in the x/z view."""
        self.slab(mat, corners, [tuple(range(len(corners)))], (0, -depth, 0))

    def box(self, mat, x, d, z, w, length, h):
        self.panel(mat, [(x + i*w/2, d + length/2, z + k*h/2)
                         for i, k in ((-1,-1), (1,-1), (1,1), (-1,1))], length)

    def skin(self, coords, xs, ds, thickness=.19):
        top = [coords(x, d) for d in ds for x in xs]
        n = len(xs)
        faces = [(i, i+n, i+n+1, i+1)
                 for i in range(len(top) - n) if (i+1) % n]
        self.slab("slate", top, faces, (0, 0, -thickness))

    def pipe(self, mat, path, radius, sides=6):
        """Closed sweep with optional per-ring radii, including sloped finials."""
        # Construct the rings in the original right-handed Blender frame.
        points = [Vector((x, -d, z)) for x, d, z in path]
        coords = []
        faces = []
        axis = (points[1] - points[0]).normalized()
        u = Vector((1, 0, 0) if abs(axis.x) < .9 else (0, 1, 0))
        for k, p in enumerate(points):
            tangent = (points[min(k+1, len(points)-1)] - points[max(k-1, 0)]).normalized()
            v = tangent.cross(u).normalized()
            u = v.cross(tangent).normalized()
            r = radius[k] if isinstance(radius, tuple) else radius
            for j in range(sides):
                t = 2 * pi * j / sides
                x, y, z = p + r * (u * cos(t) + v * sin(t))
                coords.append((x, -y, z))
                if k:
                    a = (k-1)*sides + j
                    b = (k-1)*sides + (j+1) % sides
                    faces.append((a, b, b+sides, a+sides))
        faces.extend([tuple(reversed(range(sides))),
                      tuple(range(len(coords)-sides, len(coords)))])
        self.add(mat, coords, faces)

    def tile(self, x, ds, height):
        self.pipe("tile", [(x, d, height(x, d) + .027) for d in ds], .076)
        # Round forward end with a raised medallion and recessed scallop.
        d = ds[-1]
        z = height(x, d)
        self.pipe("ridge", [(x, d+offset, z+.011) for offset in (-.065, .039, .051)],
                  (.084, .091, .067), 8)
        self.pipe("tile", [(x, d+.048, z+.011), (x, d+.06, z+.011)], .044, 8)
        self.panel("slate", [(x+dx, d+.02, z+dz) for dx, dz in
                             ((.02,-.055), (.138,-.193), (.255,-.055), (.21,-.024), (.05,-.024))],
                   .078)

    def eaves(self, half, d, inner, bottom, height, gap=0):
        # Continuous cornice, closed soffit and visible rafter tails.
        spans = [(-half, -gap), (gap, half)] if gap else [(-half, half)]
        count = round(half / .42)

        def outer(x):
            return height(x, d) - .12

        for start, stop in spans:
            xs = steps(start, stop, 24 if gap else 48)

            def base(x):
                # Retain the gap through the full soffit depth.
                ratio = (half*inner/d - gap)/(half - gap)
                return (gap if x >= 0 else -gap)*(1-ratio) + x*ratio

            for mat, r, drop in (("tile", .086, 0), ("wood", .071, .126)):
                self.pipe(mat, [(x, d-.084, outer(x)-drop) for x in xs], r)
            self.skin(lambda x, t: (base(x)*(1-t)+x*t, inner+(d-inner)*t,
                                    bottom*(1-t)+(outer(x)-.023)*t),
                      xs, [0, 1], .105)
            for x in steps(-half+.15, half-.15, 2*count):
                if start < x < stop:
                    self.pipe("wood", [(base(x), inner, bottom-.08),
                                       (x, d-.052, outer(x)-.14)], .096, 4)


def scroll(face, x, d, z, sign, scale=1, axial=False):
    """Small modeled ridge-end volute. The profile is a study, not a scan."""
    path = [(-.62, .04), (-.23, .15), (.025, .34), (.07, .54),
            (-.02, .70), (-.16, .75), (-.28, .70), (-.30, .58), (-.22, .53)]
    def point(u, v, depth):
        du = sign*u*scale
        dx, dd = (-depth, du) if axial else (du, depth)
        return x+dx, d+dd, z+v*scale

    face.pipe("ridge", [point(u, v, 0) for u, v in path],
              tuple(r * scale for r in (.18, .22, .16, .116, .097, .086, .08, .07, .059)), 9)
    face.pipe("slate", [point(u, v, .084*scale) for u, v in path], .033*scale, 6)


def main_height(x, d):
    t = d / HALL_EAVE
    lift = max(0, (abs(x)-26.25) / (HALL_END-26.25))
    return 10.81 + 6.91*(1-t)**1.525 + .79*t*lift**3 + .052*t**14


def hall_face(turn):
    face = Face("Hall", turn)
    # Leave the tower footprint free from the south roof skin and ribs.
    cut = -TOWER_Y - 10.485/2 + .035
    for side in (-1, 1):
        xs = steps(5.22, GABLE, 17)
        if side < 0:
            xs = [-x for x in reversed(xs)]
        face.skin(lambda x, d: (x, d, main_height(x, d)),
                  xs, steps(0, BREAK, 12) + steps(BREAK, HALL_EAVE, 7)[1:])
        # Triangular wing at each hip, extruded down from its curved surface.
        triangle = [(side*GABLE, BREAK, main_height(GABLE, BREAK))]
        faces = []
        for k in range(1, 8):
            t = k/7
            d = BREAK + t*(HALL_EAVE-BREAK)
            inner = len(triangle)
            for x in steps(GABLE, GABLE + (HALL_END-GABLE)*t, k):
                triangle.append((side*x, d, main_height(x, d)))
            for j in range(k):
                i = inner + j
                faces.append((i-k, i, i+1))
                if j:
                    faces.append((i-k-1, i, i-k))
        if side < 0:
            faces = [p[::-1] for p in faces]
        face.slab("slate", triangle, faces, (0, 0, -.19))
        # Close the attic behind the upswept hips. Each fascia follows the
        # curve at the bearing, without flattening the exposed soffit.
        ends = sorted((side*26.0, side*32.23))
        face.panel("wood", [(x, 9.55, 10.37) for x in ends] +
                   [(x, 9.55, main_height(x, 9.55)-.085)
                    for x in steps(ends[1], ends[0], 10)], .177)
        for d0, d1, r in [(0, BREAK, .168), (BREAK, HALL_EAVE, .152)]:
            ridge = []
            for d in steps(d0, d1, 18):
                x = GABLE + (HALL_END-GABLE)*max(0, (d-BREAK)/(HALL_EAVE-BREAK))
                z = main_height(x, d) + .171
                ridge.append((side*x, d, z))
            face.pipe("ridge", ridge, r, 9)
            face.pipe("slate", [(x, d, z-.185) for x, d, z in ridge], r*1.06, 8)
    face.skin(lambda x, d: (x, d, main_height(x, d)), [-5.22, 5.22],
              steps(0, cut, 3) if not turn else steps(0, BREAK, 12)+steps(BREAK, HALL_EAVE, 7)[1:])
    for x in steps(-34.65, 34.65, 252):
        start = 0
        if abs(x) > GABLE:
            start = BREAK + (HALL_EAVE-BREAK)*(abs(x)-GABLE)/(HALL_END-GABLE)
        if not turn and abs(x) < 5.22:
            face.pipe("tile", [(x, d, main_height(x, d)+.027) for d in steps(0, cut, 3)], .076)
        else:
            face.tile(x, steps(start, HALL_EAVE, max(1, round((HALL_EAVE-start)*1.6))), main_height)
    face.eaves(HALL_END, HALL_EAVE, 9.55, 10.457, main_height, gap=0 if turn else 5.22)
    if turn == 0:
        face.box("ridge", 0, 0, 17.856, 56.82, .49, .476)
        face.pipe("slate", [(-28.51, 0, 18.11), (28.51, 0, 18.11)], .157, 10)
        for side in (-1, 1):
            scroll(face, side*28.05, 0, 18.12, side, .953)
    face.finish()


def hall_end(turn):
    f = Face("Hall", turn)
    # Return roof from the triangular gable wall to the east / west lip.
    def edge(d):
        return BREAK + (HALL_EAVE-BREAK)*(d-GABLE)/(HALL_END-GABLE)

    def height(x, d):
        t = (d-GABLE)/(HALL_END-GABLE)
        side_z = main_height(d, min(HALL_EAVE, edge(d)))
        centre_z = 10.81 + (main_height(GABLE, BREAK)+.31-10.81)*(1-t)**1.48
        return centre_z + (side_z-centre_z)*(x / edge(d))**4

    f.skin(lambda t, d: (edge(d)*t, d, height(edge(d)*t, d)),
           steps(-1, 1, 36), steps(GABLE, HALL_END, 14))
    for x in steps(-11, 11, 80):
        start = GABLE + (HALL_END-GABLE)*max(0, (abs(x)-BREAK)/(HALL_EAVE-BREAK))
        f.tile(x, steps(start, HALL_END, max(1, round((HALL_END-start)*2))), height)
    f.eaves(HALL_EAVE, HALL_END, 32.23, 10.45, height)
    f.panel("wood", [(-9.55, 32.23, 10.37), (9.55, 32.23, 10.37)] +
            [(x, 32.23, height(x, 32.23)-.085) for x in steps(9.55, -9.55, 20)], .167)

    # Vertical web at the midpoint of each overhanging return. It joins
    # the cornice to the curved shell outboard of the bearing wall.
    web = [(-.075, 32.17, 10.397), (-.075, HALL_END-.04, 10.602)]
    web += [(-.075, d, height(0, d)-.081)
            for d in steps(HALL_END-.04, 32.17, 15)]
    f.slab("wood", web, [tuple(range(len(web)))], (.15, 0, 0))

    # Set the pale field of the gable back under the projecting bargeboards.
    wall = GABLE - .33
    profile = [(x, wall, main_height(GABLE, abs(x))-.075)
               for x in steps(BREAK, -BREAK, 32)]
    f.panel("stone", [(-BREAK, wall, 10.26), (BREAK, wall, 10.26)] + profile, .41)
    f.box("sill", 0, wall+.072, 12.455, 10.88, .45, .16)
    for s in (-1, 1):
        rake = [(s*x, GABLE+.055, main_height(GABLE, x)-.143)
                for x in steps(0, BREAK, 30)]
        f.pipe("slate", rake, .171, 8)
        f.pipe("ridge", [(x, d+.01, z-.222) for x, d, z in rake], .115, 8)
        for x in steps(.15, BREAK-.15, 27):
            z = main_height(GABLE, x)-.316
            f.pipe("tile", [(s*x, wall+.022, z), (s*x, GABLE+.129, z)], .116, 8)
    for n, z in ((3, 13.18), (2, 14.25)):
        for i in range(n):
            x = (i-(n-1)/2) * 1.74
            f.box("wood", x, wall+.028, z, 1.39, .086, .894)
            for dz in steps(-.36, .36, 6):
                f.box("ridge", x, wall+.095, z+dz, 1.31, .128, .064)
            f.box("slate", x, wall+.142, z, .059, .058, .90)
    f.box("wood", 0, wall+.08, 15.76, .154, .22, 1.83)
    for s in (-1, 1):
        f.pipe("ridge", [(0, wall+.158, 14.85), (s*.22, wall+.158, 15.045),
                         (s*.174, wall+.158, 15.212), (s*.48, wall+.158, 15.37)],
               (.102, .119, .078, .047))
    f.finish()


def tower_gable(turn):
    f = Face("Tower", turn)
    back, end = 3.54, 3.86
    shoulder = 3.22

    def rake(x):
        return 29.933 - 3.226*abs(x)/shoulder

    # Orthogonal ridges meet in four valleys. Each of the two upper slopes
    # starts at a diagonal valley, so no crossing roofs under the other face.
    for side in (-1, 1):
        f.skin(lambda u, t: (u, abs(u)+(end-abs(u))*t, rake(u)),
               [0, shoulder] if side > 0 else [-shoulder, 0], [0, 1], .209)
        for d in steps(.275, 3.82, 13):
            x = min(d, shoulder)
            f.pipe("tile", [(0, d, rake(0)+.039), (side*x, d, rake(x)+.039)], .082)
        if side == 1:
            f.pipe("slate", [(0, 0, rake(0)+.014),
                             (shoulder, shoulder, rake(shoulder)+.014)], .112)
        for d, h, r, m in [(3.88, .11, .168, "ridge"), (3.88, -.084, .116, "slate"),
                           (3.79, -.35, .175, "ridge"), (3.77, -.536, .08, "slate")]:
            f.pipe(m, [(0, d, rake(0)+h), (side*shoulder, d, rake(shoulder)+h)], r, 9)
        for x in steps(.134, 3.106, 14):
            z = rake(x)-.324
            f.pipe("tile", [(side*x, back, z), (side*x, 3.997, z)], .128, 9)
        scroll(f, side*1.725, 3.889, rake(1.725)+.197, -side, .50)

    # Field, mouldings and fine lattice. Only the south gable bears the
    # contemporary red star, as seen in the reference photograph.
    f.panel("slate", [(-3.31, back-.031, 25.25), (3.31, back-.031, 25.25),
                      (3.31, back-.031, 26.668), (0, back-.031, 29.823),
                      (-3.31, back-.031, 26.668)], .334)
    mat = "brass" if turn == 0 else "ridge"
    f.panel(mat, [(-3.12, back, 26.36), (3.12, back, 26.36), (0, back, 29.413)], .061)
    for x in steps(-2.59, 2.59, 38):
        h = 2.816 - abs(x)
        f.box("slate", x, back+.012, 26.534+h/2, .012, .027, h)
    for z in steps(26.64, 29.03, 20):
        f.box("wood", 0, back+.026, z, 2*(29.356-z), .033, .017)
    for side in (-1, 1):
        f.pipe(mat, [(0, back+.063, 29.289), (side*2.83, back+.063, 26.497)], .065, 8)
    f.box(mat, 0, back+.067, 26.561, 5.694, .108, .097)
    if turn == 0:
        star = [(0, 4.17, 27.695), (0, back-.05, 27.695)]
        for j in range(10):
            a = pi*j/5
            r = 1.347 if j % 2 == 0 else .592
            star.append((r*sin(a), 3.933 if j % 2 == 0 else 3.773, 27.695+r*cos(a)))
        f.add("red", star, [(0, 2+(j+1)%10, 2+j) for j in range(10)]
              + [(1, 2+j, 2+(j+1)%10) for j in range(10)])

    f.box("ridge", 0, end/2, 30.066, .418, end, .443)
    f.pipe("tile", [(0, 0, 30.307), (0, end, 30.307)], .143, 10)
    f.box("slate", 0, end-.117, 30.127, .433, .475, .772)
    f.box("ridge", 0, end-.117, 30.505, .51, .532, .10)
    scroll(f, 0, end-.145, 30.453, 1, 1.024, axial=True)
    for s in (-1, 1):
        f.pipe("ridge", [(s*.226, d, 30.222) for d in (.11, end-.27)], .045)
        for d in steps(.29, end-.42, 19):
            f.pipe("tile", [(s*.213, d, 30.042), (s*.213, d, 30.21)], .047)
    if turn == 0:
        # One central crown. The ridge ends read as volutes in both elevations.
        f.box("slate", 0, 0, 30.256, .628, .628, .608)
        f.box("ridge", 0, 0, 30.553, .724, .724, .099)
        rings = [(30.592, .34), (30.69, .357), (30.726, .219), (30.902, .218),
                 (30.97, .291), (31.048, .312), (31.824, .498), (32.051, .451),
                 (32.177, .261), (32.225, .085)]
        f.pipe("ridge", [(0, 0, z) for z, r in rings], tuple(r for z, r in rings), 14)

    # Lower skirt, running continuously around the four gables.
    def apron(x, d):
        t = (d-shoulder)/(TOWER_EAVE-shoulder)
        return 25.392 + 1.315*(1-t)**1.44 + .572*abs(x/d)**8*t**2

    f.skin(lambda u, d: (d*u, d, apron(d*u, d)),
           steps(-1, 1, 30), steps(shoulder, TOWER_EAVE, 12))
    for x in steps(-6.05, 6.05, 44):
        start = max(abs(x), shoulder)
        f.tile(x, steps(start, TOWER_EAVE, max(2, round(3*(TOWER_EAVE-start)))), apron)
    hip = [(d, d, apron(d, d)) for d in steps(shoulder, TOWER_EAVE, 17)]
    for z, radius, mat in [(-.035, .125, "tile"), (.116, .128, "slate"), (.234, .112, "ridge")]:
        f.pipe(mat, [(x, d, h+z) for x, d, h in hip], radius, 8)
    f.eaves(TOWER_EAVE, TOWER_EAVE, 5.206, 24.905, apron)
    f.panel("wood", [(-5.206, 5.206, 24.82), (5.206, 5.206, 24.82)] +
            [(x, 5.206, apron(x, 5.206)-.085) for x in steps(5.206, -5.206, 20)], .135)
    f.finish()


def build():
    for turn in range(4):
        if turn % 2:
            hall_end(turn)
        else:
            hall_face(turn)
        tower_gable(turn)
