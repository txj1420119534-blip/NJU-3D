"""Exterior roof study. Heights from published elevations, profiles inferred.

All local frames look north at the south elevation before rotation. Positive
depth goes towards the viewer. Each skin, rib and trim has a closed underside.
Interlocking parts are separate solids, not a fused manufacturing mesh.
"""

from math import cos, pi, sin

import bpy
from mathutils import Vector

from dimensions import CY as TOWER_Y, TOWER, DEPTH, SPAN

HALL_EAVE = 11.40
# Set back for the 98.3 mm projected hip cap, 70 m overall span.
HALL_END = 34.90168
BREAK = 7.08
GABLE = 28.39
TOWER_EAVE = 6.35
BEARING = DEPTH/2
NOTCH = TOWER/2-.0225
SEAT = TOWER/2-.0365


def steps(lo, hi, n):
    return [lo + (hi - lo) * i / n for i in range(n + 1)]


class Face:
    """Batch repeated details by roof face and finish, with a rigid local frame."""

    def __init__(self, body, turn):
        self.prefix = body + "Roof_" + "SENW"[turn] + "_"
        self.tower = body == 'Tower'
        self.y = TOWER_Y if self.tower else 0
        self.turn = turn
        self.parts = {}
        self.curved = {}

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
            # Only turned clay surfaces share shading normals across facets.
            # Keep terminal caps, timber, drip profiles and relief edges hard.
            smooth = self.curved.get(mat)
            if smooth:
                flags = [False]*len(faces)
                for a,b in smooth:
                    flags[a:b] = [True]*(b-a)
                mesh.polygons.foreach_set('use_smooth',flags)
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
        if sides >= 6 and mat in ('tile','ridge','slate'):
            end = len(self.parts[mat][1])
            self.curved.setdefault(mat,[]).append((end-len(faces), end-2))

    def tile(self, x, ds, height):
        # Lapped barrels. Exaggerate the exposed lip by a few millimetres
        # so the stepped joint survives beyond close-up shots.
        course = [(ds[0], .074)]
        for b in ds[1:]:
            if self.tower or b > ds[-1]-1.85:
                course.extend([(b-.033, .083), (b-.016, .087)])
            course.append((b, .075))
        self.pipe("tile", [(x, t, height(x, t)+.024) for t, _ in course],
                  tuple(r for _, r in course), 8 if self.tower else 6)
        d = ds[-1]
        z = height(x, d)
        if self.tower:
            # Curved pan tiles. The U-profile sits between raised barrels and
            # drains out over the pointed ceramic drip. Lower the shaded seat.
            spans = [.045, .095, .143, .191, .23]
            rows = [(ds[0],.005)]
            for b in ds[1:]:
                rows.extend([(b-.009,.017), (b,.004)])
            def gutter(dx, row):
                t, joint = row
                # Trim the uphill corners to the diagonal hip.
                t += max(0, abs(x+dx)-ds[0])*(d-t)/(d-ds[0])
                return x+dx, t, height(x+dx,t)+joint+3.24*(dx-.1375)**2
            self.skin(gutter, spans, rows, .034)
        self.roundel(x, d, z+.006)
        # Pointed drip edge between two adjacent pan tiles.
        self.panel("slate", [(x+dx, d+.02, z+dz) for dx, dz in
                             ((.02,-.055), (.138,-.193), (.255,-.055), (.21,-.024), (.05,-.024))],
                   .078)
        self.panel("tile", [(x+dx, d+.034, z+dz) for dx, dz in
                            ((.068,-.061), (.138,-.156), (.208,-.061))], .019)

    def roundel(self, x, d, z):
        """Cast tile end. Recessed face, proud rim and a coiled relief."""
        profile = [(-.067, .083), (.041, .099), (.062, .087), (.062, .068), (.045, .062)]
        n = 24 if self.tower else 10
        pts = [(x+r*cos(2*pi*j/n), d+t, z+r*sin(2*pi*j/n))
               for t, r in profile for j in range(n)]
        quads = []
        for k in range(len(profile)-1):
            for j in range(n):
                a, b = k*n+j, k*n+(j+1)%n
                quads.append((a,b,b+n,a+n))
        self.add("ridge", pts, quads+[tuple(reversed(range(n))), tuple(range(len(pts)-n,len(pts)))])
        # A stylised coiling dragon in bas-relief, mirrored at alternate
        # positions. The archive identifies the motif, not its exact carving.
        coil = [(46,6), (49,29), (31,27), (26,47), (19,38), (2,56),
                (2,46), (-21,46), (-40,34), (-53,10), (-50,-19),
                (-32,-43), (-6,-56), (26,-47), (46,-25), (30,-30),
                (34,-11), (17,-27), (-2,-33), (-23,-24), (-29,-2),
                (-20,18), (-1,27), (13,15), (3,7), (12,-6), (33,5)]
        sign = 1 if round(x/.275)%2 else -1
        self.panel("tile", [(x+sign*u*.001, d+.06, z+v*.001)
                            for u,v in coil[::sign]], .019)
        if self.tower:
            self.pipe("ridge", [(x+sign*.025,d+t,z+.019) for t in (.056,.065)],
                      (.008,.006), 8)
            self.pipe("tile", [(x-sign*.01,d+t,z-.006) for t in (.041,.058,.065)],
                      (.015,.013,.006), 8)

    def eaves(self, half, d, inner, bottom, height, gap=0):
        # Continuous cornice, closed soffit and visible rafter tails.
        spans = [(-half, -gap), (gap, half)] if gap else [(-half, half)]
        count = round(half / .42)
        # Common wall corner under both plates, even on a non-square hip.
        root = inner if self.tower else (BEARING if self.turn%2 else SPAN/2)

        def outer(x):
            return height(x, d) - .12

        for start, stop in spans:
            xs = steps(start, stop, 24 if gap else 48)

            def base(x):
                # Retain the gap through the full soffit depth.
                ratio = (root - gap)/(half - gap)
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
            (-.02, .70), (-.16, .75), (-.28, .70), (-.30, .58), (-.20, .55), (-.158, .606)]
    def point(u, v, depth):
        du = sign*u*scale
        dx, dd = (-depth, du) if axial else (du, depth)
        return x+dx, d+dd, z+v*scale

    def stroke(mat, curve, depth, radii):
        face.pipe(mat, [point(u, v, depth*scale) for u, v in curve],
                  tuple(r*scale for r in radii), 9)

    stroke("tile", [(-.821,-.077), (-.68,-.025), (-.559,.035)],
           0, (.057,.132,.171))
    # Raised spiral and solid crest cheek, after the west ridge silhouette.
    stroke("tile", [(-.27,.125),(-.14,.387),(-.126,.589),(-.16,.674)],
           0, (.148,.186,.159,.106))
    stroke("tile", path, 0, (.18, .22, .16, .116, .104, .086, .086, .074, .067, .047))
    # Curled silhouette and recessed cheek are visible in the photographs.
    # Eye, brow, scales and paired tendrils are interpretive relief detail.
    for side in (-1, 1):
        stroke("ridge", path[2:], side*.123, (.05,.044,.036,.033,.03,.028,.022,.015))
        stroke("tile", [(-.522,.063), (-.217,.118), (-.08,.282), (-.105,.447)],
               side*.172, (.041,.061,.039,.021))
        for u,v in ((-.5,.038),(-.505,.15)):
            stroke("ivory", [(u,v),(u-.018,v+.045)], side*.163, (.014,.026))
        stroke("slate", [(-.59,.084), (-.36,.089), (-.17,.153), (-.018,.317)],
               side*.167, (.035,.056,.047,.021))
        stroke("tile", [(-.37,.209), (-.27,.377), (-.217,.442), (-.24,.57)],
               side*.127, (.082,.068,.045,.013))
        for k in range(4):
            u,v = -.52+.085*k, .14+.047*k
            stroke("ridge", [(u-.038,v+.021),(u,v-.014),(u+.029,v+.017)],
                   side*(.172+.009*k), (.009,.023,.011))
        for m, a, b, r in [("slate",.122,.186,.076), ("ivory",.18,.211,.047),
                           ("slate",.209,.224,.023)]:
            face.pipe(m, [point(-.076,.302,side*t*scale) for t in [a,b]], r*scale, 9)
        stroke("ridge", [(-.22,.34),(-.107,.39),(-.011,.366),(.06,.43)],
               side*.155, (.012,.036,.028,.011))
        stroke("ridge", [(-.41,.028),(-.246,-.033),(-.018,.008),(.15,.134),(.20,.27)],
               side*.101, (.021,.039,.049,.035,.01))
    stroke("tile", [(-.25,.044),(.02,.089),(.154,.149),(.16,.222)],
           0, (.135,.148,.112,.064))


def main_height(x, d):
    t = d / HALL_EAVE
    lift = max(0, (abs(x)-26.25) / (HALL_END-26.25))
    return 10.81 + 6.91*(1-t)**1.48 + .853*t*lift**4.12 + .052*t**14


def hall_face(turn):
    face = Face("Hall", turn)
    # Leave the tower footprint free from the south roof skin and ribs.
    cut = -TOWER_Y - TOWER/2 + .035
    for side in (-1, 1):
        xs = steps(NOTCH, GABLE, 17)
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
        face.panel("wood", [(x, BEARING, 10.37) for x in ends] +
                   [(x, BEARING, main_height(x, BEARING)-.085)
                    for x in steps(ends[1], ends[0], 10)], .177)
        for d0, d1, r in [(0, BREAK, .168), (BREAK, HALL_EAVE, .152)]:
            ridge = []
            for d in steps(d0, d1, 18):
                x = GABLE + (HALL_END-GABLE)*max(0, (d-BREAK)/(HALL_EAVE-BREAK))
                z = main_height(x, d) + .171
                ridge.append((side*x, d, z))
            face.pipe("ridge", ridge, r, 9)
            face.pipe("slate", [(x, d, z-.185) for x, d, z in ridge], r*1.06, 8)
            for side_offset in (-.115,.115):
                face.pipe("tile", [(x+side_offset, d, z-.037)
                                  for x,d,z in ridge[:-1]], .056, 8)
        meet = main_height(GABLE, BREAK)
        face.pipe("ridge", [(side*GABLE,BREAK,meet+v) for v in (-.2,.19,.312)],
                  (.204,.217,.146), 10)
        face.pipe("tile", [(side*GABLE,BREAK+.127,meet+.043),
                           (side*GABLE,BREAK+.263,meet+.043)], .139, 10)
    face.skin(lambda x, d: (x, d, main_height(x, d)), [-NOTCH, NOTCH],
              steps(0, cut, 3) if not turn else steps(0, BREAK, 12)+steps(BREAK, HALL_EAVE, 7)[1:])
    for x in steps(-34.65, 34.65, 252):
        start = 0
        if abs(x) > GABLE:
            start = BREAK + (HALL_EAVE-BREAK)*(abs(x)-GABLE)/(HALL_END-GABLE)
        if not turn and abs(x) < NOTCH:
            face.pipe("tile", [(x, d, main_height(x, d)+.027) for d in steps(0, cut, 3)], .076)
        else:
            face.tile(x, steps(start, HALL_EAVE, max(1, round((HALL_EAVE-start)*1.6))), main_height)
    # A single heavy hip rafter meets the two rafter fans below each verge.
    for side in (-1,1):
        face.pipe("wood", [(side*SPAN/2, BEARING, 10.314),
                           (side*(HALL_END-.05), HALL_EAVE-.04,
                            main_height(HALL_END,HALL_EAVE)-.274)], .163, 4)
    face.eaves(HALL_END, HALL_EAVE, BEARING, 10.45, main_height, gap=0 if turn else NOTCH)
    if turn == 0:
        # The principal ridge carries a pierced diaper between its two
        # continuous rails, visible against the sky in the west approach.
        face.box("slate", 0, 0, 17.756, 56.82, .419, .211)
        face.pipe("ridge", [(-28.51, 0, 18.181), (28.51, 0, 18.181)], .082, 10)
        for side in (-1, 1):
            # Preserve the nominal 18.915 m crest, including the roll.
            scroll(face, side*28.05, 0, 18.12, side, .952446)
            face.box("tile", side*27.98, 0, 17.956, .824, .391, .424)
            for z, offset, radius in ((17.849,.214,.052), (18.124,.147,.047)):
                face.pipe("tile", [(x, side*offset, z) for x in (-28.30,28.30)], radius, 8)
            for x in steps(-27.60,27.60,209):
                face.pipe("tile", [(x-.129*side, side*.116, 17.843),
                                   (x+.129*side, side*.116, 18.147)], .046)
            for x in steps(-26.5, 26.5, 12):
                face.box("ridge", x, side*.095, 17.978, .127, .204, .433)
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
    f.eaves(HALL_EAVE, HALL_END, SPAN/2, 10.45, height)
    f.panel("wood", [(-BEARING, 32.23, 10.37), (BEARING, 32.23, 10.37)] +
            [(x, 32.23, height(x, 32.23)-.085) for x in steps(BEARING, -BEARING, 20)], .167)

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
            f.roundel(s*x, GABLE+.116, z)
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
    back, end = 2.654, 2.759
    shoulder = 3.065
    spring = 26.902

    def rake(x):
        return 30.048 - (30.048-spring)*abs(x)/shoulder

    # The upper cross ridge projects less than the feet of the rakes.
    # A flared verge shortens the exposed return in the archive tower view.
    def verge(x):
        return end + .429*abs(x)/shoulder

    for side in (-1, 1):
        f.skin(lambda u, t: (u, abs(u)+(verge(u)-abs(u))*t, rake(u)),
               [0, shoulder] if side > 0 else [-shoulder, 0], [0, 1], .209)
        for d in steps(.265, 3.12, 11):
            x = min(d, shoulder)
            u0 = max(0,(d-end)*shoulder/.429)
            lap = [(u0, .078)]
            for u in steps(u0, x, max(1, round((x-u0)/.306)))[1:]:
                lap.extend([(u-.012,.093), (u,.077)])
            f.pipe("tile", [(side*u,d,rake(u)+.038) for u,r in lap],
                   tuple(r for u,r in lap), 8)
        if side == 1:
            f.pipe("slate", [(0, 0, rake(0)+.014),
                             (shoulder, shoulder, rake(shoulder)+.014)], .112)
        for d, h, r, m in [(.02, .11, .168, "ridge"), (.02, -.084, .116, "slate"),
                           (-.07, -.35, .175, "ridge"), (-.09, -.536, .08, "slate")]:
            f.pipe(m, [(x, verge(x)+d, rake(x)+h) for x in (0,side*shoulder)], r, 9)
        for x in steps(.134, 2.976, 13):
            z = rake(x)-.324
            f.pipe("tile", [(side*x, max(x, back)-.024, z),
                            (side*x, verge(x)+.117, z)], .128, 9)
            f.roundel(side*x, verge(x)+.103, z)
        for depth, offset in ((.103,.006), (.095,-.137)):
            f.pipe("slate", [(x,verge(x)+depth,rake(x)+offset)
                             for x in (0,side*shoulder)], .062, 8)
        f.pipe("tile", [(side*x,verge(x)+.03,rake(x)+offset) for x, offset in
                        [(1.593,.222),(1.922,.286),(2.055,.326),(2.157,.217)]],
               (.078,.139,.156,.064), 8)
        # A pointed mask straddles the rake. It is distinct from the rolled
        # end of the upper horizontal ridge. Pair of small white eye beads.
        x, d, z = 1.914, verge(1.914), rake(1.914)
        f.pipe("tile", [(side*(x+u),d+.06,z+v) for u,v in
                        [(.159,.143), (.115,.298), (.156,.483), (.237,.627)]],
               (.114,.146,.101,.016), 9)
        for front in (-1, 1):
            f.pipe("ridge", [(side*(x+u), d+front*.139, z+v) for u,v in
                            [(.26,.001), (.138,.188), (.052,.262), (-.04,.343)]],
                   (.055,.065,.047,.022), 8)
            f.pipe("ivory", [(side*(x+.098),d+front*v,z+.205)
                            for v in (.122,.201)], .026, 8)
        # Square shoulder blocks receive the down-slope hip cap.
        f.box("slate",side*shoulder,verge(shoulder),spring+.085,.312,.337,.354)
        f.box("tile",side*shoulder,verge(shoulder),spring+.252,.342,.353,.079)
        f.pipe("ridge", [(side*shoulder,verge(shoulder),spring+.284),
                         (side*3.331,3.331,spring+.126)], .115, 9)

    f.pipe("slate", [(0,end-.184,29.72), (0,end+.127,29.72)], .142, 8)
    f.roundel(0,end+.104,29.72)

    # Modern south and west elevations show a warm ochre lattice.
    # Assume symmetry for the remaining panels, star on the south only.
    f.panel("slate", [(-back, back-.031, 25.25), (back, back-.031, 25.25),
                      (back, back-.031, 26.95), (0, back-.031, 29.898),
                      (-back, back-.031, 26.95)], .334)
    mat = "brass"
    f.panel(mat, [(-2.81, back, 26.72), (2.81, back, 26.72), (0, back, 29.40)], .061)
    for x in steps(-2.59, 2.59, 38):
        h = 2.65 - .94*abs(x)
        f.box("slate", x, back+.012, 26.72+h/2, .012, .027, h)
    for z in steps(26.82, 29.12, 20):
        f.box("wood", 0, back+.026, z, 2.06*(29.373-z), .033, .017)
    for side in (-1, 1):
        f.pipe(mat, [(0, back+.063, 29.283), (side*2.74, back+.063, 26.735)], .079, 8)
    f.box(mat, 0, back+.067, 26.793, 5.48, .108, .097)
    # Broad wooden edges follow the diagonal cap and enclose a deep reveal.
    for side in (-1,1):
        f.pipe(mat, [(x,verge(x)-.036,rake(x)-.708)
                     for x in (0,side*2.589)], .068, 8)
        f.pipe("slate", [(x,verge(x)+.052,rake(x)-.194)
                         for x in (0,side*shoulder)], .096, 8)
    if turn == 0:
        star = [(0, end+.389, 27.848), (0, back-.05, 27.848)]
        for j in range(10):
            a = pi*j/5
            r = 1.312 if j % 2 == 0 else .515
            star.append((r*sin(a), end+.073 if j % 2 == 0 else end-.087, 27.848+r*cos(a)))
        f.add("red", star, [(0, 2+(j+1)%10, 2+j) for j in range(10)]
              + [(1, 2+j, 2+(j+1)%10) for j in range(10)])

    f.box("ridge", 0, end/2, 30.066, .418, end, .443)
    f.pipe("tile", [(0, 0, 30.307), (0, end, 30.307)], .143, 10)
    f.box("slate", 0, end-.117, 30.127, .433, .475, .772)
    f.box("ridge", 0, end-.117, 30.505, .51, .532, .10)
    scroll(f, 0, end-.145, 30.364, 1, .794, axial=True)
    for s in (-1, 1):
        f.pipe("ridge", [(s*.226, d, 30.222) for d in (.11, end-.27)], .045)
        for d in steps(.29, end-.42, 19):
            f.pipe("tile", [(s*.213, d, 30.042), (s*.213, d, 30.21)], .047)
    # Deep mouldings frame the carved panel below each outer scroll.
    f.box("tile", 0, end+.12, 30.106, .349, .073, .549)
    for s in (-1, 1):
        f.pipe("ridge", [(s*.135, end+.16, 30.323), (s*.095, end+.16, 30.06),
                         (0, end+.16, 29.93)], (.026, .046, .027))
    if turn == 0:
        # One central crown. The ridge ends read as volutes in both elevations.
        f.box("slate", 0, 0, 30.181, .628, .628, .758)
        f.box("ridge", 0, 0, 30.553, .724, .724, .099)
        rings = [(30.592, .34), (30.69, .357), (30.726, .219), (30.902, .218),
                 (30.97, .291), (31.048, .312), (31.824, .417), (32.051, .366),
                 (32.177, .261), (32.225, .085)]
        f.pipe("ridge", [(0, 0, z) for z, r in rings], tuple(r for z, r in rings), 24)
        for j in range(12):
            a = j*pi/6
            f.pipe("tile", [((r-.012)*cos(a), (r-.012)*sin(a), z)
                            for z,r in rings[5:-1]], (.022,.036,.032,.013))

    # Lower skirt, running continuously around the four gables.
    def apron(x, d):
        t = (d-shoulder)/(TOWER_EAVE-shoulder)
        return 25.435 + (spring-25.435)*(1-t)**1.285 + .731*abs(x/d)**8*t**1.41

    f.skin(lambda u, d: (d*u, d, apron(d*u, d)),
           steps(-1, 1, 30), steps(shoulder, TOWER_EAVE, 12))
    for x in steps(-6.05, 6.05, 44):
        start = max(abs(x), shoulder)
        f.tile(x, steps(start, TOWER_EAVE, max(2, round(3*(TOWER_EAVE-start)))), apron)
    hip = [(d, d, apron(d, d)) for d in steps(shoulder, TOWER_EAVE, 17)]
    for z, radius, mat in [(-.035, .125, "tile"), (.116, .128, "slate"), (.234, .112, "ridge")]:
        f.pipe(mat, [(x, d, h+z) for x, d, h in hip], radius, 8)
    # Individual ridge caps lap around the corner. The double bead catches
    # a narrow highlight in elevation.
    for k in range(1,len(hip),2):
        x,d,z = hip[k]
        f.pipe("tile", [(x+t,d+t,z+.234+t*(z-hip[k-1][2])/(x-hip[k-1][0]))
                        for t in (-.022,.022)], .129, 10)
    # Hip fillets and the stepped timber brackets below the apron.
    for s in (-1,1):
        f.pipe("tile", [(x+s*.078,d-s*.078,h+.147) for x,d,h in hip], .054, 8)
    for x in steps(-SEAT+.30,SEAT-.30,10):
        f.box("wood", x, SEAT+.198, 24.664, .239, .462, .298)
        f.box("tile", x, SEAT+.344, 24.77, .583, .24, .135)
        for s in (-1,1):
            f.pipe("wood", [(x,SEAT+.184,24.565), (x+s*.212,SEAT+.472,24.78),
                            (x+s*.259,SEAT+.628,24.962)], (.087,.098,.099), 6)
    f.eaves(TOWER_EAVE, TOWER_EAVE, SEAT, 24.905, apron)
    f.panel("wood", [(-SEAT, SEAT, 24.82), (SEAT, SEAT, 24.82)] +
            [(x, SEAT, apron(x, SEAT)-.085) for x in steps(SEAT, -SEAT, 20)], .135)
    f.finish()


def build():
    for turn in range(4):
        if turn % 2:
            hall_end(turn)
        else:
            hall_face(turn)
        tower_gable(turn)
