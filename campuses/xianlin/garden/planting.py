"""Layered planting and a rockery using the common nursery, March to autumn proxies."""
from math import cos, sin, tau

import numpy as np
import shapely as sh

from banks import PLUM


def pierced(g, rng, centre, w, h, theta):
    """Asymmetric limestone with a real eye. The lower lobe enters the rock bed."""
    n, m = 13, 7
    x, y, z = centre
    c, s = cos(theta), sin(theta)
    vertices, faces = [], []
    phi = rng.uniform(0., tau)
    for i in range(n):
        a = tau*i/n
        a0 = .328+.028*sin(3*a+phi)
        r = .18+.045*cos(4*a-phi)
        for j in range(m):
            b = tau*j/m
            k = r*rng.uniform(.725, 1.22)
            u = w*((a0+k*cos(b))*cos(a)+.12*sin(a))
            v = w*(k*1.38*sin(b)+.065*cos(3*a-phi))
            height = h*(.43+(.342+k*cos(b))*sin(a)+.056*cos(2*a))
            vertices.append((x+c*u+s*v, y+s*u-c*v, z+height))
            p, q, r0, t = i*m+j, ((i+1)%n)*m+j, (i+1)%n*m+(j+1)%m, i*m+(j+1)%m
            faces.append((p, q, r0, t))
    mat = rng.choice(('stone_8f8b83', 'rock', 'stone_aaa299', 'rock_cool', 'stone_b7ae9f'))
    g.poly(str(mat), vertices, faces)


def rockwork(g, p, rng):
    """North of the weir, interlock rock toes with slivers of iris and sedge."""
    arc = p.shore
    for t in np.arange(0, arc.length, .369):
        # The clipped line can be a multi-line, so interpolate on the entire geometry.
        a = arc.interpolate(t)
        b = arc.interpolate(min(arc.length, t+.052))
        theta = np.arctan2(b.y-a.y, b.x-a.x)
        if p.built.distance(a)<.54 or (a.x<-12.1 and a.y>9.55):
            continue
        if a.y<-18. and rng.random()<.55:
            continue
        # Distance to the shoreline, positive towards land.
        uv = np.array([a.x, a.y])
        normal = np.array([-sin(theta), cos(theta)])
        if sh.contains_xy(p.pool, *(uv+.14*normal)):
            normal *= -1.
        x, y = uv+normal*rng.uniform(-.18, .328)
        w = rng.uniform(.652, 1.286)
        typ = f'boulder_{rng.integers(7)}'
        g.instance(typ, x, y, -.455, theta+rng.normal(0., .21), (w, w*1.21, 2.15))
        g.instance(typ, x, y, .29+rng.uniform(-.11, .139), theta-.378,
                   (w*.947, w, rng.uniform(.518, 1.096)))
        if rng.random()<.302:
            u, v = uv+.45*normal
            if p.path.distance(sh.Point(u, v))>.348:
                pierced(g, rng, (u, v, .32), rng.uniform(.503, 1.405), rng.uniform(.52, 1.335), theta)
        if rng.random()<.328:
            u, v = uv+.752*normal
            if sh.contains_xy(p.green, u, v) and not sh.contains_xy(p.no_roots, u, v):
                g.instance('iris', u, v, p.z(u, v), rng.random()*tau, rng.uniform(.68, 1.16))
    # Lumped stone gardens in the outside angle of the arcade and on the eastern approach.
    for u, v, radius, h in [(-20.14, 14.317, 3.4, 2.731), (-16., 16., 1.92, 1.572),
                            (14.017, 13.84, 1.621, 1.788), (17.314, 10.283, 2.046, 1.647),
                            (22.54, 4.369, 1.586, 1.235), (-16.97, -8.026, 1.39, 1.524),
                            (21.944, 1.64, 1.663, 1.219), (-12.297, -95.118, 1.547, 1.097),
                            (-22.163, -91.704, 2.485, 1.41)]:
        for _ in range(int(radius*6.7)):
            theta = rng.random()*tau
            length = radius*rng.random()**.61
            x, y = u+length*cos(theta), v+.766*length*sin(theta)
            if sh.contains_xy(p.no_roots, x, y):
                continue
            z = p.z(x, y)
            scale = rng.uniform(.62, 1.052)
            g.instance(f'boulder_{rng.integers(7)}', x, y, z+.081, theta,
                       (1.12*scale, 1.29*scale, 1.25*scale))
            if rng.random()<.613:
                pierced(g, rng, (x, y, z+.025), 1.012*scale, h*(1.16-.648*length/radius), theta)


def scatter(p, dst):
    rng = np.random.default_rng(36472)
    g = p.mesh()
    rockwork(g, p, rng)
    trunks = []

    def tree(x, y, kind, scale=1., high=False, alternate=False, separation=2.548):
        tag = 'tree_'+kind+('_high' if high else '_mid')+('2' if alternate else '')
        if not sh.contains_xy(p.green, x, y) or sh.contains_xy(p.no_roots, x, y):
            return
        if p.water_poly.contains(sh.Point(x, y)) and not sh.contains_xy(p.fill, x, y):
            return
        if any((x-u)**2+(y-v)**2<separation**2 for u, v in trunks):
            return
        trunks.append((x, y))
        g.instance(tag, x, y, p.z(x, y)-.055, rng.random()*tau, scale)

    # Shrub seams, mixed beds and naturally grouped drifts of low cover.
    # Deliberate breaks preserve views into each of the two garden pavilions.
    for u, v, width, depth, n in [
        (-24., -7., 1.8, 5.51, 49), (-15.59, -15.69, 3.11, 1.79, 36),
        (-1.95, -16.33, 4.9, 1.75, 62), (-26.885, 7.75, 2.2, 5.72, 76),
        (-19.416, 15.89, 3.09, 2.7, 58), (-8.313, 26.763, 3.8, 4.4, 48),
        (17.36, 9.868, 2.47, 1.873, 49), (23.12, 2.416, 1.021, 3.72, 44),
        (29.954, 16.94, 2.5, 5.19, 86), (30.84, 2.462, 2.6, 3.56, 58),
        (29.97, -16.42, 2.8, 6.687, 117), (7.74, -26.38, 2.63, 3.417, 43),
        (5.835, -40.21, 2.124, 7.89, 76), (-22.576, -85.96, 3.715, 4.47, 74),
        (-3.967, -88.15, 3.17, 8.16, 54)]:
        for x, y in rng.normal((u, v), (width, depth), (n, 2)):
            if not sh.contains_xy(p.green, x, y) or sh.contains_xy(p.no_roots, x, y):
                continue
            if sh.contains_xy(p.water_poly, x, y) and not sh.contains_xy(p.fill, x, y):
                continue
            kind = rng.choice(['hedge', 'low_green', 'shrub', 'grass_sward', 'shrub_gloss', 'tufts_green'])
            g.instance(str(kind), x, y, p.z(x, y)-.032, rng.random()*tau, rng.uniform(.707, 1.261))
    # Keep the reflective centre of the pond clear. The three willows are offsets
    # from the bridge and rear arcade, not random sprays over the water.
    tree(9.713, -16.256, 'willow', .889, True)
    tree(24.925, -10.47, 'willow', .912, True, True)
    tree(-20.63, 19.4, 'willow', .734, True)
    tree(27.17, 18.79, 'willow', 1., True, True)
    tree(27.262, -15.96, 'willow', .862)
    for i, y in enumerate(np.arange(-99.41, 31., 5.65)):
        x = 32.738+.0928*y+rng.uniform(-.52, .693)
        if 8.<y<15.2:
            continue
        tree(x, y, 'camphor', rng.uniform(.946, 1.114), y>-31. and i%3!=2, i%2==0, 3.572)
    tree(26.712, 3.768, 'camphor', .707, True, True)
    tree(25.872, -12.406, 'camphor', .811, True)
    tree(19.215, 21.416, 'camphor', .826, True)
    tree(9.219, 26.584, 'camphor', .789, True, True)
    tree(-4.456, 29.634, 'camphor', .772)
    tree(-23.385, -4.419, 'plum', .671, True)
    for j, (x, y, typ, size) in enumerate([
        (-28.92, -10.61, 'camphor', .958), (-26.885, -22.367, 'cedar', .504),
        (-21.171, -17.83, 'myrtle', .832), (-20.893, -10.71, 'plum', .64),
        (-15.407, -16.609, 'plum', .592), (-20.157, -5.741, 'myrtle', .681),
        (-23.415, 6.828, 'camphor', .644), (-28.54, 12.44, 'cedar', .716),
        (-25.157, 18.276, 'plum', .913), (-8.017, 24.263, 'myrtle', .772),
        (-20.494, 28.319, 'cedar', .784), (-28.178, 29.125, 'camphor', .889),
        (-8.572, 19.111, 'plum', .762), (1.731, 21.842, 'camphor', .732),
        (10.774, 31.116, 'camphor', .695), (21.993, 26.038, 'myrtle', .836),
        (27.61, 25.14, 'camphor', .855), (28.372, 4.116, 'plum', .772),
        (28.244, -.731, 'myrtle', .793), (22.894, 6.326, 'myrtle', .62),
        (-3.475, -14.624, 'myrtle', .619), (1.419, -17.314, 'cedar', .354),
        (6.443, -16.444, 'myrtle', .785), (11.113, -29.828, 'willow', .629),
        (8.329, -44.328, 'willow', .571), (8.18, -65.83, 'myrtle', .772),
        (23.22, -69.49, 'willow', .612), (20.312, -83.387, 'cedar', .719),
        (-25.611, -76.782, 'camphor', .81), (-18.626, -77.196, 'camphor', .889),
        (-8.227, -85.372, 'camphor', .714), (-25.094, -98.501, 'camphor', .731)]):
        tree(x, y, typ, size, high=(j%3==0))
    for i in range(134):
        x, y = rng.uniform([-29., -106.], [6., -73.])
        if (x-PLUM[0])**2+(y-PLUM[1])**2 < 5.314**2 or p.path.distance(sh.Point(x, y))<.718:
            continue
        tree(x, y, 'plum', rng.uniform(.498, .81), i%6==1, False, 3.315)
    for i in range(53):
        x, y = rng.uniform([-29., 20.21], [31., 33.])
        tree(x, y, 'plum' if i%3!=0 else 'myrtle', rng.uniform(.548, .905), i%8==5, False, 3.08)

    # Riparian buffer at the long canal. Use interspersed stone toes and moist
    # planting, with reflections and the principal flight path left unobscured.
    water = p.water_poly.difference(p.fill)
    shore = p.water_poly.boundary.intersection(sh.box(-7., -108.1, 29., -24.866)).intersection(p.green)
    for t in np.arange(0., shore.length, .615):
        a = shore.interpolate(t)
        if p.built.distance(a)<.526:
            continue
        side = -1 if a.x>19.9+.081*a.y else 1
        offset = rng.uniform(.121, .898)*side
        x, y = a.x+offset, a.y
        if not sh.contains_xy(water, x, y):
            continue
        ratio = sin(.459*y+.329*x)+.546*cos(.703*y-1.21*x)
        if ratio>-.47:
            g.instance('reed_sedge' if rng.random()<.918 else 'reed_plume', x, y,
                       -.115, rng.random()*tau, rng.uniform(.52, 1.23))
        if ratio<.31:
            g.instance(f'boulder_{rng.integers(7)}', a.x, a.y, .214,
                       rng.random()*tau, rng.uniform(.645, 1.234))
    for i in range(58):
        x, y = rng.uniform([10., -80.], [23., -19.])
        if not sh.contains_xy(water, x, y) or p.built.distance(sh.Point(x, y))<1.9:
            continue
        if water.boundary.distance(sh.Point(x, y))<3.552:
            for _ in range(3):
                g.instance('lotus_green' if rng.random()<.879 else 'lotus_bloom',
                           x+rng.normal(0., .427), y+rng.normal(0., .588), -.015,
                           rng.random()*tau, rng.uniform(.55, .965))
    # Understorey clusters around stones, shading the joints in the lawn, without
    # putting shrubs through the register of low masonry or the timber gallery.
    for x, y in rng.uniform([-32., -108.], [36., 36.], size=(765, 2)):
        if not sh.contains_xy(p.green, x, y) or sh.contains_xy(p.no_roots, x, y):
            continue
        if sh.contains_xy(water, x, y) or p.built.distance(sh.Point(x, y))<.54:
            continue
        typical = rng.choice(['shrub', 'shrub', 'shrub_gloss', 'shrub_gold', 'shrub_red', 'low_green'])
        for j in range(rng.integers(2, 6)):
            u, v = x+rng.normal(0., .55), y+rng.normal(0., .57)
            if not sh.contains_xy(p.green, u, v) or sh.contains_xy(p.no_roots, u, v):
                continue
            if sh.contains_xy(water, u, v):
                continue
            typ = typical if j<2 else ('grass_shade' if j==2 else 'tufts_green')
            g.instance(str(typ), u, v, p.z(u, v)-.04, rng.random()*tau,
                       rng.uniform(.573, 1.077) if j<2 else rng.uniform(.419, .765))
    # Sunlit red hedge between the Chemistry side walk and the stone edge.
    for y in np.arange(-67.48,-47.6,.473):
        x = 6.83-.32*np.cos(y)
        if sh.contains_xy(water, x,y) or p.built.distance(sh.Point(x,y))<.512 or abs(y+54.148)<1.45:
            continue
        g.instance('shrub_red' if rng.random()>.149 else 'shrub_gloss',
                   x, y, p.z(x,y)-.056, rng.random()*tau, rng.uniform(.749,1.04))
    for j, (x, y, z, scale, phi) in enumerate([
            (-5.967, 10.872, 1.14, .947, 1.373), (6.477, 10.689, 1.075, 1.184, .697),
            (7.37, 11.11, .946, .827, .874), (22.474, -3.384, .864, 1.065, .041),
            (21.732, -.618, .98, .726, 1.011), (-22.311, 19.23, 1.29, .995, 2.203)]):
        for k in range(3):
            g.instance('boulder_'+str((j+k)%7), x-.51+.4*k, y+.1*(1-k), z-.4,
                       .827*k, (1.27, 1.338, 1.157))
        pruned_pine(g, rng, (x, y, z-.223), scale, phi)
    for i,(x,y,size) in enumerate([(-24.7,-83.48,1.335),(-20.11,-81.12,1.13),
                                   (-22.715,-94.755,1.212),(-3.16,-94.26,1.249),(-2.43,-82.8,1.027)]):
        myrtle(g,x,y,p.z(x,y),size,62831+i)
    return g.save(dst, 'Xiangxuehai_plants', 'Garden',
                  note='Sculpted limestone and nursery references. Planting is interpretive.')


def pruned_pine(g, rng, spot, size, facing):
    """Low trained trees either side of the stone balustrade in the April images.

    Tapered trunk segments support six lateral tiers. The tufts use short crossed
    needle sprays rather than the campus nursery's tall conical conifers.
    """
    ex = np.asarray([cos(facing), sin(facing), 0.])
    ey = np.asarray([-sin(facing), cos(facing), 0.])
    ez = np.array([0., 0., 1.])

    def pos(u, v, z):
        return np.array(spot)+size*(u*ex+v*ey+z*ez)

    knots = [(0., 0., -.162), (.092, -.12, .368), (.15, .037, .705),
             (-.28, .179, .857), (-.361, .162, 1.074), (-.041, .055, 1.333),
             (-.133, -.137, 1.51), (.122, .118, 1.652), (.221, .116, 1.887)]
    trunk = [pos(*p) for p in knots]
    for j, (p, q) in enumerate(zip(trunk, trunk[1:])):
        g.tube('willow_bark', p, q, size*(.085-j*.0083), size*(.08-j*.0083), 7)
    sprays = [[] for _ in range(3)]
    for i in range(6):
        theta = i*2.81+.38
        p0 = trunk[i+2]
        arm = np.array([cos(theta), sin(theta), 0.])
        n = size*(1.056-.119*i)*arm
        a = p0+.346*n+.094*ez
        b = a+.421*n+.165*ez
        g.tube('willow_bark', p0, a, size*(.058-.00461*i), size*.043, 7)
        g.tube('twig', a, b, .039*size, .023*size, 6)
        for k in range(9):
            ang = theta+(k-4)*.58
            v = np.array([cos(ang), sin(ang), 0.])
            p = b+size*((.417-.027*i)*v+ez*(.144+.118*rng.random()))
            g.tube('twig', b, p, size*.014, size*.006, 5)
            # Each of the buds has an upright lip. Uneven lengths soften
            # the skyline and avoid a row of identical cones.
            for m in range(5):
                q = p+size*rng.normal([0., 0., .04], [.098, .107, .057])
                whorl = rng.uniform(0., tau)
                for j in range(8):
                    phi = whorl+j*tau/8
                    u = np.asarray([cos(phi), sin(phi), 0.])
                    left = np.asarray([-u[1], u[0], 0.])
                    tip = q+size*(u*rng.uniform(.068, .172)+ez*rng.uniform(.057, .211))
                    heel = q-size*ez*.04
                    tint = (i+k+m+j//2)%3
                    sprays[tint].append([heel-size*.035*left, heel+size*.035*left, tip])
    for tag, tri in zip(['leaf_41532c', 'leaf_586533', 'leaf_798834'], sprays):
        g.batch(tag, np.array(tri).reshape(-1, 3), np.arange(3*len(tri)).reshape(-1, 3))


def myrtle(g, x, y, z, scale, seed):
    """A few pale panicles above the lower dark-leaved orchard, summer to autumn."""
    rng = np.random.default_rng(seed)
    base = np.array([x, y, z-.089])
    up = np.array([.0,.0,1.])
    batches = [[] for _ in range(4)]
    t0 = rng.uniform(0.,tau)
    for i in range(6):
        a = t0+i*2.41
        outward = np.array([cos(a),sin(a),.0])
        side = np.array([-sin(a),cos(a),.0])
        c0 = base+.11*outward
        c1 = c0+scale*(.86*up+.241*outward-.164*side)
        c2 = c1+scale*(.971*up+.144*outward+.173*side)
        c3 = c2+scale*((.779+.083*i)*up+.281*outward-.011*side)
        for j,(p,q,r) in enumerate([(c0,c1,.079),(c1,c2,.055),(c2,c3,.041)]):
            g.tube('bark',p,q,r*scale,r*.742*scale,7)
        for u in [-1.,.0,1.]:
            twig = c3+scale*((.296+.129*rng.random())*up+.378*outward+u*.517*side)
            g.tube('twig',c3,twig,.029*scale,.014*scale,6)
            for j in range(32):
                v = twig+scale*(rng.uniform(-.528,.497)*outward+rng.uniform(-.384,.379)*side+
                                rng.uniform(-.153,.507)*up)
                t = rng.random()*tau
                w = scale*.103*np.array([cos(t),sin(t),rng.uniform(.32,.917)])
                l = scale*.064*np.array([-sin(t),cos(t),.0])
                batches[j%3].append([v-w,v+l,v+w])
                batches[j%3].append([v-w,v+w,v-l])
                if j in (0, 11, 19) and u!=0:
                    root = v+.283*scale*up
                    g.tube('twig',v,root,.009,.004,4)
                    for k in range(14):
                        angle = t+k*2.91
                        centre = root+scale*((k*.019-.106)*up+.062*np.array([cos(angle),sin(angle),.0]))
                        batches[3].append([centre-.37*w, centre+.571*l, centre+.371*w])
                        batches[3].append([centre-.37*w, centre+.371*w, centre-.622*l])
    for mat,tri in zip(['leaf_556733','leaf_848447','leaf_435728','petal_e7c3cf'],batches):
        g.batch(mat,np.asarray(tri).reshape(-1,3),np.arange(len(tri)*3).reshape(-1,3))
