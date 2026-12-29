"""Photographic correction for the isolated --film --gym-survey option.

All coordinates below are relative to the unaltered w99814425 plate anchor.
Measurements and camera check are in ../registration/gym.py. Only the drawn
facades, podium and their shared joints move. Site pads retain the same IDs.
"""
from math import pi, floor

from mathutils import Vector, geometry

from kit import SWATCHES, distance, edges, plates, rings
from facade import entrance, glazing


def plate(ring, source=None):
    """Re-tessellate a simple CCW outline after changing its shared corners."""
    vectors = [Vector(p) for p in ring]
    faces = []
    area = 0.
    for a,b,c in geometry.tessellate_polygon([vectors]):
        cross = (vectors[b]-vectors[a]).cross(vectors[c]-vectors[a])
        if abs(cross) < 1.e-6:
            raise ValueError('Collapsed survey triangle')
        faces.append((a,b,c) if cross > 0 else (c,b,a))
        area += abs(cross)
    if abs(area-sum(Vector(p).cross(Vector(q)) for p,q in edges(ring))) > .1:
        raise ValueError('Invalid signed survey area')
    return dict(source or {}, vertices=ring, faces=faces, loops=[list(range(len(ring)))],
                area_m2=area/2, surveyed=True)


def grid(g, polygon, z, spacing, angle, label):
    """Clip two perpendicular sets of stone or panel joints at real edges."""
    for axis in (angle, angle+pi/2):
        side = g.turn(0, 0, axis)
        uv = [side.local(*g.at(*pt)) for pt in polygon]
        ys = [y for _,y in uv]
        for i in range(floor(min(ys)/spacing)+1, floor(max(ys)/spacing)+1):
            y = i*spacing
            hits = sorted(a+(c-a)*(y-b)/(d-b) for (a,b),(c,d) in edges(uv)
                          if min(b,d) <= y < max(b,d))
            for x0,x1 in zip(hits[::2], hits[1::2]):
                if x1-x0 > .10:
                    side.box(label, (x0+x1)/2, y, z, x1-x0-.036, .016, .006)


def vestibule(g, ring):
    """Six-sided infill. South and east panes meet at the corner by the steps."""
    mask = plate(ring)
    # Keep some transmission at the calibrated 110–180 m review distances.
    # This material is isolated from the rest of the campus window library.
    pane = g.kit.surface('glass_gym')
    for node in pane.node_tree.nodes:
        if node.type == 'MAP_RANGE':
            node.inputs['From Min'].default_value = 94.
            node.inputs['From Max'].default_value = 253.
            node.inputs['To Min'].default_value = 1.52
    g.slab('gym_mint', mask, 4.588, 4.643)
    g.slab('ivory', mask, 9.32, 9.49)
    g.slab('zinc', mask, 9.49, 9.63)
    grid(g, ring, 9.631, 1.49, .463, 'pewter')
    # Four segments face outwards, including the short returns.
    # The other edges abut the main hall and do not need a duplicate wall.
    for j,panes in enumerate((13,15,1,0,0,7)):
        if panes == 0:
            continue
        a,b = ring[j],ring[(j+1)%len(ring)]
        side,w = g.side(a,b),distance(a,b)
        side.box('darkmetal', w/2, .012, 9.252, w, .088, .223)
        side.box('pewter', w/2, .043, 4.603, w, .076, .125)
        span = w/panes
        for i in range(panes):
            x = (i+.5)*span
            door = j == 1 and i in (2,3,4,5)
            side.box('darkmetal' if j == 1 else 'sill', x-span/2, .052,
                     4.641, .071, .141, 4.62)
            side.box('glass_gym', x, .061, 4.721, span-.049, .019, 4.55)
            if door:
                side.box('handle', x+(.46 if i%2 == 0 else -.46)*span, -.047,
                         5.50, .034, .057, .73)
        for z in (7.114,8.161):
            side.box('darkmetal', w/2, .018, z, w, .108, .064)
        if j == 1:
            # The blue portal occupies four of the east glass bays. The
            # opaque frames sit forward of the original glass and header.
            for k in (2,6):
                side.box('gym_frame', k*span, -.059, 4.644, .141, .076, 2.455)
            side.box('gym_frame', 4*span, -.067, 7.031, 4*span+.14, .077, .137)
            for k in (0,1,6,7,8,9,10,11,12,13,14):
                side.box('glass_silver', (k+.5)*span, .046, 5.754, span-.076, .006, .114)
            side.box('graphite', 4.*span, .332, 7.116, 4.*span+.16, .816, .195)
            side.box('brushed', 4.*span, .03, 4.645, 4.*span+.14, .082, .048)
        for i in range(1, panes, 4):
            side.box('pewter', i*span, .48, 4.64, .158, .163, 4.72)
            side.box('lamp_white', i*span, .98, 9.231, .13, .65, .088)
    # Keep the visible roof drains at the southwest return, away from the panes.
    for x,y in ((26.,-39.5), (27.38,-38.81), (28.76,-38.13)):
        g.box('steel', x, y, 9.636, .384, .433, .076)
        for j in range(6):
            g.box('fan', x, y+(j-2.5)*.067, 9.712, .32, .037, .008)


def parapet(f, w):
    f.box('brushed', w/2, .056, 5.602, w, .065, .044)
    for j in range(1+round(w/1.24)):
        f.box('steel', w*j/round(w/1.24), .078, 4.59, .047, .045, 1.032)
    f.box('glass_silver', w/2, .101, 4.677, w-.052, .016, .912)


def number(face, digit, x, z):
    """Large numeral with a compact two-character suffix, not three equal ems."""
    # 门 and 号 are about half the numeral height in 1, 3 and 7. The east
    # turn of the podium (2) remains inferred. The annex is later relevelled.
    height = {1:.505, 2:.428, 3:.427, 7:.504}[digit]
    wide = {1:.272, 2:.305, 3:.364, 7:.334}[digit]
    half = .247
    colour = {1:'brushed', 2:'brushed', 3:'gymred', 7:'steel'}[digit]
    if digit == 3:
        face.box('white', x, -.051, z-.141, .993, .056, .282)
        face.box('white', x-.298, -.046, z-.24, .411, .055, .48)
    ob = face.letters(f'{digit}号门', x, -.099 if digit == 3 else -.043, z,
                      .36, colour)
    # Each glyph occupies a separate interval at this one font size. Re-space
    # signed solids before the common contour cleanup and UV0 pass.
    cells = [[], [], []]
    for vertex in ob.data.vertices:
        cells[0 if vertex.co.x < -.29 else 1 if vertex.co.x < .128 else 2].append(vertex)
    for glyph, center, width, cap in zip(cells, (-.298, .076, .374),
                                        (wide, half, half*.92), (height, half, half)):
        if not glyph:
            raise ValueError('Review Noto CJK numeral metrics')
        for i, span, offset in ((0, width, center), (1, cap, 0.)):
            low, high = min(v.co[i] for v in glyph), max(v.co[i] for v in glyph)
            for v in glyph:
                v.co[i] = (v.co[i]-(high+low)/2)*span/(high-low)+offset
    ob.data.update()


def podium_windows(side):
    # Six framed recesses along the platform face, estimated on
    # xl-3-03 left. Small glazing and rims stay outside the opaque wall.
    for x, z in ((-.10,3.12),(2.86,.72),(4.7,1.86),(8.29,1.82),
                 (9.5,1.25),(11.37,2.39)):
        for side_sign in (-1, 1):
            side.box('steel', x+.274*side_sign, -.073, z-.289, .05, .111, .578)
            side.box('steel', x, -.073, z+.265*side_sign-.024, .496, .111, .048)
        side.box('glass_sage', x, -.096, z-.234, .488, .026, .47)


def stair(f, w, run):
    """Two flights with a clear landing and two intermediate handrail lines."""
    clear, left = 11.46, .43
    right = w-clear-left
    riser = 4.59/34.
    flight = (run-1.65)/2
    going = flight/17.
    # Stone side walls continue to the outer face of the first entrance.
    for start, span in ((0., left), (left+clear, right)):
        f.box('shadow', start+span/2, run/2, -.39, span, run, 4.98)
        f.box('slate', start+span/2, run/2, 4.59, span, run, .057)
    outer = f.turn(w-right+.158, 0, pi/2)
    # The wall signed "1" faces the approach, not the closed seam between
    # stair and platform. The 2010 and VR views put the numeral about 1.1 m
    # short of the right edge of the cheek. See registration/gym_views.py.
    number(f, 1, w-1.091, 3.674)
    parapet(outer, run)
    parapet(f.turn(w-right+.158, 0), right-.158)
    for level in (.57,1.26,1.95,2.64,3.33,4.02):
        f.box('slate', w-.5*right, -.011, level, right-.014, .018, .017)
    center = left+clear/2
    for part in (0,1):
        base = 17.*riser*part
        y = (flight+1.65)*part
        for j in range(17):
            height = base+(j+1)*riser
            f.box('basalt', center, y+(j+.5)*going, -.33, clear, going, height+.3)
            f.box('paver', center, y+(j+.5)*going-.013, height-.03,
                  clear, going+.019, .03)
            f.box('limestone', center, y+j*going-.009, height, clear-.013, .028, .003)
        if part == 0:
            f.box('paver', center, flight+.825, -.15, clear, 1.65, 2.445)
    for x in (left+.066, left+clear/3, left+clear*2/3, left+clear-.066):
        y = 0.
        for part in (0,1):
            z = part*2.295
            f.rod('brushed', (x,y,z+1.035), (x,y+flight,z+3.33), .064)
            for j in (0,4,8,12,16):
                base = z+j*riser
                f.rod('brushed', (x,y+j*going,base), (x,y+j*going,base+1.046), .045)
            y += flight
            if not part:
                f.rod('brushed', (x,y,3.33), (x,y+1.65,3.33), .064)
                y += 1.65


def podium(g, ring):
    plates(g, plate(ring), (0., 4.59), roof='paver')
    grid(g, ring, 4.591, 1.24, .463, 'mortar')
    # The stair is registered on its inner lip, entirely within the site pad.
    upper = g.side(ring[0], ring[1])
    run = 12.62
    stair(upper.turn(0, -run), distance(*ring[:2]), run)
    podium_windows(g.side(ring[2], ring[3]))
    for j,(a,b) in enumerate(edges(ring)):
        if j in (0,1,3,4,5,6):
            continue
        side = g.side(a,b)
        w = distance(a,b)
        if j in (7,8):
            x = 4.23 if j == 7 else w-13.78
            for start,end in ((0,x-1.67),(x+1.67,w)):
                side.box('shadow', (start+end)/2, .21, -.39, end-start, .42, 4.751)
            entrance(side, x, 0., 3.34, 4.21, 'slate', False)
            number(side, 3 if j == 7 else 2, x, 3.914)
        else:
            side.box('shadow', w/2, .211, -.39, w, .42, 4.751)
        for h in (.57,1.26,1.95,2.64,3.33,4.02):
            side.box('slate', w/2, -.011, h, w, .018, .017)
        if j in (2,7):
            parapet(side, w)


def annex_return(f, w):
    """Recess beside the red hall, facing the raised square.

    The 2025 published view shows an opening about six metres wide on
    this face. The opening type and the back wall remain provisional.
    Dimensions here precede the rescaling in film.gym_section.
    """
    scale = (12.22+.47+.082)/11.05
    floor, head, roof = 4.59*scale, 8.96*scale, 12.22
    left, end = .23, 6.
    if w <= end:
        raise ValueError('Unexpected north wing return')
    f.box('shadow', w/2, .63, 0., w, .45, floor)
    for x1, x2 in ((0.,left),(end,w)):
        f.box('ashlar', (x1+x2)/2, .21, floor, x2-x1, .42, roof-floor)
    middle, span = (left+end)/2, end-left
    f.box('ashlar', middle, .21, head, span, .42, roof-head)
    f.box('graphite', middle, -.023, head-.057, span+.13, .12, .181)
    f.box('graphite', middle, 1.185, head-.076, span, 2.21, .081)
    for x in (left+.038, end-.038):
        f.box('graphite', x, 1.186, floor, .076, 2.352, head-floor)
    f.box('basalt', middle, 1.04, floor-.011, span-.155, 2.57, .12)
    for i in range(2):
        f.box('zinc', middle, -.147+.265*i, floor+.033, span-.155, .26, .136+.137*i)
    glazing(f, middle, 2.28, floor+.321, span-.145, head-floor-.417, 'glass_shadow', 6)
    f.box('darkroom', middle, 2.52, floor+.229, span, .15, head-floor)
    for z in (5.13,6.385,7.644,8.91,10.14):
        x = end if z < 9. else 0.
        f.box('mortar', (x+w)/2, -.012, z*scale, w-x, .024, .017)


def annex_entry(f, w):
    """East elevation. The mapped point is close to the entrance's left jamb.

    Heights here are pre-remap like north_wing in sports.py. The film profile
    subsequently maps the 12.772 m parapet to 11.05 m.
    """
    left, right = 34.2, 43.56
    x, span = (left+right)/2, right-left

    def opening(x0, x1, z, top, panes, frame=False):
        center, width = (x0+x1)/2, x1-x0
        glazing(f, center, .22, z, width, top-z, 'glass_shadow', panes,
                False, 'pewter' if frame else 'steel')
        f.box('darkroom', center, 1.41, z, width, .18, top-z)
        if frame:
            for x in (x0, x1):
                f.box('sill', x, -.124, z, .089, .502, top-z)
            for height in (z,top):
                f.box('sill', center, -.126, height-.06, width+.094, .51, .114)
        else:
            for height in (z+1.44, z+3.85, top-2.25):
                f.box('steel', center, .161, height, width, .091, .068)

    def panel(a, b, z, top):
        f.box('ashlar', (a+b)/2, .185, z, b-a, .37, top-z)

    # Four recessed horizontal windows in each storey. Keep an unpierced
    # end wall where the stone podium returns.
    holes = [(7.48+5.98*i,12.78+5.98*i) for i in range(4)]
    edge = 0.
    for a,b in holes:
        panel(edge, a, 0., 12.22)
        for lo,hi in ((0.,2.64),(4.18,8.57),(10.1,12.22)):
            panel(a,b,lo,hi)
        for lo,hi in ((2.64,4.18),(8.57,10.1)):
            opening(a,b,lo,hi,6,True)
        edge = b
    panel(edge,left,0.,12.22)
    # Deep portico. There is no surveyed interior behind the back doors.
    for a,b in ((left,left+1.28),(left+3.87,left+6.32),(left+7.52,right)):
        panel(a,b,5.14,12.22)
    for a,b,top in ((left+1.28,left+3.87,9.12),(left+6.32,left+7.52,7.76)):
        panel(a,b,5.14,6.36)
        panel(a,b,top,12.22)
        glazing(f,(a+b)/2,.281,6.36,b-a,top-6.36,'glass_shadow',2,False)
        if b-a > 2.:
            f.box('sill', (a+b)/2, .208, 7.689, b-a, .085, .066)
    for a in (left+.061, right-.061):
        f.box('ashlar', a, 2.68, .77, .12, 5.36, 4.38)
    f.box('pewter', x, 2.81, 5.035, span, 5.42, .106)
    f.box('basalt', x, 2.38, 0., span, 5.91, .81)
    glazing(f, x, 5.23, .81, span-.15, 4.18, 'glass_shadow', 8)
    for i in range(6):
        z = (i+1)*.135
        f.box('basalt', x, -2.487+.343*i, 0., span, .344, z)
        f.box('limestone', x, -2.648+.343*i, z, span, .065, .018)
    for k in (-1,1):
        f.box('nickel', x+span*.542*k,-.036,3.02,.66,.082,.62)
        f.box('brass', x+span*.542*k,-.079,3.145,.53,.04,.076)
    number(f, 7, x-.205, 5.624)
    # Eight tall slot windows. The spacing beyond the north window clears
    # the adjacent return and its metalwork.
    edge = right
    for i in range(8):
        a = right+2.41+(w-right-4.68)*i/7.
        panel(edge, a, 0., 12.22)
        panel(a,a+1.32,0.,2.07)
        panel(a,a+1.32,10.38,12.22)
        opening(a,a+1.32,2.07,10.38,1)
        edge = a+1.32
    panel(edge,w,0.,12.22)
    for z in (1.14, 1.93, 10.61, 11.67):
        for a,b in ([(0.,w)] if z > 10 else [(0.,left),(right,w)]):
            f.box('mortar', (a+b)/2, -.01, z, b-a, .023, .014)
    for j in range(11):
        f.box('pewter', w*(j+.5)/11, 9.84, 12.22, .142, 19.2, .039)
    for j in range(4):
        f.box('pewter', w*.5, j*4.88+1.05, 12.22, w*.958, .113, .041)
    for j in range(3):
        f.box('zinc', 12.42+11.73*j, 17.11, 12.22, 1.41, 2.94, .83)


def inner_skin(red, w, d):
    # White inboard parapet and the horizontal reveals behind the red fins.
    for angle,s,t in ((0.,w,d),(pi/2,d,w),(pi,w,d),(3*pi/2,d,w)):
        wall = red.turn(0.,0.,angle)
        wall.box('porcelain',0.,-t+.193,18.73,2*s-.405,.041,1.268)
        for i in (1,3,5,8,10):
            x = s*((i+.5)/6.-1.)
            wall.box('bronzed_shadow',x,-t-.009,10.65,4.47,.021,1.02)
            for j in range(3):
                wall.box('burgundy',x+(j-1)*1.12,-t-.027,10.65,.071,.025,1.02)
    # Low service trunk on the visible inner return of the north annex.
    red.box('sill',w+1.84,15.88,10.59,3.27,24.69,.91)
    for y in (7.05,13.62):
        red.box('zinc',w+4.73,y,10.64,2.84,1.39,.68)
        red.box('fan',w+6.181,y,10.79,.044,1.186,.43)


def corner_screen(red, w, d):
    """Folded fins and recessed rails visible beyond the bamboo in view 10.

    Heights are measured up from the apron datum. The screen pitch is an
    estimate from repeated highlight bands on both walls, not a shop drawing.
    """
    SWATCHES.update(rib_edge='db9994', rib_inside='462c37')
    # Use one watertight extrusion per blade, including its narrow turned edge.
    profile = [(-.023, -.367), (.023, -.367), (.034, -.353),
               (.034, -.127), (-.034, -.127), (-.034, -.353)]
    n = len(profile)
    sides = [(i, (i+1)%n, n+(i+1)%n, n+i) for i in range(n)]
    faces = [*sides, tuple(reversed(range(n))), tuple(range(n, 2*n))]
    # side() takes points in its parent's coordinates. Apply the measured
    # turn and translation exactly once, in the red frame.
    corner = (-w, -d)
    for end, length, west in [((w, -d), 2*w, False), ((-w, d), 2*d, True)]:
        wall = red.side(end, corner) if west else red.side(corner, end)
        for x, point in [(0., end if west else corner), (length, corner if west else end)]:
            if distance(red.local(*wall.at(x, 0.)), point) > .0001:
                raise ValueError('Screen does not span its supporting wall')
        count = round(length/.361)
        pitch = length/count
        for k in range(count):
            x = pitch*(k+.5)
            # The head of the west canopy interrupts the lower run of fins.
            low = 4.272 if west and 11.98 < x-d < 21.65 else .198
            vertices = [(x+u, v, z) for z in (low, 19.99) for u, v in profile]
            wall.add('gymred', vertices, faces)
            wall.geometry[2][-len(faces)] = 'rib_edge'
        # Back rails and light fixing plates sit behind the blades. Avoid a
        # continuous line cutting across the outside of the oxide-red screen.
        for height in (10.56, 14.49, 19.38):
            wall.box('rib_inside', length/2, -.079, height, length, .104, .083)
            for k in range(0, count, 5):
                x = length - k*pitch if west else k*pitch
                width = .477 if not k else .152
                wall.box('brushed', x, -.148, height-.034, width, .056, .146)
                if not k:
                    # Short folded corner strap behind the first pair of fins.
                    mid = length - .346 if west else .346
                    wall.box('brushed', mid, -.2, height-.042, .253, .107, .105)
                    wall.box('aluminium', mid, -.249, height+.082, .253, .039, .043)
        wall.box('darkmetal', length/2, -.178, 19.996, length+.756, .415, .093)
        # A dark plinth just under the fins, interrupted at the west entrance.
        for a, b in ([(0., d+12.02), (d+21.54, length)] if west else [(0., length)]):
            wall.box('graphite', (a+b)/2, -.089, .024, b-a, .301, .169)
    seam = red.turn(-w, -d, -pi/4)
    seam.box('graphite', 0., -.113, .06, .462, .052, 19.92)
    seam.box('enamel', 0., -.313, .198, .046, .354, 19.784)
    for z in (10.56, 14.49, 19.38):
        seam.box('brushed', 0., -.336, z-.021, .153, .146, .125)


def build(g, rows, hall, wing, *, west_court=False):
    SWATCHES.update(gym_frame='21516b', gym_mint='98d46a', bronzed_shadow='bf9382', glass_gym='597769')
    source,platform,annex,_ = rows
    p = g.turn(*source['anchor'], source['yaw'])
    red = p.turn(-2.185, -2.124, .01714)
    # The projecting metal coping, not the glass plane, is measured at the
    # four aerial corners. Account for roughly 90 mm of metal overhang.
    w,d = 32.58,32.50
    red_ring = [red.at(-w,-d), red.at(w,-d), red.at(w,d), red.at(-w,d)]
    box = plate(red_ring, source)
    box.update(anchor=red.at(0,0), yaw=red.a, west_court=west_court)
    g.kit.film.gym_section(g, hall, box)
    inner_skin(red, w, d)
    if west_court:
        corner_screen(red, w, d)
    # Make both interfaces meet this smaller, turned square. The far corners
    # of the annex and the outer faces of the occupied podium stay fixed.
    def east(y):
        return p.local(*red.at(w, y))

    def south(x):
        return p.local(*red.at(x, -d))

    a = [p.local(*v) for v in next(rings(annex))]
    u = [p.local(*v) for v in next(rings(platform))]
    if len(a) != 10 or len(u) != 13:
        raise ValueError('Review changed OSM joint vertices')
    a[0],a[1],a[9] = east(d),east(-6.73),p.local(*red.at(-4.03,d))
    podium(p, [*u[:5], a[1], east(-d), south(12.), u[11]])
    # Keep the intermediate floor behind the tall slot glazing. The original
    # pad is unchanged. Only the east edge of this internal slab recedes.
    floor_ring = a.copy()
    for i in (2,3,4,5):
        x,y = floor_ring[i]
        floor_ring[i] = (x-.48, y+.093)
    p.slab('paver', plate(floor_ring), 5.02, 5.23)
    vestibule(p, [(25.61,-43.11), (41.27,-35.34), (32.45,-16.81),
                  east(-15.21), east(-d), south(23.29)])
    g.kit.film.gym_section(g, wing, plate([p.at(*pt) for pt in a], annex), annex=True)
