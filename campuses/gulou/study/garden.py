"""Early autumn, south court of the North Building. Render-only planting study.

Tree and lawn positions follow the proportions of the archival aerial view.
They are illustrative. No photographs or external plant assets are embedded.
All foliage is intentional two-sided sheet geometry, never a collision surface.
"""
import random
from math import cos, sin, tau

import bpy
from mathutils import Vector, noise


def finish(name, swatch, mottled=None):
    """sRGB swatches, with optional variation in metres for ground surfaces."""
    def color(hex_rgb):
        return tuple((v/255)**2.2 for v in bytes.fromhex(hex_rgb)) + (1.0,)

    mat = bpy.data.materials.new('Garden_' + name)
    mat.diffuse_color = color(swatch)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bs = nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = color(swatch)
    bs.inputs['Roughness'].default_value = .86
    bs.inputs['Specular IOR Level'].default_value = .17
    if mottled:
        tex = nodes.new('ShaderNodeTexCoord')
        tex.location = (-970, 100)

        def field(scale, y):
            node = nodes.new('ShaderNodeTexNoise')
            node.location = (-740, y)
            node.inputs['Scale'].default_value = scale
            node.inputs['Detail'].default_value = 6.
            node.inputs['Roughness'].default_value = .68
            links.new(tex.outputs['Object'], node.inputs['Vector'])
            return node.outputs['Fac']

        macro = field(.145, 200)
        grain = field(27, -140)
        overlay = nodes.new('ShaderNodeMixRGB')
        overlay.location = (-520, 140)
        overlay.inputs[0].default_value = .48
        links.new(macro, overlay.inputs[1])
        links.new(grain, overlay.inputs[2])
        ramp = nodes.new('ShaderNodeValToRGB')
        ramp.location = (-310, 180)
        a, b = ramp.color_ramp.elements
        a.position, b.position = .36, .66
        a.color, b.color = color(mottled[0]), color(mottled[1])
        ramp.color_ramp.elements.new(.51).color = color(swatch)
        links.new(overlay.outputs[0], ramp.inputs[0])
        links.new(ramp.outputs[0], bs.inputs['Base Color'])
        bump = nodes.new('ShaderNodeBump')
        bump.location = (-280, -120)
        bump.inputs['Distance'].default_value = .035
        bump.inputs['Strength'].default_value = .42
        links.new(grain, bump.inputs['Height'])
        links.new(bump.outputs[0], bs.inputs['Normal'])
    return mat


class Part:
    """Build only one data block per independently placed botanical element."""
    def __init__(self):
        self.v, self.f, self.indices = [], [], []

    def add(self, material, points, faces):
        index = len(self.v)
        self.v.extend(points)
        for face in faces:
            self.f.append(tuple(index + k for k in face))
            self.indices.append(material)

    def rod(self, a, b, radius, taper=.7, n=5):
        axis = (b-a).normalized()
        u = axis.orthogonal().normalized()
        v = axis.cross(u)
        ring = [radius*(u*cos(tau*i/n) + v*sin(tau*i/n)) for i in range(n)]
        self.add(0, [a+r for r in ring] + [b+r*taper for r in ring],
                 [(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)] +
                 [tuple(reversed(range(n))), tuple(range(n,2*n))])

    def mesh(self, name, materials):
        me = bpy.data.meshes.new('Garden_' + name)
        me.from_pydata(self.v, [], self.f)
        for mat in materials:
            me.materials.append(mat)
        me.polygons.foreach_set('material_index', self.indices)
        me.update()
        return me


def place(name, mesh, point=(0,0,0), angle=0, scale=1):
    obj = bpy.data.objects.new('Garden_' + name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = point
    obj.rotation_euler.z = angle
    obj.scale = (scale,)*3


def courtyard(rng):
    turf = finish('Grass', '77904e', ('405f37', 'b6a861'))
    curb = finish('Edging', 'c0b9a9')
    flags = [finish('Paver_%d' % i, shade, ('8f887a', 'ded3c4'))
             for i, shade in enumerate(('b7af9f','bfb5a5','b0ab9d'))]
    bed = Part()

    def panel(slot, west, east, south, north, z):
        bed.add(slot, [(west,south,z), (east,south,z), (east,north,z), (west,north,z)],
                [(0,1,2,3)])

    panel(0, -300, 300, -270, 260, -.026)
    # Two cross paths and a broad central walk, with lighter edge stones.
    def walk(x0, x1, y0, y1, nx, ny, z=-.004):
        panel(1, x0, x1, y0, y1, z-.005)
        dx, dy = (x1-x0)/nx, (y1-y0)/ny
        for i in range(nx):
            for j in range(ny):
                x, y = x0+dx*i, y0+dy*j
                panel(rng.randrange(2,5), x+.008, x+dx-.008, y+.008, y+dy-.008, z)
        if nx > ny:
            for y in (y0, y1):
                panel(1, x0, x1, y-.085, y+.085, z+.002)
        else:
            for x in (x0, x1):
                panel(1, x-.085, x+.085, y0, y1, z+.002)

    walk(-1.55, 1.55, -138, -11.7, 4, 130)
    for s in (-1,1):
        lo, hi = sorted((1.55*s, 32.6*s))
        walk(lo, hi, -38.8, -36.2, 35, 3)
        walk(lo, hi, -51.5, -49.1, 35, 3)
        walk(34.1*s-1.5, 34.1*s+1.5, -62, -9.6, 4, 58)
    walk(-35.6,35.6,-16.4,-13.1,78,4,.001)
    walk(-96,96,-66,-62,164,4,.001)
    # The entry apron and service paths sit under the first stone riser.
    panel(2, -3.35, 3.35, -15.1, -11.6, .005)
    for s in (-1,1):
        panel(2, 34*s-1.74, 34*s+1.74, -13.1, 13, -.005)
    place('Court', bed.mesh('Court', [turf, curb, *flags]))

    # Patchy meadow along the walk, most visible near the lawn camera.
    blades = Part()
    for _ in range(6400):
        x = rng.choice((-1, 1))*(1.68+10*rng.random()**3)
        y = rng.uniform(-58, -21)
        if -39 < y < -36 or -51.7 < y < -48.9:
            continue
        for _ in range(3):
            u, v = x+rng.uniform(-.045,.045), y+rng.uniform(-.045,.045)
            blades.add(rng.randrange(3), [(u-.008,v,-.028),(u+.008,v,-.028),
                       (u+rng.uniform(-.055,.055),v+.018,rng.uniform(.02,.09))], [(0,1,2)])
    mats = [finish('Tuft_%d'%i, shade) for i, shade in enumerate(('99ad52','627636','b3ad63'))]
    place('Verge', blades.mesh('Verge', mats))


def avenue(rng):
    """Variations from four branching trees, shared as linked mesh instances."""
    bark = finish('Bark', '5a4737')
    palette = [bark] + [finish('Canopy_%d'%i, rgb) for i, rgb in enumerate(
        ('214734','365b39','477141','607b40','829343','a39849','809950','a26033'))]

    def hedge():
        # Rows of low shrubs along the front, below the first-course windows.
        t = Part()
        for j in range(14):
            x = rng.uniform(-.78,.78)
            y = rng.uniform(-.42,.42)
            stem = Vector((x,y,-.03))
            end = Vector((x,y,rng.uniform(.42,.81)))
            t.rod(stem,end,.034)
            for _ in range(85):
                u = rng.uniform(0,tau)
                r = rng.uniform(.02,.36)
                p = end + Vector((r*cos(u),r*sin(u),rng.uniform(-.23,.21)))
                along = Vector((.122*cos(u),.122*sin(u),rng.uniform(-.11,.14)))
                side = Vector((-.078*sin(u),.078*cos(u),.021))
                t.add(rng.choice((1,2,2,3,3,4)), (p-along,p-side,p+along,p+side), [(0,1,2,3)])
        return t.mesh('LowShrub', palette)

    def tree(index):
        t = Part()
        def reach(p, a, dist, up):
            return p + Vector((dist*cos(a),dist*sin(a),up))

        stem = Vector((0,0,-.04))
        for i in range(5):
            q = reach(stem, rng.uniform(0,tau), rng.uniform(.06,.17), .65)
            t.rod(stem,q,.225-.021*i,.94,10)
            stem = q
        # Staggered leaders carry successively finer radial branches.
        for i in range(8):
            a = i*2.4 + rng.uniform(-.24,.24)
            tip = i >= 6
            offset = .55 if tip else rng.uniform(1.2,2.12)
            height = rng.uniform(3.9,4.65) if tip else rng.uniform(1.33,3.3)
            elbow = reach(stem, a+.2, offset*.38, height*.58)
            end = reach(stem, a, offset, height)
            t.rod(stem,elbow,.105,.76,7)
            t.rod(elbow,end,.079,.44,6)
            for j in range(6):
                b = a+j*2.4
                p = elbow.lerp(end, rng.uniform(.56,1))
                crown = reach(p,b,rng.uniform(.56,1.25),rng.uniform(-.25,.94))
                t.rod(p,crown,.038,.37)
                for k in range(6):
                    c = b+k*2.4
                    twig = reach(crown,c,rng.uniform(.45,.85),rng.uniform(-.4,.64))
                    t.rod(crown,twig,.016,.25,4)
                    base = rng.choice((1,2,2,2,3,3,4,4,5)) if index<3 else rng.choice((3,4,4,5,6))
                    for _ in range(5):
                        d = rng.uniform(0,tau)
                        start = reach(twig,d,rng.uniform(.02,.31),rng.uniform(-.25,.25))
                        for j in range(10):
                            theta = j*2.4 + d
                            off = rng.uniform(.03,.29)
                            center = reach(start,theta,off,rng.uniform(-.14,.15))
                            # A folded, two-sided leaf. Different planes catch light.
                            e = rng.uniform(.105,.184)
                            u = Vector((e*cos(theta),e*sin(theta),rng.uniform(-.125,.093)))
                            v = Vector((-e*sin(theta)*.57,e*cos(theta)*.57,rng.uniform(-.06,.06)))
                            mat = min(7,max(1,base + rng.choice((-1,0,0,0,1))))
                            if index==3 and rng.random()<.1:
                                mat = 8
                            t.add(mat, (center-u, center-v, center+u, center+v+Vector((0,0,.052))),
                                  [(0,1,2),(0,2,3)])
        return t.mesh('Crown_%d'%index, palette)

    variants = [tree(i) for i in range(4)]
    locations = []
    for s in (-1,1):
        # Lower crowns preserve the line of sight to the entrance and tower.
        for x in (10.4,16.6,23.9,30.1):
            locations.append((s*x, -19+rng.uniform(-.8,.8), rng.uniform(.79,1.06)))
        for j in range(10):
            locations.append((s*rng.uniform(41,44), -51+j*8, rng.uniform(1.05,1.63)))
        for j in range(6):
            locations.append((s*(j*7.75+3), rng.uniform(16,20), rng.uniform(1.25,1.75)))
        # The south-east section of this inferred belt is lower planting,
        # leaving a view of the entrance across the lawn from the south-east.
        for j in range(5):
            x = j*6.76+6
            locations.append((s*x, rng.uniform(-59,-56), rng.uniform(.64,.78) if s>0 else rng.uniform(1.1,1.48)))
        for j in range(10):
            locations.append((s*rng.uniform(47,53), -52+j*9, rng.uniform(1.33,1.89)))
            locations.append((s*(j*7.75+3), rng.uniform(26,32), rng.uniform(1.32,2.02)))
    for i,(x,y,scale) in enumerate(locations):
        mesh, angle = rng.choice(variants), rng.uniform(0,tau)
        if 9<x<31 and y<-54:
            continue
        place('Tree_%02d'%i, mesh, (x,y,0), angle, scale)

    shrub = hedge()
    for s in (-1,1):
        for i in range(14):
            place('Hedge_%d_%02d'%(s,i), shrub,
                  (s*(7.27+1.73*i),-11.75,0),rng.uniform(-.13,.13),rng.uniform(.9,1.19))

    for i in range(8):
        place('Belt_%02d'%i, shrub,
              (10.8+i*2.57,rng.uniform(-58.6,-57.4),0),rng.uniform(-.2,.2),rng.uniform(1.35,1.84))


def creeper(rng):
    """Boston ivy. Multi-scale patches with a sparse fringe of climbing shoots."""
    palette = [finish('Vine', '584229')] + [
        finish('Ivy_%d'%i, shade) for i, shade in enumerate(
        ('37492c','556033','637335','828339','a09745','c59a43','9d4227','b54824','722d21'))]

    def sheet(name, project, left, right, low, high, keep, density, phase):
        ivy = Part()

        def leaf(x, z, d, size, tint):
            a = rng.uniform(-.74,.74)
            tilt = rng.uniform(.12,.74)
            fold = rng.uniform(.09,.38)
            co, si = size*cos(a), size*sin(a)
            def p(u,v,w=0):
                return project(x+co*u+si*v, z+si*u-co*v, d+size*(w+v*tilt))
            # The central vein and two pointed side lobes.
            ivy.add(tint, (p(0,-.75), p(.66,-.51), p(.98,.34), p(.39,.22),
                           p(.04,1.19,fold), p(-.39,.22), p(-.98,.34), p(-.66,-.51)),
                    [(0,3,2,1),(0,4,3),(0,5,4),(0,7,6,5)])

        def growth(x,z):
            return (noise.noise((x*.53,z*.34,phase)) +
                    .55*noise.noise((x*1.87,z*1.08,phase)) +
                    .32*noise.noise((x*3.64,z*3.11,phase)))

        def shade(x,z):
            heat = noise.noise((x*.39,z*.53,phase+23))
            heat += .51*noise.noise((x*1.81,z*1.78,phase+12))
            if heat>.49:
                return rng.choice((6,7,7,8,9))
            return min(6, max(1, int(3.2+3*heat + rng.uniform(-1.3,1.6))))

        for _ in range(int((right-left)*(high-low)*density)):
            x,z = rng.uniform(left,right),rng.uniform(low,high)
            value = growth(x,z)
            threshold = keep(x,z)
            if value < threshold:
                continue
            depth = .135+min(.21,.16*(value-threshold))
            # A dark, broad leaf under the brighter small leaves at the edge.
            size = rng.uniform(.071,.15)
            if rng.random()<.24:
                leaf(x,z,depth-.065,size*1.51,rng.choice((1,1,2,3)))
            leaf(x,z,depth+rng.uniform(-.036,.085),size,shade(x,z))

        # Sparse shoots continue over bare brick beyond the denser drifts.
        for _ in range(int((right-left)*7)):
            x = rng.uniform(left,right)
            z = rng.uniform(low,high)
            if growth(x,z)<keep(x,z):
                continue
            step = rng.choice((-.132,.132))
            start = Vector(project(x,z,.148))
            for i in range(rng.randrange(5,19)):
                x += rng.uniform(-.113,.113)
                z += step
                if not (left<x<right and low<z<high) or keep(x,z)>1:
                    break
                point = Vector(project(x,z,.148))
                ivy.rod(start,point,.01,.95,3)
                start = point
                leaf(x+(-1)**i*.045,z,.17,rng.uniform(.065,.115),shade(x,z))
        place(name, ivy.mesh(name, palette))

    def tower(x,z):
        u = abs(x)
        if z<9.64 and u<2.94:
            return 4
        if (12<z<14.4 or 17.6<z<20) and u<.7:
            return 4
        if 21.1<z<24.57 and u<2.77:
            return 4
        return -.45 + .095*sin(z*.8+x*.4) + max(0,2.1-z)*.38

    sheet('Ivy_Tower', lambda x,z,d: (x,-11.8425-d,z),
          -5.49,5.49,.55,24.67,tower,62,3.2)

    def side(x,z):
        # x is longitudinal distance north of the tower centre on each side.
        if x>-3 and z < 10.7 + 7.55*(1-(6.6-x)/11.2)**1.62:
            return 4
        return tower(x,z)

    for s in (-1,1):
        sheet('Ivy_Return_%d'%s, lambda x,z,d: (s*(5.2425+d),x-6.6,z),
              -5.50,5.24,.6,24.67,side,42,5.3+s)
    # Ivy trailing from the upper rail and past the ends of the balcony.
    def railing(x,z):
        return .19-.18*abs(x) + 1.4*max(0,21.26-z) + 1.7*max(0,z-22.16)
    sheet('Ivy_Balcony', lambda x,z,d: (x,-12.475-d*.61,z),
          -2.92,2.92,20.7,22.54,railing,69,22.6)
    windows = (6.68,9.06,11.44,13.82,16.20,18.58,20.96,23.34,26.24,28.24,30.24)

    def wing(x,z):
        if x < -30.91 and z < 1.22:
            return 4
        if (1.77<z<4.5 or 6.11<z<8.97) and min(abs(abs(x)-c) for c in windows)<.69:
            return 4
        return .15+.21*sin(x*1.63) + max(0,5-z)*.064 - max(0,z-7)*.141

    for s in (-1,1):
        left, right = sorted((5.24*s,32.22*s))
        sheet('Ivy_Wing_%d'%s, lambda x,z,d: (x,-9.6-d,z),
              left,right,.67,9.83,wing,42,9.7+s)


def build():
    """Link the entire removable landscape into the current collection."""
    courtyard(random.Random(202))
    avenue(random.Random(1902))
    creeper(random.Random(1919))
