"""Geometry for the red auditorium facing Xiangxuehai, built inside the science library.

The footprint, IDs and collection remain those of science/selection. This module
uses its Blender geometry API; no GeoPython import is needed by the library.
"""
from kit import SWATCHES, distance
from facade import bay, glazing

PODIUM = 14.325
TOP = 17.182
RED = 'xiang_terracotta'
DARK = 'xiang_fin'


def roof_piece(g, vertices, z):
    """Each of the three cut pieces is star shaped about its vertex average."""
    n = len(vertices)
    centre = tuple(sum(row)/n for row in zip(*vertices))
    triangles = []
    for i, (a, b) in enumerate(zip(vertices, vertices[1:]+vertices[:1])):
        u, v = a[0]-centre[0], a[1]-centre[1]
        s, t = b[0]-centre[0], b[1]-centre[1]
        if u*t-v*s<.00001:
            raise ValueError('The w609088088 survey ring has changed; revise the auditorium split')
        triangles.append([n, i, (i+1)%n])
    g.slab('ash', {'vertices': [*vertices, centre], 'faces': triangles, 'loops': [list(range(n))]},
           z-.215, z)


def fins(g, w, n):
    d = w/n
    for z, h in [(0., 4.65), (4.65, 4.33)]:
        for i in range(n):
            x = (i+.5)*d
            glazing(g, x, .238, z+.104, d-.053, h-.213, 'glass_shadow', 1, True)
            g.box('darkroom', x, 1.24, z, d+.016, .103, h-.047)
            g.box('steel', x, .014, z, d, .307, .159)
            g.box('darkmetal', x, .014, z+h-.27, d+.03, .325, .269)
            if z:
                g.box(DARK, x-.257*d, -.051, z, d*.41, .439, h)
            else:
                g.box('darkmetal', x-d*.425, .093, z, .113, .297, h)
        g.box('steel', w*.5, .053, z+h-.044, w, .691, .091)


def slips(g, x0, x1, z0, z1, mat=RED, y=-.034):
    """Through-body terracotta, horizontal grout and a subtle vertical running joint."""
    if x1-x0<.002:
        return
    g.box(mat, .5*(x0+x1), y+.176, z0, x1-x0, .352, z1-z0)
    n = max(1, round((x1-x0)/1.021))
    for i in range(1, n):
        g.box('brick', x0+(x1-x0)*i/n, y-.0007, z0, .009, .006, z1-z0)


def block(g, start, end, *, east=False, north=False):
    w = distance(start, end)
    f = g.side(start, end)
    if east or north:
        fins(f, w, 17 if east else 16)
    for j, (z, h) in enumerate([(8.98, 4.18), (13.16, TOP-13.16)]):
        y0, y1 = z+.642, z+h-.613
        # From 5-05 L: paired, offset runs of six vertically proportioned windows.
        centres = [w*(i+(.694 if not j else .441))/6 for i in range(6)] if east else []
        cursor = 0.
        cut = .328
        for x in centres:
            left, right = x-cut, x+cut
            slips(f, cursor, left, z, z+h)
            slips(f, left, right, z, y0)
            slips(f, left, right, y1, z+h)
            glazing(f, x, .24, y0, 2*cut-.013, y1-y0, 'glass_shadow', 1, False, 'aluminium')
            f.box('darkroom', x, .835, y0-.028, .83, .058, y1-y0+.042)
            for sign in (-1, 1):
                f.box('ashlar', x+sign*cut, -.023, y0, .046, .068, y1-y0)
                f.box('aluminium', x, -.028, (y0 if sign<0 else y1)-.028, .718, .134, .06)
            cursor = right
        slips(f, cursor, w, z, z+h)
        for i in range(1, 12):
            t = z+h*i/12
            if y0<t<y1 and centres:
                spans = zip([0.]+[x+cut for x in centres], [x-cut for x in centres]+[w])
            else:
                spans = [(0., w)]
            for a, b in spans:
                f.box('brick', (a+b)*.5, -.035, t, b-a, .006, .011)
    f.box('darkmetal', w/2, .112, TOP-.095, w, .331, .311)
    f.box('aluminium', w/2, .112, TOP+.209, w+.083, .346, .046)


def wing(g, a, b, facing):
    f, w = g.side(a, b), distance(a, b)
    if w<=2.6:
        f.box('ashlar', w/2, .172, 0., w, .355, PODIUM+.27)
        return
    n = max(1, round(w/3.281))
    width = w/n
    for j, (z, h) in enumerate([(0., 4.65), (4.65, 4.33), (8.98, 4.18)]):
        for i in range(n):
            x = (i+.5)*width
            if facing=='west-return':
                if i==n//2 and j:
                    bay(f, x, z, width, h, i+j, 'ashlar', .71, .45, .28, count=2)
                else:
                    f.box('ashlar', x, .21, z, width, .43, h)
            else:
                bay(f, x, z, width, h, j+n+i, 'clay', .698, .15, .075,
                    .395, 'steel', glass='glass_sage', count=3)
                if j:
                    f.box('porcelain', x, -.15, z, width, .593, .487)
                    f.box('aluminium', x, -.457, z+.427, width, .066, .093)
        f.box('limestone', w/2, .032, z+h-.183, w, .542, .22)
    f.box('ashlar', w/2, .152, 13.14, w, .369, PODIUM+.29-13.14)
    f.box('aluminium', w/2, .125, PODIUM+.253, w+.082, .493, .068)


def auditorium(g, row):
    SWATCHES.update({RED:'bd5946', DARK:'973737'})
    ring = row['vertices']
    if len(ring)!=15 or row['loops']!=[list(range(15))]:
        raise ValueError('Reconcile updated w609088088 geometry with the 2026 controls.')
    v = ring
    # The footprint has a lower south block and a narrow western return.
    # Split only the roof. Intermediate slabs keep the full survey ring.
    for z in [0., 4.65, 8.98, 13.16]:
        g.slab('paver', row, z-.23 if z else -2.07, z)
    cut = tuple(v[14][k]+v[10][k]-v[12][k] for k in range(2))
    step = tuple(v[6][k]+(cut[k]-v[6][k])*.277 for k in range(2))
    roof_piece(g, [*v[10:], cut], TOP)
    roof_piece(g, [*v[:7], step, cut, v[14]], PODIUM)
    roof_piece(g, [*v[6:11], cut, step], PODIUM)
    # Project the fenestration through the shallow kink at the east survey edge.
    a = tuple(v[11][k]+(v[11][k]-v[12][k])*(distance(v[10],v[11])/distance(v[11],v[12]))
              for k in range(2))
    block(g, a, v[12], east=True)
    block(g, v[12], v[14], north=True)
    for p, q in [(v[14], cut), (cut, a)]:
        f, w = g.side(p, q), distance(p, q)
        slips(f, 0., w, PODIUM, TOP+.206)
        f.box('aluminium', w/2, .147, TOP+.201, w+.098, .432, .072)
    for i, j in [(0,5), (5,6), (6,7), (7,8), (8,9), (9,10), (14,0)]:
        end = a if j==10 else v[j]
        if i in (7,8,9):
            reading_rooms(g, v[i], end, i==7)
        else:
            wing(g, v[i], end, 'west-return' if i==14 else 'side')
    # Two drain channels and expansion joints visible from 5-05.
    f = g.side(v[12], v[14])
    for x in [4.137, 10.636, 17.32]:
        f.box('mortar', x, 10.415, TOP, .089, 20.465, .026)
    for y in [3.22, 8.711, 14.973]:
        f.box('mortar', 10.02, y, TOP, 19.62, .108, .018)


def reading_rooms(g, p, q, south):
    """Tall terracotta blades and alternating sash widths in the southern block."""
    from facade import light_room
    f, w = g.side(p, q), distance(p,q)
    n = 8 if south else max(2,round(w/3.01))
    step = w/n
    for j, (z,h) in enumerate([(0.,4.65), (4.65,4.33), (8.98,4.18)]):
        f.box('darkmetal', w*.5, .022, z+h-.285, w, .438, .293)
        f.box('steel', w*.5, -.156, z+h-.291, w+.036, .177, .102)
        f.box('pewter', w*.5, .081, z, w, .244, .143)
        for i in range(n):
            x = step*(i+.5)
            if j==0 and south:
                f.box('timber', x, .032, .0, step+.005, .168, h-.245)
                continue
            active = 'glass_shadow' if not j else ('glass_sage','glass_blue','glass_silver')[(i+2*j)%3]
            # Two unequal sashes share the horizontal transom.
            light_room(f,x,.268,z+.176,step-.086,h-.448,i+j,2.31,False)
            for k, (u,d) in enumerate([(.14,.28),(.64,.72)]):
                x0 = step*(i+u)
                glazing(f,x0,.207,z+.144,step*d-.067,h-.435,active,1,False)
                f.box('darkmetal',x0,.201,z+h*.57,step*d-.027,.125,.062)
                if k==0:
                    f.box('darkmetal',x0,.191,z+h*.376,step*d-.034,.108,.039)
            f.box(DARK, x-step*.5, -.055,z,step*.189,.492,h-.212)
            f.box('brick', x-step*.216, .082,z,step*.041,.246,h-.266)
            if i==n-1:
                f.box(DARK,w-.108,-.036,z,.217,.454,h-.232)
    f.box('darkmetal',w*.5,.09,13.145,w,.458,PODIUM+.235-13.145)
    f.box('steel',w*.5,.015,PODIUM+.217,w+.02,.512,.064)
