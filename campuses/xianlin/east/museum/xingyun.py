"""Survey variant of the eastern conference and museum complex.

A different plan from landmarks/conference.py. Reuse the measured hotel room
module and base components. Build the two adjoining wings in a common frame.
"""
from math import pi

from kit import lines, SWATCHES
from facade import bay, glazing, entrance, rail, light_room, plant_unit
from conference import suite
from mass import (ANCHOR, YAW, WEST, EAST, WALL, NORTH, RISE, TOP, REVEAL, DEPTH, TOE,
                  LEFT, RIGHT, SOUTH, RETURN1, RETURN2, LOW, HOTEL, ABUT)


SWATCHES.update({'pale_granite': 'bbbcc0', 'red_pane': '83232a', 'cove': '773827',
                 'red_jamb': '9e3931', 'terrace': 'bdb6ac', 'pale_joint': '777e85'})
STONE = 'pale_granite'
PITCH = 3.83
FIRST = LOW+1.94
COPING = FIRST+7*PITCH


def jointed(f, x, z, w, h, nx, nz, y=0, thickness=.52, material=STONE):
    f.box(material, x, y+thickness/2, z, w, thickness, h)
    lines(f, x, y-.009, z+.028, w-.012, h-.055, nx, nz, 'pale_joint')


def lettering(f, name, x, y, z, w, h, paint='white'):
    """Set visible sign extents. Typeset reconstructions, no traced emblems."""
    ob = f.letters(name, x, y, z, .74, paint, 1.09)
    mins = [min(v.co[k] for v in ob.data.vertices) for k in (0, 1)]
    maxs = [max(v.co[k] for v in ob.data.vertices) for k in (0, 1)]
    for v in ob.data.vertices:
        for k, span in enumerate((w, h)):
            v.co[k] = ((v.co[k]-mins[k])/(maxs[k]-mins[k])-.5)*span
    ob.data.update()


def hotel_wall(f, width, n, wall):
    """Real alternating half bays, seven rows of rooms, open roof reveal."""
    u = width/(2*n+1)
    outside = wall != 'return'
    for j in range(2*n+1):
        x = (j+.5)*u
        jointed(f, x, LOW, u, FIRST-LOW, 2, 2)
        if j > 0 and j%2 == 0:
            f.box('red_jamb', x, -.059, FIRST-.2, u+.07, .17, .2)
            f.box('red_jamb', x-u*.465, -.051, LOW, .15, .16, FIRST-LOW)
        for i in range(7):
            z = FIRST+i*PITCH
            code = (i*i+3*j+ord(wall[0]))%19
            is_bay = j > 0 and (i+j)%2 == 0
            cut = is_bay and (outside or (6 <= j <= 7 and i > 0))
            if cut:
                tone = ('glass_museum', 'glass_sage', 'glass_shadow', 'glass_blue')[code%4]
                x0 = x-.105
                f.box('red_jamb', x+.44*u, .203, z, .12*u, .62, PITCH)
                f.box('red_jamb', x, .191, z+PITCH-.81, u, .61, .81)
                f.box('steel', x0, .23, z, u*.88, .42, .154)
                glazing(f, x0, .367, z+.15, u*.88, PITCH-.94, tone, 1, False)
                f.box('aluminium', x0+.184*u, .29, z+.14, .058, .106, PITCH-.92)
                for h in (.84, 2.54):
                    f.box('aluminium', x0-.128*u, .295, z+h, u*.62, .13, .051)
                if wall == 'east' and i in (1, 2, 3) and 7 <= j < 2*n-5:
                    f.repeat('guestroom_'+str(code%2), lambda g: suite(g, code%2), x0, 0, z, u/2.18)
                else:
                    light_room(f, x0, .516, z+.135, .91*u, PITCH-.25, code, 3.8)
            else:
                jointed(f, x, z, u, PITCH, 2, 4, material=STONE if code%5 else 'dove')
                if is_bay and not outside:
                    f.box('ruby', x+u*.452, -.056, z, u*.094, .149, PITCH)
                    f.box('ruby', x, -.057, z+PITCH-.207, u+.02, .157, .207)
        # Upper-storey parapet has square cut-outs. The southern and eastern
        # signs replace the last two holes in each front.
        if j%2 and outside and (wall == 'north' or j < 2*n-4):
            f.box('ruby', x+.43*u, .17, COPING, .14*u, .52, HOTEL-COPING)
            f.box('ruby', x, .18, HOTEL-.655, u, .56, .655)
            f.box('dove', x-.066*u, .234, COPING-.18, .86*u, .49, .31)
            rail(f, x-.08*u, .39, COPING, u*.83, 'aluminium', 1.023, 2)
        else:
            jointed(f, x, COPING, u, HOTEL-COPING, 2, 3)
    # Alternating masonry returns shown on the west walls, not full room fronts.
    f.box('aluminium', width/2, .285, HOTEL-.07, width+.01, .67, .07)
    if wall in ('south', 'east'):
        f.box('steel', width-5.41, -.055, HOTEL-2.048, 9.37, .076, .084)
        lettering(f, '南大国际会议中心', width-5.41, -.155, HOTEL-1.24, 9.14, 1.157)


def ribbed(f, x, z, w, h, y=0):
    f.box('claret', x, y+.23, z, w, .46, h)
    n = max(round(w/.172), 1)
    for i in range(n):
        f.box('ruby', x+((i+.5)/n-.5)*w, y-.024, z, .057, .108, h)


def rear(f, w):
    last = .61
    for x in (.235*w, .43*w, .827*w, w+.925):
        ribbed(f, (last+x-1.535)/2, 0, x-1.535-last, 4.06, .61)
        if x < w:
            entrance(f.turn(0, .61), x, 0, 3.07, 4.06, 'claret', False)
        last = x+1.535
    for x in (.306, w-.306):
        f.box(STONE, x, .13, -.19, .614, 1.47, 4.28)
    jointed(f, w/2, 4.06, w, 1.35, round(w/1.3), 1, -.61, 2.12)
    ribbed(f, w/2, 5.41, w-2, LOW-5.41, 1.34)


def south_entrance(f, w):
    """Suspended awning, recessed glass upper lobby and hanging red fins."""
    for j in range(12):
        gap = w/12
        x = (j+.5)*gap
        if 3 <= j <= 8:
            if 5 <= j <= 6:
                entrance(f, x, 0, gap, 4.73, 'ruby', False)
            else:
                bay(f, x, 0, gap, 4.73, j, 'ruby', .88, .03, .07, .52,
                    glass='glass_shadow', count=4, inside=True)
            f.box('ruby', x, .34, 4.73, gap, .73, .68)
        else:
            jointed(f, x, .001, gap, 5.41, 4, 5)
            if j in (0, 1, 10):
                f.box('frame', x+.45, -.036, .15, 1.41, .16, 3.17)
                for m in range(15):
                    f.box('sill', x+.45, -.17, .26+m*.196, 1.4, .141, .061)
        glazing(f, x, 1.91, RISE, gap, LOW-RISE, 'glass_museum', 4)
        light_room(f, x, 2.12, RISE, gap-.072, LOW-RISE-.1, j, 5.12)
    f.box('ash', w/2, 1.01, RISE-.29, w, 2.11, .29)
    f.box('darkmetal', 26, -3.28, 4.22, 29.52, 6.83, .127)
    for j in range(19):
        f.box('glass_silver', 12.02+j*1.554, -3.28, 4.36, 1.505, 6.89, .094)
        f.box('red_jamb', 12.28+j*1.54, -3.248, 4.053, .112, 6.85, .19)
    for j in range(4):
        x = 13.14+j*8.63
        f.rod('aluminium', (x, -6.27, 4.45), (x, .23, LOW+.34), .139, 8)
    for end in (0., w-.1):
        glazing(f.turn(end, 0, pi/2), .95, 0, RISE, 1.88, LOW-RISE, 'glass_shadow', 2)


def hotel(f):
    # U-shaped block opening west, with the returns checked on both obliques.
    abut = ABUT
    w = RIGHT-LEFT
    for z in [LOW]+[FIRST+PITCH*i for i in range(1, 8)]:
        for p, q in ((SOUTH, RETURN1), (RETURN2, NORTH)):
            f.box('ash', (LEFT+RIGHT)/2, (p+q)/2, z-.23, w, q-p, .23)
        f.box('ash', (abut+RIGHT)/2, 5, z-.23, RIGHT-abut, RETURN2-RETURN1, .23)
    for y in (-23., 26.):
        for j in range(9):
            f.repeat('ventilator', plant_unit, 22+j*4.78, y, COPING)
        f.box('zinc', 40.8, y+2., COPING, 46.6, .4, .41)
        f.box('agate', 28.6, y*.825, COPING, 14.5, 5.61, 1.87)
        f.box('aluminium', 28.6, y*.825, COPING+1.87, 14.78, 5.83, .19)
    for x, y, a, run, n, label in (
            (LEFT, SOUTH, 0, w, 12, 'south'), (RIGHT, SOUTH, pi/2, NORTH-SOUTH, 15, 'east'),
            (RIGHT, NORTH, pi, w, 12, 'north'), (LEFT, NORTH, -pi/2, NORTH-RETURN2, 5, 'return'),
            (LEFT, RETURN1, -pi/2, RETURN1-SOUTH, 6, 'return')):
        wall = f.turn(x, y, a)
        hotel_wall(wall, run, n, label)
        if label == 'return':
            jointed(wall, run/2, RISE, run, LOW-RISE, round(run), 4)
        elif label == 'south':
            south_entrance(wall, run)
        else:
            rear(wall, run)
    for x, y, a, run in ((abut, RETURN2, -pi/2, 18), (abut, RETURN1, pi, abut-LEFT),
                         (LEFT, RETURN2, 0, abut-LEFT)):
        g = f.turn(x, y, a)
        ribbed(g, run/2, LOW, run, FIRST-LOW)
        gap = run/round(run/4.)
        for i in range(7):
            for j in range(round(run/gap)):
                bay(g, (j+.5)*gap, FIRST+i*PITCH, gap, PITCH, i+j,
                    'ruby', .27, .16, .13, .55, room=True, count=1, glass='glass_shadow')
        ribbed(g, run/2, COPING, run, HOTEL-COPING)
    f.box('ash', (LEFT+RIGHT)/2, (SOUTH+NORTH)/2, -.91, w, NORTH-SOUTH, .928)
    f.box('quartz', (LEFT+RIGHT)/2, (SOUTH+NORTH)/2, RISE-.26, w-.18, NORTH-SOUTH-.16, .24)



def wedge(frame, x, y, length, width, base, rise):
    pts = [(x+u*width, v, z) for u in (-.5, .5)
           for v, z in ((y, base), (y+length, base), (y+length, base+rise))]
    frame.add('basalt', pts, [(2, 1, 0), (3, 4, 5), (0, 1, 4, 3),
                              (1, 2, 5, 4), (2, 0, 3, 5)])


def stair(f):
    # The great stair runs south past the portal. Its southern rail is well
    # beyond the end of the lettering wall, next to the at-grade door.
    right = -16.5
    center = (NORTH+right)*.5
    w, d = NORTH-right, WEST-TOE
    a = f.turn(TOE, center, -pi/2)
    a.box('ashlar', 0, d/2-.41, -.98, w+.69, d+.82, 1.008)
    # Two intervals of flat paving interrupt the flight. A low continuous
    # toe keeps the stair seated on the older graded surface.
    runs = (12, 11, 11)
    y, z = 0., 0.
    for idx, count in enumerate(runs):
        length, rise = count*.413, RISE*count/sum(runs)
        for j in range(count):
            t = z+rise*(j+1)/count
            dy = y+length*(j+.5)/count
            a.box('ashlar', 0, dy, .012, w, .413, t-.04)
            a.box('terrace', 0, dy-.015, t-.03, w+.014, .441, .03)
            a.box('basalt', 0, dy-.214, t-.084, w-.11, .021, .029)
            if j in (2, 9):
                for k in range(6):
                    a.box('slate', (k-2.5)*8.16, dy, t, .76, .51, .109)
        landing = 1.92 if idx < len(runs)-1 else d-y-length
        a.box('ashlar', 0, y+length+.5*landing, 0., w, landing, z+rise)
        for sign in (-1, 1):
            x = sign*w/2
            a.slope('basalt', x, y+.5*length, z-.88, .48, length, rise, 1.65)
            a.slope('dove', x, y+.5*length, z+.77, .51, length, rise, .08)
            a.box('basalt', x, y+length+.5*landing, -.58, .48, landing, z+rise+1.43)
            for j in range(5):
                a.box('steel', x, y+j*length/5, z+j*rise/5+.8, .072, .078, .57)
            a.rod('steel', (x, y, z+1.34), (x, y+length, z+rise+1.34), .076)
            a.rod('steel', (x, y+length, z+rise+1.34), (x, y+length+landing, z+rise+1.34), .076)
            # Return face below the nosings, including the exposed stone end.
            if z > 0:
                a.box('basalt', x, y+.5*length, -.59, .472, length, z+.737)
            wedge(a, x, y, length, .453, z, rise)
        z, y = z+rise, y+length+landing
    if abs(z-RISE) > .001 or abs(y-d) > .001:
        raise AssertionError('Landing not closed')
    # The south approach is not another raised terrace. Two short returns
    # shelter the independent entrance below a bridged apron.
    h = right-SOUTH
    w0 = f.turn(WEST, right, -pi/2)
    w0.box('paver', h/2, (-d+DEPTH)/2, -.97, h+.34, d+DEPTH, 1.01)
    w0.slope('basalt', h-.27, -.5*d, .024, .54, d, RISE-.58, .56)
    w0.slope('dove', h-.27, -.5*d, .58, .63, d, RISE-.58, .09)
    for s in (1, -1):
        x = h/2 + s*(h/2-.27)
        w0.box('basalt', x, DEPTH/2, 0., .523, DEPTH, RISE)
        w0.box('basalt', x, -d/2, -.11, .48, d, .69)
        if s == 1:
            wedge(w0, x, -d, d, .514, .025, RISE-.58)
    w0.box('graphite', h/2, .44, RISE-.85, h, .89, .85)
    lines(w0, h/2, -.012, RISE-.84, h, .816, 14, 1)
    w0.box('cove', h/2, DEPTH*.51, 4.41, h-.91, DEPTH, .18)
    for i in range(26):
        w0.box('hotel_oak', .72+.475*i, 2.71, 4.355, .065, DEPTH-.41, .105)
    for i in range(3):
        w0.box('lamp', 1.86+i*4.7, 2.86, 4.31, .98, .16, .078)
    w0.box('glass_museum', h/2, .073, RISE, h-.96, .051, 1.14)
    rail(w0, h/2, .03, RISE, h-.92, 'steel', 1.23, 1)
    door = w0.turn(0, DEPTH)
    ribbed(door, 3.051, -.13, 5.12, 4.61)
    lettering(door, '南京大学美术馆', 3.026, -.131, 2.88, 3.85, .49, 'brushed')
    for j in range(2):
        entrance(door, 7.454+3.706*j, 0., 3.71, 4.45, 'steel', False)


def vermilion(f, width, height, columns, rows, base):
    """Back-painted modular screen with a continuous reflective outer skin."""
    u, v = width/columns, height/rows
    for j in range(columns):
        x = u*(j+.5)
        f.box('red_pane', x, .167, base, u-.022, .289, height)
        f.box('profile', x, -.013, base, u*.973, .055, height)
        for k in range(rows):
            z = base+k*v
            f.box('glass_october' if (j*5+k)%7 else 'glass_amber',
                  x, -.089, z+.258*v, .503*u, .068, .52*v)
        f.box('glass_vermilion', x, -.152, base+.015, u-.023, .019, height-.027)
    for j in range(columns+1):
        f.box('red_pane', j*u, -.133, base, .031, .095, height)
    for k in range(rows+1):
        f.box('red_pane', width/2, -.16, base+k*v-.01, width, .065, .045)


def portal(f):
    width, height = NORTH-WALL, TOP-RISE
    opening = width-2*REVEAL
    west = f.turn(WEST, NORTH, -pi/2)
    for x in (REVEAL/2, width-REVEAL/2):
        jointed(west, x, RISE, REVEAL, height-1.17, 2, 16, thickness=DEPTH+.35)
    jointed(west, width/2, TOP-1.17, width, 1.17, 36, 1, thickness=DEPTH+.35)
    # Clad returns and underside of the monumental reveal.
    for x in (REVEAL+.023, width-REVEAL-.023):
        west.box('cove', x, DEPTH*.5, RISE, .095, DEPTH-.131, height-1.169)
        for i in range(22):
            west.box('hotel_oak', x, .214+i*.234, RISE, .119, .041, height-1.291)
    west.box('cove', width/2, DEPTH*.5, TOP-1.293, opening, DEPTH-.161, .129)
    for j in range(20):
        west.box('hotel_oak', width/2, .134+j*.254, TOP-1.32, opening, .064, .048)
    west.box('terrace', width/2, DEPTH*.54, RISE-.201, width, DEPTH*1.08, .203)
    screen = west.turn(REVEAL, DEPTH)
    for i in range(30):
        u = opening/30
        x = (i+.5)*u
        pane = 'glass_museum' if 8 <= i < 22 else 'glass_october'
        glazing(screen, x, .019, RISE, u-.015, 2.781, pane, 1, False, 'red_jamb')
        if 8 <= i < 22:
            screen.box('brass', x+(-.521 if i%2 else .521), -.113, RISE+.76, .054, .117, 1.09)
            screen.box('red_jamb', x, -.024, RISE+2.44, u, .084, .08)
        else:
            for sign in (-1, 1):
                screen.box('red_pane', x+sign*.37*u, -.052, RISE, .265*u, .114, 2.75)
    screen.box('red_jamb', opening/2, .072, RISE+2.78, opening, .34, .11)
    vermilion(screen, opening, TOP-1.308-RISE-2.89, 30, 9, RISE+2.89)
    # Upper reception, stone counter and a lit ceiling visible behind the doors.
    west.box('warmroom', width/2, 16.91, RISE, width-.92, .33, 9.68)
    west.box('ivory', width/2, 11.11, 9.7, width-.83, 11.38, .18)
    west.box('timber', width/2, 13.71, RISE, 13.77, .95, .99)
    west.box('limestone', width/2, 13.71, RISE+.99, 13.92, 1.03, .08)
    for j in range(10):
        west.box('lamp', 3.+j*4.15, 10., 9.64, 3.45, .39, .097)


def paired_bay(f, x, z, w, h, variant):
    # Unequal light and transom arrangement from the architect's close-up.
    jointed(f, x, z, w, .704, 4, 1)
    jointed(f, x, z+h-.61, w, .61, 4, 1)
    for i in (-1, 1):
        jointed(f, x+i*.462*w, z+.704, .076*w, h-1.314, 1, 3)
    d, u = h-1.314, .424*w
    f.box('red_jamb', x, .142, z+.71, .105, .53, d)
    for i in (-1, 1):
        v = x+i*u*.5
        s = z+.71+(.58 if i > 0 else 0)
        f.box('profile', v, .258, z+.71+(0 if i > 0 else d-.58), u, .64, .58)
        glazing(f, v, .562, s, u, d-.58, 'glass_silver' if variant != 2 else 'glass_blue', 2)
        f.box('frame', v+.163*i, .526, s+.83, .77*u, .18, .06)
    light_room(f, x, .71, z+.61, w-.15, h-.741, variant, 4.2, furniture=variant%3 == 0)


def gallery_wall(f, span, north):
    left = 5.36 if north else 17.51
    right = 17.51 if north else 5.36
    n = 14
    lo, hi = 9.35, 20.36
    # Two rows of framed windows above a deeply recessed red lobby.
    for x, w in ((left*.5, left), (span-.5*right, right)):
        jointed(f, x, RISE, w, TOP-RISE, round(w), 16)
    if not north:
        lettering(f, '星\n云\n楼', 1.89, -.1, 18.36, .67, 2.96)
    gap = (span-left-right)/n
    for j in range(n):
        x = left+gap*(j+.5)
        for i in range(2):
            paired_bay(f, x, lo+(hi-lo)*i/2, gap, (hi-lo)/2, (7*j+i)%11)
        if not north and j in (3, 4, 5):
            # Shadowed terrace passage below the connecting span.
            f.box('cove', x, 3.1, lo-.12, gap, 6.21, .12)
            entrance(f.turn(0, 5.62), x, RISE, gap, lo-RISE-.12, 'claret', False)
        else:
            bay(f, x, RISE, gap, lo-RISE, j, 'ruby', .896, .04, .13, .6,
                'red_jamb', .96, True, 'glass_october', 5)
    jointed(f, (span+left-right)/2, hi, span-left-right, TOP-hi, n*4, 2)
    if north:
        for j in range(18):
            bay(f, (j+.5)*span/18, .04, span/18, RISE-.04, j,
                'agate', .72, .11, .18, .68, 'ruby', .62, True, count=3)


def podium(f):
    """Terrace, gallery ground floor and southern conference door."""
    width = LEFT-WEST
    f.box('ash', (WEST+LEFT)/2, (SOUTH+NORTH)/2, -1., width, NORTH-SOUTH, 1.034)
    f.box('terrace', (WEST+LEFT)/2, (SOUTH+NORTH)/2, RISE-.29, width, NORTH-SOUTH, .29)
    a = f.turn(WEST, SOUTH)
    # Set out paired glass rails above a projecting stone lintel.
    for j in range(44):
        u = width/44
        a.box('glass_museum', (j+.5)*u, .26, RISE+.07, u-.016, .033, 1.08)
    rail(a, width/2, .27, RISE, width, 'steel', 1.19, 1)
    jointed(a, width/2, RISE-1.11, width, 1.11, 77, 1)
    for x, w in ((2.79, 5.58), (32.05, 9.7), (46.29, 4.), (89.97, 3.06)):
        jointed(a, x, .028, w, RISE-1.138, round(w/1.12), 4)
    for edge, span, n in ((5.58, 21.62, 9), (36.9, 7.39, 3), (48.29, 40.15, 17)):
        for j in range(n):
            u = span/n
            x = edge+(j+.5)*u
            if edge > 48 and j in (12, 13, 14):
                entrance(a, x, .035, u, RISE-1.145, 'ruby', False)
            else:
                # Two south-facing display interiors would project through
                # the glass at the perpendicular, recessed museum entrance.
                room = not (edge == 5.58 and j < 2)
                bay(a, x, .034, u, RISE-1.144, j, 'claret', .78, .01, .12,
                    .52, 'ruby', .27, room, 'glass_shadow', 2)
            a.box('red_jamb', x, .083, 3.74, u, .17, .528)
            for m in range(3):
                a.box('claret', x, -.018, 3.8+.16*m, u, .055, .081)
    lettering(a, '会议中心', 80.42, -.121, 4.855, 3.34, .61)
    lettering(a, '会\n议\n中\n心\n入\n口', 46.16, -.133, 3.77, .41, 2.98)
    a.box('glass_museum', 80.35, -.544, 4.167, 5.04, 1.24, .056)
    a.box('profile', 80.35, -1.24, 4.125, 5.16, .08, .148)
    for y in (-22., -14.):
        f.box('paver', (WEST+LEFT)/2, y, RISE, width, .05, .02)
    for j in range(15):
        f.box('paver', WEST+3.+6.07*j, -18.51, RISE, .04, 22.77, .018)
    # Display plinths and benches are indicative, no reproductions of exhibits.
    for z, y in ((.034, -16.), (14.86, 11.)):
        for j in range(4):
            x = -58+j*11.72
            f.box('ivory', x, y, z+.266, 4.18, .37, 2.68)
            f.box('millwork', x, y, z, 4.56, .58, .266)
            for s in (-1, 1):
                f.box('limestone', x, y+s*2.58, z+.411, 2.66, .73, .094)
                for t in (-1, 1):
                    f.box('graphite', x+t*.97, y+s*2.58, z, .09, .58, .412)


def upper_floor(f):
    depth, width = NORTH-WALL, EAST-WEST
    gallery_wall(f.turn(WEST, WALL), width, False)
    gallery_wall(f.turn(EAST, NORTH, pi), width, True)
    # The old model put the window wall on the southern edge of the podium.
    # The occupied upper floors end at the lettering wall instead.
    a, b = WEST+DEPTH+.35, EAST
    for level in (9.35, 14.855, 20.36):
        f.box('ash', (a+b)/2, (WALL+NORTH)/2, level-.22, b-a, depth-.31, .218)
    f.box('zinc', (a+b)/2, (WALL+NORTH)/2, TOP-1.01, b-a, depth-.38, .19)
    for j in range(14):
        f.repeat('ventilator', plant_unit, -66+3.04*j, 32.18, TOP-.82)
    f.box('frame', -19.4, 14.83, TOP-.82, 31.6, 29.32, .87)
    for y in (7.75, 21.6):
        for x in (-26.8, -12.3):
            f.box('slate', x, y, TOP+.05, 9.91, 8.48, .17)
            f.box('glass_museum', x, y, TOP+.22, 9.68, 8.17, .088)
            for i in range(8):
                f.box('steel', x, y+(i-3.5)*1.145, TOP+.306, 9.62, .064, .106)
    for x in (-49., -60.):
        for y in (8., 23.):
            f.box('ashlar', x, y, TOP-.82, 5.22, 8.08, 1.64)
            f.box('aluminium', x, y, TOP+.82, 5.41, 8.2, .15)
            for k in (-1, 1):
                f.repeat('ventilator', plant_unit, x+k*1.21, y+1., TOP+.97)
    # Eastern return and suspended walkway between the two volumes.
    jointed(f.turn(EAST, WALL, pi/2), depth/2, RISE, depth, TOP-RISE, 39, 16)
    link = LEFT-EAST
    for y, rotation, x in ((WALL+1.22, 0, EAST), (NORTH, pi, LEFT)):
        side = f.turn(x, y, rotation)
        glazing(side, link/2, 1., RISE, link, 3.26, 'glass_museum', 8)
        vermilion(side, link, 11.84, 9, 8, RISE+3.26)
        jointed(side, link/2, RISE+15.10, link, .41, 10, 1)
        if y == NORTH:
            jointed(side, link/2, -.06, link, RISE+.06, 10, 6)
    for level in (RISE+3.255, 14.9, RISE+15.1):
        f.box('ashlar', .5*(EAST+LEFT), (NORTH+WALL+1.22)/2,
              level-.21, link, depth-1.22, .21)


def build(g, rows):
    if ([r['id'] for r in rows] != ['w350502475', 'w388029846'] or
            abs(rows[0]['yaw']-YAW) > 1.e-6 or
            any(abs(u-v) > .002 for u, v in zip(rows[0]['anchor'], ANCHOR))):
        raise ValueError('Survey and conference plate differ. Revisit the control points.')
    SWATCHES['glass_vermilion'] = 'a52a28'
    for row in rows:
        g.slab('ash', row, -1.45, 0)
    f = g.turn(*ANCHOR, YAW)
    hotel(f)
    podium(f)
    upper_floor(f)
    stair(f)
    portal(f)
