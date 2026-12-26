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
    """Variations from four branching trees, shared as linked mesh instances."""
    bark = finish('Bark', '524137', ('2a2119','73644f'))
    palette = [bark] + [finish('Canopy_%d'%i, rgb) for i, rgb in enumerate(
        ('183620','244a30','395c33','577336','7c893e','95803e','748f3d','8b4d29'))]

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
        # Stagger taller shade trees with a second, lower row seen from the lawn.
        for x in (8.9,15.5,23.9,30.5):
            locations.append((s*(x+rng.uniform(-.85,.85)), -19.87+rng.uniform(-1.55,1.55),
                              rng.uniform(.92,1.26)))
        for x in (12.,20.4,28.5):
            locations.append((s*(x+rng.uniform(-1.25,1.25)), -23.4+rng.uniform(-1,1),
                              rng.uniform(.52,.85)))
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
        if 6<x<31 and y<-54:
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
    grain = rng.normal(0,.042,x.shape)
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


def creeper(rng):
    """A shading canopy, meandering woody stems and younger trailing growth."""
    import numpy as np
    veins = venation()
    palette = [blade_material('Ivy_%d'%i, shade, veins) for i, shade in enumerate(
        ('202a15','2d3d1e','3d5025','4b5a25','646b2a','787330','977c39',
         '913527','a3432b','58271e','394d23','50602b'))]
    stem = finish('Vine','503727')
    # Local u across the blade, v hanging down, w in relief off the wall.
    outline = [(0,-.14,.21), (0,-.52,0), (.37,-.71,-.03), (.73,-.47,.12),
               (.75,-.22,.06), (1.04,.35,.13), (.61,.26,.02), (.45,.53,.09),
               (.38,.48,.02), (0,1.31,.22), (-.38,.48,.02), (-.45,.53,.09),
               (-.61,.26,.02), (-1.04,.35,.13), (-.75,-.22,.06),
               (-.73,-.47,.12), (-.37,-.71,-.03)]
    # Single fan per lobed blade, with a ridged central rib.
    uv = np.array([((u+1.2)/2.4,(1.5-v)/2.4) for u,v,w in outline],dtype='f')
    n = len(outline)
    fan = [(0,1+i%(n-1),i) for i in range(1,n)]

    def sheet(name, project, left, right, low, high, keep, density, phase):
        ivy, vines = Part(), Part()
        faces = [f[::-1] for f in fan] if name=="Ivy_Return_-1" else fan

        def leaf(x, z, depth, size, tint, angle, anchor=None):
            tilt = rng.uniform(.12,.64)
            skew = rng.uniform(-.38,.38)
            spread = rng.uniform(.69,1.17)
            curl = rng.uniform(.32,1.21)
            co,si = size*cos(angle),size*sin(angle)
            # Each blade bends individually, with the midrib lifted from the plane.
            pts = [project(x+co*u*spread+si*v, z+si*u*spread-co*v,
                           depth+size*(w*curl+v*tilt+skew*u+.18*u*v*sin(13*x+z))) for u,v,w in outline]
            ivy.add(tint,pts,faces)
            # Petiole extending from the basal notch into the woody mat.
            u,v,d = anchor or (x-si*.98,z+co*.98,.003)
            root = project(u,v,d)
            width = .0028
            a = pts[1]
            b = project(x-si*.52+width,z+co*.52,depth-size*.52*tilt)
            c = project(u+width,v,d)
            vines.add(0,[a,b,c,root],[(0,1,2,3)])

        def growth(x,z):
            return (noise.noise((x*.54,z*.33,phase)) +
                    .63*noise.noise((x*1.96,z*.87,phase)) +
                    .39*noise.noise((x*4.1,z*2.52,phase)))

        def shade(x,z):
            heat = (noise.noise((x*.44,z*.41,phase+23)) +
                    .48*noise.noise((x*1.94,z*1.41,phase+12)))
            if heat>.58:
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
                size = rng.uniform(.058,.119)
                angle = rng.uniform(-.73,.73) + .29*sin(x*2.3+z*1.26)
                if rng.random() < .3:
                    leaf(x,z,depth-.053,size*1.45,rng.choice((0,1,2)),angle-.66)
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
                    autumn = rng.random()<.34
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
        if z<9.53 and u<2.85+.071*sin(z*4.7)+.16*sin(x*3.3+z*2.4):
            return 4
        if (12.28<z<14.22 or 17.79<z<19.78) and u<.42:
            return 4
        if 21.35<z<24.31 and u<2.52:
            return 4
        return -.60 + .11*sin(z*.8+x*.4) + max(0,2.3-z)*.74

    half = TOWER/2
    south = CY-half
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
        if (1.93<z<4.38 or 6.21<z<8.74) and min(abs(abs(x)-c) for c in windows)<.56:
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
