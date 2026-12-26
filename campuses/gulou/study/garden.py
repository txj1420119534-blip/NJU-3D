"""Early autumn, south court of the North Building. Render-only planting study.

Tree and lawn positions follow the proportions of the archival aerial view.
They are illustrative. No photographs or external plant assets are embedded.
All foliage is intentional two-sided sheet geometry, never a collision surface.
"""
import random
from math import cos, sin, tau

import bpy
from mathutils import Vector, noise

from dimensions import DEPTH, TOWER, CY, SPAN, ENTRY_RUN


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
    turf = finish('Grass', '64833e', ('315430', 'a8a459'))
    curb = finish('Edging', '8f8d82')
    flags = [finish('Paver_%d' % i, shade, ('77776e', 'cfc9bd'))
             for i, shade in enumerate(('aaa496','b5afa2','9e998e'))]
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

    walk(-1.55, 1.55, -138, -14.9, 4, 152)
    for s in (-1,1):
        lo, hi = sorted((1.55*s, 32.6*s))
        walk(lo, hi, -38.8, -36.2, 35, 3)
        walk(lo, hi, -51.5, -49.1, 35, 3)
        walk(34.1*s-1.5, 34.1*s+1.5, -62, -DEPTH/2, 4, 58)
    walk(-35.6,35.6,-16.4,-13.1,78,4,.001)
    walk(-96,96,-66,-62,164,4,.001)
    # The entry apron and service paths sit under the first stone riser.
    landing = CY-TOWER/2
    walk(-3.35,3.35,landing-ENTRY_RUN-.6,landing,8,4,.005)
    for s in (-1,1):
        panel(2, 34*s-1.74, 34*s+1.74, -13.1, 13, -.005)
    place('Court', bed.mesh('Court', [turf, curb, *flags]))

    # Patchy meadow along the walk, most visible near the lawn camera.
    blades = Part()
    for _ in range(14800):
        x = rng.choice((-1, 1))*(1.68+10*rng.random()**3)
        y = rng.uniform(-58, -21)
        if -39 < y < -36 or -51.7 < y < -48.9:
            continue
        for _ in range(3):
            u, v = x+rng.uniform(-.045,.045), y+rng.uniform(-.045,.045)
            blades.add(rng.randrange(3), [(u-.008,v,-.028),(u+.008,v,-.028),
                       (u+rng.uniform(-.055,.055),v+.018,rng.uniform(.02,.09))], [(0,1,2)])
    mats = [finish('Tuft_%d'%i, shade) for i, shade in enumerate(('829d46','455f2d','919343'))]
    place('Verge', blades.mesh('Verge', mats))


def avenue(rng):
    """Broadleaf and evergreen silhouettes from shared botanical meshes."""
    bark = finish('Bark', '524137', ('2a2119','73644f'))
    palette = [bark] + [finish('Canopy_%d'%i, rgb) for i, rgb in enumerate(
        ('16361d','1e4329','2d5233','365e32','446d3c','607937','788d3c','8b4d29'))]

    # Thin foliage transmits a fraction of sunlight to the shaded side.
    for mat in palette[1:]:
        nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
        surface = nodes.get('Principled BSDF')
        surface.inputs['Roughness'].default_value = .59
        thin = nodes.new('ShaderNodeBsdfTranslucent')
        thin.location = (0,386)
        thin.inputs['Color'].default_value = mat.diffuse_color
        mix = nodes.new('ShaderNodeMixShader')
        mix.location = (290,286)
        mix.inputs[0].default_value = .18
        link(surface.outputs[0],mix.inputs[1])
        link(thin.outputs[0],mix.inputs[2])
        out = nodes.get('Material Output')
        out.location = (501,280)
        link(mix.outputs[0],out.inputs[0])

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
                # Each shoot carries a cluster of smaller, folded leaves.
                # Keep the planting stream independent from the blade shapes.
                slope = rng.uniform(-.11,.14)
                tint = rng.choice((1,2,2,3,3,4))
                if r>.22:
                    t.rod(end,p,.005,.35,3)
                for k in range(4):
                    a = u+k*2.40
                    long = Vector((.051*cos(a),.051*sin(a),.018+.36*slope))
                    wide = Vector((-.024*sin(a),.024*cos(a),.009))
                    origin = p+Vector((0,0,.039*k))
                    mid = origin+long
                    tip = origin+2.1*long+Vector((0,0,-.018))
                    t.add(tint+(k==3), (origin,mid-wide,tip,mid+wide+Vector((0,0,.018))),
                          [(0,1,2),(2,3,0)])
        return t.mesh('LowShrub', palette)

    def tree(index):
        """Bifurcating leaders, a shared root flare and outward leaf sprays."""
        # Each tree has a distinct habit. Keep the random stream independent
        # from the survey layout when adjusting the number of twigs.
        rng = random.Random(531+index)
        spread,level,tip,blade = (
            (1.14,1.79,7.40,.105), (.86,2.70,8.65,.132),
            (1.19,2.18,6.98,.12), (.76,1.47,8.14,.103),
            (1.03,1.03,6.27,.115), (.62,1.12,9.36,.122))[index]
        t = Part()
        def reach(p, a, dist, up):
            return p + Vector((dist*cos(a),dist*sin(a),up))

        def limb(p,q,radius,end_radius,sides=6):
            # A subtle change in direction where the limb bears weight.
            knee = reach(p.lerp(q,.47),rng.random()*tau,
                         (p-q).length*.084,rng.uniform(-.07,.11))
            r = .53*radius+.47*end_radius
            t.rod(p,knee,radius,r/radius,sides)
            t.rod(knee,q,r,end_radius/r,sides)
            return knee

        foot = Vector((0,0,-.064))
        base = Vector((.047,-.039,.39))
        t.rod(foot,base,.354,.61,12)
        for i in range(7):
            root = reach(foot,i*.9,rng.uniform(.48,.89),-.059)
            t.rod(base,root,rng.uniform(.093,.158),.51,7)
        joint = reach(base,rng.random()*tau,.14,level-base.z)
        limb(base,joint,.223,.168,10)
        trunk = reach(joint,rng.random()*tau,rng.uniform(.22,.68),.57*(tip-level))
        fork = limb(joint,trunk,.157,.069,9)

        # Stagger low lateral branches and near-vertical leaders. Place the
        # foliage along their twigs, with partial views into the darker core.
        for i in range(10):
            a = i*2.4 + rng.uniform(-.32,.32)
            start = (joint,fork,trunk)[i//4]
            height = (tip-level)*(.18+.085*i+rng.uniform(-.17,.12))
            reach_m = spread*rng.uniform(1.33,2.48)*(1. if i<7 else .45)
            end = reach(start,a,reach_m,level+height-start.z)
            elbow = limb(start,end,rng.uniform(.068,.106),.037,7)
            for j in range(6):
                b = a + rng.uniform(-1.61,1.61)
                p = elbow.lerp(end, j/5)
                crown = reach(p,b,spread*rng.uniform(.46,1.21),rng.uniform(-.22,.93))
                limb(p,crown,.033,.012,4)
                base_color = rng.choice((1,2,2,3,3,4)) + (index==3)
                for k in range(6):
                    c = b + k*2.4 + rng.uniform(-.6,.6)
                    twig = reach(crown,c,rng.uniform(.23,.76),rng.uniform(-.47,.54))
                    t.rod(crown,twig,.012,.31,3)
                    for j in range(5):
                        d = c+j*2.4
                        start = crown.lerp(twig,.54+.115*j)
                        out = reach(start,d,rng.uniform(.26,.57),rng.uniform(-.31,.42))
                        t.rod(start,out,.005,.42,3)
                        lit = base_color + (out.z>tip-.8) + (out.z>twig.z)
                        for m in range(12):
                            theta = m*2.4 + d + rng.uniform(-.4,.4)
                            p = start.lerp(out,(m+1)/12)
                            # Each folded, two-sided blade starts on the shoot.
                            e = blade*rng.uniform(.61,1.19)
                            mid = reach(p,theta,e,rng.uniform(-.061,.093))
                            side = Vector((-e*sin(theta)*.53,e*cos(theta)*.53,rng.uniform(-.045,.045)))
                            end_leaf = reach(mid,theta,e,rng.uniform(-.121,.046))
                            mat = min(7,max(1,lit+rng.choice((-1,0,0,0,1))))
                            if index==3 and rng.random()<.052:
                                mat = 8
                            t.add(mat, (p,mid-side,end_leaf,mid+side+Vector((0,0,.029))),
                                  [(0,1,2),(0,2,3)])
        return t.mesh('Crown_%d'%index, palette)

    def evergreen(upright):
        """Tiered outer branches and fine shoots under two contrasting habits."""
        rng = random.Random(1840+upright)
        t = Part()
        origin = Vector((0,0,-.082))
        crown = 11.1 if upright else 16.6
        low = 2.18 if upright else 3.55

        def reach(p,a,r,dz):
            return p + Vector((r*cos(a),r*sin(a),dz))

        axis = Vector((.12,.08,low))
        t.rod(origin,axis,.278,.75,11)
        for layer in range(13):
            fraction = layer/13
            r = .20-.17*fraction
            tip = reach(axis,rng.random()*tau,.114,(crown-low)/13)
            t.rod(axis,tip,r,1-.014/r,8)
            # Lower leaders of the taller specimen leave windows under the crown.
            for i in range(rng.randint(4,6) if upright else rng.randint(3,5)):
                a = layer*2.4+1.42*i+rng.uniform(-.33,.33)
                width = (2.46 if upright else 4.22)*(1-.77*fraction**1.9)
                length = width*rng.uniform(.57,1.14)
                p = axis.lerp(tip,rng.random())
                turn = reach(p,a,length*.44,rng.uniform(-.3,.44))
                end = reach(turn,a+rng.uniform(-.35,.35),length*.56,
                            rng.uniform(.8,1.33) if upright else rng.uniform(-.18,.47))
                t.rod(p,turn,.073,.63)
                t.rod(turn,end,.046,.33,4)
                for j in range(12):
                    u = (j+rng.random())/12
                    start = turn.lerp(end,u)
                    side = a + (-1 if j%2 else 1)*rng.uniform(.48,1.46)
                    twig = reach(start,side,rng.uniform(.26,.98)*(1-u*.44),
                                 rng.uniform(.35,.76) if upright else rng.uniform(-.24,.14))
                    t.rod(start,twig,.015,.22,3)
                    for k in range(9):
                        b = side+k*2.4
                        q = start.lerp(twig,(k+1)/9)
                        v = reach(q,b,rng.uniform(.10,.33),
                                  rng.uniform(.15,.45) if upright else rng.uniform(-.32,.17))
                        t.rod(q,v,.006,.12,3)
                        shade = rng.choice((2,3,4,5) if upright else (1,1,2,2,3))
                        for m in range(12):
                            w = q.lerp(v,m/12)
                            angle = b+m*2.4
                            d = .048 if upright else .065
                            direction = rng.uniform(.07,.24) if upright else rng.uniform(-.13,.11)
                            leaf_tip = reach(w,angle,rng.uniform(.12,.27),direction)
                            h = (w+leaf_tip)*.5
                            n = Vector((d*sin(angle),-d*cos(angle),.026))
                            t.add(shade+(m>8), (w,h+n,leaf_tip,h-n), [(0,1,2),(0,2,3)])
            axis = tip
        return t.mesh('Conifer_%d'%upright,palette)

    column, spreading = evergreen(True), evergreen(False)
    # Twin uprights at the south entrance and asymmetric high crowns at both ends.
    for i,(x,y,scale) in enumerate([(-4.95,-18.27,.88),(5.75,-17.60,.85),
                                    (-14.,-23.5,.66),(9.8,-24.1,.72)]):
        place('Column_%d'%i,column,(x,y,0),i*1.78,scale)
    for i,(x,y,scale) in enumerate([(-30.93,-16.96,.99),(26.45,-17.04,.92)]):
        place('Spreading_%d'%i,spreading,(x,y,0),i*2.54,scale)

    variants = [tree(i) for i in range(6)]
    locations = []
    for s in (-1,1):
        # Stagger taller shade trees with a second, lower row seen from the lawn.
        for x in (8.1,15.5,22.5,30.5):
            locations.append((s*(x+rng.uniform(-.85,.85)), -19.87+rng.uniform(-1.55,1.55),
                              rng.uniform(1.06,1.44)))
        for x in (10.5,17.6,21.2,27.8):
            locations.append((s*(x+rng.uniform(-1.25,1.25)), -23.4+rng.uniform(-1,1),
                              rng.uniform(.66,1.03)))
        for j in range(10):
            locations.append((s*rng.uniform(41,44), -51+j*8, rng.uniform(1.05,1.63)))
        for j in range(6):
            locations.append((s*(j*7.75+3), rng.uniform(16,20), rng.uniform(1.25,1.75)))
        # Southern belt bordering the walk, with low planting across both
        # oblique archival sightlines and a small tree towards the south-east.
        for j in range(5):
            x = j*6.76+6
            locations.append((s*x, rng.uniform(-59,-56), rng.uniform(.64,.78) if s>0 else rng.uniform(1.1,1.48)))
        for j in range(10):
            locations.append((s*rng.uniform(47,53), -52+j*9, rng.uniform(1.33,1.89)))
            locations.append((s*(j*7.75+3), rng.uniform(26,32), rng.uniform(1.32,2.02)))
    for i,(x,y,scale) in enumerate(locations):
        mesh, angle = rng.choice(variants), rng.uniform(0,tau)
        if x<31 and y<-54:
            continue
        place('Tree_%02d'%i, mesh, (x,y,0), angle, scale)

    # The aerial view shows a low bank of foliage beneath the taller row.
    # Retain the open centre line to the south doors and clear both footpaths.
    for s in (-1,1):
        for i,x in enumerate((6.64,10.4,15.2,19.4,24.3,28.4,31.5)):
            x = s*(x+rng.uniform(-.56,.56))
            y = rng.uniform(-25.4,-21.6)
            place('Understory_%d_%d'%(s,i),rng.choice(variants[2:5]),
                  (x,y,0),rng.random()*tau,rng.uniform(.35,.66))

    shrub = hedge()
    for s in (-1,1):
        for i in range(14):
            place('Hedge_%d_%02d'%(s,i), shrub,
                  (s*(7.27+1.73*i),-11.75,0),rng.uniform(-.13,.13),rng.uniform(.9,1.19))

    for side in (-1,1):
        for i in range(13):
            x = side*(4.14+i*2.19+rng.uniform(-.38,.38))
            y = rng.uniform(-27.21,-25.87)
            place('Lower_%d_%d'%(side,i), shrub,(x,y,0),rng.uniform(-.6,.6),rng.uniform(1.6,2.48))

    for i in range(8):
        place('Belt_%02d'%i, shrub,
              (10.8+i*2.57,rng.uniform(-58.6,-57.4),0),rng.uniform(-.2,.2),rng.uniform(1.35,1.84))

    for i in range(11):
        place('Border_%02d'%i,shrub,(-7.3-i*2.54,rng.uniform(-61.4,-60.8),0),
              rng.uniform(-.12,.12),rng.uniform(.73,1.13))

    # Shorter crowns against the north bays, visible in the reverse portrait.
    for i,(x,y,scale,variant) in enumerate([
            (-7.2,13.6,.64,2), (-4.85,12.4,.52,1), (-1.25,13.8,.51,0),
            (1.8,12.8,.57,3), (4.5,13.4,.67,2), (7.4,12.9,.63,1)]):
        place('Sapling_%02d'%i, variants[variant], (x,y,0), rng.uniform(0,tau), scale)


def venation():
    """A shared, generated vein field on the leaf blade's local UVs."""
    import numpy as np
    size = 256
    image = bpy.data.images.new('Garden_leaf_veins', size, size, alpha=False)
    image.colorspace_settings.name = 'Non-Color'
    y, x = np.mgrid[:size,:size] / (size-1)
    x, y = abs(2.4*x-1.2), 1.5-2.4*y
    rng = np.random.default_rng(1919)
    field = np.zeros_like(x)

    def vein(x1, y1, x2, y2, thickness):
        a, b = x2-x1, y2-y1
        u = np.clip(((x-x1)*a+(y-y1)*b)/(a*a+b*b),0,1)
        dist = ((x-x1-a*u)**2+(y-y1-b*u)**2)**.5
        np.maximum(field, np.clip(1.15-dist/(thickness*(1-.81*u)),0,1), out=field)

    vein(0,-.53,0,1.39,.045)
    vein(0,-.41,1.02,.34,.035)
    vein(0,-.46,.76,-.44,.028)
    for i in range(5):
        vein(0,i*.24-.21,.62-i*.045,i*.18+.2,.019)
    for i in range(4):
        vein(.17+i*.20,-.29+i*.15,.54+i*.105,-.49+i*.14,.017)
    # Fine secondary veins and a few asymmetric dry spots on the blade.
    for i in range(4):
        for direction in (-1,1):
            vein(.21,.04+i*.22,.32+.025*i,.032+i*.22+direction*.085,.009)
    sx = 2.4*np.linspace(0,1,size)-1.2
    spots = np.zeros_like(x)
    for _ in range(21):
        u,v = rng.uniform(-.91,.91),rng.uniform(-.56,.91)
        radius = rng.uniform(.004,.039)
        spots += np.clip(1-((sx-u)**2+(y-v)**2)/radius**2,0,1)
    grain = rng.normal(0,.035,x.shape)-spots*.19
    fine = .026*np.sin(x*98-56*y+np.sin(x*70)) + grain
    value = np.clip(.36 + .30*field + .075*np.sin(x*8+2*y) + fine
                    + .06*np.sin(17*x+6*y+np.cos(21*y))*np.cos(17*y-5*x),0,1)
    data = np.stack([value]*3 + [np.ones_like(x)], axis=-1)
    image.pixels.foreach_set(data.astype('f').ravel())
    image.pack()
    return image


def blade_material(name, swatch, veins):
    """Backlit leaf with a lighter underside and a raised, palmate vein network."""
    mat = finish(name, swatch)
    nodes = mat.node_tree.nodes
    link = mat.node_tree.links.new
    bs = nodes.get('Principled BSDF')
    bs.inputs['Roughness'].default_value = .49
    bs.inputs['Specular IOR Level'].default_value = .23

    def node(kind,x,y):
        n = nodes.new('ShaderNode'+kind)
        n.location = (x,y)
        return n

    image = node('TexImage',-1000,160)
    image.image = veins
    shades = node('ValToRGB',-665,165)
    a,b = shades.color_ramp.elements
    a.position,b.position = .18,.9
    rgb = mat.diffuse_color[:3]
    a.color = tuple(.56*c for c in rgb)+(1.,)
    b.color = tuple(min(1.,2.33*c+.014) for c in rgb)+(1.,)
    link(image.outputs['Color'],shades.inputs[0])
    bump = node('Bump',-565,-155)
    bump.inputs['Strength'].default_value = .26
    bump.inputs['Distance'].default_value = .00065
    link(image.outputs['Color'],bump.inputs['Height'])
    link(bump.outputs[0],bs.inputs['Normal'])
    link(shades.outputs[0],bs.inputs['Base Color'])
    thin = node('BsdfTranslucent',-15,405)
    link(shades.outputs[0],thin.inputs['Color'])
    side = node('NewGeometry',-510,433)
    weight = node('Math',-254,505)
    weight.operation = 'MULTIPLY_ADD'
    link(side.outputs['Backfacing'], weight.inputs[0])
    weight.inputs[1].default_value = .17
    weight.inputs[2].default_value = .13
    mix = node('MixShader',328,260)
    link(weight.outputs[0],mix.inputs[0])
    link(bs.outputs[0],mix.inputs[1])
    link(thin.outputs[0],mix.inputs[2])
    out = nodes.get('Material Output')
    out.location = (555,260)
    link(mix.outputs[0],out.inputs['Surface'])
    return mat


def creeper(rng, *, summer_overlay=False):
    """A shading canopy, meandering woody stems and younger trailing growth."""
    import numpy as np
    if summer_overlay:
        palette = [bpy.data.materials['Garden_Ivy_'+str(i)] for i in range(12)]
        stem = bpy.data.materials['Garden_Vine']
    else:
        veins = venation()
        palette = [blade_material('Ivy_%d'%i, shade, veins) for i, shade in enumerate(
            ('172c1c','1d3920','2e4727','385324','4c662c','677a32','938046',
             '793524','984531','51261a','2e482a','40592d'))]
        stem = finish('Vine','503727')
    # Local u across the blade, v hanging down, w in relief off the wall.
    edge = [(.24,-.69,.023),(.45,-.70,-.052),(.69,-.51,.047),
            (.79,-.32,.091),(.73,-.23,.031),(.92,.06,.11),(1.04,.35,.183),
            (.60,.26,.017),(.56,.49,.10),(.44,.47,.031),(.35,.75,.141),
            (.26,.72,.05),(.19,.99,.21)]
    def blade_outline(detail):
        # Keep the serrations on the foreground leaves. On distant elevations
        # retain the lobes and curvature with a less expensive outline.
        half = edge if detail else [edge[i] for i in (0,1,3,4,6,7,9,10,12)]
        return [(0,-.14,.22),(0,-.52,0),*half,(0,1.28,.08),
                *((-u,v,w) for u,v,w in reversed(half))]

    def sheet(name, project, left, right, low, high, keep, density, phase):
        outline = blade_outline(name in ('Ivy_Tower','Ivy_Wing_1','Ivy_Balcony'))
        # Single fan per lobed blade, with a ridged central rib.
        uv = np.array([((u+1.2)/2.4,(1.5-v)/2.4) for u,v,w in outline],dtype='f')
        n = len(outline)
        fan = [(0,1+i%(n-1),i) for i in range(1,n)]
        ivy, vines = Part(), Part()
        faces = [f[::-1] for f in fan] if name=="Ivy_Return_-1" else fan

        def leaf(x, z, depth, size, tint, angle, anchor=None):
            tilt = rng.uniform(.12,.64)
            skew = rng.uniform(-.38,.38)
            spread = rng.uniform(.69,1.17)
            curl = rng.uniform(.32,1.21)
            co,si = size*cos(angle),size*sin(angle)
            # Each blade bends individually, with the midrib lifted from the plane.
            twist = .24*sin(13*x+z)
            # Smooth local variation in asymmetry, depth of the lobes and tip roll.
            bend = .127*sin(x*39+z*11)
            lobe = .18*sin(z*35-x*15)
            pts = []
            for u,v,w in outline:
                lateral = u*spread*(1+u*bend+lobe*abs(u)) + bend*v*v
                drop = v*(1-.57*lobe)
                relief = w*curl + v*tilt + skew*u + twist*u*v - .11*v*v
                pts.append(project(x+co*lateral+si*drop,z+si*lateral-co*drop,
                                   depth+size*relief))
            ivy.add(tint,pts,faces)
            # Petiole extending from the basal notch into the woody mat.
            u,v,d = anchor or (x-si*.98,z+co*.98,.003)
            root = project(u,v,d)
            width = .0028
            a = pts[1]
            c = project(u+width,v,d)
            b = tuple(q+e-r for q,e,r in zip(a,c,root))
            vines.add(0,[a,b,c,root],[(0,1,2,3)])

        def growth(x,z):
            return (noise.noise((x*.54,z*.33,phase)) +
                    .63*noise.noise((x*1.96,z*.87,phase)) +
                    .39*noise.noise((x*4.1,z*2.52,phase)))

        def shade(x,z):
            heat = (noise.noise((x*.44,z*.41,phase+23)) +
                    .48*noise.noise((x*1.94,z*1.41,phase+12)))
            if heat>.65:
                return rng.choice((6,7,7,8,9))
            if heat<-.17:
                return rng.choice((1,2,10,10,11))
            return min(6,max(0,int(3.1+3.6*heat+rng.uniform(-1.5,1.65))))

        # Offset rows with jitter avoid isolated points. Leaf size and stand-off
        # are correlated with the density of the surrounding vegetation.
        pitch = density**-.5
        for row in range(int((high-low)/pitch)):
            for col in range(int((right-left)/pitch)):
                x = left+(col+rng.random())*pitch
                z = low+(row+rng.random())*pitch
                value = growth(x,z)-keep(x,z)
                if value < 0:
                    continue
                depth = .082+min(.129,.118*value)
                size = rng.uniform(.053,.112)
                angle = rng.uniform(-.73,.73) + .29*sin(x*2.3+z*1.26)
                if rng.random() < .3:
                    leaf(x,z,depth-.053,size*1.32,rng.choice((0,1,2)),angle-.66)
                leaf(x,z,depth+rng.uniform(-.048,.065),size,shade(x,z),angle)

        # Woody stems and drooping tendrils with alternating leaf attachments.
        for _ in range(int((right-left)*(high-low)*.71)):
            x,z = rng.uniform(left,right),rng.uniform(low,high)
            if growth(x,z)<keep(x,z):
                continue
            step = rng.choice((-.097,-.115,.104))
            direction = rng.uniform(-1.37,1.37)
            drift = rng.uniform(-.065,.065)
            start = Vector(project(x,z,.005))
            length = rng.randrange(7,25)
            for i in range(length):
                x += drift+.043*sin(i*.7+direction)+rng.uniform(-.061,.061)
                z += step
                if not (left<x<right and low<z<high) or keep(x,z)>1:
                    break
                width = .012*(1-.72*i/length)
                depth = .08 + .086*sin(i*.16+direction)**2
                point = Vector(project(x,z,depth))
                vines.rod(start,point,width,.89,4)
                start = point
                if rng.random()<.87:
                    side = 1 if i%2 else -1
                    a = side*rng.uniform(.45,1.04)
                    size = rng.uniform(.05,.115)*(1-.31*i/length)
                    leaf(x+sin(a)*size*.55,z-cos(a)*size*.55,depth+.018,size,shade(x,z),a,(x,z,depth))

        if name == 'Ivy_Balcony':
            # New shoots descend from the handrail and curl over the lintel.
            for z0,depth,count in [(22.16,.155,43),(24.53,-.56,38)]:
                for _ in range(count):
                    x = rng.uniform(-2.86,2.86)
                    length = int(rng.uniform(3,10) + 7*(abs(x)/2.86)**2)
                    start = Vector(project(x,z0,-.98 if z0>23 else .08))
                    drift = rng.uniform(-.022,.022)
                    autumn = rng.random()<.23
                    for i in range(length):
                        x += drift + rng.uniform(-.043,.043)
                        z = z0-i*.093
                        d = depth+.077*sin(x*2+i*.35)
                        point = Vector(project(x,z,d))
                        vines.rod(start,point,.008*(1-.7*i/length),.92,4)
                        start = point
                        for side in (-1,1):
                            angle = side*rng.uniform(.5,1.27)
                            size = rng.uniform(.062,.135)*(1-.43*i/length)
                            tint = rng.choice((6,7,8,9)) if autumn else shade(x,z)
                            leaf(x+side*size*.72,z-size*.55,d+.06,size,tint,angle,(x,z,d))

        mesh = ivy.mesh(name,palette)
        ids = np.empty(len(mesh.loops),dtype=np.int32)
        mesh.loops.foreach_get('vertex_index',ids)
        layer = mesh.uv_layers.new(name='Blade',do_init=False)
        layer.data.foreach_set('uv',uv[ids%n].ravel())
        mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),dtype=bool))
        mesh.update()
        place(name,mesh)
        if vines.f:
            place(name+'_Stems',vines.mesh(name+'_Stems',[stem]))

    def tower(x,z):
        u = abs(x)
        if z<9.53 and u<2.93+.071*sin(z*4.7)+.16*sin(x*3.3+z*2.4):
            return 4
        if (12.15<z<14.33 or 17.70<z<19.91) and u<.51:
            return 4
        if 21.35<z<24.31 and u<2.52:
            return 4
        return -.68 + .11*sin(z*.8+x*.4) + max(0,2.3-z)*.74

    half = TOWER/2
    south = CY-half
    if summer_overlay:
        # A separate 2013 study. Carry shoots over the two stair windows
        # and across the rails, leaving small holes under the upper lintel.
        sheet('SummerRunner',lambda x,z,d:(x,south-.165-d,z),
              -5.02,5.02,9.25,21.36,lambda x,z: -.47+.37*sin(x*4+z*1.7),36,31.)
        def holes(x,z):
            if z<21.12 or z>24.61:
                return -.43 + .43*sin(x*3.8)
            return -.85+2.73*max(0.,1-1.3*abs(z-23.41))*max(0.,1-1.48*abs(abs(x)-.93))
        sheet('SummerCurtain',lambda x,z,d:(x,south-.885-d-.12*sin(x*3+z*2),z),
              -3.05,3.05,20.89,24.87,holes,77,6.)
        return
    sheet('Ivy_Tower', lambda x,z,d: (x,south-d,z),
          -half-.13,half+.13,.48,24.79,tower,87,3.2)

    def side(x,z):
        if x+CY > -DEPTH/2 and z < 10.7 + 7.55*(1+(x+CY)/11.2)**1.54:
            return 4
        return tower(x,z)

    for s in (-1,1):
        sheet('Ivy_Return_%d'%s, lambda x,z,d: (s*(half+d),x+CY,z),
              -half-.13,half,.61,24.79,side,65,5.3+s)
    # Ivy trailing from the upper rail and past the ends of the balcony.
    def railing(x,z):
        return -.04-.21*abs(x) + 1.18*max(0,21.26-z) + 1.7*max(0,z-22.16)
    sheet('Ivy_Balcony', lambda x,z,d: (x,south-.62-d*.61,z),
          -2.92,2.92,20.41,22.86,railing,89,22.6)
    from walls import BAYS as windows

    def back(x,z):
        if (1.87<z<4.36 or 6.24<z<8.77) and min(
                abs(abs(x)-c) for c in (0,2.36,4.72,*windows))<.60:
            return 4
        return -.63+max(0,abs(x)-9)*.47 + max(0,4.2-z)*.23

    sheet('Ivy_North',lambda x,z,d: (-x,DEPTH/2+d,z),
          -11.7,11.7,1.06,10.11,back,75,5.65)

    def wing(x,z):
        if x < -30.91 and z < 1.22:
            return 4
        if (1.84<z<4.42 or 6.20<z<8.83) and min(abs(abs(x)-c) for c in windows)<.62:
            return 4
        return -.31+.13*sin(x*1.52) + max(0,4.5-z)*.18 - max(0,z-7)*.175

    for s in (-1,1):
        left, right = sorted(((half+.02)*s,(SPAN/2-.06)*s))
        sheet('Ivy_Wing_%d'%s, lambda x,z,d: (x,-DEPTH/2-d,z),
              left,right,.58,9.92,wing,72,9.7+s)


def build():
    """Link the entire removable landscape into the current collection."""
    courtyard(random.Random(202))
    avenue(random.Random(1902))
    creeper(random.Random(1919))
