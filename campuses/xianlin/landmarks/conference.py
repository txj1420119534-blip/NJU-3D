"""Xingyun Lou, its museum entrance and international guest house.

The two old map features share an edge. Preserve both for the podium, then
divide the complex by use, following the completed ADINJU photographs and
the 2025 university plan. The museum is inside Xingyun Lou.
"""
from math import pi

from kit import lines, SWATCHES
from facade import bay, glazing, entrance, rail, light_room, GLASS, plant_unit

SWATCHES.update({
    'ruby': '963e37', 'claret': '742824', 'agate': 'a4a19d', 'quartz': 'aaa8a1',
    'glass_museum': '718b9a', 'glass_october': 'af7861', 'hotel_oak': '755238',
    'beige': 'b6a17f', 'hotel_floor': '735039', 'suede': '68543f',
})
LOW = 9.78
PITCH = 3.83
TOP = LOW+7*PITCH


def suite(f, k):
    """A window-facing hotel room. Furniture cues from ADINJU 436 figures 4–5."""
    f.box('hotel_floor', 0, 3.92, 0, 4.25, 6.71, .32)
    f.box('beige', 0, 7.23, .32, 4.25, .17, 3.51)
    for side in (-1, 1):
        f.box('suede', side*2.086, 3.9, .32, .124, 6.72, 3.5)
        f.box('curtain', side*.941, .9, .36, .36, .105, 3.27)
        f.box('lamp', side*1.82, 3.9, 3.46, .111, 6.3, .064)
    f.box('ivory', 0, 3.91, 3.54, 4.09, 6.72, .24)
    f.box('hotel_oak', 0, 7.04, .36, 1.24, .22, 2.45)
    f.box('brass', .39, 6.86, 1.26, .14, .17, .04)
    f.box('suede', -.114, 3.69, .32, 2.22, 3.23, .031)
    f.box('timber', 1.66, 4.3, .32, .71, 2.16, 1.21)
    f.box('ivory', .36, 4.18, .66, 2.14, 1.84, .39)
    f.box('hotel_oak', .36, 4.18, .354, 2.06, 1.72, .31)
    f.box('beige', -.37, 4.18, 1.051, .63, 1.85, .027)
    for sign in (-1, 1):
        f.box('porcelain', 1.09, 4.18+sign*.417, 1.074, .44, .69, .14)
    f.box('hotel_oak', 1.54, 2.71, .32, .72, .77, .66)
    f.rod('brass', (1.54, 2.72, .98), (1.54, 2.72, 1.55), .072)
    f.rod('lamp', (1.54, 2.72, 1.42), (1.54, 2.72, 1.72), .48, 12, .72)
    f.box('black', -1.98, 4.09, 1.48, .079, 1.26, .81)
    f.box('hotel_oak', -1.86, 4.32, .32, .43, 2.18, .53)
    if k == 1:
        f.box('glass_silver', 1.15, 7.03, 1.23, .82, .18, 1.51)
    for x in (-1.3, 1.27):
        f.box('lamp_white', x, 3.83, 3.482, .115, .115, .058)


def checkered(g, width, n, side, front):
    # A red inverted L crosses each reveal and steps one half bay per floor.
    # Work in half bays so the stone fills the alternating positions.
    slots = n*2
    u = width/slots
    for j in range(7):
        z = LOW+j*PITCH
        for m in range(slots):
            x = (m+.5)*u
            pane = (m-j-side)%2 == 0
            if pane and front:
                tone = ('glass_blue', 'glass_shadow', 'glass_museum', 'glass_sage')[(m+j+side)%4]
                g.box('ruby', x-u*.424, .178, z, u*.152, .483, PITCH)
                g.box('ruby', x, .236, z+PITCH-.762, u, .548, .762)
                g.box('darkmetal', x+.16, .31, z+.03, u*.81, .16, .253)
                glazing(g, x+.137, .439, z+.18, .826*u, PITCH-.942, tone, 1, False)
                g.box('steel', x-u*.188, .32, z+.175, .069, .169, PITCH-.938)
                for q in (.71, 2.46):
                    g.box('steel', x+.39, .337, z+q, u*.57, .148, .067)
                code = (m*3+j*j+7*side)%17
                if side == 1 and j in (1, 2) and 7 < m < slots-6:
                    g.repeat('guestroom_'+str(code%2), lambda b: suite(b, code%2),
                             x+.136, 0, z, u/2.23)
                else:
                    light_room(g, x, .63, z+.19, u-.14, PITCH-.27, code, 4.1)
            else:
                g.box('agate' if (m+j)%5 else 'quartz', x, .28, z, u, .56, PITCH)
                lines(g, x, -.011, z+.026, u, PITCH-.052, 2, 4, 'ash')
                if pane and not front:
                    g.box('ruby', x-u*.407, -.052, z, .143*u, .16, PITCH)
                    g.box('ruby', x, -.061, z+PITCH-.216, u, .18, .216)
    for j in range(slots):
        x = (j+.5)*u
        if front and j%2 == side%2 and (side != 1 or j < slots-4):
            bay(g, x, TOP, u, 2.68, j+side, 'ruby', .79, .12, .29, .34, room=False)
        else:
            g.box('agate', x, .21, TOP, u, .45, 2.68)
        g.box('agate', x, .076, LOW-1.81, u, .38, 1.81)
        if j%2 != side%2:
            g.box('ruby', x-u*.45, -.123, LOW-1.81, .17, .17, 1.89)
            g.box('ruby', x, -.124, LOW-.174, u, .18, .184)
    g.box('aluminium', width/2, .22, TOP+2.68, width+.16, .94, .18)
    if side == 0:
        g.letters('南大国际会议中心', width-6.55, -.067, TOP+1.29, .95, 'brass')
    if side == 1:
        g.letters('NJU CONFERENCE CENTER', width-4.41, -.083, TOP+1.27, .39, 'steel')


def conference_center(f):
    # The upper hotel has three linked ranges around a west-facing court.
    # Wall and floor lengths follow the 2025 map proportions, with unaltered
    # street length at south and east.
    for z in [LOW+PITCH*i for i in range(8)]:
        for y in (-22.5, 22.5):
            f.box('ash', 42.01, y, z-.231, 53.98, 22.99, .231)
        f.box('ash', 59.08, 0, z-.231, 19.84, 22.99, .231)
    for j in range(9):
        for y in (-28, 29):
            f.repeat('ventilator', plant_unit, 22.61+j*4.48, y, TOP)
    for y in (-28, 28):
        f.box('slate', 42.8, y, TOP, 45.6, .42, .24)
        f.box('ashlar', 25.06, y*.71, TOP, 13.2, 6.07, 1.86)
        f.box('aluminium', 25.06, y*.71, TOP+1.86, 13.61, 6.48, .28)
    for x, y, a, width, n, side in ((15, -34, 0, 54, 13, 0), (69, -34, pi/2, 68, 15, 1),
                                   (69, 34, pi, 54, 13, 2), (15, 34, -pi/2, 23, 5, 3),
                                   (15, -11, -pi/2, 23, 5, 3)):
        checkered(f.turn(x, y, a), width, n, side, side != 3)
    for x, y, a, width in ((49.16, 11, -pi/2, 22), (49.16, -11, pi, 34.16),
                           (15, 11, 0, 34.16)):
        court = f.turn(x, y, a)
        n = round(width/4.1)
        gap = width/n
        for k in range(7):
            for i in range(n):
                bay(court, gap*(i+.5), LOW+PITCH*k, gap, PITCH, k+i, 'brick',
                    .52 if a != pi/2 else .31, .21, .26, .45, room=True)
        court.box('brick', width/2, .22, TOP, width, .47, 2.7)
    # Projecting canopy at the south hotel entrance.
    s = f.turn(15, -34)
    for j in range(12):
        x = (j+.5)*4.5
        if j in (5, 6, 7):
            entrance(s, x, .09, 4.5, 4.64, 'steel', False)
        else:
            bay(s, x, 0, 4.5, 4.77, j, 'agate', .57, .21, .17, .55)
        s.box('agate', x, .23, 4.73, 4.5, .46, 3.26)
        lines(s, x, -.014, 4.77, 4.5, 3.17, 4, 3, 'ash')
    s.box('steel', 28, -2.83, 4.45, 28.52, 6.37, .29)
    for j in range(16):
        s.box('glass_silver', 14.63+j*1.78, -2.84, 4.74, 1.71, 6.11, .051)
    for j in range(5):
        s.rod('darkmetal', (16+j*5.91, -5.7, 4.74), (16+j*5.91, .21, 7.29), .082)
    s.letters('南大国际会议中心', 28.2, -.084, 5.91, .86, 'steel', 1.39)
    podium(f.turn(69, -34, pi/2), 68)
    podium(f.turn(69, 34, pi), 54)


def podium(f, width):
    # Red aluminium battens around the double-storey base, with exposed doors.
    n = 3
    doors = [width*v for v in (.236, .436, .83)]
    end = 0
    for q in range(n+1):
        step = doors[q]-1.53 if q < n else width
        f.box('claret', (end+step)/2, .47, -.98, step-end, .62, 5.23)
        if q < n:
            entrance(f, doors[q], 0, 3.07, 4.26, 'claret', False)
            end = step+3.06
    f.box('agate', width/2, .25, 4.12, width, 2.65, 1.24)
    for x in (.37, width-.37):
        f.box('agate', x, -.34, -.76, .74, 1.43, 5.12)
    f.box('claret', width/2, 1.39, 5.36, width, .61, 2.63)
    for i in range(round(width/.152)):
        x = (i+.5)*.152
        if not any(abs(x-q)<1.51 for q in doors):
            f.box('ruby', x, .121, 0, .046, .12, 4.11)
        f.box('ruby', x, 1.06, 5.36, .038, .112, 2.62)


def museum_screen(g):
    # A double-height frame spanning the reflective red screen at the west stair.
    width = 42.48
    for sign in (-1, 1):
        g.box('agate', sign*20.52, 4.75, 5.24, 1.44, 9.5, 16.92)
        g.box('claret', sign*19.76, 4.63, 5.37, .171, 8.86, 15.31)
        lines(g, sign*20.52, -.011, 5.32, 1.41, 16.84, 2, 17, 'ash')
    g.box('agate', 0, 4.87, 20.79, width, 9.74, 1.37)
    g.box('claret', 0, 4.92, 20.41, width-2.85, 9.52, .38)
    for j in range(27):
        x = (j-13)*1.454
        if abs(j-13) <= 6:
            glazing(g, x, 7.33, 5.36, 1.453, 3.06, 'glass_october', 1, True, 'claret')
            g.box('brass', x-.59, 7.18, 6.12, .036, .16, .88)
        else:
            g.box('ruby', x, 7.31, 5.36, 1.454, .26, 3.09)
            glazing(g, x, 7.11, 5.39, 1.26, 3.01, 'glass_october', 1, False, 'claret')
        for k in range(9):
            z = 8.42+k*1.337
            g.box('ruby', x, 7.29, z, 1.451, .271, 1.331)
            g.box('glass_october' if (j+k)%4 else 'glass_silver', x, 7.12, z+.395, .71, .081, .63)
            g.box('steel', x, 7.01, z, 1.46, .079, .028)
        g.box('darkmetal', x-.717, 7.01, 8.44, .031, .057, 11.94)
    for j in range(21):
        g.box('ruby', 0, .39+j*.33, 20.39, 39.36, .061, .071)
    # Visible foyer and inner gallery. Artwork is left out.
    g.box('warmroom', 0, 13.8, 5.21, 40.37, .16, 14.93)
    for j in range(9):
        g.box('lamp', (j-4)*4.11, 9.81, 9.43, 2.34, .51, .126)
    g.box('hotel_oak', 0, 12.19, 5.4, 12.76, .91, 1.16)
    g.box('ivory', 0, 12.19, 6.55, 12.85, 1.08, .076)


def star(f):
    # West-facing portal, full steps and separate ground-level gallery door.
    front = f.turn(-66.66, 12.62, -pi/2)
    stair_width = 43.6
    rise = 5.36
    for j in range(32):
        distance = (j+.5)*.391
        height = rise*(j+1)/32
        front.box('ashlar', 0, -15.43+distance, -.51, stair_width, .393, height+.51)
        front.box('agate', 0, -15.46+distance, height, stair_width+.049, .404, .029)
        if j%7 == 3:
            for i in range(5):
                front.box('steel', (i-2)*8.14, -15.653+distance, height-.11, .37, .071, .063)
    for side in (-1, 1):
        x = side*21.78
        front.slope('basalt', x, -9.19, -.49, .43, 12.51, rise, 1.13)
        for j in range(10):
            y = -15.46+j*1.395
            front.box('steel', x, y, j*rise/9+.23, .051, .07, 1.13)
        front.rod('steel', (x, -15.45, 1.34), (x, -2.94, rise+1.34), .066)
    front.box('ashlar', 0, 5.37, -.71, stair_width, 16.64, rise+.73)
    front.box('quartz', 0, 5.48, rise, stair_width, 16.79, .063)
    museum_screen(front)
    side = f.turn(-69.05, -9.36, -pi/2)
    side.box('basalt', 12.43, 3.61, 4.26, 25.62, 13.11, 1.14)
    for i in range(6):
        entry = 2.1+4.14*i
        if i in (1, 2, 3):
            entrance(side, entry, 0, 4.15, 4.32, 'brick', False)
        else:
            side.box('ruby', entry, .32, 0, 4.15, .63, 4.33)
    side.letters('南京大学美术馆', 2.09, -.073, 3.22, .36, 'brass', 1.21)
    rail(side, 12.3, -2.74, 5.37, 24.62, 'steel', 1.12, 1)
    side.box('glass_shop', 12.5, -2.77, 5.49, 24.61, .061, .94)
    # The higher southern bar is visible behind the broad stair. An expressed
    # frame wraps two rows of paired windows above the red recessed colonnade.
    # Keep the outer stair opening free of intermediate floor edges.
    # Upper plates stop at the back of the recessed crimson screen.
    for z in (5.4, 11.12, 16.51, 21.42):
        edge = -58.78
        f.box('ash', (15+edge)/2, 12.68, z-.24, 15-edge, 42.52, .215)
    # The gallery continues beneath a flat, walkable terrace. The upper
    # floors retreat almost 21 m eastward from the lower doors.
    f.box('ash', -24.92, -21.81, 5.14, 79.84, 26.16, .23)
    for z in (9.52, 14.43, 20.04):
        f.box('ash', -16.75, -21.81, z-.23, 63.5, 26.16, .23)
    terrace = f.turn(-48.5, -8.59, -pi/2)
    for i in range(6):
        x = (i+.5)*4.317
        bay(terrace, x, 5.37, 4.317, 4.12, i, 'ruby', .89, .03, .15,
            .44, room=True, count=4, glass='glass_museum')
        terrace.box('agate', x, .35, 9.46, 4.318, .72, 10.58)
        lines(terrace, x, -.013, 9.5, 4.31, 10.49, 4, 10, 'ash')
    terrace.box('agate', 12.95, .116, 8.38, 25.9, 1.97, 1.06)
    terrace.box('agate', 12.95, .13, 20.04, 25.9, .68, .78)
    gallery = f.turn(-69.09, -34.49)
    for i in range(5):
        x = (i+.5)*4.123
        bay(gallery, x, 0, 4.123, 4.26, i, 'ruby', .71, .19, .18, room=True)
    gallery.box('basalt', 10.3, -.05, 4.26, 20.62, .88, 1.12)
    rail(gallery, 10.3, -.21, 5.37, 20.61, 'steel', 1.12, 1)
    gallery.box('glass_shop', 10.31, -.23, 5.49, 20.63, .061, .94)
    for y, n in ((-34.49, 14), (33.86, 17)):
        south = y < 0
        facade = f.turn(-48.5 if south else 15, y, 0 if south else pi)
        span = 63.5 if south else 73.72
        height = 20.04 if south else 21.42
        cols = 15 if south else 20
        for j in range(cols):
            x = (j+.5)*span/cols
            bay(facade, x, 0, span/cols, 9.4, j, 'ruby', .711, .18, .22, .84,
                recess=2.12, room=True, count=4)
            if j%5 == 0:
                facade.box('agate', x, .31, -.11, 1.38, 1.21, 9.71)
        left = 6.3 if south else 16.33
        right = 5.48 if south else 7.4
        for i in range(2):
            z = 9.41+i*(height-9.41)/2
            pitch = (span-left-right)/n
            h = (height-9.41)/2
            for j in range(n):
                x = left+pitch*(j+.5)
                for direction in (-1, 1):
                    bay(facade, x+pitch*.25*direction, z, pitch*.5, h, i+j, 'agate',
                        .78, .24, .22, .52, room=True, count=1, glass='glass_silver')
                    facade.box('ruby', x+pitch*.25*direction, -.071,
                               z+h*(.664 if direction < 0 else .213), pitch*.395, .155, .372)
            for x, w in ((left/2, left), (span-right/2, right)):
                facade.box('agate', x, .33, z, w, .66, h)
                lines(facade, x, -.013, z+.03, w, h-.06, max(1, round(w/.96)), 5, 'ash')
        facade.box('agate', span/2, .17, height, span, .48, .78)
        facade.box('agate', span/2, .34, 8.38, span, 1.86, 1.06)
    # Under the terraced gallery, another transom serves the side entrance.
    for j in range(9):
        x = -58.18+(j+.5)*4.06
        f.box('lamp_white', x, -13.4, 4.83, 1.43, .31, .063)
    lip = f.turn(-66.67, -8.59)
    lip.box('agate', 8.84, .36, 5.03, 17.68, .86, 17.16)
    lines(lip, 8.84, -.092, 5.36, 17.68, 16.8, 16, 16, 'ash')
    lip.letters('星\n云\n楼', 1.54, -.161, 19.01, .687, 'white')
    # Roof terraces, skylight and mechanical enclosure.
    for j in range(18):
        f.repeat('ventilator', plant_unit, -53+3.36*j, 26.71, 21.42)
    for x in (-30.2, -12.7):
        f.box('glass_silver', x, 7, 21.42, 9, 23.43, .46)
        for j in range(8):
            f.box('aluminium', x, -3.42+j*2.94, 21.82, 9, .073, .149)
    for x in (-41.17, -7.02):
        f.box('basalt', x, -23.71, 20.04, 8.55, 5.57, 1.91)
        f.box('agate', x, -23.71, 21.95, 8.77, 5.82, .14)
    for i in range(12):
        f.box('mortar', -46.41+i*5.28, -21.91, 20.04, .061, 24.71, .046)


def complex_building(g, rows):
    for row in rows:
        g.slab('ash', row, -1.45, 0)
    center = g.turn(*rows[0]['anchor'], rows[0]['yaw'])
    conference_center(center)
    star(center)
