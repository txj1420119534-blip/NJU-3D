"""Small mesh batches, rigid local frames, shared bays and metric materials.

Facade coordinates run left to right when viewed from outside. Positive Y goes
inside. Box elevations refer to the lower face. All distances are metres.
"""
from math import sin, cos, atan2, hypot, tau, pi
from pathlib import Path

import bpy
from mathutils import Vector
import numpy as np


SWATCHES = {
    'vine_lime': '839547', 'vine_olive': '626f33', 'vine_dark': '3d542b',
    'vine_leaf': '798836', 'vine_young': '9a9c50', 'vein': '6c5844',
    'basalt': '767372', 'rhyolite': '898584', 'pewter': '626363', 'oxide': '964036',
    'lacquer': 'c82b20', 'caramel': 'ac7655', 'pv': '2e4355', 'nickel': 'bbc5c9',
    'ash': '92918d', 'sandstone': 'c5beb0', 'limestone': 'ddd8c9', 'porcelain': 'e2e0d7',
    'ashlar': 'b5afa6', 'white': 'f0f2e9', 'brick': '914d40', 'clay': '9e6353',
    'graphite': '666361', 'shadow': '393b40', 'slate': '575c5c', 'paver': '9e9e9a',
    'mortar': '77736e', 'aluminium': 'bebfbb', 'steel': '62696e', 'darkmetal': '31383b',
    'gymred': '932838', 'enamel': 'ab3545', 'burgundy': '6a2535', 'blue': '75a2bc',
    'shopred': '9b3d31', 'pine': '265648', 'saffron': 'c88d40', 'lagoon': '2e7d89',
    'glass_blue': '688392', 'glass_silver': '909ca4', 'glass_sage': '5a7678',
    'glass_shadow': '3d4e57', 'glass_amber': '746858', 'glass_shop': '678680',
    'black': '181d21', 'curtain': 'b1b0a5', 'blind': 'a9b7b5', 'cloth': '83847d',
    'darkroom': '554f47', 'coolroom': '666d70', 'warmroom': '988a73', 'ivory': 'ded0b2',
    'lamp_hid': 'ffdfba', 'lamp': 'f0d6a2', 'lamp_white': 'ffeccf', 'chalk': '34504a', 'seat': '677b84',
    'brass': 'b99353', 'oak': 'b07948', 'timber': '805237', 'bamboo': 'ce9a5c',
    'pool': '3395ab', 'water': '508f9e', 'racing': '3a6b96', 'rust': '9a4024',
}


def pigment(text):
    return (*(float(v/255)**2.2 for v in bytes.fromhex(text)), 1.0)


def material(tag):
    rgb = pigment(SWATCHES[tag])
    m = bpy.data.materials.new('xl_mat_hero_'+tag+'_01')
    m.use_nodes = True
    m.diffuse_color = rgb
    tree = m.node_tree
    nodes, wire = tree.nodes, tree.links.new
    bs = nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = rgb
    bs.inputs['Roughness'].default_value = .68
    if tag.startswith('glass_'):
        # A thin transparent component keeps the rooms legible at street height.
        bs.inputs['Roughness'].default_value = .12
        bs.inputs['Metallic'].default_value = .25
        bs.inputs['Coat Weight'].default_value = .56
        bs.inputs['Coat Roughness'].default_value = .095
        clear = nodes.new('ShaderNodeBsdfTransparent')
        clear.location = (-10, 445)
        clear.inputs[0].default_value = (.88, .95, .94, 1)
        mix = nodes.new('ShaderNodeMixShader')
        mix.location = (290, 200)
        # Pane meshes have two faces. At normal incidence their combined
        # clear-through weights range from 10% to 44%. Grazing views reflect.
        ratio = {'glass_shop': .66, 'glass_shadow': .32, 'glass_sage': .49,
                 'glass_silver': .44, 'glass_museum': .52, 'glass_october': .37}.get(tag, .51)
        weight = nodes.new('ShaderNodeFresnel')
        weight.location = (-215, 664)
        weight.inputs['IOR'].default_value = 1.49
        fresnel = nodes.new('ShaderNodeMath')
        fresnel.location = (32, 673)
        fresnel.operation = 'MULTIPLY_ADD'
        fresnel.inputs[1].default_value = -ratio
        fresnel.inputs[2].default_value = ratio
        wire(weight.outputs[0], fresnel.inputs[0])
        wire(fresnel.outputs[0], mix.inputs[0])
        wire(bs.outputs[0], mix.inputs[1])
        wire(clear.outputs[0], mix.inputs[2])
        out = nodes.get('Material Output')
        out.location = (560, 200)
        wire(mix.outputs[0], out.inputs[0])
    elif tag in ('blind', 'ivory', 'warmroom', 'nickel'):
        bs.inputs['Emission Color'].default_value = rgb
        bs.inputs['Emission Strength'].default_value = .95 if tag == 'warmroom' else .18
    elif tag.startswith('lamp'):
        bs.inputs['Emission Color'].default_value = rgb
        bs.inputs['Emission Strength'].default_value = {'lamp': 2.9, 'lamp_hid': 34.7}.get(tag, 4.3)
    elif tag == 'water':
        bs.inputs['Roughness'].default_value = .11
        bs.inputs['IOR'].default_value = 1.33
        bs.inputs['Transmission Weight'].default_value = .49
    elif tag in ('steel', 'aluminium', 'darkmetal', 'enamel', 'brass'):
        bs.inputs['Metallic'].default_value = .66
        bs.inputs['Roughness'].default_value = .32
    elif tag in ('ash', 'ashlar', 'limestone', 'sandstone', 'porcelain', 'graphite',
                 'paver', 'white', 'brick', 'gymred', 'clay', 'slate', 'mortar', 'rhyolite', 'basalt', 'pewter', 'oxide'):
        tex = nodes.new('ShaderNodeTexCoord')
        tex.location = (-900, 160)
        noise = nodes.new('ShaderNodeTexNoise')
        noise.location = (-680, 160)
        noise.inputs['Scale'].default_value = .74
        noise.inputs['Detail'].default_value = 4
        noise.inputs['Roughness'].default_value = .72
        wire(tex.outputs['Object'], noise.inputs[0])
        grain = nodes.new('ShaderNodeTexNoise')
        grain.location = (-680, -210)
        grain.inputs['Scale'].default_value = 59
        grain.inputs['Detail'].default_value = 2
        wire(tex.outputs['Object'], grain.inputs[0])
        tones = nodes.new('ShaderNodeValToRGB')
        tones.location = (-395, 200)
        a, b = tones.color_ramp.elements
        a.position, b.position = .32, .72
        a.color = (*(s*.82 for s in rgb[:3]), 1)
        b.color = (*(s*1.13 for s in rgb[:3]), 1)
        wire(noise.outputs[0], tones.inputs[0])
        wire(tones.outputs[0], bs.inputs['Base Color'])
        relief = nodes.new('ShaderNodeBump')
        relief.location = (-365, -180)
        relief.inputs['Strength'].default_value = .24
        relief.inputs['Distance'].default_value = .003
        wire(grain.outputs[0], relief.inputs['Height'])
        wire(relief.outputs[0], bs.inputs['Normal'])
    return m


def uv0(mesh):
    """Metric box mapping in the prototype's coordinate system."""
    v = np.empty((len(mesh.vertices), 3), np.float32)
    n = np.empty((len(mesh.polygons), 3), np.float32)
    loops = np.empty(len(mesh.loops), np.int32)
    sizes = np.empty(len(mesh.polygons), np.int32)
    mesh.vertices.foreach_get('co', v.ravel())
    mesh.polygons.foreach_get('normal', n.ravel())
    mesh.polygons.foreach_get('loop_total', sizes)
    mesh.loops.foreach_get('vertex_index', loops)
    axis = np.repeat(abs(n).argmax(axis=1), sizes)
    uv = np.stack((v[loops, (axis == 0).astype(int)], v[loops, np.where(axis == 2, 1, 2)]), axis=1)
    layer = mesh.uv_layers.new(name='UV0', do_init=False)
    layer.data.foreach_set('uv', (uv*.5).ravel())


def distance(a, b):
    return hypot(a[0]-b[0], a[1]-b[1])


def unit(a, b):
    return atan2(b[1]-a[1], b[0]-a[0])


def rings(row):
    for loop in row['loops']:
        yield [row['vertices'][i] for i in loop]


def simplify(ring, tolerance=.26):
    """Coalesce nearly straight bays, but keep survey vertices in floor slabs."""
    q = list(ring)
    while len(q) > 3:
        for i, (a, b, c) in enumerate(zip(q[-1:]+q[:-1], q, q[1:]+q[:1])):
            d = distance(a, c)
            if d and distance(a, b)+distance(b, c)-d < .10:
                if abs((c[0]-a[0])*(b[1]-a[1])-(c[1]-a[1])*(b[0]-a[0])) <= tolerance*d:
                    q.pop(i)
                    break
        else:
            break
    return q


def edges(ring):
    yield from zip(ring, ring[1:]+ring[:1])


def plates(g, row, heights, floor='paver', roof='ash'):
    """Closed surfaces with exact OSM outer and inner rings."""
    for j, h in enumerate(heights):
        bottom = heights[j]-.24 if j else -1.45
        g.slab(floor if j < len(heights)-1 else roof, row, bottom, h)


CUBE = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4),
        (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


class Batch:
    def __init__(self, kit, values=None, origin=(0, 0), yaw=0):
        self.kit = kit
        self.geometry = values if values is not None else ([], [], [])
        self.x, self.y = origin
        self.a = yaw
        self.c, self.s = cos(yaw), sin(yaw)

    def at(self, x, y):
        return self.x+x*self.c-y*self.s, self.y+x*self.s+y*self.c

    def local(self, x, y):
        x, y = x-self.x, y-self.y
        return x*self.c+y*self.s, y*self.c-x*self.s

    def turn(self, x, y, a=0):
        return Batch(self.kit, self.geometry, self.at(x, y), self.a+a)

    def side(self, a, b):
        return self.turn(*a, unit(a, b))

    def add(self, label, vertices, faces):
        v, f, m = self.geometry
        n = len(v)
        c, s, u, w = self.c, self.s, self.x, self.y
        v.extend((u+c*x-s*y, w+s*x+c*y, z) for x, y, z in vertices)
        f.extend(tuple(i+n for i in face) for face in faces)
        m.extend([label]*len(faces))

    def box(self, label, x, y, z, width, depth, height):
        if min(width, depth, height) < .0005:
            raise ValueError(('Invalid dimensions', label, width, depth, height))
        left, right = x-width/2, x+width/2
        lo, hi = y-depth/2, y+depth/2
        top = z+height
        self.add(label, ((left, lo, z), (right, lo, z), (right, hi, z), (left, hi, z),
                         (left, lo, top), (right, lo, top), (right, hi, top), (left, hi, top)), CUBE)

    def rod(self, label, p, q, width, n=6, taper=1):
        a, b = Vector(p), Vector(q)
        axis = (b-a).normalized()
        guide = Vector((0, 0, 1)) if abs(axis.z) < .94 else Vector((0, 1, 0))
        u = axis.cross(guide).normalized()*(width/2)
        v = axis.cross(u)
        pts = [point+(cos(i*tau/n)*u+sin(i*tau/n)*v)*r
               for point, r in ((a, 1), (b, taper)) for i in range(n)]
        faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
        faces.extend((i, (i+1)%n, (i+1)%n+n, i+n) for i in range(n))
        self.add(label, pts, faces)

    def slope(self, label, x, y, z, w, d, hz, thickness):
        """Solid sloping roof, rising by hz in the positive Y direction."""
        pts = [(x+u*w/2, y+v*d/2, z+hz*(v+1)/2+r)
               for r in (0, thickness) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        self.add(label, pts, CUBE)

    def slab(self, label, row, base, top):
        points = row['vertices']
        count = len(points)
        v = [(x, y, height) for height in (base, top) for x, y in points]
        f = [tuple(reversed(t)) for t in row['faces']]
        f.extend(tuple(i+count for i in t) for t in row['faces'])
        for loop in row['loops']:
            for a, b in edges(loop):
                f.append((a, b, b+count, a+count))
        self.add(label, v, f)

    def mesh(self, key):
        vertices, faces, labels = self.geometry
        if not faces:
            raise ValueError(('Empty mesh', key))
        mesh = bpy.data.meshes.new('xl_hero_mesh_'+key)
        mesh.from_pydata(vertices, [], faces)
        slots = {}
        for tag in dict.fromkeys(labels):
            slots[tag] = len(slots)
            mesh.materials.append(self.kit.surface(tag))
        mesh.polygons.foreach_set('material_index', [slots[tag] for tag in labels])
        mesh.update()
        if mesh.validate():
            raise ValueError(('Invalid topology', key))
        uv0(mesh)
        return mesh

    def emit(self, key):
        return self.kit.link(key, self.mesh(key))

    def repeat(self, key, fn, x=0, y=0, z=0, scale=1):
        if key not in self.kit.prototypes:
            sample = Batch(self.kit)
            fn(sample)
            self.kit.prototypes[key] = sample.mesh(key)
        ob = self.kit.link(key, self.kit.prototypes[key])
        ob.location = (*self.at(x, y), z)
        ob.rotation_euler.z = self.a
        ob.scale.x = scale
        return ob

    def letters(self, text, x, y, z, size, material='brass', spacing=1.12):
        if self.kit.font is None:
            path = Path('/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc')
            if not path.is_file():
                raise FileNotFoundError('Install fonts-noto-cjk')
            self.kit.font = bpy.data.fonts.load(str(path))
        font = bpy.data.curves.new('Temporary lettering', 'FONT')
        # The CJK TTC has a large ascender/descender box. Convert
        # nominal cap height to the Blender font unit before meshing.
        font.font, font.body, font.size = self.kit.font, text, size*2.81
        font.align_x = 'CENTER'
        font.align_y = 'CENTER'
        font.resolution_u = 2
        font.extrude = .018
        font.space_character = spacing
        font.space_line = .48
        source = bpy.data.objects.new('Temporary lettering', font)
        self.kit.collection.objects.link(source)
        dg = bpy.context.evaluated_depsgraph_get()
        mesh = bpy.data.meshes.new_from_object(source.evaluated_get(dg))
        # Curve conversion leaves occasional collinear tessellation faces
        # at CJK outline tangencies. Cull only these exact zero-area faces.
        valid = [tuple(t.vertices) for t in mesh.loop_triangles if t.area > 1e-10]
        used = sorted({index for face in valid for index in face})
        positions = [tuple(mesh.vertices[i].co) for i in used]
        remap = {v: i for i, v in enumerate(used)}
        bpy.data.meshes.remove(mesh)
        mesh = bpy.data.meshes.new('Clean lettering')
        mesh.from_pydata(positions, [], [tuple(remap[i] for i in face) for face in valid])
        mesh.update()
        mesh.name = 'xl_hero_letters_'+self.kit.key
        mesh.materials.append(self.kit.surface(material))
        uv0(mesh)
        ob = self.kit.link('sign', mesh)
        ob.location = (*self.at(x, y), z)
        ob.rotation_euler = (pi/2, 0, self.a)
        ob['label'] = text
        bpy.data.objects.remove(source, do_unlink=True)
        bpy.data.curves.remove(font)
        return ob


class Kit:
    def __init__(self, data):
        self.data = data
        self.materials = {}
        self.prototypes = {}
        self.font = None
        self.collection = None
        self.key = None
        self.film = None

    def begin(self, info):
        self.key = info['key']
        self.collection = bpy.data.collections.new(info['collection'])
        bpy.context.scene.collection.children.link(self.collection)
        self.collection['label'] = info['name']
        self.collection['ids'] = ','.join(info['ids'])
        self.collection['origin'] = info['anchor']
        return Batch(self)

    def surface(self, tag):
        if tag not in self.materials:
            self.materials[tag] = material(tag)
            if self.film:
                self.film.finish(self.materials[tag], tag)
        return self.materials[tag]

    def link(self, name, mesh):
        ob = bpy.data.objects.new('xl_'+self.key+'_'+name, mesh)
        self.collection.objects.link(ob)
        return ob


def lines(g, x, y, z, w, d, nx, nz, tag='mortar'):
    """Fine metal joints on the face of one stone panel, including its edges."""
    for i in range(nx+1):
        g.box(tag, x+(i/nx-.5)*w, y-.008, z, .017, .029, d)
    for j in range(nz+1):
        g.box(tag, x, y-.009, z+j*d/nz, w, .03, .016)
