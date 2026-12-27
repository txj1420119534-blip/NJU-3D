"""Campus courts and the long membrane hall immediately north of the tennis bank."""
from math import pi, acos, sin, sqrt

from mesh import Mesh
from fittings import stripe, perimeter, arc, net, hoop, enclosure, wear, fence, dugout
from track import football


def basketball(m, w=15., h=28., faded=False, indoor=False, seed=0):
    perimeter(m, w, h)
    m.box('chalk', 0, 0, .009, w+.24, .052, .002)
    m.tube('court_red', (0, 0, .002), (0, 0, .005), 1.8, n=36)
    arc(m, 0, 0, 1.8, n=44)
    for sign in (-1, 1):
        g = Mesh((0, h*.5*sign, 180 if sign > 0 else 0))
        hoop(g, .599 if h < 27 else .817)
        paint = 'rub_af826d' if faded else 'court_red'
        g.box(paint, 0, 2.9, .002, 4.9, 5.8, .002)
        if faded:
            # VR 4 down. The red paint is visibly worn pale at each basket.
            g.box('rub_b5a58d', 0, 2.84, .004, 4.26, 5.19, .001)
            wear(g, 0, 2.9, 4.63, 5.67, 39, 1024+seed+sign, ('court', 'court_red', 'rub_ae9c84'))
            wear(g, 0, 6.44, 11.94, 5.31, 28, 100+seed+sign, ('court_dark', 'rub_475e59'))
        perimeter(g, 4.9, 5.8, y=2.9, z=.011)
        arc(g, 0, 5.8, 1.8, 0, pi, n=48)
        for u in range(6):
            a = pi+u*pi/6
            arc(g, 0, 5.8, 1.8, a, a+pi/12, n=84)
        for side in (-1, 1):
            for k in (1.75, 2.59, 3.43, 4.27, 5.11):
                g.box('chalk', side*2.55, k, .011, .15, .051, .002)
            g.box('chalk', side*1.276, 1.401, .009, .052, .378, .002)
        arc(g, 0, 1.575, 1.276, 0, pi)
        r = min(6.75, w*.5-.68)
        x = min(6.6, r-.15)
        a = acos(x/r)
        arc(g, 0, 1.575, r, a, pi-a, n=100)
        length = 1.575+sin(a)*r
        for side in (-1, 1):
            g.box('chalk', side*x, length/2, .009, .052, length, .002)
        m.merge(g)
    if indoor:
        for k in range(27):
            m.box('tint_b18156', 0, k-13., .0003, w-.182, .014, .001)


def racket(m, kind):
    if kind == 'tennis':
        w, h, singles, line = 10.97, 23.77, 8.23, 6.40
        net(m, 12.798, 1.07, .938, .156)
    else:
        w, h, singles, line = 6.1, 13.4, 5.18, 1.98
        net(m, 6.1, 1.55, .764, .026)
    m.box('court', 0, 0, -.003, w+.064, h+.071, .006)
    perimeter(m, w, h)
    for s in (-1, 1):
        m.box('chalk', s*singles/2, 0, .009, .046, h, .002)
        m.box('chalk', 0, s*line, .011, singles if kind == 'tennis' else w, .05, .002)
        if kind == 'badminton':
            m.box('chalk', 0, s*(h/2-.76), .011, w, .051, .002)
            m.box('chalk', 0, s*(h/2+line)/2, .009, .049, h/2-line, .002)
        else:
            m.box('chalk', 0, 12.02*s, .009, .054, .21, .002)
    if kind == 'tennis':
        m.box('chalk', 0, 0, .009, .051, line*2, .002)
        m.box('chalk', 0, 0, .009, .055, .113, .928)


def volleyball(m, sand=False):
    w, h = (8, 16) if sand else (9, 18)
    border = 'court_blue' if sand else 'chalk'
    if not sand:
        m.box('court_red', 0, 0, -.003, w, h, .006)
        for s in range(-1, 2):
            m.box('chalk', 0, s*3., .009, w, .051, .002)
    perimeter(m, w, h, tag=border, d=.069)
    net(m, w+1.51, 2.43, .996, .054, 'post')
    for s in (-1, 1):
        x = s*(w/2+.763)
        m.tube('paint_438d92', (x, 0, .073), (x, 0, 1.613), .118)
        for j in range(9):
            m.box('white' if j%2 else 'ruby', s*w/2, -.011, 2.328+j*.103, .035, .035, .103)


def dome(m):
    """Cream fabric shell, access doors, arched ribs and raised ridge vent."""
    length, half = 73.32, 14.94
    for j in range(4):
        g = Mesh(((j-1.5)*17.93, 0, 0))
        basketball(g, 14.79, 26.71, indoor=True)
        m.merge(g)
    for s in (-1, 1):
        for j in range(6):
            x = (j-2.5)*12.27
            m.box('post', x-6.115, s*half, -.13, .185, .232, 4.84)
            m.box('ruby', x, s*half, .011, 12.28, .193, .732)
            m.box('glass_soft', x, s*half, .743, 12.28, .083, 2.78)
            m.box('ivory', x, s*half, 3.52, 12.28, .197, 1.086)
            for i in range(8):
                m.box('frame', x+(i-3.5)*1.526, s*half, .743, .048, .141, 2.79)
        m.box('ruby', 0, s*half, 4.29, length+.07, .221, .26)
        k = Mesh((s*length/2, 0, s*90))
        k.box('post', 0, 0, 3.27, half*2, .29, 1.23)
        for j in (-1, 1):
            k.box('post', j*8.769, 0, -.091, 12.437, .371, 3.412)
            k.box('ruby', j*8.769, -.187, .112, 12.437, .033, .89)
            k.box('glass', j*2.37, -.006, .044, 4.56, .068, 2.94)
            for i in range(2):
                k.box('frame', j*(2.413+i*1.83), -.064, 0, .081, .103, 3.21)
            k.box('steel', .187*j, -.089, .957, .041, .11, .732)
        k.box('steel', 0, -.031, 0, .093, .087, 3.235)
        for i in range(17):
            k.box('frame', (i-8)*.329, -.102, 7.211, .193, .237, 1.003)
        for i in range(7):
            k.box('alum', 0, -.179, 7.24+i*.145, 5.91, .137, .047)
        k.box('alum', 0, -.369, 3.12, 7.47, .903, .23)
        k.box('ruby', 0, -.841, 3.11, 7.53, .081, .243)
        m.merge(k)
    # The bowed roof has solid standing seams and a distinct upper rooflight.
    def crown(y):
        return 4.53+7.2*sqrt(max(0., 1.-(y/half)**2))
    for i in range(24):
        y = half*sin(pi*(i/24-.5))
        v = half*sin(pi*((i+1)/24-.5))
        z, t = crown(y), crown(v)
        # Explicit axes keep the long strip parallel to X even at the eaves.
        pts = [(x, u, h+dz) for dz in (-.073, .076)
               for x, u, h in ((-length/2, y, z), (length/2, y, z),
                               (length/2, v, t), (-length/2, v, t))]
        m.poly('tint_d1c4ad' if i%4 != 1 else 'tint_d7cbb8', pts,
               [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5),
                (2, 3, 7, 6), (3, 0, 4, 7)])
        for s in (-1, 1):
            end = s*(length/2-.117)
            verts = [(end+u, a, level) for u, a, high in ((-.079, y, z), (.079, y, z),
                     (.079, v, t), (-.079, v, t)) for level in (4.48, high)]
            m.poly('ivory', verts, [(6, 4, 2, 0), (1, 3, 5, 7), (0, 2, 3, 1),
                                   (2, 4, 5, 3), (4, 6, 7, 5), (6, 0, 1, 7)])
            m.bar('post', (s*length/2, y, z), (s*length/2, v, t), .207, .246)
        for j in range(13):
            x = (j-6)*6.088
            m.bar('panel', (x, y, z-.142), (x, v, t-.142), .154, .531)
    for j in range(16):
        x = (j-7.5)*4.053
        m.box('glass_soft', x, 0, 11.66, 4.051, 3.21, .36)
        m.box('post', x+1.996, 0, 11.72, .091, 3.26, .35)
        for s in (-1, 1):
            m.box('bulb', x, 6.68*s, 10.03, 1.079, .368, .132)
    for s in (-1, 1):
        m.box('alum', 0, 6.68*s, 10.16, 71.33, .19, .237)


def bank(m, key):
    if key == 'w99661839':
        enclosure(m, 74.19, 98.1, 3.82, (-18.72, 18.72))
        for j in range(4):
            x = (j-1.5)*18.59-.56
            for k in range(3):
                row = Mesh((x, (k-1)*32.24, 0))
                basketball(row, faded=True, seed=12*j+k)
                m.merge(row)
            for s in (-1, 1):
                g = Mesh((x+3.19, s*16.14, 180 if s == 1 else 0))
                dugout(g, 5.13, 'panel', j == 2)
                m.merge(g)
    elif key in ('w99814429', 'w99814430'):
        narrow = key == 'w99814430'
        pitch = 15.05 if narrow else 16.27
        enclosure(m, 45.31 if narrow else 49.77, 27.41, 3.23, (0,))
        for j in (-1, 0, 1):
            g = Mesh((j*pitch, 0, 0))
            basketball(g, 14.17 if narrow else 15., 25.47)
            m.merge(g)
    elif key == 'w448870036':
        enclosure(m, 74.4, 30.8, 4.01, (0,))
        for j in range(4):
            g = Mesh(((j-1.5)*18.45, 0, 0))
            basketball(g, 15., 27.97)
            m.merge(g)
    elif key == 'w99814419':
        enclosure(m, 75.4, 72.63, 4.52, (-18.71, 18.71))
        for j in range(4):
            x = (j-1.5)*18.75
            for s in (-1, 1):
                g = Mesh((x, s*18.19, 0))
                racket(g, 'tennis')
                wear(g, 0, 0, 10.9, 23.7, 47, 593+j*19+s, ('court_dark', 'turf_alt'))
                m.merge(g)
                seat = Mesh((x+5.03, s*1.46, 0 if s > 0 else 180))
                dugout(seat, 3.18)
                m.merge(seat)
        fence(m, 74.93, 3.16, (-18.71, 18.71))
        for j in range(3):
            g = Mesh(((j-1)*18.75, 0, 90))
            fence(g, 71.94, 2.76, (-18, 18))
            m.merge(g)
    elif key == 'w118862429':
        dome(m)
    elif key in ('w448870031', 'w118862383', 'w448870038'):
        sand = key == 'w448870038'
        count, pitch, depth = {'w448870031': (6, 14.66, 24.77), 'w118862383': (5, 15.18, 23.62),
                               'w448870038': (3, 23.86, 24.96)}[key]
        enclosure(m, pitch*count+.36, depth, 3.61, (-pitch, pitch))
        for j in range(count):
            g = Mesh(((j-(count-1)/2)*pitch, 0, 0))
            volleyball(g, sand)
            if sand:
                wear(g, 0, 0, 16, 22, 115, 163+j*2, ('grit_ac967d', 'grit_c4a588'))
            m.merge(g)
    elif key == 'w448870034':
        enclosure(m, 71.93, 49.16, 5.14, (-24, 24))
        g = Mesh((0, 0, 90))
        football(g, 40.18, 63.38, 'turf_alt', 'turf', True)
        m.merge(g)
    elif key == 'w961829934':
        for s in (-1, 1):
            g = Mesh((9.63*s, 0, 90))
            racket(g, 'badminton')
            m.merge(g)
    elif key == 'w961829937':
        # The northern pad has no sport tag. Retain an unmarked exercise
        # surface until further evidence establishes the line markings.
        perimeter(m, 19.07, 32.32, 'border', d=.121)
    else:
        raise ValueError(key)
