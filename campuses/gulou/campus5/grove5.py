"""Gulou 05. Autumn growth, architectural topiary and orchard floor in metres."""
from collections import Counter
from math import cos, hypot, sin, sqrt, tau
from pathlib import Path
from random import Random
import sys

import bpy
from mathutils import Vector
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'campus3'))
from grove import Parts, UP, finish, floor, frame, uv0


def paint(label, tones, kind='blade'):
    palette = {}
    for i, tone in enumerate(tones.split()):
        m = bpy.data.materials.new(f'gulou_mat_grove5_{label}_{i}_05')
        finish(m, kind, tone)
        palette[i] = m
    return palette


def offset(a, r, z):
    return Vector((cos(a)*r, sin(a)*r, z))


def north(x, y):
    return x*.98743+y*.15805, y*.98743-x*.15805


def aisle(x, y):
    x += 30.3599
    y += 342.8585
    return x*cos(.112)+y*sin(.112), y*cos(.112)-x*sin(.112)


def precinct(x, y, assets):
    """Distance to each asset's oriented footprint envelope, positive outside."""
    best = 1000
    name = None
    for label, (a, b, yaw, w, h) in assets:
        u = abs((x-a)*cos(yaw)+(y-b)*sin(yaw))-w/2
        v = abs((y-b)*cos(yaw)-(x-a)*sin(yaw))-h/2
        d = max(u, v)
        if d < best:
            best, name = d, label
    return best, name


def growth(source, index, avenue):
    """Deform continuous branch scaffolds and all their leaves together."""
    mesh = source.copy()
    species = source.name.removeprefix('gulou_veg_grove4_').removeprefix('gulou_veg_crown_')
    tag = 'avenue' if avenue else 'garden'
    mesh.name = f'gulou_veg_grove5_tree_{species}_{tag}_{index}'
    coords = np.empty((len(mesh.vertices), 3), np.float32)
    mesh.vertices.foreach_get('co', coords.ravel())
    x, y, z = coords.T.copy()
    t = np.clip((z-1.9)/5.8, 0, 1)
    reach = t*t*(3-2*t)
    lean = np.maximum(0, z-.25)
    phase = index*2.13+.7
    crown = np.arctan2(y, x)
    wave = np.sin(crown*2+phase+.52*z)*.096+np.sin(crown*4-phase)*.046
    gain = (.83 if avenue else .20) if species != 'cedar' else (.41 if avenue else .095)
    spread = 1+reach*(gain+wave)
    roll = reach*.27*np.cos(phase+.55*z)
    coords[:, 0] = spread*(x*np.cos(roll)-y*np.sin(roll)) + lean*.093*cos(phase)
    coords[:, 1] = spread*(y*np.cos(roll)+x*np.sin(roll)) + lean*.092*sin(phase)
    coords[:, 2] += reach*(x*.103*cos(phase)+y*.086*sin(phase))
    if avenue:
        # Raise the main forks above pedestrians. Keep root positions intact.
        coords[:, 2] += np.clip((z-1.)/2.2, 0, 1)*1.05
    mesh.vertices.foreach_set('co', coords.ravel())
    mesh.update()
    return mesh


def crowns(scene, assets):
    pools = {}
    counts = Counter()
    roots = []
    around = Counter()
    for ob in sorted(scene.objects, key=lambda o: o.name):
        if not ob.name.startswith(('gulou_veg_tree_', 'gulou_veg_canopy_')):
            continue
        x, y = ob.location[:2]
        d, label = precinct(x, y, assets)
        u, v = aisle(x, y)
        avenue = abs(u) < 12 and 7 < v < 104
        roots.append((x, y, d, label, avenue))
        detailed = ob.data.name.startswith('gulou_veg_grove4_')
        if not detailed and d > 16 and not avenue:
            continue
        if d < 16:
            around[label] += 1
        variant = int(ob.name.split('_')[-1]) % 2
        key = (ob.data, variant, avenue)
        if key not in pools:
            pools[key] = growth(*key)
        ob.data = pools[key]
        counts['avenue' if avenue else 'garden' if detailed else 'precinct'] += 1
    return roots, dict(instances=dict(counts), prototypes=len(pools), near_buildings=dict(around),
                       unique_triangles=sum(len(m.loop_triangles) for m in pools.values()))


SWATCHES = {
    'yew': '112b19 234424 355827 537932 82943a',
    'azalea': '233719 42542a 5b712b 7a8836 a5ad43',
    'maple': '4f1916 7d211a 98301a ba421c d66c29',
    'glossy': '102a24 234932 396638 607f3f 8f9e4b',
}


def bush(label):
    """Clipped spheres near the steps, looser sprays and red tips elsewhere."""
    clipped = label == 'yew'
    rng = Random(401+list(SWATCHES).index(label))
    u = rng.uniform
    palette = paint('leaf_'+label, SWATCHES[label])
    palette[5] = paint('twig_'+label, '423423', 'bark')[0]
    g = Parts()
    for j in range(15):
        a = j*2.39996
        root = offset(a, .096, -.095)
        mid = offset(a, u(.22, .37), u(.37, .63))
        g.rod(5, root, mid, .029, .42, 4)
        for k in range(5):
            angle = a+u(-.47, .47)
            tip = offset(angle, u(.46, .68), u(.48, 1.08))
            g.rod(5, mid, tip, .011, .27, 3)
    n = 1740 if clipped else 1080
    for i in range(n):
        t = u(-.83, 1)
        a = i*2.39996
        r = u(.71, .824) if clipped else u(.52, .93)
        if not clipped:
            r *= .94+.14*sin(4*a-2*t)+.07*cos(7*a)
        center = offset(a, r*sqrt(1-t*t), .71+.765*t)
        if label == 'maple':
            center.z += .13*sin(a*3)+.28
        z = u(.013, .11)
        length = u(.079, .167) if clipped else u(.105, .245)
        a += u(-1.21, 1.21)
        stem = offset(a, length, z)
        side = offset(a+tau/4, length*u(.23, .52), u(-.039, .026))
        tint = min(4, max(0, int(1.64+1.36*t)+rng.choice((-1, 0, 1, 1, 2))))
        b = center
        tip = b+stem
        if label == 'maple':
            g.face(tint, (b, b+stem*.4-side*1.5, b+stem*.48-side*.42,
                          tip-UP*.033, b+stem*.45+side*.53, b+stem*.39+side*1.5))
        else:
            g.face(tint, (b, b+stem*.47-side, tip-UP*.02, b+stem*.5+side))
    mesh = g.mesh('gulou_veg_grove5_hedge_'+label, palette)
    uv0(mesh)
    return mesh


def border_grass():
    """Arched straps of mondo-like groundcover under the avenue trees."""
    g = Parts()
    rng = Random(1910)
    u = rng.uniform
    for cluster in range(9):
        b = offset(cluster*2.4, u(.06, .42), -.04)
        for j in range(19):
            a = j*2.4+cluster
            d = offset(a, u(.09, .31), 0)
            h = u(.16, .39)
            side = offset(a+tau/4, u(.009, .017), 0)
            m = b+d*.26+UP*h*.7
            n = b+d*.59+UP*h
            tip = b+d+UP*h*u(.45, .98)
            k = rng.randrange(5)
            g.add(k, (b-side, b+side, m-side, m+side, n-side*.67, n+side*.67, tip),
                  [(0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 6)])
    mesh = g.mesh('gulou_veg_grove5_mondo', paint('leaf_mondo', '1d371b 314b1e 486026 5f7639 7a883c'))
    uv0(mesh)
    return mesh


def understory(scene, ground, assets, roots, lamps):
    proto = {name: bush(name) for name in SWATCHES}
    proto['mondo'] = border_grass()
    rng = Random(1915)
    u = rng.uniform
    placed = []
    counts = Counter()
    spread = Counter()
    stair = []

    def plant(x, y, name, size, *, steps=False):
        point, kind = ground(x, y)
        if kind not in ('lawn', 'green'):
            return False
        a, b = north(x, y)
        if not steps and abs(a) < 26 and -45 < b < -16:
            return False
        d, building = precinct(x, y, assets)
        radius = (.49 if name == 'mondo' else .86)*size
        if d < radius+.55:
            return False
        if any(hypot(x-lx, y-ly) < radius+.27 for lx, ly, *_ in lamps):
            return False
        if any(hypot(x-lx, y-ly) < .81*(radius+r) for lx, ly, r in placed):
            return False
        if any(hypot(x-lx, y-ly) < radius+.18 for lx, ly, *_ in roots):
            return False
        # Sample the sloped lawn footprint, without placing across kerbs.
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q, k = ground(x+.73*radius*dx, y+.73*radius*dy)
            if k not in ('green', 'lawn') or abs(q.z-point.z) > .135:
                return False
        ob = bpy.data.objects.new(f'gulou_veg_05_{name}_{counts[name]:03d}', proto[name])
        scene.collection.objects.link(ob)
        ob.location = point
        ob.rotation_euler.z = u(0, tau)
        ob.scale = (size, size*u(.91, 1.08), size*u(.89, 1.13))
        placed.append((x, y, radius))
        counts[name] += 1
        if steps:
            stair.append(dict(name=ob.name, u=a, v=b, z=point.z, size=size))
        if d < 18:
            spread[building] += 1
        return True

    for a, b, size in ((-4.36, -24.74, .89), (1.42, -24.74, .86), (-5.85, -24.58, .98),
                       (2.88, -24.58, .97), (-4.27, -26.19, .74), (1.52, -26.19, .77)):
        plant(*frame(a, b), 'yew', size, steps=True)
    # Keep the avenue sightline clear. Low clumps sit on either side.
    for side in (-1, 1):
        for j in range(102):
            a = side*u(3.45, 6.9)
            b = u(10, 53)
            label = 'mondo' if j % 4 else 'glossy'
            plant(*frame(a, b, True), label, u(.47, .78))
    for x, y, d, building, avenue in roots:
        if not avenue and (d > 17 or d < 1.2):
            continue
        if abs(north(x, y)[0]) < 8 and -105 < north(x, y)[1] < -12:
            continue
        label = rng.choice(('azalea', 'glossy', 'maple', 'glossy'))
        for j in range(5):
            a = u(0, tau)
            r = u(.89, 2.04)
            px, py = x+r*cos(a), y+r*sin(a)
            if avenue and abs(aisle(px, py)[0]) < 3.35:
                continue
            if plant(px, py, label, u(.5, .93)):
                break
        if rng.random() < .58:
            for j in range(3):
                a = u(0, tau)
                if plant(x+1.33*cos(a), y+1.33*sin(a), 'mondo', u(.5, 1.14)):
                    break
    return dict(by_type=dict(counts), near_buildings=dict(spread), stair=stair,
                unique_triangles=sum(len(m.loop_triangles) for m in proto.values()))


def drift(ground, roots):
    """Irregular windrows of curled ginkgo fans and narrow bronze leaves."""
    rng = Random(1908)
    u = rng.uniform
    g = Parts()
    colours = paint('fallen', '90501c bc791f d69326 d8a536 efbb42 9e4021 735122', 'sprig')
    occupied = set()
    count = Counter()
    for x, y, d, building, avenue in roots:
        a, b = north(x, y)
        near = abs(a) < 33 and -108 < b < -12
        if not avenue and not near and d > 12:
            continue
        for j in range(15 if avenue else 5):
            angle = u(0, tau)
            r = u(1.15, 7.15 if avenue else 4.3)
            cx, cy = x+r*cos(angle), y+r*sin(angle)
            for _ in range(rng.randrange(3, 9)):
                px, py = cx+u(-.84, .84), cy+u(-.51, .51)
                cell = round(10*px), round(10*py)
                if cell in occupied:
                    continue
                a, b = north(px, py)
                if abs(a) < 26 and -45 < b < -16:
                    continue
                p, kind = ground(px, py)
                if kind not in ('green', 'walk', 'lawn', 'asphalt', 'rim'):
                    continue
                if kind in ('green', 'lawn') and rng.random() < .53:
                    continue
                occupied.add(cell)
                p.z += .005
                turn = angle+u(-1.7, 1.7)
                length = u(.049, .124)
                tip = offset(turn, length, u(.006, .019))
                edge = offset(turn+tau/4, length*u(.43, .68), 0)
                k = rng.randrange(7)
                if k in (1, 2, 3, 4):
                    g.face(k, (p, p+tip*.58-edge, p+tip*.91-edge*.61,
                               p+tip-edge*.14, p+tip*.72, p+tip+edge*.19,
                               p+tip*.89+edge*.69, p+tip*.48+edge))
                    g.face(k, (p-tip*.54, p+edge*.05, p-edge*.05))
                else:
                    g.face(k, (p, p+tip*.42-edge*.56, p+tip+UP*.009, p+tip*.48+edge*.62))
                count[kind] += 1
    ob = g.emit('gulou_veg_grove5_fallen', colours)
    uv0(ob.data)
    return dict(leaves=sum(count.values()), by_surface=dict(count),
                triangles=len(ob.data.loop_triangles))


def apply(scene, raw):
    """Run once on a 04 scene after the new terrain and steps are in place."""
    if scene.get('grove5'):
        raise ValueError('Planting 05 already present')
    ground = floor(raw)
    assets = [(k['asset'], k['frame']) for k in raw['buildings'] if k['asset']]
    roots, trees = crowns(scene, assets)
    shrubs = understory(scene, ground, assets, roots, raw['lamps'])
    leaves = drift(ground, roots)
    scene['grove5'] = True
    bpy.context.view_layer.update()
    return dict(crowns=trees, understory=shrubs, drift=leaves,
                wind={'grove5_tree_': 1, 'grove5_hedge_': 3, 'other_new': 0})
