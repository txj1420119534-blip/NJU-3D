"""Four south-axis colleges. West elevations use the university VR cube faces.

Frame coordinates are in metres. The apertures, fins, glazing, lobby and signs
are independent solids. Plan positions use the projected rims, including courts.
"""
from math import pi

from kit import lines, plates
from facade import bay, entrance, glazing, rail, stair, services, coping, plant_unit, GLASS, light_room
from courts import fronts, axis

WEST = {
    'pan': (16, 1.38, 3, 5),
    'zhu': (13, 4.70, 3, 7),
    'kunshan': (13, 3.85, 3, 7),
}
SIGN = {
    'pan': ('潘忠来楼', '电子科学与工程学院'),
    'zhu': ('朱共山楼', '地球科学与工程学院'),
    'kunshan': ('昆山楼', '地理与海洋科学学院'),
}
H = [0, 4.58, 8.82, 12.98, 17.14, 21.30, 25.46, 29.62]


def lamp(g):
    # Lathed cloth lantern with brass ferrules, ribbing and short silk tassel.
    p = [(-.89, .048), (-.55, .061), (-.462, .215), (-.379, .24),
         (-.32, .51), (-.22, .76), (-.11, .85), (0, .88), (.125, .84),
         (.22, .78), (.33, .5), (.38, .26), (.46, .24), (.461, .038), (.98, .038)]
    for i, ((z, d), (z2, d2)) in enumerate(zip(p, p[1:])):
        tag = 'lacquer' if 3 <= i <= 10 else 'darkmetal' if i == 13 else 'brass'
        g.rod(tag, (0, 0, z), (0, 0, z2), d, 16, d2/d)


def rectangle(g, tag, x, y, z, w, d, h, nx, ny):
    g.box(tag, x, y+d/2, z, w, d, h)
    lines(g, x, y, z, w, h, nx, ny, 'slate' if tag == 'basalt' else 'ash')


def lobby(g, width, key):
    pan = key == 'pan'
    kun = key == 'kunshan'
    rise = 1.14 if pan else 1.54 if not kun else .99
    run = 2.39 if pan else 3.15 if not kun else 1.91
    height = 8.82
    calibrated = pan and g.kit.film
    front = -5.02 if calibrated else -5.7 if pan else -3.43
    reveal = -3.04 if pan else -1.29
    doors = width-3.13 if pan else 7.93
    # Street stair and stone portal. The ground floor extends into the lobby.
    landing = front-.93
    stair(g, 0, landing-run, -.061, width, run, rise+.023, round(rise/.152), False)
    g.box('basalt', 0, landing/2+1.35, -.69, width+.21, abs(landing)+2.73, rise+.69)
    g.box('paver', 0, landing/2+1.34, rise, width+.02, abs(landing)+2.7, .025)
    for i in (-1, 1):
        g.slope('basalt', (width/2+.3)*i, landing-run/2, -.57, .6, run, rise, 1.14)
        g.box('rhyolite', (width/2+.3)*i, landing+.61, -.02, .6, 1.25, rise+.56)
    # Side colonnades framing a taller glazed vestibule.
    if not pan:
        g.box('shadow', 0, .16, height-.45, width+.2, 4.36, .45)
        wing = (width-doors-2.73)/2
        for sign in (-1, 1):
            x = (width-wing)/2*sign
            glazing(g, x, .41, rise, wing, 7.28, 'glass_blue', 6)
            n = max(6, round(wing/.26))
            for i in range(n):
                g.box('steel', x+((i+.5)/n-.5)*wing, -.22, rise, .091, .33, height-rise-.35)
    head = 7.05 if calibrated else 7.82 if pan else 6.49 if not kun else 7.71
    lintel_h = 1.52 if pan else 1.78
    tw = doors+2.65
    for side in (-1, 1):
        rectangle(g, 'basalt' if pan else 'ashlar', side*(doors/2+.665), front,
                  .02, 1.33, abs(front)+1.64, head-.02, 1, 7)
    rectangle(g, 'rhyolite' if pan else 'ashlar', 0, front-.014, head,
              tw, abs(front)+1.83, lintel_h, round(tw/.96), 2)
    if pan:
        spacer, lid = (.225, .715) if calibrated else (.68, .88)
        g.box('slate', 0, front/2, head+lintel_h, tw-1.87, abs(front)-.85, spacer)
        rectangle(g, 'ashlar', 0, front-1.08, head+lintel_h+spacer, tw+1.43, abs(front)+2.7, lid, 18, 1)
        g.letters(SIGN[key][1], 0, front-.08, head+.78, .91, 'white', 1.58)
    if pan:
        for i in range(4):
            g.repeat('silk_lantern', lamp, (i-1.5)*doors*.212, front+1.06, head-1.07)
    # Dark aluminium mullions, a continuous transom, paired glass doors and handles.
    modules = 5 if pan else 3
    span = doors/modules
    for j in range(modules):
        x = (j-(modules-1)/2)*span
        glazing(g, x, reveal, rise+.035, span, 2.78, 'glass_shop', 2, False, 'steel')
        for sign in (-1, 1):
            g.box('brass', x+.137*sign, reveal-.08, rise+.66, .052, .092, 1.42)
    glazing(g, 0, reveal, rise+2.82, doors, head-rise-2.82, 'glass_silver', modules*2)
    for h in (rise+2.81, head-.11):
        g.box('aluminium', 0, reveal-.12, h, doors, .28, .09)
    for i in range(5):
        g.box('lamp_white', (i-2)*doors*.18, front+1.17, head-.095, .18, .18, .092)
    if calibrated:
        import yifu
        yifu.pan_lobby(g, doors, front, reveal, rise, head)
    else:
        g.box('warmroom', 0, 4.47, rise, doors, .12, head-rise)
    for k in range(4):
        g.box('lamp', (k-1.5)*doors*.208, .91, 4.12, 1.71, .29, .12)
        g.box('lamp', (k-1.5)*doors*.208, 2.71, head-.42, 1.71, .29, .12)
        for z in (rise+2.41, rise+3.88):
            g.box('aluminium', (k-1.5)*doors*.208, .41, z, doors*.201, .08, .085)
    g.box('ivory', 0, 2.84, rise, doors*.59, .92, .99)
    g.box('basalt', 0, 2.84, rise+.99, doors*.61, .99, .106)
    for sign in (-1, 1):
        g.box('steel', (doors/2-.3)*sign, 1.2, rise, .33, 4.6, 3.01)


def lab(g, key, code, count):
    # One 4 m wide reference, repeated with the measured local pitch.
    pan = key == 'pan'
    skin = 'rhyolite' if pan else 'basalt'
    for j in range(count):
        z = j*4.16
        h = 4.16
        k = j*3+code+j*j
        inner = 2.97 if pan else 2.91
        nd = .93 if pan else 1.02
        for i in (-1, 1):
            dx = (4-inner)/2
            g.box(skin, i*(2-dx/2), nd*.5, z, dx, nd, h)
        g.box(skin, 0, nd/2, z, inner, nd, .48 if not pan else .36)
        g.box(skin, 0, nd/2, z+h-.57, inner, nd, .57)
        # Red ceramic vertical fin offset left of centre.
        g.box('oxide', -.59, nd*.5+.157, z+.37, .226, nd-.136, h-.93)
        for x, gap in ((-1.12, .78), (.515, 1.949)):
            glazing(g, x, nd, z+.38, gap, h-.95, GLASS[k%6], 1 if x < 0 else 2)
        g.box('porcelain' if pan else 'slate', 0, .126, z+.37, inner, .162, .93)
        for i in range(7):
            g.box('nickel' if pan else 'steel', (i-3)*.367, .024, z+.38, .028, .053, .93)
        g.box('aluminium', 0, .016, z+1.31, inner, .061, .056)
        g.box('mortar', 0, -.011, z+.061, 4, .03, .022)
        for sign in (-1, 1):
            g.box('steel', 1.413*sign, nd*.89, z+.54, .034, .076, 2.65)
        lines(g, -1.76, -.003, z+.1, .48, h-.2, 1, 4, 'mortar')
        light_room(g, 0, nd+.14, z, 3.95, h-.19, k, 3.09, j == 0 and code%2 == 1)


def university(g, row, key):
    # Red-brick west spur of Kunshan has a lower roof. The base plate remains
    # the exact complete mapped polygon. Storeys 4 and 5 use its eastern half.
    step = row.get('step')
    if step:
        plates(g, row, H[:4])
        for h in H[4:6]:
            g.slab('ash', step, h-.23, h)
        coping(g, step, H[5], 1.29, 'basalt')
        services(g, step, H[5], 5)
    else:
        plates(g, row, H[:6])
        coping(g, row, H[5], 1.29 if key != 'pan' else .63,
               'basalt' if key != 'pan' else 'ashlar')
        services(g, row, H[5], 5)
    loc = g.turn(*row['anchor'], row['yaw'])
    for k, (f, w, outside) in enumerate(fronts(g, row)):
        side = axis(f, row['yaw'])
        u, v = loc.local(*f.at(w/2, 0))
        if key == 'kunshan' and u < -18.1:
            spur(f, w, side)
            continue
        if key == 'kunshan' and side == 0 and outside and w > 80:
            # Front continues behind the low spur. The west return is visible
            # above its glass and red brick roof.
            link = loc.turn(-17.61, -5.23, -pi/2)
            for i in range(2):
                for j in range(5):
                    bay(link, 1.7+3.4*j, H[3+i], 3.4, 4.16, i+j, 'basalt')
        if w < 5.1:
            f.box('basalt', w/2, .23, 0, w, .46, H[5])
            continue
        principal = outside and side == 3 and w >= 39
        lab_style = 'pan' if key == 'pan' else 'zhu'
        if principal:
            n, margin, pos, size = WEST[key]
            if key == 'pan' and g.kit.film:
                # University panorama 2-04 left, 22 openings + 10 portal marks.
                # Four bays give 7.4 px RMS, the former five give 22.1 at 1280 px.
                pos, size = 4, 4
            if key == 'kunshan':
                margin = 3.61
        else:
            n = max(1, round((w-1.6)/3.91))
            margin, pos, size = .77, -1, 0
        span = (w-margin*2)/n
        for x in (margin/2, w-margin/2):
            f.box('rhyolite' if key == 'pan' else 'basalt', x, .44, 0, margin, .88, H[5])
        if principal:
            xc = margin+(pos+size/2)*span
            lobby(f.turn(xc, 0), span*size, key)
            if key != 'pan':
                f.letters(SIGN[key][1], w/2, -.14, 21.69, 1.016, 'white', 1.64)
                f.letters('\n'.join(SIGN[key][0]), .64, -.15, 20.32, .746, 'white', 1)
        for j in range(n):
            x = margin+(j+.5)*span
            # Three upper recessed storeys under the parapet.
            code = (j+3*k)%6
            if key == 'pan' and g.kit.film and outside and side in (0, 3) and w > 10:
                import yifu
                yifu.pan(f, side, w, n, j, code, x, span, H[2], pos <= j < pos+size)
            else:
                f.repeat(f'lab_{lab_style}_{code}', lambda b: lab(b, lab_style, code, 3),
                         x, -.018, H[2], span/4)
            if pos <= j < pos+size:
                continue
            if not outside:
                for level in range(2):
                    bay(f, x, H[level], span, H[level+1]-H[level], code+level,
                        'basalt', .71, .18, .12, .44)
            elif side in (0, 2, 3) and j < .77*n:
                sub = 2 if key == 'pan' else 1
                pitch = span/sub
                for m in range(sub):
                    xx = x+pitch*(m+.5-sub/2)
                    for level in range(2):
                        bay(f, xx, H[level], pitch, H[level+1]-H[level], code+level,
                            'pewter', .64 if sub == 1 else .48, .16, .12, .49,
                            frame='steel', count=3 if sub == 1 else 1,
                            inside=level == 0 and sub == 1 and j%4 == 1)
                f.box('mortar', x, -.033, H[1], span, .12, .051)
            else:
                for level in range(2):
                    if j == n-2 and level == 0 and w > 30:
                        entrance(f, x, 0, span, H[1], 'basalt', False)
                    else:
                        bay(f, x, H[level], span, H[level+1]-H[level], code, 'basalt', .62, .26, .21)
        if outside and w > 20:
            f.box('steel', w/2, -.021, H[2]-.067, w, .14, .107)
            for d in (.68, w-.68):
                f.rod('steel', (d, -.063, .36), (d, -.063, H[5]+.26), .085)
    roof(loc, key)


def roof(f, key):
    z = H[5]
    if key == 'pan':
        for i in range(2):
            for j in range(12):
                x, y = -40.2+j*2.12, -33.8+3.1*i
                f.slope('pv', x, y, z+.22, 2.03, 1.71, .99, .051)
                f.box('steel', x, y+.76, z, .14, .1, 1.14)
        # Raised utility yard visible above the eastern court in aerial 30.
        for i in range(5):
            for j in range(3):
                f.repeat('ventilator', plant_unit, 24+3*i, -16+2.86*j, z)
        for j in range(2):
            f.box('limestone', 36.6, -18.26+j*17, z, 27.3, .32, 2.14)
            f.box('limestone', 23.1+j*27, -9.75, z, .32, 17, 2.14)
            f.box('blue', 29.4+j*11, -7.75, z+.56, 6.41, 2.12, .61)
    if key == 'zhu':
        for i in range(12):
            f.rod('white', (4*i-23, 19, z), (4*i-23, 19, z+1.6), .21)
            f.repeat('ventilator', plant_unit, 4*i-23, 24.5, z)
        f.box('basalt', 33.71, -2.5, z, 5.45, 21, 2.57)
        f.box('aluminium', 33.71, -2.5, z+2.57, 5.83, 21.33, .16)
    if key == 'kunshan':
        for j in range(5):
            f.repeat('ventilator', plant_unit, -8.8, j*3.29+9, z)
        for i in range(6):
            for j in range(3):
                f.repeat('ventilator', plant_unit, -25-3.7*i, -14.7+2.3*j, H[3])


def spur(f, w, side):
    height = H[3]
    n = max(1, round(w/4.2))
    span = w/n
    f.box('slate', w/2, .1, height, w, .29, .68)
    for j in range(n):
        x = span*(j+.5)
        if side == 2 and j < 3:
            for k in range(3):
                glazing(f, x, .22, k*4.32, span, 4.31, 'glass_shop', 3)
            continue
        # Fluted brick buttresses frame double-height ribbon glazing.
        f.box('oxide', x-span*.197, .27, 0, span*.60, 1.21, height+.72)
        f.box('slate', x+span*.3, .36, 0, span*.4, .52, 4.1)
        for j2 in range(12):
            f.box('steel', x+span*.3, .043, j2*.32+.27, span*.4, .16, .07)
        for k in range(2):
            glazing(f, x+span*.3, .11, 4.06+k*4.455, span*.4, 4.46, 'glass_silver', 2)
        f.box('aluminium', x-span*.197, .25, height+.72, span*.619, 1.33, .055)


def changzhou(g, row):
    # The lecture wing has three levels. Two tall parallel office ranges
    # stand behind the stepped west court, as seen from the entrance.
    plates(g, row, H[:4])
    coping(g, row, H[3], .59, 'basalt')
    for k, (f, w, outside) in enumerate(fronts(g, row)):
        side = axis(f, row['yaw'])
        west = side == 3 and outside and w > 26
        count = max(1, round(w/2.64))
        if west:
            count = 18
        pitch = w/count
        for j in range(count):
            x = pitch*(j+.5)
            f.box('basalt', x, .18, H[1], pitch, .42, .91)
            f.box('rhyolite', x, .25, H[3]-.93, pitch, .56, .94)
            f.box('basalt', x-pitch*.5+.36, .22, H[1], .72, .83, 8.4)
            glazing(f, x+.36, .33, H[1]+.91, pitch-.72, 6.58, GLASS[(k*3+j)%6], 2)
            f.box('pewter', x+.36, .21, 8.31, pitch-.7, .48, .86)
            for z in (6.04, 6.36, 6.68):
                f.box('aluminium', x+.36, .16, z, pitch-.7, .12, .054)
            for z in H[1:3]:
                light_room(f, x, .56, z, pitch, 4.04, j+k)
            if west:
                if j%2 == 0:
                    rectangle(f, 'basalt', x-pitch/2+.47, -.23, 0, .94, 2.67, 4.58, 1, 4)
                if j%2:
                    r = f.turn(0, 1.78)
                    entrance(r, x-pitch/2+.46, .46, pitch*2-.93, 4.12, 'slate', False)
                    if j in (7, 9, 11, 13):
                        f.repeat('silk_lantern', lamp, x-pitch/2+.46, .92, 3.6)
            else:
                bay(f, x, 0, pitch, 4.58, j+k, 'rhyolite', .53, .19, .17, .5)
        if west:
            g0 = f.turn(w*.53, 0)
            stair(g0, 0, -1.53, -.06, w*.89, 1.57, .48, 3, False)
            g0.box('basalt', 0, 1.52, 0, w*.89, 3.13, .46)
            for i in range(13):
                x = (i-6)*2.136
                g0.box('steel', x, .29, 13.46, .063, .12, 2.42)
                g0.rod('steel', (x, .32, 15.63), (x, 2.54, H[3]), .081)
            for z in (13.83, 14.79, 15.58):
                g0.box('steel', 0, .22, z, 25.74, .144, .063)
            g0.letters('计算机科学与技术系', 0, .08, 15.23, 1.28, 'white', 1.76)
            g0.letters('DEPARTMENT OF COMPUTER SCIENCE AND TECHNOLOGY', 0, .08, 13.99,
                       .55, 'white', 1.1)
    for wing in row['wings']:
        for z in H[4:7]:
            g.slab('ash', wing, z-.24, z)
        coping(g, wing, H[6], .81, 'basalt')
        services(g, wing, H[6], 2)
        for i, (f, w, outside) in enumerate(fronts(g, wing)):
            n = max(1, round(w/3.36))
            gap = w/n
            for j in range(n):
                x = gap*(j+.5)
                for m in range(3):
                    bay(f, x, H[3+m], gap, 4.16, i+j+5*m, 'rhyolite', .71, .28, .145, .62)
                    f.box('clay', x, -.072, H[3+m]+.36, .713*gap, .15, .78)
                f.box('basalt', x-gap*.459, -.28, H[3], .278, .6, H[6]-H[3])
