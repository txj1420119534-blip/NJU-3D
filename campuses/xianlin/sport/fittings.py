"""Small courtside equipment. Local forward direction +Y faces into play."""
from math import pi, tau, sin, cos, hypot, atan2, degrees, ceil
from random import Random

from mesh import Mesh


def stripe(m, tag, a, b, width=.055, z=.009):
    x, y = a
    u, v = b
    m.box(tag, (x+u)/2, (y+v)/2, z, hypot(u-x, v-y), width, .002, degrees(atan2(v-y, u-x)))


def perimeter(m, w, h, tag='chalk', x=0., y=0., d=.051, z=.009):
    for s in (-1, 1):
        m.box(tag, x+s*w/2, y, z, d, h+d, .002)
        m.box(tag, x, y+s*h/2, z, w-d, d, .002)


def arc(m, x, y, r, a=0., b=tau, tag='chalk', w=.056, z=.009, depth=.002, n=64):
    # Closed annular strip, with square caps only on partial arcs.
    full = b-a > tau-1.e-6
    count = max(4, ceil(n*(b-a)/tau))
    coords, faces = [], []
    for i in range(count+int(not full)):
        t = a+(b-a)*i/count
        for radius, h in ((r-w/2, z), (r+w/2, z), (r+w/2, z+depth), (r-w/2, z+depth)):
            coords.append((x+radius*cos(t), y+radius*sin(t), h))
    for i in range(count):
        j = (i+1)%count if full else i+1
        for k in range(4):
            l = (k+1)%4
            faces.append((4*i+k, 4*j+k, 4*j+l, 4*i+l))
    if not full:
        faces.extend(((0, 1, 2, 3), tuple(4*count+k for k in (3, 2, 1, 0))))
    m.poly(tag, coords, faces)


def wear(m, x, y, w, h, count, seed, palette, z=.005):
    """Skid and abrasion clusters. Keep them slightly below the line paint."""
    rnd = Random(seed)
    for i in range(count):
        u = x+w*rnd.uniform(-.43, .43)
        v = y+h*rnd.uniform(-.42, .42)
        size = rnd.uniform(.03, .35)
        angle = rnd.uniform(-24, 22)
        tone = rnd.choice(palette)
        for j in range(1+i%3):
            m.box(tone, u+j*.032, v+j*.073, z+.0003*j, size*rnd.uniform(.72, 1.72),
                  size*rnd.uniform(.18, .39), .001, angle+j*6)


def panel(m, x, y, z, w, h, tone='mesh', step=.162, wire=.009):
    # Square welded sports mesh. Long horizontal wires replace one object per cell.
    count = ceil(w/step)
    for i in range(count):
        m.box(tone, x+w*((i+.5)/count-.5), y, z, wire, wire, h)
    count = ceil(h/step)
    for j in range(count+1):
        m.box(tone, x, y-wire*.76, z+h*j/count, w, wire, wire)


def fence(m, width, height=3.81, entrances=(), tone='mesh', mesh_size=.22):
    """Boundary along X centred on zero. Keep assigned gate gaps open."""
    edges = [-width/2]
    for x in sorted(entrances):
        edges.extend((x-.914, x+.914))
    edges.append(width/2)
    for lo, hi in zip(edges[::2], edges[1::2]):
        n = max(1, ceil((hi-lo)/3.27))
        w = (hi-lo)/n
        for i in range(n+1):
            x = lo+i*w
            m.box('cement', x, 0, -.076, .222, .222, .257)
            m.box(tone, x, 0, .073, .086, .085, height)
            m.box('frame', x, 0, height+.075, .112, .107, .082)
        for z in (.113, .899, height):
            m.box(tone, (lo+hi)/2, 0, z, hi-lo, .063, .058)
        panel(m, (lo+hi)/2, 0, .148, hi-lo, height-.141, tone, mesh_size)


def enclosure(m, width, length, height=3.71, gaps=()):
    for s in (-1, 1):
        end = Mesh((0, s*length/2, 180 if s == 1 else 0))
        fence(end, width, height, gaps)
        m.merge(end)
        wing = Mesh((width*s/2, 0, s*90))
        fence(wing, length-.18, height, (0,))
        m.merge(wing)


def dugout(m, width=6.6, cover='panel', aged=False):
    """Covered player bench facing +Y, with a curved sheet-metal roof."""
    n = round(width/.568)
    for j in range(n):
        x = width*((j+.5)/n-.5)
        m.box('court_blue' if j%3 else 'navy', x, -.12, .447, width/n-.028, .502, .068)
        m.box('court_blue', x, -.338, .479, width/n-.035, .058, .426, lean=(0, -.097))
    m.box('steel', 0, 0, .331, width, .071, .13)
    for i in range(4):
        x = width*(i/3-.5)
        m.box('steel', x, -.59, -.028, .077, .075, 2.216)
        m.box('steel', x, -.132, 0, .082, .084, .46)
        m.bar('steel', (x, -.59, 1.51), (x, .49, 2.23), .046)
    for j in range(6):
        y = -.678+j*.257
        z = 2.21-.137*y*y
        m.bar(cover, (0, y, z), (0, y+.264, 2.21-.137*(y+.264)**2), width+.13, .052)
        if aged and j in (1, 2, 4):
            for i in range(6):
                m.box('redtan', (i-2.57)*width/6, y+.126, z+.039, .298, .102, .009, i*3)
    m.box('glass_soft', 0, -.581, .592, width, .024, 1.402)


def soccer_goal(m, w=7.32, h=2.44, depth=1.88):
    radius = .059 if w > 5 else .041
    for s in (-1, 1):
        x = s*(w/2+radius)
        m.tube('white', (x, 0, .011), (x, 0, h+.123), radius, n=10)
        m.bar('post', (x, 0, .046), (x, -depth, .046), .058)
        m.bar('post', (x, 0, h), (x, -depth*.55, h), .049)
        m.bar('post', (x, -depth, .046), (x, -.55*depth, h), .043)
        for i in range(1, 10):
            k = i/10
            m.bar('chalk', (x, 0, h*k), (x, -depth*(1-.45*k), h*k), .008)
        for i in range(1, 8):
            k = i/8
            m.bar('chalk', (x, -depth*k, .052), (x, -.55*depth*k, h), .008)
    m.tube('white', (-w/2-.085, 0, h+radius), (w/2+.085, 0, h+radius), radius, n=10)
    m.bar('post', (-w/2, -depth, .049), (w/2, -depth, .049), .058)
    n = ceil(w/.181)
    for i in range(n+1):
        x = w*(i/n-.5)
        m.bar('chalk', (x, -depth, .042), (x, -depth*.55, h), .009)
        m.bar('chalk', (x, -depth*.55, h), (x, 0, h), .009)
    for i in range(1, 14):
        k = i/13
        m.bar('chalk', (-w/2, -depth*(1-.45*k), h*k), (w/2, -depth*(1-.45*k), h*k), .009)
        if i%3 == 0:
            m.bar('chalk', (-w/2, -.55*k*depth, h), (w/2, -.55*k*depth, h), .009)


def hoop(m, reach=.787):
    green = 'paint_508776'
    m.box('frame', 0, -reach, -.051, .465, .465, .163)
    m.box(green, 0, -reach, .073, .218, .215, 2.812)
    m.box('mesh', 0, -reach, .18, .326, .325, 1.68)
    for s in (-1, 1):
        m.bar(green, (.063*s, -reach, 2.278), (.457*s, 1.177, 3.307), .093)
        m.bar(green, (.063*s, -reach, 2.846), (.457*s, 1.177, 3.782), .106)
        m.box('post', .892*s, 1.201, 2.896, .051, .087, 1.058)
        m.box('white', .292*s, 1.254, 3.031, .033, .024, .467)
    m.box('crystal', 0, 1.215, 2.927, 1.789, .053, .996)
    for z in (2.897, 3.907):
        m.box('white', 0, 1.231, z, 1.813, .081, .053)
    for z in (3.041, 3.47):
        m.box('white', 0, 1.254, z, .612, .027, .031)
    m.box('ruby', 0, 1.314, 3.005, .147, .163, .068)
    arc(m, 0, 1.575, .229, tag='paint_c9471f', w=.022, z=3.039, depth=.022, n=24)
    for j in range(10):
        a = tau*j/10
        for s in (-1, 1):
            u = a+s*.66
            m.bar('white', (.222*cos(a), 1.575+.222*sin(a), 3.044),
                  (.143*cos(u), 1.575+.143*sin(u), 2.656), .008)
    arc(m, 0, 1.575, .143, tag='chalk', w=.012, z=2.654, depth=.012, n=12)


def net(m, span, top, height, sag, poles='mesh'):
    for s in (-1, 1):
        m.tube(poles, (s*span/2, 0, 0), (s*span/2, 0, top+.174), .057, n=8)
        m.tube('white', (s*span/2, 0, top+.157), (s*span/2, 0, top+.203), .061, n=8)
        m.box('steel', s*span/2, 0, .001, .256, .241, .161)
        m.box('frame', s*(span/2+.054), -.011, top-.44, .092, .157, .123)
    n = max(4, ceil(span/.166))
    for j in range(n+1):
        u = j/n
        z = top-4*u*(1-u)*sag
        x = (u-.5)*span
        m.box('frame', x, 0, z-height, .008, .008, height)
    for j in range(10):
        x = (j/10-.5)*span
        z = top-4*j*(10-j)*sag/100
        z1 = top-4*(j+1)*(9-j)*sag/100
        for k in range(8):
            d = k*height/7
            m.bar('chalk' if not k else 'frame', (x, 0, z-d), (x+span/10, 0, z1-d),
                  .029 if not k else .008, .062 if not k else .008)
