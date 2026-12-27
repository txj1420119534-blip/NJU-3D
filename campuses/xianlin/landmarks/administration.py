"""Administration south tower and seasonally ivy-clad frontage."""
from random import Random
from math import cos, sin, tau
from kit import plates, lines, SWATCHES
from courts import fronts, axis
from facade import bay, entrance, glazing, coping, services, GLASS


# Vines are a summer state. The December movie shows the same walls bare.
def leaf(b, rnd, p, radius, spin, index):
    """Lobed blade folded along the midrib with small upward-pointing ears."""
    x,y,z = p
    colours = ('vine_dark', 'vine_deep', 'vine_shade', 'vine_olive',
               'vine_leaf', 'vine_sun', 'vine_lime', 'vine_young')
    s = sin(spin)
    c = cos(spin)
    # The tip falls away from the stem and rolls a little around the midrib.
    twist = rnd.uniform(-.44,.44)
    fall = rnd.uniform(.143,.731)
    scale = rnd.uniform(.76,1.12)
    verts = [(x,y-.314*radius,z)]
    for u,v in [(0.,.54),(-.479,.867),(-.825,.49),(-.781,.04),(-1.04,-.371),
                (-.474,-.368),(-.333,-.785),(0.,-1.36),(.365,-.732),
                (.453,-.385),(.994,-.372),(.744,.06),(.834,.478),(.453,.812)]:
        u *= scale
        t = twist*u+fall*v-.146*(1-abs(u))+.048*rnd.random()
        verts.append((x+radius*(u*c-v*s), y+radius*t, z+radius*(v*c+u*s)))
    b.add(colours[index],verts,[(0,i,i%14+1) for i in range(1,15)])


def vine(b,seed,horizontal):
    rnd = Random(4217+seed)
    w,h = (1.36,1.19) if horizontal else (1.19,4.05)
    n = 6 if horizontal else 5
    levels = 6 if horizontal else 19
    tone = rnd.uniform(-.72,.76)
    for branch in range(n):
        # A woody stalk following a wandering path. Most leaves lie close
        # to it, with individual hanging tendrils near the sides and the soffit.
        x0 = w*((branch+.5)/n-.5)
        y0 = -.06-.02*rnd.random()
        phase = rnd.uniform(0,tau)
        a = (x0,y0,-.042)
        offset = rnd.uniform(-.097,.065)
        for j in range(levels):
            wave = sin(.584*j+phase)
            x = x0+.096*wave+rnd.uniform(-.065,.065)
            q = (x,y0+.042*cos(j*.447+phase),h*(j+1)/levels+offset)
            b.rod('vein',a,q,.011,4,taper=.91)
            if rnd.random()>.072:
                for k in range(4):
                    t = (k+rnd.random())*.25
                    dx = (-1 if k%2 else 1)*rnd.uniform(.04,.168)
                    spread = rnd.uniform(.038,.171)
                    p = (x*t+a[0]*(1-t)+dx, a[1]-spread, q[2]*t+a[2]*(1-t)+rnd.uniform(-.064,.064))
                    c = 2.38+wave*.83+tone+spread*6.74+rnd.uniform(-1.9,1.72)
                    leaf(b,rnd,p,rnd.uniform(.049,.103),dx*4.91+rnd.uniform(-.46,.46),
                         max(0,min(7,round(c))))
            a = q
        if horizontal or branch in (0,n-1):
            # Irregular bunches bend out over the deep window reveals.
            x,y,z = x0,y0-.096,rnd.uniform(.029,.273) if horizontal else rnd.uniform(1.1,4.)
            p = (x,y,z)
            for j in range(rnd.randint(3,10)):
                x += .042*cos(j*.56+phase)
                y -= rnd.uniform(.001,.015)
                z -= rnd.uniform(.055,.101)
                b.rod('vein',p,(x,y,z),.009,4,taper=.81)
                p = (x,y,z)
                leaf(b,rnd,(x+.042*(-1)**j,y-.027,z),.091-.004*j,(-1)**j*.586,rnd.randint(1,6))


def office(g, row):
    SWATCHES.update(vine_shade='314719', vine_sun='718130', vine_deep='294322',
                    vine_dark='26331b', vine_olive='455a25', vine_leaf='5f7525',
                    vine_lime='808c35', vine_young='a2aa40')
    plates(g, row, [0, 4.06, 8.12, 12.18])
    coping(g, row, 12.18, .76, 'ashlar')
    services(g, row, 12.18, 0, False)
    for rank, (f, w, outside) in enumerate(fronts(g, row)):
        side = axis(f, row['yaw'])
        if w < 4.1:
            f.box('ashlar', w/2, .27, 0, w, .54, 12.18)
            continue
        if side == 0 and 9.1 < w < 11.3:
            tower(f, w)
            continue
        front = side == 0 and w > 27
        n = max(1, round(w/(2.62 if front else 3.1)))
        gap = w/n
        for j in range(n):
            for k in range(3):
                code = (j+2*k+rank)%7
                z = k*4.06
                x = gap*(j+.5)
                if k == 0 and j == n//2 and side == 2 and w > 21:
                    entrance(f, x, 0, gap, 4.06, 'ashlar')
                else:
                    bay(f, x, z, gap, 4.06, code, 'ashlar',
                        .405 if front else .57, .15 if k < 2 else .26, .14 if k < 2 else .27,
                        .58, frame='steel', count=1 if front else 2)
                if front:
                    f.box('vine_dark', j*gap+.08, -.041, z, gap*.432, .108, 4.06)
                    f.box('vine_shade', x, -.051, z+3.44, gap, .106, 1.15 if k < 2 else 1.28)
                    f.repeat('ivy_strip_'+str(code), lambda b: vine(b, code, False),
                             j*gap+.09, -.158, z, gap*.391)
                    for seg in (-1,1):
                        variant = (code+seg)%7
                        band = f.repeat('ivy_band_'+str(variant), lambda b: vine(b, variant+21, True),
                                        x+seg*.216*gap, -.153, z+3.291, gap*.344)
                        if k==2:
                            band.scale.z = 1.191+.027*(code%3)
                    if k==2 and j%3:
                        f.repeat('ivy_band_'+str(code),lambda b:vine(b,code+21,True),
                                 x,-.16,z+3.625,gap*.39)
        if front:
            f.box('vine_dark', w-.38, -.021, 0, .73, .17, 12.19)
            for k in range(3):
                f.repeat('ivy_strip_'+str(k), lambda b: vine(b, k, False),
                         w-.44, -.078, k*4.06, .73)


def tower(f, w):
    center = f.turn(w/2, 0)
    center.box('shadow', 0, 4.54, 12.18, w-.7, 8.92, 12.39)
    entrance(center, 0, 0, w*.372, 4.06, 'slate', False)
    for k in range(1, 6):
        z = 4.06*k
        glazing(center, 0, -.44, z+.24, w*.415, 3.58, 'glass_silver', 3)
        center.box('graphite', 0, -.22, z-.2, w*.43, .94, .47)
        for side in (-1, 1):
            bay(center.turn(w*side*.365, -.331), 0, z, w*.263, 4.06, k, 'ashlar', .56, .26, .17, .227)
    for side in (-1, 1):
        center.box('ashlar', w*side*.367, .29, 0, w*.264, 1.13, 4.06)
        center.box('basalt', w*side*.216, -.62, 0, .52, 1.74, 24.62)
        center.box('ashlar', w*side*.479, 2.29, 0, .77, 5.82, 24.65)
        lines(center, w*side*.367, -.57, 0, w*.243, 4.03, 2, 4)
        center.box('ashlar', w*side*.479, 6.73, 12.18, .71, 3.79, 12.23)
    # VR: climbing strands reach the fourth and fifth storey on the tower.
    for side in (-1,1):
        for j in range(2):
            x = side*w*(.262+.185*j)
            for k in range(4+j):
                code = (j+2*k+side)%7
                tip = center.repeat('ivy_strip_'+str(code),lambda b:vine(b,code,False),
                                    x,-1.039 if j==0 else -.93,4.06*k,.73 if j else .53)
                if k==3+j:
                    tip.scale.z = .46+.108*code
                    tip.scale.x *= .69
    center.box('slate', 0, 3.85, 24.45, w+.16, 9.97, .32)
    center.box('basalt', 0, 3.85, 24.76, w+.81, 10.61, .63)
    center.box('steel', 0, 3.85, 25.4, w+1.09, 10.96, .11)


def north(g, row):
    # Seven stacked office rows sit above a double-height portico and a
    # perforated screen. Keep the court visible through the central void.
    base, step = 12.91, 3.7
    top = base+7*step
    plates(g, row, [0]+[base+step*i for i in range(8)])
    coping(g, row, top, 2.06, 'ashlar')
    services(g, row, top, 2)
    for rank, (f, w, exterior) in enumerate(fronts(g, row)):
        side = axis(f, row['yaw'])
        if side in (0, 2):
            mid = w*.5
            # Structural bays frame the rectangular passage at the south axis.
            for s in (-1, 1):
                for d in (4.37, 12.67, 21.19, 29.62):
                    f.box('agate', mid+s*d, 1.49, 0, .91, 2.29, 11.72)
                fw = mid-12.61
                for j in range(9):
                    pitch = fw/9
                    x = mid+s*(12.61+pitch*(j+.5))
                    bay(f, x, 0, pitch, 10.59, j+rank, 'agate', .577, .073, .117, .76,
                        frame='steel', glass='glass_silver', count=1)
                    f.box('aluminium', x, .48, 4.61, pitch*.61, .28, .093)
                pitch = (mid-2.24-2.725-1.19)/8
                for j in range(8):
                    x = mid+s*(3.915+(j+.5)*pitch)
                    for k in range(7):
                        code = (j*7+k*3+rank+j*k)%6
                        z = base+step*k
                        bay(f, x, z, pitch, step, code, 'agate', .681,
                            .248, .12, .573, count=3, glass=GLASS[code], inside=(k == 0 and j%3 == 2))
                        # Deep-set blind tracks and ashlar joints at each bay.
                        lines(f, x, -.013, z+.031, pitch, .88, 3, 1, 'ash')
                        for edge in (-1, 1):
                            f.box('basalt', x+pitch*.337*edge, .296, z+.92, .093, .55, 2.34)
                    f.box('limestone', x, -.79, top-1.04, .26, 2.11, 1.64)
                for level in range(7):
                    bay(f, mid+s*3.32, base+level*step, 1.19, step,
                        rank+level, 'agate', .668, .24, .12, .48, count=1)
            for k in range(7):
                bay(f, mid, base+k*step, 5.45, step, k+rank, 'agate',
                    .72, .248, .12, .57, count=4)
            f.box('agate', 1.11, .24, base, 2.24, .58, top-base)
            f.box('agate', w-1.11, .24, base, 2.24, .58, top-base)
            f.box('agate', mid, .76, 10.34, w, 2.48, 1.16)
            # A narrow red grille separates the two main masses.
            f.box('darkmetal', mid, .49, 11.41, w-.39, .29, 1.47)
            for i in range(120):
                f.box('brick', (i+.5)*w/120, .19, 11.56, .211, .26, 1.36)
            for z in (11.71, 12.27, 12.72):
                f.box('claret', mid, .12, z, w-.18, .22, .131)
            f.box('agate', mid, -.074, 12.88, w+.06, .97, .53)
            f.box('agate', mid, -.073, top-.42, w+.44, 1.27, 2.47)
            f.box('steel', mid, -.817, top+1.88, w+.51, 2.28, .27)
            lines(f, mid, -.72, top-.41, w, 2.22, 64, 2)
        else:
            for i in range(5):
                pitch = w/5
                bay(f, pitch*(i+.5), 0, pitch, 10.48, i, 'agate', .38, .061, .096, .43)
                f.box('agate', pitch*(i+.5), .25, 10.41, pitch, .58, top-10.41)
                lines(f, pitch*(i+.5), -.061, 10.45, pitch, top-10.49, 4, 28, 'ash')
            glazing(f, w*.5, -.13, 10.41, 1.34, top-10.46, 'glass_sage')
            for z in range(8):
                f.box('steel', w*.5, -.29, 10.76+step*z, 1.37, .14, .113)
