"""Fang Zhaozhou gym, Wei Hua grandstand and the second fitness precinct."""
from math import cos, sin, pi, tau
from kit import CUBE, lines, rings, edges, simplify, plates, distance
from facade import bay, glazing, entrance, rail, coping, stair, services, plant_unit


def court(g):
    g.box('bamboo', 0, 0, .04, 23, 36, .064)
    for i in range(51):
        g.box('oak', -10+.4*i, 0, .105, .009, 35.7, .003)
    for side in (-1, 1):
        g.box('white', side*7.5, 0, .11, .055, 28.04, .011)
        g.box('white', 0, side*14, .11, 15.05, .056, .011)
        g.box('racing', 0, side*11.1, .11, 4.85, 5.73, .012)
        g.box('white', 0, side*8.23, .11, 4.89, .05, .018)
        g.box('steel', 0, side*15.26, .1, .22, .22, 3.48)
        g.box('white', 0, side*13.72, 3.08, 1.81, .072, 1.05)
        g.rod('steel', (0, side*15.25, 3.53), (0, side*13.75, 3.53), .142)
        for j in range(12):
            a, b = tau*j/12, tau*(j+1)/12
            g.rod('rust', (.23*cos(a), side*13.4+.23*sin(a), 3.15),
                  (.23*cos(b), side*13.4+.23*sin(b), 3.15), .03)
        for j in range(11):
            x = side*(13+.82*j)
            g.box('ash', x, 0, 0, .82, 32, .46*(j+1))
            for block in (-1, 1):
                g.box('seat', x, block*8.21, .46*(j+1), .45, 14.32, .114)
                g.box('racing', x+.22*side, block*8.21, .46*(j+1), .072, 14.32, .52)
    g.box('white', 0, 0, .11, 15.01, .084, .021)
    for j in range(32):
        a, b = tau*j/32, tau*(j+1)/32
        g.rod('white', (1.8*cos(a), 1.8*sin(a), .114), (1.8*cos(b), 1.8*sin(b), .114), .056)


def hall(g, row):
    center = g.turn(*row['anchor'], row['yaw'])
    court(center)
    g.slab('slate', row, -1.45, 0)
    g.slab('burgundy' if row.get('surveyed') else 'aluminium', row, 21.06, 21.35)
    coping(g, row, 21.35, 1.42, 'gymred')
    for p, q in edges(simplify(next(rings(row)), .67)):
        f = g.side(p, q)
        w = distance(p, q)
        k = round((f.a-row['yaw'])*2/pi)%4
        f.box('burgundy', w/2, .22, 10.35, w, .43, 10.8)
        # On the close study the fins cross these floors in one piece.
        # Add them after gym_section has finished mapping the elevations.
        screened = row.get('west_court') and k in (0, 3)
        if not screened:
            n = round(w/.33)
            for i in range(n):
                f.box('gymred', w*(i+.5)/n, -.036, 10.38, .153, .148, 12.31)
            for z in (10.38, 15.19, 22.59):
                f.box('enamel', w/2, -.074, z, w+.04, .18, .088)
        if k == 1:
            if row.get('surveyed'):
                f.letters('方肇周体育馆', 5.21, -.21, 21.15, 1.245, 'limestone', 1.18)
            else:
                f.letters('方肇周体育馆', 5.9, -.17, 21.14, 1.21, 'limestone', 1.18)
        count = max(1, round(w/5.56))
        gap = w/count
        for i in range(count):
            x = (i+.5)*gap
            # Photo 10 shows a continuous red screen at the south base.
            # The single legible west access and canopy belong to the separate
            # courtyard layer. Keep the original variant available for comparison.
            if not screened and i in (count//4, 3*count//4):
                entrance(f, x, 0, gap, 4.59, 'shadow', k == 3)
            else:
                bay(f, x, 0, gap, 4.59, i, 'shadow', .81, .12, .16, room=False, count=4)
            glazing(f, x, .39, 4.59, gap, 5.78, 'glass_shop', 4)
            f.box('gymred', x-gap/2, .162, 4.59, .21, .49, 5.84)
            if not screened:
                for j in range(12):
                    f.box('enamel', i*gap+(j+.5)*gap/12, -.044, 4.64, .067, .121, 5.74)
        f.box('gymred', w/2, .14, 4.51, w, .5, .28)
    # Standing seams and a shallow folded ridge. Roof follows the tall red hall.
    if g.kit.film:
        center = center.turn(0, 0, pi/2)
    for sign in (-1, 1):
        strip = center.turn(0, 0, pi if sign < 0 else 0)
        strip.slope('porcelain', 0, 16.1, 22.12, 64.35, 32.2, -.71, .076)
        for j in range(84):
            strip.slope('aluminium', (j-41.5)*.753, 16.1, 22.19, .036, 32.2, -.71, .051)
    center.box('steel', 0, 0, 22.1, 64.8, .81, .19)
    for j in range(8):
        x = -28+8*j
        for z in (18.53, 20.62):
            center.box('steel', x, 0, z, .21, 64.4, .29)
        for i in range(20):
            center.rod('steel', (x, 3.2*i-32, 18.64+2.12*(i%2)),
                       (x, 3.2*i-28.8, 18.64+2.12*((i+1)%2)), .187)
        for k in range(5):
            center.box('lamp_hid', x, 9*(k-2), 18.41, 1.42, .88, .11)


def north_wing(g, row):
    plates(g, row, (0, 12.22) if row.get('surveyed') else (0, 6.05, 12.22))
    coping(g, row, 12.22, .47)
    # The long eastern facade contains entrance 7. Locate its face from the map point.
    for p, q in edges(simplify(next(rings(row)), .95)):
        f, w = g.side(p, q), distance(p, q)
        door, d = f.local(-342.4, -103.1)
        if abs(d) < 1.4 and 12 < door < w-16:
            if row.get('surveyed'):
                from gym_survey import annex_entry
                annex_entry(f, w)
                continue
            x = door+.16
            left = x-4.77
            for j in range(2):
                for i in range(4):
                    h = 6.05 if j == 0 else 6.17
                    span = left/4
                    bay(f, span*(i+.5), j*6.05, span, h, j+i, 'ashlar', .836, .39, .38,
                        recess=.02, count=6)
                    outline = f.turn(span*(i+.5), 0)
                    for sign in (-1, 1):
                        outline.box('steel', sign*span*.414, -.14, j*6.05+2.26, .104, .45, 1.56)
                    for z in (2.26, 3.78):
                        outline.box('steel', 0, -.145, j*6.05+z, .84*span, .46, .088)
            entrance(f, x, .59, 9.54, 4.64, 'ashlar', False)
            stair(f, x, -1.94, 0, 9.46, 2.02, .54, 4, False)
            for half in (-1, 1):
                bay(f, x+half*2.385, 5.23, 4.77, 6.99, 0, 'ashlar', .47 if half < 0 else .23,
                    .26, .41 if half < 0 else .56)
            n = 8
            span = (w-x-4.77)/n
            for i in range(n):
                y = x+4.77+span*(i+.5)
                bay(f, y, 0, span, 12.22, 2+i, 'ashlar', .44, .22, .164, count=1)
                for h in (5.12, 7.61):
                    f.box('steel', y, .28, h, .441*span, .114, .074)
            for z in (1.62, 5.38, 6.86, 10.6, 11.91):
                f.box('mortar', w/2, -.013, z, w, .036, .024)
            for j in range(10):
                f.box('mortar', w*(j+.5)/10, 10.1, 12.22, .12, 19.6, .035)
            for j in range(4):
                f.box('mortar', w*.5, j*4.8+1.12, 12.22, w*.958, .13, .038)
            for j in range(4):
                f.repeat('ventilator', plant_unit, 14.87+6.4*j, 14.3, 12.22)
            f.letters('7', x, -.075, 4.92, .33, 'white')
        elif row.get('surveyed') and distance(p, row['vertices'][1]) < .3:
            from gym_survey import annex_return
            annex_return(f, w)
        elif w < 5:
            f.box('ashlar', w/2, .22, 0, w, .44, 12.22)
        else:
            n = max(1, round(w/5.88))
            for j in range(n):
                for i in range(2):
                    xx = w*(j+.5)/n
                    entry = next(p for p in g.kit.data['entries'][row['id']] if p['name']=='6号门')
                    ex, ey = f.local(*entry['xy'])
                    if i == 0 and abs(xx-ex) < w/n*.5 and abs(ey) < .88:
                        entrance(f, xx, 0, w/n, 6.11, 'ashlar', False)
                    else:
                        bay(f, xx, i*6.11, w/n, 6.11, i+j, 'ashlar', .65, .44, .27, count=4,
                            room=not row.get('surveyed') or 0 < j < n-1)
        f.box('aluminium', w/2, -.06, 12.16, w, .16, .103)
    services(g, row, 12.22, 1, False)


def gym(g, rows, *, surveyed=False):
    if surveyed:
        import gym_survey
        return gym_survey.build(g, rows, hall, north_wing)
    if g.kit.film:
        g.kit.film.gym_section(g, hall, rows[0])
    else:
        hall(g, rows[0])
    platform = rows[1]
    plates(g, platform, (0, 4.59))
    for a, b in edges(simplify(next(rings(platform)))):
        f, w = g.side(a, b), distance(a, b)
        entries = g.kit.data['entries'][platform['id']]
        openings = [f.local(*point['xy']) for point in entries]
        pos = next((x for x, y in openings if abs(y) < .31 and 1.73 < x < w-1.73), None)
        if pos:
            entrance(f, pos, 0, 3.08, 4.42, 'slate', False)
            for x, d in ((0, pos-1.54), (pos+1.54, w-pos-1.54)):
                f.box('shadow', x+d/2, .22, 0, d, .44, 4.47)
        else:
            f.box('shadow', w/2, .22, 0, w, .44, 4.47)
        if w > 12:
            f.box('mortar', w*.5, 2.12, 4.6, w*.82, .086, .033)
        if w > 8:
            f.box('steel', w/2, -.06, 4.4, w, .45, .164)
            rail(f, w/2, .08, 4.59, w, 'aluminium', 1.03, 3)
    if g.kit.film:
        g.kit.film.gym_section(g, north_wing, rows[2], annex=True)
    else:
        north_wing(g, rows[2])
    p = g.turn(*rows[0]['anchor'], rows[0]['yaw'])
    vestibule = p.turn(41.82, -30.9, pi/2)
    vestibule.box('steel', 8.62, 4.28, 9.17, 17.96, 9.31, .26)
    glazing(vestibule, 8.62, 0, 4.59, 17.24, 4.55, 'glass_shop', 12)
    glazing(vestibule.turn(0, 0, -pi/2), -4.16, 0, 4.59, 8.32, 4.55, 'glass_shop', 6)
    entrance(vestibule, 9.14, 4.59, 5.35, 3.8, 'steel', False)
    # The east stair has its own map outline and leads to the raised glass lobby.
    a, b = (71.60, -31.90), (65.30, -19.40)
    f = p.side(a, b)
    w = distance(a, b)
    for i in range(2):
        stair(f, w/2, i*7, i*2.28, w, 5.62, 2.28, 14)
        f.box('ashlar', w/2, 6.31+i*7, (i+1)*2.28-.37, w, 1.41, .37)
    for side in (-.19, w+.19):
        f.slope('shadow', side, 7, -.66, .41, 14, 4.56, 1.19)


def swimming_pool(g, row):
    """Two offset halls, based on the ADINJU completion photographs (135)."""
    g.slab('slate', row, -1.45, 0)
    p = g.turn(*row['anchor'], row['yaw'])
    # Taller natatorium. Metal cladding is interrupted by thin red strips,
    # not a regularly punched masonry window wall.
    p.box('ashlar', 10, 7.61, -.058, 64.6, 30.04, .091)
    p.box('aluminium', 10, 7.61, 13.76, 64.6, 30.04, .36)
    for j in range(83):
        p.box('aluminium', -21.99+.781*j, 7.59, 14.12, .06, 29.99, .068)
    for x, y, a, width in ((-22.24, -7.4, 0, 64.5), (42.26, -7.4, pi/2, 30),
                           (42.26, 22.6, pi, 64.5), (-22.24, 22.6, -pi/2, 30)):
        h = p.turn(x, y, a)
        h.box('graphite', width/2, .71, -.61, width, .51, 4.94)
        glazing(h, width/2, .58, 4.29, width, 1.83, 'glass_shop', round(width/1.18), False)
        h.box('aluminium', width/2, .27, 6.12, width, .62, 7.93)
        nx = round(width/2.5)
        lines(h, width/2, -.051, 6.14, width, 7.89, nx, 10, 'ash')
        for j in range(10):
            n = max(0, round((j-.36)*.71))
            for k in range(n):
                i = nx-1-((7*k+3*j)%min(nx, 3+2*j))
                h.box('enamel', (i+.5)*width/nx, -.067, 13.28-.774*j,
                      width/nx-.045, .05, .332)
        h.box('aluminium', width/2, .31, 14.05, width+.1, .92, .19)
    # Low entry pavilion. Tall mullions, glass set behind extruded fins,
    # two pushed-out metal boxes and the stair to the elevated side lobby.
    p.box('slate', -13, -14.96, 9.21, 58.7, 15.32, .26)
    p.box('slate', -32.27, -3.32, 9.21, 20.22, 8.28, .26)
    p.box('ashlar', -13, -14.96, 4.11, 58.7, 15.32, .32)
    for x, y, a, width in ((-42.35, -22.6, 0, 58.7), (16.35, -22.6, pi/2, 15.23),
                           (-22.23, .8, pi, 20.12), (-42.35, .8, -pi/2, 23.4)):
        f = p.turn(x, y, a)
        n = round(width/4.25)
        for i in range(n):
            x = (i+.5)*width/n
            if a == 0 and abs(i-(n-1)/2) <= 1:
                entrance(f, x, .02, width/n, 3.87, 'darkmetal', False)
            else:
                glazing(f, x, .45, 0, width/n, 3.89, 'glass_shop', 3)
            glazing(f, x, .41, 4.04, width/n, 5.23, 'glass_shadow', 3, False)
            f.box('lamp_white', x, 1.09, 3.86, 1.1, .206, .074)
        f.box('steel', width/2, .174, 3.82, width, .64, .52)
        for i in range(10*n):
            x = (i+.5)*width/(10*n)
            f.box('aluminium', x, .05, 4.25, .117, .49, 5.18)
        f.box('steel', width/2, .068, 9.36, width+.043, .51, .186)
    f = p.turn(-42.35, -22.6)
    f.box('ashlar', 29.35, -.38, 6.83, 20.73, 1.51, 3.62)
    lines(f, 29.35, -1.154, 6.86, 20.72, 3.56, 14, 4, 'mortar')
    f.box('ashlar', 29.35, -.407, 3.51, 21.06, 1.4, .73)
    for sign in (-1, 1):
        f.box('steel', 29.35+10.36*sign, .47, 9.46, .14, 1.42, .98)
    p.box('ash', 3.1, -13.39, 9.47, 8.89, 5.21, 1.03)
    for j in range(6):
        p.repeat('ventilator', plant_unit, -3.82-1.71*j, -10.71, 9.47)
    for j in range(4):
        a = -32.61+j*3.08
        p.box('glass_blue', a, -9.2, 9.47, 1.91, 8.14, .22)
    stair(p, 18.38, -18.1, .017, 3.9, 8.23, 4.39, 26)
    p.box('ashlar', 18.38, -8.44, 4, 3.95, 3.03, .43)
    rail(p.turn(20.31, -9.94, pi/2), 1.48, 0, 4.42, 2.98)
    # Inferred 50 × 21 m eight-lane layout. Engineering tolerances, depth,
    # changing rooms and circulation are outside this exterior study.
    p.box('pool', 10, 7.6, .037, 50.34, 21.24, .054)
    p.box('water', 10, 7.6, .091, 50, 21, .039)
    for j in range(9):
        y = 7.6-10+2.5*j
        p.rod('white' if j%2 else 'racing', (-15, y, .137), (35, y, .137), .086)
        if j == 8:
            break
        for x in (-15.38, 35.38):
            p.box('porcelain', x, y+1.25, .04, .51, .65, .43)
            p.box('racing', x, y+1.25, .47, .61, .72, .076)
    for j in range(11):
        x = -20.36+6.07*j
        for z in (11.34, 13.37):
            p.box('steel', x, 7.6, z, .19, 29.81, .22)
        for i in range(12):
            z1, z2 = (11.4, 13.51) if i%2 else (13.51, 11.4)
            p.rod('steel', (x, -6.8+2.4*i, z1), (x, -4.4+2.4*i, z2), .112)
        for y in (1.1, 14.1):
            p.box('lamp_hid', x, y, 11.22, .91, .43, .12)


def mast(g):
    g.box('ash', 0, 0, -1.4, 1.38, 1.38, 1.93)
    g.rod('white', (0, 0, 0), (0, 0, 31.4), .65, 12, .48)
    g.box('steel', 0, 0, 29.45, 4.49, .36, .29)
    for k in range(7):
        x = (k-3)*.6
        g.box('steel', x, 0, 29.42, .067, .14, 2.59)
        for i in range(4):
            h = 29.75+i*.57
            g.box('darkmetal', x, 0, h, .54, .34, .44)
            g.box('porcelain', x, -.18, h+.04, .45, .064, .359)


def stands(g, info):
    # Grandstand width measured against the soccer field in the nadir image.
    if info['key'] == 'track2':
        return track2(g, info)
    f = g.turn(*info['anchor'], info['yaw']+pi/2)
    length = 91.0
    y = 57.94
    depth = 8.7
    lo = -.16
    for side in (-1, 1):
        span = length/2-10.7
        segment = f.turn((length/2-span/2)*side, y)
        for step in range(11):
            z = step*.38
            segment.box('ash', 0, (step+.5)*depth/11, lo-1.24, span, depth/11, z+1.63)
            segment.box('limestone', 0, (step+.5)*depth/11, z+.23, span, depth/11, .057)
            for k in range(2):
                segment.box('slate', (.5-k)*span*.48, (step+.64)*depth/11, z+.3,
                            span*.43, depth/22, .111)
        rail(segment, 0, depth-.02, 4.08, span, 'steel', 1.11, 3)
        rail(segment.turn(span*side/2, 0, pi/2), depth/2, 0, 4.13, depth)
        f.turn(29.3*side, y+depth+1.9).repeat('stadium_mast', mast)
    f.box('ashlar', 0, y+depth*.56, -1.4, 21.4, depth*.93, 1.36)
    f.box('slate', 0, y+depth-.14, 0, 21.4, .3, 4.12)
    f.box('ashlar', 0, y+depth*.56, 3.52, 21.4, depth, .59)
    for side in (-1, 1):
        f.box('ashlar', 10.35*side, y+depth*.49, 0, .72, depth, 3.6)
        for x in (10, 20, 30, 40):
            f.box('steel', side*x, y+depth-.17, 4.21, .072, .31, 1.04)
    for j in range(5):
        bay(f, (j-2)*4, 0, 4, 3.52, j, 'limestone', .8, .22, .15, recess=y-.23, count=3)
    f.box('limestone', 0, y+depth*.5, 4.09, 21.88, depth+.83, .22)
    for x in (-10.36, -5.21, 0, 5.21, 10.36):
        f.box('ashlar', x, y+depth-.49, 4.31, .46, .53, 4.16)
        f.slope('limestone', x, y+depth*.44, 9.03, .37, depth+2.13, -.67, .41)
    rail(f, 0, y-.13, 4.31, 21.55, 'aluminium')
    f.slope('ashlar', 0, y+depth*.44, 8.86, 21.86, depth+2.13, -.67, .25)


def second_hall(g, row):
    # The survey projects the whole roof. Reserve a recessed band for the
    # sloping side skin and its castellated skylight edge.
    f = g.turn(*row['anchor'], row['yaw'])
    g.slab('slate', row, -1.45, 0)
    for x in (-21, 21):
        court(f.turn(x, 0))
    g.slab('ashlar', row, 14.98, 15.29)
    f.box('aluminium', 0, 0, 15.29, 91.82, 33.64, .34)
    for j in range(122):
        f.box('aluminium', (j-60.5)*.747, 0, 15.63, .059, 33.47, .054)
    for i in range(11):
        x = -42.1+8.42*i
        f.box('steel', x, 0, 13.4, .19, 39.6, .26)
        f.box('lamp_white', x, 0, 13.29, .84, .89, .11)
    for side in (-1, 1):
        h = f.turn(0, side*21.31, pi if side == 1 else 0)
        h.box('darkmetal', 0, 1.16, -.84, 91.94, .46, 12.09)
        for j in range(11):
            x = (j-5)*8.31
            h.box('glass_blue', x-3.8, .86, .31, .79, .09, 10.77)
            # A trapezoidal section keeps the real chamfer above each reveal.
            q = h.turn(x+.37, 0)
            pts = [(u, y, z) for y, z in ((.87, .17), (1.33, .17), (.28, 11.19), (-.16, 11.19))
                   for u in (-3.7, 3.7)]
            q.add('aluminium', [pts[i] for i in (0, 1, 3, 2, 6, 7, 5, 4)], CUBE)
            for k in range(7):
                dx = (k-3)*.96
                q.rod('steel', (dx, .86, .17), (dx, -.17, 11.19), .037, 4)
        h.slope('aluminium', 0, 2.29, 11.16, 92.05, 4.93, 4.09, .17)
        for j in range(88):
            h.slope('porcelain', (j-43.5)*1.041, 2.26, 11.24, .06, 4.92, 4.08, .167)
        h.box('limestone', 0, .78, -.41, 91.94, .39, .85)
        # Red entrance volume set against turquoise glazing on the short side.
        end = f.turn(45.98*side, 0, pi/2*side)
        for j in range(4):
            glazing(end, 0, .29, 3.71*j, 42.4, 3.71, 'glass_blue', 28)
        for i in range(57):
            end.box('steel', (i-28)*.74, .07, 0, .076, .28, 14.99)
        for j in range(6):
            x = (j-2.5)*5.32
            if j == 4:
                entrance(end.turn(0, -1.31), x, 0, 5.32, 6.03, 'brick', False)
                end.box('oxide', x, -.69, 6.03, 5.32, 1.25, 2.08)
            else:
                bay(end, x, 0, 5.32, 8.11, j, 'oxide', .192, .33, .3, .61,
                    recess=-1.31, room=False, count=1)
        end.box('aluminium', 0, -.69, 8.05, 32.17, 1.38, .18)
        end.box('porcelain', 0, -.63, 14.97, 42.53, 2.71, .59)


def elevated_stand(g, span, main=False):
    depth = 8.84
    color = 'oxide' if main else 'ashlar'
    n = max(2, round(span/4.2))
    for j in range(n):
        x = (j+.5-n/2)*span/n
        if j == n//2:
            entrance(g, x, 0, span/n, 3.37, color, False)
        elif main or j%3 == 1:
            bay(g, x, 0, span/n, 3.37, j, color, .73, .32, .19)
        else:
            g.box(color, x, .27, -.22, span/n, .54, 3.59)
    g.box('slate', 0, depth-.17, -.91, span, .39, 7.36)
    g.box('ash', 0, depth/2, 3.23, span, depth, .23)
    for level in range(8):
        d = depth/8
        h = level*.395
        g.box('graphite', 0, d*(level+.5), 3.45, span, d, h+.4)
        g.box('ashlar', 0, d*(level+.06), 3.85+h, span, .16, .044)
        g.box('porcelain', span*.13, d*(level+.27), 3.69+h, 1.22, d*.5, .196)
        if main:
            g.box('seat', 0, d*(level+.66), 3.86+h, span*.83, .41, .174)
    for side in (-1, 1):
        g.box('limestone', (span-.33)/2*side, depth/2, -.94, .32, depth, 4.43)
        g.slope('ash', (span-.24)/2*side, depth/2, 3.09, .22, depth, 3.16, 1.08)
    rail(g, 0, -.07, 3.53, span, 'steel', 1.11, 4)
    rail(g, 0, depth-.03, 6.49, span, 'steel', 1.14, 4)


def track2(g, info):
    axis = g.turn(*info['anchor'], info['yaw']+pi/2)
    f = axis.turn(0, 53.74)
    elevated_stand(f, 19.6, main=True)
    for side in (-1, 1):
        elevated_stand(f.turn(side*32.6, 0), 37.24)
        # Turn the uncovered bleachers toward the curved end of the track.
        angled = f.turn(62.35*side, -1.06, -.17*side)
        elevated_stand(angled, 22.3)
        next_wing = f.turn(79.31*side, -7.19, -.68*side)
        elevated_stand(next_wing, 14.67)
        f.turn(30.4*side, 9.6).repeat('stadium_mast', mast)
    f.slope('aluminium', 0, 4.62, 9.34, 103, 10.28, .3, .26)
    for j in range(15):
        x = (j-7)*7.21
        f.box('steel', x, 8.75, 5.6, .25, .26, 7.5)
        f.rod('aluminium', (x, .31, 9.4), (x, 8.75, 13), .062)
        f.rod('aluminium', (x, 4.49, 9.6), (x, 8.75, 13), .062)
    for j in range(108):
        f.slope('ashlar', (j-53.5)*.947, 4.62, 9.57, .08, 10.28, .3, .13)
