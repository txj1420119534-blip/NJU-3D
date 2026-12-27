"""North 04 second pass, independent of the 2019 archival footage at run time.

Inputs and outputs MUST be different. The timber grid and bird motif are new
drawings. The film is observation evidence only and is never used as a texture.
"""
import argparse
import hashlib
import json
from math import cos, pi, sin, tau
from pathlib import Path
import sys

import bpy
import bmesh
from mathutils import Vector

GULOU = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(GULOU / directory) for directory in ('campus', 'study', 'court')]
import model
import north as base
import shoot
from fabric import Parts
from north_lobby import pigment, F1, F2, RISE

PREFIX = 'gulou_bld_north_'
FONT = Path('/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc')


def colours():
    palette = {}
    for name, hex_rgb, rough, coat in [
        ('wood_red', '8f2523', .290, .51), ('wood_ink', '402224', .31, .39),
        ('wood_dark', '552624', .375, .31), ('wood_rail', '751b1e', .24, .59),
        ('teal', '34534e', .47, .15), ('gold', 'deab61', .31, .18),
        ('vermilion', '98432f', .43, .19), ('wing', 'f2e5c7', .35, .13),
        ('stone_flight', '9e9d94', .55, .04), ('lime', 'e4dbc8', .78, 0),
        ('brick_a', '675948', .76, 0), ('brick_b', '5c5245', .72, 0),
        ('brick_c', '756452', .8, 0), ('brick_d', '554a44', .8, 0),
        ('joint', 'ac9b7f', .8, 0), ('opal', 'ffe1ae', .32, 0),
    ]:
        m = bpy.data.materials.new('gulou_mat_north_'+name+'_04')
        m.use_nodes = True
        m.diffuse_color = pigment(hex_rgb)
        tree = m.node_tree
        shader = tree.nodes['Principled BSDF']
        sock = shader.inputs
        sock['Base Color'].default_value = m.diffuse_color
        sock['Roughness'].default_value = rough
        sock['Coat Weight'].default_value = coat
        sock['Coat Roughness'].default_value = .19
        if name == 'gold':
            sock['Metallic'].default_value = .55
        if name == 'opal':
            sock['Emission Color'].default_value = m.diffuse_color
            sock['Emission Strength'].default_value = 4.5
        if name.startswith(('brick_', 'stone_', 'wood_')):
            wood = name.startswith('wood_')
            scale = tree.nodes.new('ShaderNodeVectorMath')
            scale.operation = 'MULTIPLY'
            scale.inputs[1].default_value = (9, 8, .72) if wood else (1, 1, 1)
            noise = tree.nodes.new('ShaderNodeTexNoise')
            noise.inputs['Scale'].default_value = 9.
            noise.inputs['Detail'].default_value = 5.
            noise.inputs['Roughness'].default_value = .72
            noise.location = (-670, 0)
            scale.location = (-900, 0)
            xyz = tree.nodes.new('ShaderNodeTexCoord')
            xyz.location = (-1110, 0)
            link = tree.links.new
            link(xyz.outputs['Object'], scale.inputs[0])
            link(scale.outputs[0], noise.inputs[0])
            ramp = tree.nodes.new('ShaderNodeValToRGB')
            ramp.location = (-398, 90)
            for e, f, p in zip(ramp.color_ramp.elements, (.73, 1.23) if wood else (.41, 1.51), (.28, .69)):
                e.position = p
                e.color = (*[c*f for c in m.diffuse_color[:3]], 1)
            link(noise.outputs[0], ramp.inputs[0])
            link(ramp.outputs[0], sock['Base Color'])
            bump = tree.nodes.new('ShaderNodeBump')
            bump.location = (-322, -230)
            bump.inputs['Distance'].default_value = .00048 if wood else .007
            bump.inputs['Strength'].default_value = .55
            link(noise.outputs[0], bump.inputs['Height'])
            link(bump.outputs[0], sock['Normal'])
        palette[name] = m
    for name, label in [('white', 'sill_01'), ('stone', 'stone_01'), ('base', 'plinth_01')]:
        palette[name] = bpy.data.materials['gulou_mat_'+label]
    return palette


def scaffold(key, g, palette, width=0):
    name = PREFIX+key+'_04'
    mesh = g.mesh(name, palette)
    model.uv0(mesh)
    ob = bpy.data.objects.new(name, mesh)
    bpy.data.collections['North | Interior'].objects.link(ob)
    ob.parent = bpy.data.objects[PREFIX+'lobby_01']
    if width:
        bevel = ob.modifiers.new('Rounded edges', 'BEVEL')
        bevel.width = width
        bevel.segments = 1
    return ob


def drum(g):
    # Low masonry returns, pale stone coping, circular end stones.
    for d in (-1, 1):
        x = d*3.046
        g.box('base', x, -13.016, .556, .302, 2.114, 1.12)
        g.box('stone', x, -13.016, 1.135, .354, 2.135, .089)
        g.box('white', x, -13.016, 1.185, .384, 2.156, .032)
        g.box('stone', x, -14.21, .28, .334, .748, .558)
        g.box('white', x, -14.21, .553, .362, .767, .065)
        for radius, inner, outer, mat in [
            (.344, -.155, .155, 'stone'), (.313, -.172, .172, 'white'),
            (.294, -.181, .181, 'stone'), (.093, -.186, .186, 'white')]:
            g.rod(mat, (x+inner, -14.201, .873), (x+outer, -14.201, .873), radius, n=48)
        for i in range(12):
            a = tau*i/12
            for face in (-1, 1):
                g.rod('white', (x+face*.18, -14.201+.115*cos(a), .873+.115*sin(a)),
                      (x+face*.18, -14.201+.252*cos(a), .873+.252*sin(a)), .011, 1.81, 7)
        # Stone dado below each side-light. The doors and clear width are retained.
        g.box('stone', d*1.857, -11.785, 1.519, .907, .19, .897)
        g.box('white', d*1.857, -11.801, 1.987, .918, .231, .055)
        for x in (1.235, 2.488):
            for i in range(1, 7):
                g.box('base', d*x, -12.111, 1.735+i*.281, .335, .012, .005)


def flight(g, d):
    # Match the existing 4 + 16 riser chain and direction. The outside stair
    # returns remain on their previous wall lines. All coordinates in metres.
    low, turn, far = -2.54, -4.188, -8.764
    inner, width, run = 2.614, 1.736, .286
    middle = d*(inner+width/2)
    landing = F1+4*RISE
    for i in range(4):
        x = d*(1.47+(i+.5)*run)
        h = (i+1)*RISE
        g.box('lime', x, -3.364, F1+(h-.047)/2, run, 1.648, h-.047)
        g.box('stone_flight', x-d*.01, -3.364, F1+h-.0235, run+.02, 1.657, .047)
    g.box('lime', middle, -3.364, F1+.325, width, 1.648, .65)
    g.box('stone_flight', middle, -3.364, landing-.025, width, 1.648, .05)
    for i in range(16):
        y, h = turn-run*(i+.5), (i+5)*RISE
        g.box('lime', middle, y, F1+(h-.048)/2, width, run, h-.048)
        g.box('stone_flight', middle, y+.011, F1+h-.024, width, run+.022, .048)
    start = Vector((d*1.515, turn+.066, F1+RISE))
    corner = Vector((d*2.679, turn+.066, landing))
    end = Vector((d*2.679, far-.013, F2))
    head = Vector((d*2.679, low, F2))
    outer = Vector((d*4.298, low, F2))

    def post(p):
        x, y, z = p
        g.box('wood_rail', x, y, z+.49, .118, .118, 1.015)
        g.box('wood_red', x, y, z+1.015, .137, .137, .044)

    def rail(p, q, n):
        # Red fretwork. The pattern follows the raking stringer on each flight.
        def seg(a, b, z, height):
            # Build rectangular, not tubular, rails along the measured slope.
            u = (b-a).cross(Vector((0, 0, 1))).normalized()
            w = .039 if z > .86 else .022
            pts = [v+i*w*u+Vector((0, 0, z+j*height/2)) for v in (a,b)
                   for i,j in ((-1,-1),(-1,1),(1,1),(1,-1))]
            g.add('wood_rail', pts, [(3,2,1,0), (4,5,6,7)]+
                  [(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)])

        for z in (.075, .478, .938):
            seg(p, q, z, .072 if z>.9 else .046)
        for i in range(n):
            a, b = p.lerp(q,i/n), p.lerp(q,(i+1)/n)
            x, y, z = a
            g.box('wood_rail', x, y, z+.501, .048, .048, .883)
            u, v = a.lerp(b, .234), a.lerp(b, .766)
            for h in (.261, .692):
                seg(u, v, h, .038)
            for x, y, z in [u, v]:
                g.box('wood_red', x, y, z+.478, .039, .039, .454)

    for p in (start, corner, end, head, outer):
        post(p)
    rail(start, corner, 2)
    rail(corner, end, 8)
    rail(end, head, 10)
    rail(head, outer, 3)

    # Worn city bricks and pale mortar along the flight.
    shades = ('brick_a','brick_c','brick_b','brick_d','brick_c','brick_b','brick_a')
    for i in range(16):
        y = turn-run*(i+.5)
        z = F1+(i+5)*RISE
        g.box('joint', d*4.281, y, z+.553, .029, run, 1.10)
        for row in range(7):
            g.box(shades[(3*i+row)%7], d*4.267, y, z+.078+.156*row, .026, run-.009, .147)
    # Vertical bond at the stair landing.
    for j in range(11):
        x = d*(2.285+j*.183)
        for k in range(3):
            g.box(shades[(j+5*k)%7], x, -2.552, 2.086+k*.643, .17, .049, .628)


def crane(g, x, y, r):
    # A newly drawn white bird and cloud scrolls, viewed from below.
    def mark(material, coords, layer):
        ring = [(x+u*r, y+v*r) for u,v in coords]
        area = sum(a*d-b*c for (a,b),(c,d) in zip(ring, ring[1:]+ring[:1]))
        z = 4.205-.0017*layer
        g.wall(material, ring if area>0 else ring[::-1], z, z+.0019)

    mark('wing', [(-.24,-.09),(-.19,.03),(-.081,.124),(.154,.092),(.366,-.037),
                  (.505,-.216),(.29,-.144),(.32,-.23),(.037,-.116)], 3)
    for s in (-1, 1):
        mark('wing', [(-.11,.039),(s*.33,.294),(s*.70,.439),(s*.805,.373),
                      (s*.41,.194),(s*.25,.023),(s*.081,-.046)], 4)
        for i in range(6):
            a = .202+i*.079
            mark('wing', [(s*a,.133+i*.041),(s*(a+.116),.22+i*.028),
                          (s*(a+.174),-.115+i*.024),(s*(a+.061),.042+i*.024)], 5+i)
    mark('wing', [(-.21,-.06),(-.29,.011),(-.323,.192),(-.274,.295),(-.205,.301),
                  (-.156,.21),(-.205,.239),(-.245,.191),(-.213,.099),(-.081,.008)], 11)
    mark('gold', [(-.221,.245),(-.107,.251),(-.159,.34)], 12)
    for s in (-1, 1):
        for i in range(3):
            c = s*(.12+i*.216)
            h = -.477+.153*cos(i*2.21)
            mark('vermilion', [(c-.12,h),(c-.069,h+.094),(c+.026,h+.101),
                                (c+.115,h+.01),(c+.04,h+.041),(c-.044,h+.034)], 2)


def panels(g):
    # Four-by-four coffer field and two wider transitional panels.
    def cell(x, y, w, d):
        g.box('teal', x, y, 4.253, w, d, .062)
        for a in (-1, 1):
            g.box('gold', x+a*(w/2-.033), y, 4.219, .013, d-.055, .01)
            g.box('gold', x, y+a*(d/2-.033), 4.219, w-.055, .013, .01)
        r = .355*min(w,d)
        for mat, size, z in [('gold', r, 4.214),('wood_dark', r-.015, 4.21)]:
            g.rod(mat, (x,y,z), (x,y,z+.014), size, n=40)
        crane(g, x, y, r)
    for i in range(5):
        g.box('wood_dark', (i-2)*1.035, -6.68, 4.256, .079, 4.20, .194)
        g.box('wood_dark', 0, -6.68+(i-2)*1.035, 4.253, 4.193, .081, .192)
    for i in range(4):
        for j in range(4):
            cell((i-1.5)*1.035, -6.68+(j-1.5)*1.035, .968, .968)
    for d in (-1, 1):
        cell(d*1.031, -3.518, 1.966, 1.59)
        g.box('wood_ink', d*2.079, -3.509, 4.23, .139, 1.708, .208)
    for y in (-8.944,-4.397):
        g.box('wood_ink', 0, y, 4.204, 4.692, .401, .244)
        g.box('gold', 0, y, 4.076, 4.42, .011, .015)
    # Luminous central skylight over the transverse corridor.
    g.box('opal', 0, -.422, 4.221, 2.16, 2.408, .043)
    for i in range(6):
        g.box('wood_ink', (i-2.5)*.432, -.422, 4.188, .031, 2.43, .034)
        g.box('wood_ink', 0, -.422+(i-2.5)*.482, 4.187, 2.184, .033, .035)


def joinery(g):
    for side in (-1, 1):
        for y in (-4.397, -8.944):
            x = side*2.39
            g.box('wood_red', x, y, 2.69, .381, .38, 2.844)
            g.box('wood_ink', x, y, 2.729, .387, .387, 2.065)
            for z in (1.69, 3.77):
                g.box('gold', x, y, z, .394, .394, .013)
            for off in (-.153, .153):
                g.box('teal', x+off, y-.194, 2.729, .008, .008, 1.953)
        # A vertical paper lantern scaled against the beam and plaque in the film.
        x, y = side*2.39, -4.714
        g.box('wood_ink', x, y+.093, 3.159, .207, .12, .931)
        g.box('opal', x, y, 3.159, .165, .121, .89)
        for dx in (-.088, .088):
            g.box('wood_dark', x+dx, y-.055, 3.159, .018, .024, .901)
        for dz in (-.445, -.012, .445):
            g.box('wood_dark', x, y, 3.159+dz, .203, .164, .023)
        light = bpy.data.lights.new('north_sconce_04', 'POINT')
        light.energy, light.color, light.shadow_soft_size = 32., (1.,.611,.305), .24
        ob = bpy.data.objects.new('north_sconce_04', light)
        bpy.data.collections['North | Interior'].objects.link(ob)
        ob.location = (x, y-.218, 3.157)
    # Plaque on the transverse beam. Bottom is 3.36 m above local grade.
    g.box('wood_ink', 0, -2.491, 4.171, 4.491, .189, .248)
    g.box('wood_dark', 0, -2.59, 3.722, 2.305, .139, .711)
    for s in (-1, 1):
        g.box('gold', s*1.105, -2.664, 3.722, .014, .012, .646)
        g.box('gold', 0, -2.664, 3.722+s*.319, 2.206, .012, .014)
        g.box('wood_rail', s*1.146, -2.598, 3.722, .061, .167, .725)


def sign(palette):
    # Re-typeset right to left in Noto Serif CJK. No extraction of calligraphy.
    curve = bpy.data.curves.new('Gulou inscription', 'FONT')
    curve.font = bpy.data.fonts.load(str(FONT))
    curve.body = '源 思 水 飲'
    curve.align_x, curve.align_y = 'CENTER', 'CENTER'
    curve.size, curve.resolution_u = .51, 4
    curve.extrude = .003
    text = bpy.data.objects.new('Typeset inscription', curve)
    col = bpy.data.collections['North | Interior']
    col.objects.link(text)
    bpy.context.view_layer.update()
    mesh = bpy.data.meshes.new_from_object(text.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    if len(mesh.polygons) < 300:
        raise ValueError('CJK font did not produce outlines')
    scale = 1.782/max(.001, text.dimensions.x)
    for v in mesh.vertices:
        u, w, depth = v.co
        v.co = (u*scale, -2.670-depth, 3.722+w*scale)
    mesh.update()
    model.uv0(mesh)
    name = PREFIX+'inscription_04'
    mesh.name = name
    mesh.materials.append(palette['gold'])
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.parent = bpy.data.objects[PREFIX+'lobby_01']
    bpy.data.objects.remove(text, do_unlink=True)
    return obj


def retire_old_layout(scene):
    # Only the in-memory copy is changed. Original 03 and first-pass files stay intact.
    for ob in scene.objects:
        if ob.type != 'MESH':
            continue
        if ob.name.startswith((PREFIX+'lobby_east_', PREFIX+'lobby_west_')):
            ob.hide_render = ob.hide_viewport = True
        if ob.name.startswith((PREFIX+'lobby_hall_', PREFIX+'fittings_03', PREFIX+'hall_04')):
            def remove_pendant(mesh):
                selected = [v for v in mesh.verts if abs(v.co.x)<.56 and
                            abs(v.co.y+6.653)<.56 and 3.46<v.co.z<4.356]
                if selected:
                    bmesh.ops.delete(mesh, geom=selected, context='VERTS')
            base.edit(ob, remove_pendant)
    # Keep the existing point as soft indirect fill outside the ceiling.
    light = scene.objects['Pendant'].data
    light.energy = 53.
    light.shadow_soft_size = .65


def main(source, dest):
    dest.mkdir(parents=True, exist_ok=False)
    scene = shoot.load(source)
    if PREFIX+'hall_04' not in scene.objects or PREFIX+'stairs_04' in scene.objects:
        raise ValueError('Expected North 04 first pass')
    poses = {o.name:shoot.pose(o) for o in scene.objects if o.type=='CAMERA'}
    retire_old_layout(scene)
    palette = colours()
    objects = [sign(palette)]
    for label, func, bevel in [('drums', drum, .003), ('coffers', panels, 0),
                               ('screens', joinery, .002), ('stairs', None, .003)]:
        g = Parts()
        if func:
            func(g)
        else:
            for side in (-1, 1):
                flight(g, side)
        objects.append(scaffold(label, g, palette, bevel))
    added = {ob.name:len(ob.data.loop_triangles) for ob in objects}
    bpy.context.view_layer.update()
    target = dest/'north.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True, relative_remap=False)
    scene = shoot.load(target)
    if poses != {o.name:shoot.pose(o) for o in scene.objects if o.type=='CAMERA'}:
        raise ValueError('Camera drift')
    report = dict(source_hash=hashlib.sha256(source.read_bytes()).hexdigest(),
                  sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
                  cameras=list(poses), base_triangles=added, probes=base.verify(),
                  diffuse_linear={m.name:list(m.diffuse_color) for m in bpy.data.materials
                                  if m.name.startswith('gulou_mat_north_') and m.name.endswith('_04')})
    (dest/'north.json').write_text(json.dumps(report, indent=2)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('dest', type=Path)
    args = parser.parse_args()
    main(args.source.resolve(), args.dest.resolve())
