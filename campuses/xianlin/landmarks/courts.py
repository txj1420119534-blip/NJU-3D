"""Xianlin classrooms, residence courts, canteens and offices."""
from math import pi
from kit import edges, rings, plates, distance, simplify, unit
from facade import glazing, bay, entrance, rail, coping, services, stair, GLASS, plant_unit


def fronts(g, row):
    for j, ring in enumerate(rings(row)):
        for p, q in edges(simplify(ring)):
            yield g.side(p, q), distance(p, q), j == 0


def axis(f, yaw):
    return round((f.a-yaw)*2/pi) % 4   # south, east, north, west


def teaching_bay(g, code):
    if g.kit.film:
        return g.kit.film.classroom(g, code)
    # A pair of recessed brick window cells held in a grey stone grid.
    for k in range(3):
        z = 4.1*k
        g.box('graphite', 0, .35, z, 7.2, .7, .48)
        g.box('graphite', 0, .31, z+3.7, 7.2, .62, .4)
        for side in (-1, 1):
            g.box('graphite', side*3.32, .34, z+.48, .56, .68, 3.22)
            bay(g, side*1.52, z+.48, 3.04, 3.22, code+2*k+side, 'brick', .73,
                bottom=.29, head=.068, depth=.17, recess=.39, inside=k == 0 and code in (0, 2))
        g.box('graphite', .04, .182, z+.48, .32, .34, 3.22)
        if (code+2*k)%5 == 0:
            g.box('curtain', -2.11, .142, z+1., .86, .42, .58)
            g.rod('steel', (-2.29, -.073, z+1.28), (-2.29, -.09, z+1.28), .411, 10)
        if k:
            g.box('mortar', 0, -.005, z-.015, 7.2, .014, .029)


def gallery(g, w, floors):
    n = max(1, round(w/5.4))
    unit = w/n
    for level, z in enumerate(floors[:-1]):
        h = floors[level+1]-z
        if unit < 2:
            g.box('ash', w/2, .18, z, w, .36, h)
            continue
        for j in range(n):
            x = (j+.5)*unit
            g.box('limestone', x-unit/2+.18, .23, z, .36, .48, h)
            bay(g, x, z, unit, h, j+level, 'limestone', .79, .039, .21,
                recess=1.86, room=False, count=4)
        g.box('porcelain', w/2, .12, z-.042, w, .44, .48)
        rail(g, w/2, .16, z+.39, w)


def passage(g, start, width, height, base=0):
    for x in (start+.29, start+width-.29):
        g.box('ashlar', x, 1.88, base, .58, 4.55, height)
    g.box('shadow', start+width/2, 2.03, base+height-.48, width, 5.1, .48)
    entrance(g.turn(start, 3.98), width/2, base, width, min(4.1, height-.48), shade=False)
    if height > 5:
        glazing(g, start+width/2, 4.02, base+4.1, width-.56, height-4.57, 'glass_sage', 5)


def teach(g, row, code, first):
    floors = (0, 4.2, 8.4, 12.5, 16.6, 20.7)
    plates(g, row, floors, roof='deck' if g.kit.film else 'ash')
    street_stair(g, first)
    coping(g, row, floors[-1], .89, 'graphite')
    services(g, row, floors[-1], 2)
    if g.kit.film:
        g.kit.film.roof(g, row, floors[-1], teaching=True)
    for f, w, outside in fronts(g, row):
        if not outside:
            gallery(f, w, floors)
            continue
        side = axis(f, row['yaw'])
        if w < 15:
            f.box('graphite', w/2, .22, 0, w, .44, floors[-1])
            continue
        margin = 7.25 if side == 3 or (g.kit.film and side == 1) else .98
        # Width of the street-side access well is about 7.9 m in both zones.
        south_open = (13.49 if first else 16.29) if side == 0 else None
        bays = max(1, round((w-2*margin)/7.12))
        if side == 0:
            bays = 10 if first else 9
        elif side == 3:
            bays = 5 if first else 6
        pitch = (w-2*margin)/bays
        for x in (margin/2, w-margin/2):
            f.box('graphite', x, -.19, 8.4, margin, 1.16, 12.3)
        for j in range(bays):
            x = margin+(j+.5)*pitch
            upper_in = not first and side == 2 and j == 3
            recess = ((side == 2 and not first and j == bays-3) or
                      (side == 0 and j == bays-2))
            if south_open is not None and abs(x-south_open) <= pitch*.5:
                hall_bay(f, x, pitch)
                continue
            if upper_in or recess:
                gap = 8.2 if upper_in else 12.3
                passage(f, x-.5*pitch, pitch, gap, 8.4)
                if upper_in:
                    for direction in (-1, 1):
                        bay(f, x+.25*direction*pitch, 16.6, pitch/2, 4.1, 2+j, 'graphite', .65)
                else:
                    for z in (8.4, 12.5, 16.6):
                        rail(f, x, .28, z, pitch)
            else:
                k = (j*3+code+side)%6
                f.repeat(f'classroom_{k}', lambda ob: teaching_bay(ob, k), x, -.78, 8.4, pitch/7.2)
        # Two inset limestone storeys. West-facing colonnade frames the stadium.
        lower = f.turn(0, .63)
        n = max(2, round(w/2.18))
        span = w/n
        for j in range(n):
            x = (j+.5)*span
            if south_open is not None and abs(x-south_open) <= 4.11:
                continue
            bridge_x = w-12.1 if side == 2 and first else 46.14 if side == 0 and not first else -100
            if abs(x-bridge_x) < 2.71:
                entrance(lower, x, 0, span, 4.2, 'limestone', False)
                entrance(lower, x, 4.2, span, 4.2, 'limestone', False)
                continue
            under = ((side == 3 and (j//5)%3 != 1) or (side == 2 and first and x < 18)
                     or (side == 0 and (x < 9 or x > w-13)))
            if under:
                if j%3 == 0:
                    lower.box('limestone', x, .33, 0, .92, .88, 8.4)
                lower.box('ashlar', x, 3.85, 8.11, span, 9.1, .29)
                glazing(lower, x, 5.6, .15, span, 7.87, GLASS[j%6], 2)
            elif j in (n//2, n//2+1):
                entrance(lower, x, 0, span, 4.2, shade=False)
                bay(lower, x, 4.2, span, 4.2, j, 'limestone', .55, .12, .15, room=False)
            else:
                for k in range(2):
                    bay(lower, x, k*4.2, span, 4.2, code+j+k, 'limestone', .44, .105, .15,
                        count=1, room=True)
        f.box('graphite', w/2, -.44, 20.63, w+.016, .88, .934)
        f.box('ashlar', w/2, -.16, 8.14, w, 1.25, .28)
        if not first and side == 2:
            f.box('aluminium', 26, -.92, 21.45, 7.73, .22, .089)
        if side in (1, 3):
            for j in range(4):
                f.repeat('ventilator', plant_unit, 8+1.59*j, 5, 20.7)
            for i in range(round(w/3.1)-1):
                f.box('mortar', 3.1*(i+1), 5, 20.702, .06, 9.69, .029)
            for d in (1.2, 6.6, 8.71):
                f.box('mortar', w/2, d, 20.706, w*.952, .08, .025)
    if not first:
        # The official teaching map shows a footbridge to the raised entrance.
        stair_bridge(g, (-100.298523, -123.431634), (-96.674574, -146.290833), 8.4)
    else:
        a, b = (-89.145735, -206.455598), (-84.599687, -233.312981)
        span = distance(a, b)
        bridge = g.side(a, b)
        bridge.box('ashlar', span/2, 0, 3.61, span+.82, 4.99, .59)
        for sign in (-1, 1):
            rail(bridge, span/2, sign*2.43, 4.2, span, 'aluminium', 1.25, 4)
            for x in (span*.23, span*.77):
                bridge.box('limestone', x, sign*1.97, -.53, .67, .68, 4.21)
        u, v = row['anchor']
        central = g.turn(u, v, row['yaw'])
        for i in range(4):
            x = -12+7.3*i
            central.rod('steel', (x, -22, 20.7), (x, -22, 22.33), .125)
            central.rod('aluminium', (x, -22, 22.3), (x, -22.32, 22.76), .4, 12, 4.22)
            central.rod('steel', (x, -22, 22.3), (x, -22.78, 23.38), .065)


def stair_bridge(g, start, end, rise):
    run = distance(start, end)
    f = g.turn(*start, unit(start, end)-pi/2)
    for i in range(3):
        span = (run-2.4)/3
        y = i*(span+1.20)
        stair(f, 0, y, rise*i/3, 6.9, span, rise/3, 16)
        if i < 2:
            top = rise*(i+1)/3
            f.box('ashlar', 0, y+span+.6, top-.44, 7.08, 1.23, .48)
            for side in (-1, 1):
                f.box('limestone', side*2.82, y+span+.6, -.98, .63, .78, top+.68)
                for h in (.42, 1.08):
                    f.box('steel', side*3.45, y+span+.6, top+h, .06, 1.23, .06)
    f.box('ashlar', 0, run+1.15, rise-.34, 6.89, 2.42, .38)


def residential_stack(g, variant, style, floors):
    # One shared 3.65 m prototype per combination. Open balcony, rail and room
    # are separate solids. The surrounding wall has an actual 300 mm reveal.
    if g.kit.film and style in ('balcony', 'gallery', 'market'):
        return g.kit.film.rooms(g, variant, style, floors)
    width = 3.65
    h = 3.38
    for j in range(floors):
        z = j*h
        k = (3*variant+j*5+j*j//3)%13
        end = j == floors-1
        if style == 'market' and j == 0:
            entrance(g, 0, 0, width, h, 'ashlar', False)
            g.box(('shopred', 'pine', 'saffron', 'lagoon')[variant%4], 0, -.24, h-.61, width, .41, .62)
            g.box('aluminium', 0, -.44, h-.68, width, .72, .089)
            continue
        if style in ('stairs', 'terminal'):
            wall = ('clay' if variant%2 else 'blue') if style == 'stairs' else 'graphite'
            if j == 0 and style == 'stairs':
                entrance(g, 0, z, width, h, 'ashlar')
            else:
                bay(g, 0, z, width, h, k, wall, .52 if style == 'stairs' else .4,
                    .28, .22, recess=.08, frame='steel')
            continue
        shell = 'graphite' if end or style in ('gallery', 'market') else 'limestone'
        g.box(shell, -width/2+.14, .54, z, .28, 1.23, h)
        if end:
            g.box('graphite', 0, .32, z+.05, width, .75, 1.15)
            g.box('graphite', 0, .32, z+h-.7, width, .75, .74)
        else:
            g.box(shell, 0, .36, z, width, .96, .295)
            rail(g, 0, .057, z+.21, width, 'steel', 1.04, 3)
            for i in range(8):
                g.box('steel', (i-3.5)*.416, .051, z+.24, .022, .025, .918)
        bay(g, 0, z, width, h, k, 'ashlar' if k%2 else 'limestone',
            .73, .074, .2, depth=.3, recess=1.13, count=3)
        if k%3 == 0:
            g.box('curtain', 1.11, .93, z+.31, .83, .32, .61)
            g.rod('steel', (1.07, .77, z+.6), (1.07, .74, z+.6), .436, 8)
        if not end and k in (2, 4, 9):
            g.box(('curtain', 'cloth', 'blue')[k%3], -.68, .44, z+1.17, .81, .051, 1.03)
            g.rod('steel', (-1.43, .45, z+2.23), (1.45, .45, z+2.23), .033)


def dorm(g, row, key):
    number = int(key[-2:])
    floors = int(row['tags'].get('building:levels', 6))
    heights = [3.38*i for i in range(floors+1)]
    z = heights[-1]
    plates(g, row, heights, roof='deck' if g.kit.film else 'ash')
    for f, w, outside in fronts(g, row):
        side = axis(f, row['yaw'])
        street = (side == 1 and number in (1, 3, 5)) or (side == 3 and number in (2, 4, 9))
        if g.kit.film and number <= 5 and side in (1, 3) and w < 14 and not street:
            g.kit.film.end_wall(f, w, z)
            continue
        if w < 3.15:
            f.box('graphite', w/2, .18, 0, w, .36, z)
            continue
        if g.kit.film and number <= 5 and side == 0 and w > 68:
            g.kit.film.southern_wing(f, w, number, floors, row)
            continue
        n = max(1, round(w/3.65))
        span = w/n
        for j in range(n):
            style = 'balcony' if side == 0 else 'gallery'
            if side in (1, 3) and w < 14:
                style = 'terminal'
            if street:
                style = 'market'
            if n >= 8 and j == (2 if side == 0 else n-3):
                style = 'stairs'
            variant = (j*11+number+side)%7
            k = f'res_{style}_{variant}_{floors}'
            f.repeat(k, lambda t: residential_stack(t, variant, style, floors),
                     (j+.5)*span, scale=span/3.65)
        f.box('graphite', w-.135, .52, 0, .27, 1.14, z)
        if w > 16:
            for pos in (1.11, w-1.11):
                f.rod('steel', (pos, -.17, .13), (pos, -.17, z+.44), .106)
        if street and w >= 16:
            for j in range(1, n, 3):
                x = j*span
                f.box('steel', x, -1.41, 2.56, 3.65, 1.98, .142)
                f.box('glass_shop', x, -1.38, 2.705, 3.52, 1.87, .04)
    coping(g, row, z, .7, 'graphite')
    if g.kit.film:
        g.kit.film.roof(g, row, z, number)
        if number <= 5:
            return
    services(g, row, z, number)
    if number < 6:
        f = g.turn(*row['anchor'], row['yaw'])
        for y in (-50.28, 50.28):
            for j in range(7):
                f.box('ashlar', -32+10.62*j, y, z, .078, 9.12, .04)
            f.box('steel', 0, y, z, 68.7, .174, .106)
        x = (1 if number%2 else -1)*28
        f.box('clay', x, -50.28, z, 6.1, 5.5, 3.04)
        f.box('aluminium', x, -50.28, z+3.04, 6.5, 5.9, .19)


def local_block(g, row, family, index):
    if family == 'south' and g.kit.film:
        import yifu
        return yifu.build(g, row)
    n = int(row['tags'].get('building:levels', 1))
    h = 3.96
    z = n*h
    plates(g, row, [i*h for i in range(n+1)])
    coping(g, row, z, .51, 'ashlar' if n == 1 else 'graphite')
    if n > 2:
        services(g, row, z, index, True)
    for i, (f, w, outside) in enumerate(fronts(g, row)):
        side = axis(f, row['yaw'])
        if w < 2.7:
            f.box('ashlar', w/2, .24, 0, w, .48, z)
            continue
        count = max(1, round(w/3.32))
        width = w/count
        glass = family == 'court'
        wall = 'limestone'
        if family == 'south':
            wall = 'brick' if index in (2, 5) else 'slate'
            south_facade(f, w, wall, n, index, side, i)
            continue
        for j in range(count):
            x = width*(j+.5)
            for level in range(n):
                k = j*3+i+level+index
                if level == 0 and count >= 4 and j == count//2 and (glass or side in (0, 2)):
                    entrance(f, x, 0, width, h, wall)
                else:
                    bay(f, x, level*h, width, h, k, wall,
                        .89 if glass else .55,
                        .09 if glass else .21, .13, depth=.48 if not glass else .23,
                        count=3 if glass else 2, glass='glass_shop' if glass else None,
                        room=True, inside=(not glass and level == 0 and j%3 == 1))
                    if glass and n > 1:
                        f.box('steel', x, -.165, level*h+h*.77, width, .47, .113)
            if family == 'admin':
                f.box('porcelain', x-width/2+.116, -.142, 0, .24, .375, z)
        for level in range(n):
            f.box('aluminium', w*.5, -.021, (level+1)*h-.092, w, .13, .145)


def street_stair(g, first):
    # Projected map nodes of w974593079 / w974593078, run from street to wall.
    if first:
        lo = (-70.440959, -303.028759)
        hi = (-72.639750, -292.132999)
    else:
        lo = (-118.077517, -216.329956)
        hi = (-118.766888, -211.628819)
    f = g.turn(*lo, unit(lo, hi)-pi/2)
    # The short straight run in front of zone 2 continues into the volume.
    mapped = distance(lo, hi)
    extension = 0 if first else 3.42
    run = mapped+extension
    half = (run-1.12)*.5
    for i in range(2):
        stair(f, 0, i*(half+1.12), i*2.1, 6.33, half, 2.1, 12+i)
    f.box('limestone', 0, half+.56, 1.71, 6.42, 1.13, .418)
    for i in (-1, 1):
        f.box('ashlar', i*3.16, half+.56, -.81, .39, 1.12, 3.3)
        f.box('steel', i*3.16, half+.56, 3.16, .076, 1.15, .055)
    f.box('ashlar', 0, run+.91, 3.81, 6.39, 1.86, .42)
    f.box('slate', 0, run+.21, 4.16, 6.32, .07, .06)


def hall_bay(f, x, w):
    # Open lobby showing the second-floor gallery and recessed glazed doors.
    for side in (-1, 1):
        f.box('ashlar', x+side*w*.47, 2.58, 0, .53, 5.49, 16.59)
    f.box('slate', x, 2.24, 16.13, w+.09, 5.82, .47)
    for j in range(6):
        f.box('ashlar', x, .81*j-.4, 15.91, w, .12, .22)
    for z in (4.2, 8.4, 12.5):
        f.box('ashlar', x, 2.37, z-.31, w+.05, 5.34, .36)
        entrance(f.turn(x, 4.21), 0, z, w-.71, 3.74, 'ashlar', False)
        rail(f, x, -.18, z, w-.55, 'steel', 1.14, 4)
    for d in (-1, 1):
        bay(f, x+d*w*.25, 16.6, w*.5, 4.1, 1, 'graphite', .62, .24, .22)


def south_facade(f, w, wall, n, index, side, rank):
    """Outer offices use projecting bronze fins, the red core uses sunshades."""
    h = 3.96
    z = n*h
    if index in (2, 3):
        if side == 2 and w < 15 and index == 3:
            # Zuodijiang entrance glimpsed from outside the lecture building.
            f.box('shadow', w/2, .5, 8.05, w, .9, .71)
            for k in range(2):
                glazing(f, w/2, .5, k*3.95, w, 3.9, 'glass_shop', 10)
            for k in range(33):
                if k < 11 or k > 21:
                    f.box('steel', w*(k+.5)/33, -.364, 0, .13, .57, 7.66)
            f.box('darkmetal', w/2, -.12, 7.12, w, .99, 1.87)
            f.letters('左 涤 江 楼', w/2, -.69, 8, .86, 'white', 1.48)
            entrance(f.turn(w/2, -.171), 0, 0, w*.36, 3.95, 'slate', False)
        for k in range(2 if side == 2 and w < 15 and index == 3 else 0, n):
            f.box('brick', w/2, .29, k*h, w, .58, 1.32)
            f.box('brick', w/2, .25, k*h+3.19, w, .52, .77)
            glazing(f, w/2, .62, k*h+1.32, w, 1.87, 'glass_blue', max(1, round(w/1.29)))
            for j in range(7):
                f.box('steel', w/2, -.09, k*h+1.35+j*.282, w+.03, .23, .108)
        for j in range(0, round(w), 4):
            f.box('brick', j+.1, .19, 0, .25, .75, z)
    else:
        bays = max(1, round(w/4))
        pitch = w/bays
        for j in range(bays):
            x = pitch*(j+.5)
            for k in range(n):
                code = j+3*k+rank
                if k == 0 and j == bays//2 and w > 14:
                    entrance(f, x, 0, pitch, h, 'graphite', True)
                    continue
                bay(f, x, k*h, pitch, h, code, wall, .718, .18, .16, .47,
                    count=3, frame='steel', glass=('glass_blue', 'glass_silver', 'glass_shadow')[code%3],
                    inside=j%5 == 0 and k == 0)
                if code%5 != 2:
                    # Deep, offset sunscreen panels match the outer bronzed elevations.
                    sign = -1 if code%5 < 2 else 1
                    f.box('rhyolite', x+sign*pitch*.277, -.25, k*h+.03, pitch*.205, .44, h-.07)
                    f.box('steel', x+sign*pitch*.163, -.216, k*h+.034, .118, .81, h-.08)
                    if code%3 == 1:
                        for i in range(4):
                            f.box('nickel', x, -.22, k*h+.92+i*.33, pitch*.62, .27, .063)
            f.box('slate', x-pitch*.46, -.11, 0, .22, .71, z)
            f.box('aluminium', x-pitch*.46, -.496, 0, .056, .076, z)
        for k in range(1, n):
            f.box('steel', w/2, -.091, k*h-.1, w, .25, .21)
    f.box('porcelain', w*.5, -.071, z+.47, w, .29, .087)
