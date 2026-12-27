"""Optional 26/27 student apartments at the north end of Yuandong Avenue.

A, B and E are *modelling parts*, not three asserted door numbers. The
eastern comb may have a separate access. Storey count and nominal height
follow the opening report. The union deliberately keeps the old GIS base.
"""
from math import hypot, isclose, pi

from facade import glazing, light_room
from kit import Batch, lines

SOURCE = 'https://www.nju.edu.cn/info/3181/98641.htm'
ANCHOR = (-508.5072151268973, 1118.723891224583)
YAW = -.049571147905251856
LEVELS = (0., 3.4, 6.3, 9.2, 12.1, 15.)
# Regularised envelope of r14736891, © OpenStreetMap contributors, ODbL 1.0.
# Break the three closed map courtyards at the returns, as on the 2025
# campus directory. Local survey metres. Only the first two courts carry
# explicit 26 and 27 numbers on that map.
WINGS = {
    'north': [(-42.1,16.8), (7.6,16.8), (7.6,26.6), (-31.5,26.6),
              (-31.5,56.15), (-1.7,56.15), (-1.7,37.5), (7.6,37.5),
              (7.6,66.5), (-42.1,66.5)],
    'south': [(-49.9,-66.5), (-4.9,-66.5), (-4.9,-56.), (-39.5,-56.),
              (-39.5,-24.6), (7.1,-24.6), (7.1,-14.1), (-49.9,-14.1)],
    'east': [(3.,-66.5), (49.9,-66.5), (49.9,24.4), (15.25,24.4),
             (15.25,7.5), (26.75,7.5), (26.75,14.4), (39.7,14.4),
             (39.7,-14.1), (22.,-14.1), (22.,-1.6), (15.25,-1.6),
             (15.25,-24.6), (39.7,-24.6), (39.7,-56.), (24.75,-56.),
             (24.75,-44.5), (14.5,-44.5), (14.5,-56.), (3.,-56.)],
}


def segments(loop):
    return list(zip(loop,loop[1:]+loop[:1]))


def runs(loop):
    """Partition an orthogonal plate into disjoint rectangles at each ledge."""
    heights = sorted({p[1] for p in loop})
    total = 0.
    for a,b in zip(heights,heights[1:]):
        y = (a+b)/2
        intersections = sorted(p[0] for p,q in segments(loop)
                               if min(p[1],q[1]) < y < max(p[1],q[1]))
        if len(intersections)%2:
            raise ValueError('Unpaired contour')
        for x1,x2 in zip(intersections[::2],intersections[1::2]):
            total += (x2-x1)*(b-a)
            yield (x1+x2)/2, y, x2-x1, b-a
    area = .5*sum(p[0]*q[1]-p[1]*q[0] for p,q in segments(loop))
    if not isclose(area,total):
        raise ValueError('Invalid or clockwise plate')


def bounds_area(loop):
    return sum(w*h for x,y,w,h in runs(loop))


def lattice(f, x, z, dense):
    """Perforated terracotta screen. Staggered cuts on the approach floor."""
    f.box('shadow', x, .246, z+.02, .74, .067, 2.146)
    for s in (-1,1):
        f.box('oxide', x+s*.369, .075, z, .087, .24, 2.162)
    rows = 17 if dense else 11
    pitch = 2.162/rows
    for i in range(rows):
        h = z+i*pitch
        f.box('brick', x, .043, h, .67, .19, pitch*.55)
        if dense:
            for j in (-1,0,1):
                f.box('brick', x+j*.192+.058*(i%2-.5), .051, h+pitch*.55,
                      .043, .179, pitch*.45)


def room_stack(f, seed, outside, ground):
    """Variable-height ground course, four regular storeys and a louvred bay."""
    for j,(start,end) in enumerate(zip(LEVELS,LEVELS[1:])):
        if j == 0 and not ground:
            continue
        z = start+(.42 if not j else 0)
        h = end-z
        code = (seed+11*j+3*j*j)%17
        warm = outside and (j == 0 or code%4 == 1)
        skirt = 'oxide' if warm else 'graphite'
        f.box(skirt, 0, .28, z, 4.2, .56, .423)
        f.box('dove', 0, .166, z+.415, 4.194, .447, .089)
        f.box('frame', 0, .206, z+h-.247, 4.2, .474, .247)
        f.box('darkmetal', 0, .142, z+h-.068, 4.195, .388, .058)
        side = -1 if seed%2 else 1
        for s in (-1,1):
            f.box('graphite', s*1.946, .27, z+.5, .307, .54, h-.732)
        if outside:
            x = -side*.398
            w = 2.758
            lattice(f, side*1.372, z+.489, j == 0)
            f.box('brick', side*1.372, .226, z+.41, .807, .41, .079)
        else:
            x, w = 0, 3.571
        tint = ('glass_silver','glass_museum','glass_blue','glass_sage')[code%4]
        glazing(f,x,.339,z+.501,w,h-.719,tint,4,False)
        f.box('steel', x, .294, z+1.424, w, .122, .048)
        light_room(f,x,.513,z+.406,w+.11,h-.565,code,2.06,furniture=code in (1,4,7,11))
        if code%5 == 0:
            f.box('textile_blue',x+.14*w,.622,z+.54,.29*w,.121,1.95)
        if j > 0 and outside:
            for n in (0,1):
                f.box('frame',x,.054,z+.63+.217*n,w,.068,.035)
            f.box('handle',x,.054,z+1.04,w,.068,.06)
            for n in (-1,0,1):
                f.box('steel',x+n*w*.46,.054,z+.46,.042,.048,.59)


def gable(f, width):
    # Narrow returns alternate a solid service core and a slim slit window.
    f.box('slate', width/2,.38,.414,width,.76,14.55)
    lines(f,width/2,-.011,.454,width-.02,14.46,round(width/1.41),15,'graphite')
    for j in range(5):
        h = LEVELS[j]+.84
        glazing(f,width*.4,-.112,h,1.,1.91,'glass_shadow',1,False)
        f.box('ruby',width*.4+.563,-.117,h,.14,.272,1.93)
        f.box('dove',width*.4,-.105,h-.101,1.22,.28,.104)


def plaque(f, text, x, y, z, w, h):
    sign = f.letters(text,x,y,z,.66,'white',1.17)
    for k,extent in enumerate((w,h)):
        v = [p.co[k] for p in sign.data.vertices]
        lo, hi = min(v), max(v)
        for p in sign.data.vertices:
            p.co[k] = ((p.co[k]-lo)/(hi-lo)-.5)*extent
    sign.data.update()


def lobby(f, width, number):
    """Entry inspired by the 2023 opening photograph. Position is indicative."""
    # Three risers, two independent piers, recessed transom, a staggered
    # screen and paired planters. Step dimensions are photographic estimates.
    for s in (-1,1):
        x = s*2.855
        f.box('dove',x,-2.17,.38,.466,.56,2.969)
        f.box('frame',x,-2.17,.42,.505,.61,.147)
        gap = width/2-2.80
        glazing(f,s*(2.80+gap/2),.29,.478,gap-.059,2.58,'glass_museum',4)
        f.box('graphite',s*(width/2-.042),.15,.42,.084,.34,2.93)
        f.box('darkmetal',s*2.74,.17,.42,.117,.29,2.91)
        lattice(f,s*4.86,.805,True)
        f.box('brick',s*4.86,.103,.421,.805,.263,.387)
        f.box('oxide',s*(2.8+gap/2),.085,3.05,gap,.216,.357)
        f.box('textile_blue',s*(2.8+gap*.58),.61,.5,gap*.59,.09,2.55)
        f.box('dove',s*3.696,-2.892,-.13,1.903,1.306,.557)
        f.box('soil',s*3.696,-2.892,.421,1.78,1.14,.04)
        for i in (-1,1):
            f.box('steel',s*3.121,-2.81+i*.527,.42,.037,.037,.712)
        for h in (.61,.75,1.09):
            f.box('steel',s*3.121,-2.817,h,.049,1.199,.051)
    glazing(f,0,.21,.426,5.365,2.861,'glass_shop',8,False)
    f.box('darkmetal',0,.188,2.223,5.4,.136,.088)
    for k in (-1,1):
        f.box('aluminium',k*.086,.098,1.17,.043,.071,.83)
    f.box('graphite',0,3.92,.413,width,.169,2.987)
    f.box('lamp',0,1.41,3.039,3.71,.264,.062)
    f.box('timber',1.91,3.37,.42,2.11,.76,.861)
    f.box('basalt',0,-1.248,-.55,width,2.497,.97)
    # The west foot of the stairs lies 0.19–0.21 m above the modelled
    # ground. Continue the forecourt to its grade. At the east side the
    # ground already rises by 0.13 m, so use only two exposed steps.
    if number:
        fall = .73 if number == 26 else .796
        f.box('paver',0,-2.372,-.639,9.39,4.744,.639)
        f.slope('paver',0,-8.832,-fall-.48,8.25,8.176,fall,.48)
        for i in range(-5,6):
            f.slope('steel',i*.796,-8.832,-fall-.036,.016,8.176,fall,.039)
        for i in range(10):
            r = (i+.5)/10
            f.box('mortar',0,-12.92+8.176*r,-fall*(1-r)-.02,8.24,.017,.024)
    for i in range(3 if number else 2):
        z = .14*(3-i)
        f.box('ashlar',0,-2.666-.347*i,-.109,5.412,.351,z+.109)
        f.box('limestone',0,-2.684-.347*i,z-.046,5.464,.373,.046)
    # Offset surfaces slightly to keep fascia, soffit and warm edge light distinct.
    f.box('dove',0,-1.938,3.426,8.28,4.048,.688)
    f.box('frame',0,-1.897,3.348,8.26,4.023,.081)
    f.box('lamp_white',0,-3.862,3.326,8.206,.044,.035)
    for s in (-1,1):
        f.box('lamp_white',s*4.078,-1.844,3.325,.044,4.018,.036)
    for i in range(7):
        f.box('steel',(i-3)*1.057,-1.893,3.345,.012,3.983,.007)
        f.box('steel',(i-3)*1.057,-3.963,3.426,.012,.006,.677)
    for j in range(4):
        f.box('steel',0,-3.139+.861*j,3.344,8.237,.012,.007)
        for x in (-2.225,-.44,.44,2.225):
            f.rod('lamp_white',(x,-2.663+.852*j,3.312),(x,-2.663+.852*j,3.369),.057,12)
    if number:
        plaque(f,'学生公寓',.52,-4.003,3.776,3.38,.472)
        for s in (-1,1):
            side = f.turn(s*4.14,-2.87,s*pi/2)
            side.box('slate',0,-.024,3.467,1.21,.066,.579)
            plaque(side,str(number),0,-.081,3.748,.798,.42)


def face(f, length, seed, outside, entry=None):
    f.box('slate', length*.5,.318,-.187,length,.634,.608)
    f.box('graphite', length*.5,.266,14.741,length,.528,.193)
    f.box('sill', length*.5,.27,14.934,length,.621,.066)
    if length < 12.22:
        gable(f,length)
        return
    n = max(3,round(length/3.948))
    if entry is not None and n%2 == 0:
        n += 1
    pitch = length/n
    for i in range(n):
        x = (i+.5)*pitch
        above = entry is not None and abs(i-n//2) <= 1
        variant = (3*seed+i*5)%8
        key = 'res26_%d_%d_%d'%(variant,outside,above)
        f.repeat(key,lambda sample: room_stack(sample,variant,outside,not above),x,0,0,pitch/4.2)
    if entry is not None:
        lobby(f.turn(length*.5,0),3*pitch,entry)


def roof(f, wing):
    # No evidence for a full sixth storey or the older high penthouse.
    # Keep the parapet at the stated 15 m and low provisional exhausts
    # within the nominal height. The interior court is open to the sky.
    centers = {'north':[(-36.8,33.),(-8.7,61.4)],
               'south':[(-44.6,-34.),(-21.,-61.1)],
               'east':[(44.7,-35.2),(44.7,3.),(35.,-60.8)]}
    for x,y in centers[wing]:
        f.box('sill',x,y,14.741,3.63,1.59,.152)
        for i in range(7):
            f.box('slate',x,y+(i-3)*.181,14.891,3.34,.084,.054)


def build(g,rows):
    if (len(rows) != 1 or rows[0]['id'] != 'r14736891' or
            abs(rows[0]['yaw']-YAW)>1e-6 or
            any(abs(a-b)>.002 for a,b in zip(ANCHOR,rows[0]['anchor']))):
        raise ValueError('Recheck north dorm survey origin or changed footprint')
    row = rows[0]
    g.slab('ash', row, -1.45, .012)
    g.emit('dorm_base')['osm_id'] = row['id']
    # Model separate occupied wings, not a single continuous six-storey wall.
    for key,loop in WINGS.items():
        block = Batch(g.kit)
        f = block.turn(*ANCHOR,YAW)
        for x,y,w,d in runs(loop):
            f.box('ash',x,y,-1.03,w,d,1.45)
            for level in LEVELS[1:-1]:
                f.box('ash',x,y,level-.193,w,d,.193)
            f.box('deck',x,y,14.521,w,d,.221)
        exterior = {'north':(0,1,7,8,9),'south':(0,1,5,6,7),'east':(0,1,2,3,11,12,19)}
        entry = {'north':(9,26),'south':(7,27),'east':(1,0)}
        for i,(p,q) in enumerate(segments(loop)):
            side,number = entry[key]
            face(f.side(p,q),hypot(p[0]-q[0],p[1]-q[1]),i,i in exterior[key],
                 number if i == side else None)
        roof(f,key)
        ob = block.emit('dorm_'+key)
        ob['osm_id'] = row['id']
        ob['project_wing'] = key
        ob['nominal_height_m'] = 15.
        ob['storeys'] = 5
        ob['plate_m2'] = bounds_area(loop)
        ob['reference'] = SOURCE
