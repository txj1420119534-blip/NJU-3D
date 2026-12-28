"""Optional second pass for the Xianlin library. Work entirely in metres."""
from math import pi, sin, cos

from kit import SWATCHES, pigment, distance, edges, rings, simplify
from facade import rail, entrance, bay, glazing, plant_unit

SWATCHES.update({
    'zinc': '99948f', 'textile': 'ad6866', 'textile_blue': '608597', 'ochre': 'cca167',
    'sheets': 'd8d2c0', 'denim': '4c5f73', 'dove': 'afb1b4', 'shell': 'c4c0b7',
    'fan': '565b5d', 'fan_cap': 'a2a293', 'spinach': '56653e', 'jade': '728563',
    'paintwork': 'a54b3e', 'soil': '67523d', 'deck': '827f79', 'felt': '68665f',
    'brushed': 'a4a8a8', 'profile': '772d39', 'fibre': 'c5c8be', 'sill': '94918e',
    'millwork': '85624e', 'pinewood': 'b88d64', 'handle': 'a4aaa7', 'door': '726459',
    'spine': '837771', 'lining': 'e5e1d5', 'desk': '906546', 'frame': '676662',
})


def finish(m, tag):
    """Keep near-field thin glazing. Suppress noisy secondary paths in distant windows."""
    nt = m.node_tree
    nodes, wire = nt.nodes, nt.links.new
    bs = nodes.get('Principled BSDF')
    if tag.startswith('glass_'):
        # Slightly clearer glass for rooms within 22 m. Distant
        # windows keep the same Fresnel coat and tint but concentrate samples
        # on their sky-facing reflection instead of the dark room behind.
        coat = next(node for node in nodes if node.type == 'MIX_SHADER')
        fresnel = coat.inputs[0].links[0].from_socket
        camera = nodes.new('ShaderNodeCameraData')
        camera.location = (-633, 1127)
        fade = nodes.new('ShaderNodeMapRange')
        fade.location = (-429, 1127)
        fade.interpolation_type = 'SMOOTHERSTEP'
        for name, val in [('From Min', 22.), ('From Max', 76.), ('To Min', 1.15), ('To Max', 0.)]:
            fade.inputs[name].default_value = val
        wire(camera.outputs['View Distance'], fade.inputs[0])
        mix = nodes.new('ShaderNodeMath')
        mix.location = (113, 962)
        mix.operation = 'MULTIPLY'
        wire(fade.outputs[0], mix.inputs[0])
        wire(fresnel, mix.inputs[1])
        wire(mix.outputs[0], coat.inputs[0])
    elif tag in ('gymred', 'enamel', 'profile'):
        new = {'gymred': 'a93240', 'enamel': 'b53946', 'profile': '7e2934'}
        rgb = pigment(new[tag])
        m.diffuse_color = rgb
        ramp = next((n for n in nodes if n.type == 'VALTORGB'), None)
        if ramp:
            for j, k in enumerate((.88, 1.11)):
                ramp.color_ramp.elements[j].color = (*(x*k for x in rgb[:3]), 1)
        else:
            bs.inputs['Base Color'].default_value = rgb
        bs.inputs['Metallic'].default_value = .22
        bs.inputs['Roughness'].default_value = .39
    elif tag in ('brushed', 'handle', 'fan_cap', 'zinc'):
        bs.inputs['Metallic'].default_value = .56
        bs.inputs['Roughness'].default_value = .31
    elif tag in ('denim', 'textile', 'textile_blue', 'sheets'):
        bs.inputs['Sheen Weight'].default_value = .23
    elif tag == 'deck':
        p = nodes.new('ShaderNodeTexCoord')
        p.location = (-963, 323)
        weather = nodes.new('ShaderNodeTexNoise')
        weather.location = (-718, 300)
        weather.inputs['Scale'].default_value = .38
        weather.inputs['Detail'].default_value = 7.
        weather.inputs['Roughness'].default_value = .73
        ramp = nodes.new('ShaderNodeValToRGB')
        ramp.location = (-452, 303)
        a, b = ramp.color_ramp.elements
        a.position, b.position = .28, .74
        a.color, b.color = pigment('66635d'), pigment('b0aba2')
        wire(p.outputs['Object'], weather.inputs[0])
        wire(weather.outputs[0], ramp.inputs[0])
        wire(ramp.outputs[0], bs.inputs['Base Color'])


def end_wall(f, width, height):
    f.box('graphite', width/2, .189, -.08, width, .425, height+.08)
    for j in range(1, round(width/2.4)):
        f.box('mortar', j*width/round(width/2.4), -.03, .06, .018, .02, height-.06)
    for j in range(6):
        f.box('slate', width/2, -.03, .034+j*height/6, width, .024, .019)
    f.box('limestone', width/2, -.028, height-.592, width+.013, .054, .627)


def cloth(f, tone, w, h, seed):
    """Pleats, gravity and a slight offset at the lower hem. Top edge at z=0."""
    k = seed*1.373
    pts, faces = [], []
    n = 8
    for i in range(n+1):
        x = w*(i/n-.5)
        depth = sin(i*2.22+k)*.039
        end = -h+.037*cos(i*1.41)+.037*x
        pts.extend(((x+.027, depth, end), (x+.027, depth+.014, end),
                    (x, depth*.42+.014, 0), (x, depth*.42, 0)))
    for i in range(n):
        for j in range(4):
            a, b = 4*i+j, 4*i+(j+1)%4
            faces.append((a, b, b+4, a+4))
    faces.extend(((3, 2, 1, 0), (4*n, 4*n+1, 4*n+2, 4*n+3)))
    f.add(tone, pts, faces)


def laundry(f, k, x, y, z, width):
    if k%7 in (0, 4, 5):
        return
    h = z+2.021
    f.rod('aluminium', (x-width/2, y, h), (x+width/2, y, h), .03, n=5)
    for s in (-1, 1):
        f.box('steel', x+s*(width/2-.052), y, h-.023, .08, .058, .849)
    colors = ('sheets', 'textile_blue', 'denim', 'ivory', 'sheets', 'textile', 'dove', 'ochre')
    pieces = 1 if k%3 else 2
    for j in range(pieces):
        center = x+width*(j*.37-.21 if pieces == 2 else (-.164 if k%2 else .144))
        tone = colors[(k*3+2*j)%len(colors)]
        w = min(width*.325, .54+.099*(k%4))
        if (k+j)%3:
            b = f.turn(center, y-.027)
            f.rod('steel', (center, y, h), (center, y-.027, h-.114), .018, 4)
            for s in (-1, 1):
                f.rod('pinewood', (center, y-.027, h-.114),
                      (center+s*w/2, y-.027, h-.236), .028, 4)
            drop = .224
        else:
            b = f.turn(center, y)
            drop = 0.
        # Translate a local cloth batch without adding per-garment objects.
        start = len(b.geometry[0])
        cloth(b, tone, w, .639+.149*((k+j)%4), k)
        raise_above(b, start, h-drop)


def raise_above(g, start, z):
    pts = g.geometry[0]
    pts[start:] = [(x, y, h+z) for x, y, h in pts[start:]]


def cooler(b, x, y, z):
    """A wall-hung split-system condenser, with a shield and a drain pipe."""
    f = b.turn(x, y)
    f.box('fibre', 0, .19, z, .861, .385, .61)
    f.rod('fan', (-.11, -.002, z+.31), (-.11, -.031, z+.31), .456, 12)
    f.rod('fan_cap', (-.11, -.03, z+.31), (-.11, -.058, z+.31), .109, 6)
    for i in range(6):
        f.box('fan_cap', -.11, -.045, z+.136+.066*i, .398, .026, .025)
    f.box('aluminium', .187, -.005, z+.034, .024, .012, .539)
    f.box('steel', .31, -.008, z+.481, .148, .017, .042)
    f.box('steel', 0, .253, z-.072, .912, .607, .079)
    for j in (-1, 1):
        f.rod('steel', (j*.307, .029, z-.072), (j*.307, .5, z-.419), .042, n=4)
    f.rod('ivory', (.447, .212, z+.19), (.539, .332, z+.694), .044, 5)


def plant(g, x, y, z, k):
    f = g.turn(x, y)
    f.rod('paintwork' if k%2 else 'ivory', (0, 0, z), (0, 0, z+.229), .209, 7, 1.48)
    f.rod('soil', (0, 0, z+.229), (0, 0, z+.248), .279, 7)
    for j in range(7):
        a = j*2.4
        f.rod('spinach' if j%2 else 'jade', (0, 0, z+.21),
              (.222*cos(a), .222*sin(a), z+.407+.089*(j%4)), .118, 4, .124)


def rooms(g, variant, style, floors):
    """Open laundry balconies and top-floor loggias of the low-rise blocks."""
    w = 3.65
    h = 3.38
    for j in range(floors):
        z = j*h
        k = (7*variant+3*j+j**2//4+2*(style == 'market'))%23
        if style == 'market' and j == 0:
            entrance(g, 0, 0, w, h, 'ashlar', False)
            g.box(('shopred', 'pine', 'saffron', 'lagoon')[variant%4], 0, -.24, h-.61, w, .41, .62)
            g.box('aluminium', 0, -.44, h-.68, w, .72, .089)
            for i in range(3):
                g.box('lamp_white', (i-1)*1.053, -.41, h-.7, .67, .123, .035)
            continue
        top = j+1 == floors
        dark = top or style != 'balcony'
        wall = 'graphite' if dark else 'limestone'
        g.box(wall, -w/2+.176, .55, z, .352, 1.26, h)
        g.box(wall, 0, .362, z, w, 1.016, .34)
        if top:
            g.box(wall, 0, .231, z+.34, w, .561, .849)
            g.box('zinc', 0, .216, z+1.189, w, .607, .039)
            g.box(wall, 0, .212, z+h-.694, w, .514, .697)
            for s in (-1, 1):
                g.box(wall, 1.37*s+.116, .276, z+1.189, .61, .61, 1.497)
        else:
            rail(g, 0, .07, z+.34, 3.55, 'handle', 1.044, 2)
            for i in range(7):
                g.box('steel', (i-3)*.427, .075, z+.376, .026, .029, .942)
            g.box('sill', 0, .013, z+.319, w, .33, .042)
        bay(g, 0, z, w, h, k, 'shell', .82, .086, .194, .298,
            recess=1.187, count=3)
        if not top:
            laundry(g, k, .084, .459, z+.334, 3.18)
            if k%4 in (1, 3):
                cooler(g, 1.197, .616, z+.452)
            elif k%7 in (1, 4):
                plant(g, 1.237, .479, z+.343, k)
        if k%4 == 2:
            for i in (-1, 1):
                b = g.turn(i*1.003, 1.588)
                begin = len(g.geometry[0])
                cloth(b, 'sheets' if k%3 else 'dove', .728, 2.107, k+i)
                raise_above(g, begin, z+2.742)
        if j in (0, 1) and k%3 == 0:
            g.box('millwork', -.327, 2.563, z+.77, 1.49, .66, .052)
            g.box('darkmetal', -.047, 2.715, z+.826, .54, .091, .391)
            g.box('seat', -.489, 3.119, z+.51, .47, .39, .461)
            for i in (-1, 1):
                g.box('frame', -.327+i*.67, 2.563, z, .088, .582, .77)


def classroom(g, code):
    """Recessed paired openings in the dark stone frame of both classroom courts."""
    for k in range(3):
        z = 4.1*k
        g.box('graphite', 0, .35, z, 7.2, .7, .48)
        g.box('graphite', 0, .31, z+3.7, 7.2, .62, .4)
        g.box('slate', 0, .004, z+3.74, 7.2, .026, .027)
        g.box('slate', 0, -.006, z+.299, 7.2, .03, .022)
        g.box('sill', 0, .132, z+.432, 7.18, .589, .049)
        g.box('graphite', 0, .182, z+.48, .32, .34, 3.22)
        for side in (-1, 1):
            idx = code*3+2*k+side
            x = side*1.52
            g.box('graphite', side*3.32, .34, z+.48, .56, .68, 3.22)
            for dz in (1.59, 2.63):
                g.box('slate', side*3.32, -.008, z+dz, .552, .021, .022)
            bay(g, x, z+.48, 3.04, 3.22, idx, 'brick', .754, .284, .058, .17,
                recess=.39, count=2, inside=True)
            for z1 in (.531, .977, 1.371):
                g.box('oxide', x, .375, z+z1, 2.71, .036, .028)
            g.box('paver', x, .298, z+1.35, 2.42, .33, .061)
            g.box('aluminium', x, .337, z+3.486, 2.362, .23, .06)
            if idx%3 == 2:
                cooler(g, x-.452, -.06, z+.584)
            if idx%4 == 3:
                # The folded shade remains behind the glass and reveals.
                for i in range(7):
                    g.box('dove', x, .622, z+2.86+.073*i, 2.132, .052, .021)
            if idx%3 == 0:
                g.box('chalk', x, 3.198, z+1.381, 2.264, .093, 1.145)
                g.box('aluminium', x, 3.128, z+1.33, 2.335, .149, .052)
                for i in range(4):
                    g.box('lining', x+.294*i-.46, 3.14, z+1.381, .132, .013, .018)
            for j in range(5):
                g.box(('dove', 'frame', 'textile', 'sheets')[j%4],
                      x+.46, 1.595, z+1.345+j*.037, .221+.023*(j%3), .327, .035)
            g.box('lining', x, 2.122, z+3.356, 1.05, .272, .062)
            if idx%4 == 1:
                g.box('lamp_white', x, 2.122, z+3.332, 1.02, .236, .025)


def pipe(g, x, y, z, size=1.):
    height = .687*size
    g.box('felt', x, y, z, .452, .46, .117)
    g.rod('zinc', (x, y, z+.117), (x, y, z+height), .151*size, 6)
    g.rod('shell', (x, y, z+height), (x, y, z+height+.117), .29*size, 8, .55)


def stairhead(g, x, y, z, red):
    """Opaque rooftop stair enclosures in the southern residence aerials."""
    f = g.turn(x, y)
    f.box('felt', 0, 0, z, 8.79, 6.75, .197)
    f.box('paintwork' if red else 'shell', 0, 0, z+.197, 8.57, 6.49, 3.418)
    f.box('brushed', 0, 0, z+3.615, 8.691, 6.609, .124)
    f.box('felt', 0, 0, z+3.739, 8.33, 6.268, .049)
    f.box('door', -.37, -3.261, z+.181, 1.307, .057, 2.376)
    f.box('darkmetal', -.37, -3.298, z+.194, 1.132, .023, 2.27)
    f.box('handle', .018, -3.342, z+1.024, .044, .069, .369)
    f.box('zinc', -.37, -3.56, z+2.57, 1.53, .682, .08)
    for sign in (-1, 1):
        k = f.turn(sign*4.297, -.084, sign*pi/2)
        glazing(k, 0, -.066, z+.677, .686, 2.339, 'glass_shadow', 2)
        k.box('zinc', -.448, -.069, z+.122, .072, .124, 3.51)
    for i in range(3):
        f.box('zinc', (i-1)*2.42, 0, z+3.788, .046, 6.218, .021)


def inside(loops, x, y):
    hit = False
    for ring in loops:
        for (a, b), (u, v) in edges(ring):
            if (b > y) != (v > y) and x < a+(y-b)*(u-a)/(v-b):
                hit = not hit
    return hit


def roof(g, row, z, number=0, teaching=False, annex=False):
    """Details in site orientation. Sample the real rings before placing equipment."""
    loops = list(rings(row))
    low = 0 < number <= 5
    for index, (p, q) in enumerate(edges(simplify(loops[0]))):
        f, length = g.side(p, q), distance(p, q)
        if length < 8.5:
            continue
        # An inset gutter with downpipes, breather stacks and flashing.
        def supported(x, d, w, h):
            return all(inside(loops, *f.at(x+s*w*.5, d+t*h*.5))
                       for s, t in ((0, 0), (-1, -1), (-1, 1), (1, -1), (1, 1)))
        n = max(1, round(length/4.16))
        pitch = length/n
        if supported(length/2, .54, length-1.1, .22):
            f.box('felt', length/2, .546, z+.002, length-.76, .209, .029)
            f.box('zinc', length/2, .437, z+.026, length-.79, .027, .044)
        for j in range(n):
            x = (j+.5)*pitch
            if not supported(x, 2.07, .6, 3.24):
                continue
            f.box('felt', x, 2.28, z+.006, .058, 3.41, .025)
            if (j+index)%4 == 0:
                pipe(f, x+.26, 1.81, z, .92+.18*(j%2))
            if length > 34 and (j+index)%8 == 3:
                f.box('brushed', x, .274, z, .549, .675, .19)
                if number:
                    f.rod('zinc', (x, -.208, .13), (x, -.208, z+.17), .119, 6)
                    for k in range(1, int(z/3)):
                        f.box('steel', x, -.127, 3*k, .156, .338, .058)
        if length < 32:
            continue
        for j in range(max(1, int(length/8.))):
            x = 3.34+7.94*j
            if supported(x, 5.82, 4.924, .719):
                f.box('shell' if j%3 else 'sill', x, 5.82, z-.002, 4.92, .654, .067)
            if not low and not annex and supported(x, 7.66, 1.52, 1.94) and (index+j)%4 == 0:
                f.repeat('ventilator', plant_unit, x, 7.66, z)
        if teaching and supported(length-.632, 1.11, .52, .67):
            x = length-.632
            f.rod('handle', (x, 1.11, z), (x, 1.11, z+2.73), .063, 6, .27)
            f.box('frame', x, 1.11, z, .252, .269, .427)
    if not low:
        return
    # There are four long wings per mapped comb, and alternating stairhouses
    # along the street and service sides. One primary block spans two courts.
    b = g.turn(*row['anchor'], row['yaw'])
    side = 1 if number%2 else -1
    for s in (-1, 1):
        x, y = -side*37.66, s*33.69
        if all(inside(loops, *b.at(x+u, y+v)) for u in (-3.37, 3.37) for v in (-4.47, 4.47)):
            stairhead(b.turn(x, y, pi/2), 0, 0, z, False)
    for j in range(4):
        y = (j-1.5)*33.6
        x = side*28.87
        if all(inside(loops, *b.at(x+dx, y+dy)) for dx in (-4.43, 4.43) for dy in (-3.48, 3.48)):
            stairhead(b, x, y, z, j%2 == 0)
        for i in range(10):
            x = (i-4.5)*5.4
            if inside(loops, *b.at(x, y)):
                b.box('zinc', x, y, z+.076, 5.28, .201, .139)
                b.box('felt', x, y, z, .513, .56, .084)
                if i%3 == 1:
                    pipe(b, x+.421, y+.432, z, .83)
        for i in range(6):
            x = -19.46+7.631*i
            b.box('shell', x, y+2.86, z+.127, .514, .639, .36)
            b.box('felt', x, y+2.86, z, .621, .739, .142)


def gym_section(g, fn, row, annex=False):
    """Retain podium/access levels and typography. Relevel newly made upper solids only."""
    start = len(g.geometry[0])
    objects = len(g.kit.collection.objects)
    fn(g, row)
    if annex:
        # 11.05 m to parapet. The old edge included 470 mm curb + 82 mm cap.
        def level(z):
            return z if z <= 0. else z*11.05/(12.22+.47+.082)
    else:
        # Main shell remains unchanged up to the 10.35 m underside.
        def level(z):
            if z <= 10.35:
                return z
            if z <= 21.35:
                return 10.35+(z-10.35)*8.35/11.
            return 18.70+(z-21.35)*1.4/1.42
    vertices = g.geometry[0]
    vertices[start:] = [(x, y, level(z)) for x, y, z in vertices[start:]]
    for ob in list(g.kit.collection.objects)[objects:]:
        ob.location.z = level(ob.location.z)
    if annex:
        roof(g, row, level(12.22), annex=True)
        return
    center = g.turn(*row['anchor'], row['yaw'])
    for p, q in edges(simplify(next(rings(row)), .67)):
        wall = g.side(p, q)
        w = distance(p, q)
        # The south and west walls have no continuous band of exhibition glass.
        # Ventilation strips conceal the upper glazing and leave exits clear.
        side = round((wall.a-row['yaw'])*2/pi)%4
        west_study = side in (0, 3) and row.get('west_court')
        rows = round(w/.33)
        for j in range(rows):
            x = w*(j+.5)/rows
            wall.box('gymred', x, -.117, 4.72, .237, .077, 5.633)
            if side in (0, 3):
                bays = round(w/5.56)
                if row.get('west_court'):
                    # The west wall is ordered north to south. The canopy
                    # spans local Y = -12.0 to -21.6 m in the red hall frame.
                    screened = not (side == 3 and 12.0 < x-w/2 < 21.6)
                else:
                    screened = int(x*bays/w) not in (bays//4, 3*bays//4)
                if screened:
                    wall.box('gymred', x, -.13, .17, .249, .157, 4.47)
        n = max(1, round(w/4.01))
        for j in range(n):
            x = (j+.5)*w/n
            wall.box('profile', x, -.123, 10.41, .054, .053, 9.603)
            wall.box('enamel', x, -.035, 19.987, w/n-.024, .407, .113)
            if j%3 == 0 and not west_study:
                wall.box('burgundy', x, -.043, .087, .29, .338, 4.404)
                wall.box('steel', x, -.224, .37, .18, .051, .9)
        for h in (10.369, 14.023, 19.94):
            wall.box('enamel', w/2, -.151, h, w, .093, .041 if west_study else .081)
        if west_study:
            # Pale clips either side of the south-west arris, photo 10.
            x = .14 if side == 0 else w-.14
            for h in (10.35, 14.02, 18.97):
                wall.box('brushed', x, -.223, h, .179, .128, .089)
                wall.rod('steel', (x, -.249, h+.056), (x, -.249, h+.29), .033, 6)
    for s in (-1, 1):
        end = center.turn(0, 0, pi if s == -1 else 0)
        # Stands with individually moulded seat bases, a central aisle and exit rails.
        for j in range(11):
            z = (j+1)*.46+.129
            x = 13+.82*j
            for group in (-1, 1):
                for i in range(24):
                    y = group*(1.439+i*.582)
                    tone = 'racing' if (i+j)%13 else 'seat'
                    end.box(tone, x-.041, y, z, .391, .46, .062)
                    end.box(tone, x+.137, y, z+.058, .078, .463, .348)
            if j%2 == 1:
                end.rod('steel', (x, .82, z), (x, .82, z+.9), .058)
                end.rod('steel', (x-.8, .82, z+.47), (x+.8, .82, z+1.36), .067)
        for side in (-1, 1):
            for i in range(9):
                x = side*(2.8+2.2*i)
                end.box('lamp_white', x, 11.98, 13.21, 1.18, .47, .108)
                end.rod('darkmetal', (x, 11.98, 13.318), (x, 11.98, 16.66), .026)


def stair_landing(f, tone, depth, floors):
    """Paired stair and lift reveal on the street end, with one open landing."""
    for j in range(floors):
        z = 3.38*j
        if j == floors-1:
            bay(f, 0, z, 3.65, 3.38, j, 'graphite', .68, .34, .2, count=2)
        elif depth:
            f.box('graphite', 0, .993, z, 3.65, 2.3, .361)
            for sign in (-1, 1):
                f.box(tone, sign*1.596, 1.289, z+.361, .452, 2.621, 3.019)
            rail(f, 0, .301, z+.363, 2.74, 'steel', 1.124, 3)
            glazing(f, 0, 2.411, z+.353, 2.95, 2.948, 'glass_shadow')
        else:
            bay(f, 0, z, 3.65, 3.38, 3, tone, .269, .33, .227, count=1)
            f.box(tone, -1.689, -.024, z, .167, .263, 3.38)


def southern_wing(f, w, number, floors, row):
    """Photograph 03 of the 2021 flight shows 25 bays across the main south face."""
    n = 25 if w > 81 else 22
    pitch = w/n
    mid = f.at(w*.5, 0)
    a, b = row['anchor']
    y = (mid[1]-b)*cos(row['yaw'])-(mid[0]-a)*sin(row['yaw'])
    band = round((y+56.)/33.6)
    red = band%2 == 0
    for j in range(n):
        index = n-1-j if number%2 else j
        x = (j+.5)*pitch
        variant = (j*11+number+band*3)%7
        if index in (3, 4):
            tone = 'paintwork' if red else 'limestone'
            f.repeat(f'landing_{index}_{tone}', lambda t: stair_landing(t, tone, index == 3, floors),
                     x, scale=pitch/3.65)
        elif red and index < 3:
            for k in range(floors):
                bay(f, x, k*3.38, pitch, 3.38, k+j, 'graphite', .674, .334, .214, count=2)
        else:
            f.repeat(f'res_balcony_{variant}_{floors}',
                     lambda t: rooms(t, variant, 'balcony', floors), x, scale=pitch/3.65)
        if index in (2, 5, n-3):
            f.rod('sheets', (x-pitch*.431, -.162, .08), (x-pitch*.431, -.162, floors*3.38+.26), .115)
    f.box('graphite', w-.135, .52, 0, .27, 1.14, floors*3.38)
