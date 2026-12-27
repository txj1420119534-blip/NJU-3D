"""Non-destructive, metric North 04 entrance pass on the assembled North 03 library."""
import argparse
import hashlib
import json
from math import cos, pi, sin, tau
from pathlib import Path
import sys

import bpy

GULOU = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(GULOU / directory) for directory in ('campus', 'study', 'court')]
import model
import north as base
import shoot
from fabric import Parts


def finish(material):
    """Layer local runoff, pores and lacquer over the packed albedo and normal maps."""
    family = material.get('study03')
    if family not in ('granite', 'brick', 'rail', 'veneer', 'glaze', 'brass', 'glass', 'terrazzo'):
        return False
    tree = material.node_tree
    shader = tree.nodes.get('Principled BSDF')
    if not shader:
        return False
    sockets = shader.inputs
    if family in ('rail', 'veneer', 'terrazzo', 'glass', 'brass'):
        gloss = {'rail': (.38, .18), 'veneer': (.23, .26), 'terrazzo': (.24, .30),
                 'glass': (.38, .08), 'brass': (.12, .27)}
        weight, rough = gloss[family]
        sockets['Coat Weight'].default_value = weight
        sockets['Coat Roughness'].default_value = rough
        if family == 'glass':
            sockets['IOR'].default_value = 1.51
        return True

    def node(kind, x, y):
        n = tree.nodes.new('ShaderNode' + kind)
        n.label = 'IV / ' + family
        n.location = (x, y)
        return n

    connect = tree.links.new
    coord = node('TexCoord', -1340, -780).outputs['Object']
    stretch = node('VectorMath', -1120, -780)
    stretch.operation = 'MULTIPLY'
    stretch.inputs[1].default_value = (1, 1, .21 if family != 'glaze' else 1.)
    connect(coord, stretch.inputs[0])
    runoff = node('TexNoise', -900, -780)
    connect(stretch.outputs[0], runoff.inputs[0])
    runoff.inputs['Scale'].default_value = 3.8
    runoff.inputs['Detail'].default_value = 5.
    runoff.inputs['Roughness'].default_value = .64
    ramp = node('ValToRGB', -630, -780)
    dark, clean = ramp.color_ramp.elements
    dark.position = .28
    clean.position = .67
    dark.color, clean.color = {
        'brick': ((.35, .405, .39, 1), (.91, .99, 1, 1)),
        'granite': ((.27, .25, .20, 1), (.91, .925, .895, 1)),
        'glaze': ((.51, .52, .45, 1), (.98, .99, 1, 1)),
    }[family]
    connect(runoff.outputs['Fac'], ramp.inputs[0])
    tint = node('MixRGB', -330, -780)
    tint.blend_type = 'MULTIPLY'
    tint.inputs[0].default_value = 1.
    color = sockets['Base Color']
    if color.is_linked:
        connect(color.links[0].from_socket, tint.inputs[1])
    else:
        tint.inputs[1].default_value = color.default_value
    connect(ramp.outputs[0], tint.inputs[2])
    connect(tint.outputs[0], color)
    if family != 'glaze':
        pore = node('TexNoise', -890, -1180)
        connect(coord, pore.inputs[0])
        pore.inputs['Scale'].default_value = 168.
        pore.inputs['Detail'].default_value = 2.
        bump = node('Bump', -330, -1160)
        bump.inputs['Strength'].default_value = .31
        bump.inputs['Distance'].default_value = .0024
        if sockets['Normal'].is_linked:
            connect(sockets['Normal'].links[0].from_socket, bump.inputs['Normal'])
        connect(pore.outputs['Fac'], bump.inputs['Height'])
        connect(bump.outputs[0], sockets['Normal'])
    return True


def portal(g):
    # Stone bands follow existing coursing and do not move the column centres.
    for x in (-2.488, -1.235, 1.235, 2.488):
        for z, w, y, h in ((1.261, .484, -12.18, .019), (1.439, .484, -12.18, .019),
                           (1.62, .509, -12.20, .023), (3.98, .491, -12.185, .019),
                           (4.15, .53, -12.199, .016)):
            g.box('stone', x, y, z, w, .023, h)
        for d in (-1, 1):
            g.box('stone', x+d*.18, -12.18, 1.35, .016, .023, .18)
            g.box('plinth', x+d*.054, -12.107, 2.74, .017, .006, 1.89)
            for i in range(3):
                g.box('sill', x+d*(.099+i*.047), -12.167, 3.867, .023, .019, .094)
        for i in range(8):
            a = tau*i/8
            g.rod('stone', (x, -12.169, 3.867),
                  (x+.054*cos(a), -12.168, 3.867+.054*sin(a)), .009, 1.65)
        g.rod('sill', (x, -12.169, 3.867), (x, -12.193, 3.867), .024, .71, 12)
    g.box('stone', 0, -12.247, 4.327, 5.638, .073, .044)
    for i in range(-24, 25):
        g.box('stone', i*.114, -12.318, 4.311, .068, .155, .072)
    # The fanlight retains the three-quarter-round timber profile of the source.
    for r, key in ((.945, 'oak'), (.491, 'oak'), (.167, 'gold')):
        def pos(t):
            return r*sin(t), -11.623, 3.246+.944*r*cos(t)
        for i in range(-24, 24):
            g.rod(key, pos(i*pi/48), pos((i+1)*pi/48), .012 if key == 'oak' else .008)
    for j in range(7):
        front = -14.59+j*.265
        top = (j+1)*base.F1/7
        g.rod('stone', (-2.927, front, top-.019), (2.927, front, top-.019), .012, n=8)
        for i in range(-3, 4):
            x = (i+(.25 if j%2 else -.25))*.875
            g.box('joint', x, front+.132, top, .006, .266, .004)
            g.box('joint', x, front, top-.0755, .006, .005, .151)


def hall(g):
    # Panel mouldings and inlay are hypotheses, removable as a single object.
    for sign in (-1, 1):
        x = 2.39*sign
        for y in (-4.397, -8.944):
            for z, h in ((1.68, .70), (2.94, .91), (3.827, .467)):
                d = .176 if z < 2 else .159
                for side in (-1, 1):
                    g.box('oak', x+side*.109, y+d, z, .019, .024, h)
                    g.box('oak', x, y+d, z+side*h*.5, .237, .024, .020)
                    g.box('walnut', x-sign*d, y+side*.096, z, .021, .015, h)
                    g.box('walnut', x-sign*d, y, z+side*h*.5, .021, .207, .015)
            for z in (1.29, 2.301, 3.492, 4.152):
                g.box('gold', x, y, z, .377, .377, .013)
        for dx in (-.085, .085):
            g.box('jade', sign*1.668+dx, -6.78, 1.068, .019, 5.809, .002)
        for j in range(21):
            g.box('ivory', sign*1.668, -9.46+j*.2675, 1.0695, .049, .049, .0015, pi/4)
    for rad, key, size in ((.24, 'oak', .022), (.464, 'oak', .019), (.507, 'gold', .011)):
        def pos(t):
            return rad*cos(t), -6.653+rad*sin(t), 4.315
        for i in range(56):
            g.rod(key, pos(tau*i/56), pos(tau*(i+1)/56), size)
    for i in range(16):
        t = tau*i/16
        g.box('walnut', .35*cos(t), -6.653+.35*sin(t), 4.315, .211, .046, .026, t)


def build(source, dest):
    dest.mkdir(parents=True, exist_ok=False)
    target = dest/'north.blend'
    scene = shoot.load(source)
    parent = scene.objects['gulou_bld_north_01']
    if 'gulou_bld_north_fittings_03' not in scene.objects or 'gulou_bld_north_portal_04' in scene.objects:
        raise ValueError('Expected a campus-03 North source')
    poses = {o.name: shoot.pose(o) for o in scene.objects if o.type == 'CAMERA'}
    changed = [m.name for m in bpy.data.materials if finish(m)]
    keys = dict(stone='stone_01', sill='sill_01', plinth='plinth_01', joint='north_joint_01',
                oak='craft_oak_03', walnut='craft_walnut_03', gold='craft_bronze_03',
                jade='craft_jade_03', ivory='craft_ivory_03')
    palette = {k:bpy.data.materials['gulou_mat_'+v] for k,v in keys.items()}
    additions = {}
    for key, func in (('portal', portal), ('hall', hall)):
        g = Parts()
        func(g)
        name = 'gulou_bld_north_'+key+'_04'
        mesh = g.mesh(name, palette)
        model.uv0(mesh)
        ob = bpy.data.objects.new(name, mesh)
        bpy.data.collections['North | Interior'].objects.link(ob)
        ob.parent = parent
        bevel = ob.modifiers.new('Worn arris', 'BEVEL')
        bevel.width = .0017
        bevel.segments = 2
        additions[name] = len(mesh.loop_triangles)
    bulb = scene.objects['Pendant'].data
    bulb.energy = 98.
    bulb.color = (1., .68, .384)
    bulb.shadow_soft_size = .187
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True, relative_remap=False)
    scene = shoot.load(target)
    if poses != {o.name: shoot.pose(o) for o in scene.objects if o.type == 'CAMERA'}:
        raise ValueError('Camera change on reload')
    report = dict(source_hash=hashlib.sha256(source.read_bytes()).hexdigest(),
                  sha256=hashlib.sha256(target.read_bytes()).hexdigest(), cameras=list(poses),
                  base_triangles=additions, materials=changed, probes=base.verify())
    (dest/'north.json').write_text(json.dumps(report, indent=2)+'\n')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source', type=Path)
    cli.add_argument('dest', type=Path)
    args = cli.parse_args()
    build(args.source.resolve(), args.dest.resolve())
