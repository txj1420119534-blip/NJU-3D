"""Distant context and an optional moving cloud shadow for high Xianlin views.

No change to the terrain mesh, road widths on campus, vegetation, sun angles,
route masks, measured focus geometry, or saved file.
"""

import json
from hashlib import sha256
from pathlib import Path

import bpy

BASE = Path(__file__).resolve().parents[1] / 'skyline'


def clouds(scene):
    """A broad transmission pattern at 2 km above the campus, travelling NE."""
    if bpy.data.objects.get('xl_HighCloud'):
        raise ValueError('Use a clean assembly')
    mesh = bpy.data.meshes.new('xl_HighCloud')
    mesh.from_pydata(
        [(x, y, 2060.0) for x, y in [(-14000, -14000), (14000, -14000), (14000, 14000), (-14000, 14000)]],
        [],
        [(0, 1, 2, 3)],
    )
    ob = bpy.data.objects.new(mesh.name, mesh)
    scene.collection.objects.link(ob)
    for flag in ('camera', 'diffuse', 'glossy', 'transmission', 'volume_scatter'):
        setattr(ob, 'visible_' + flag, False)
    ob.visible_shadow = True
    mat = bpy.data.materials.new('xl_high_cloud_transmission')
    mesh.materials.append(mat)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()

    def node(name, x, y=0):
        obj = tree.nodes.new('ShaderNode' + name)
        obj.location = (x, y)
        return obj

    # Offset the texture instead of moving the geometry. The local UV frame
    # remains in metres. Solar azimuth and elevation come from the scene lamp.
    tc = node('TexCoord', -1250)
    shift = node('VectorMath', -1030)
    shift.operation = 'ADD'
    tree.links.new(tc.outputs['Object'], shift.inputs[0])
    channel = shift.inputs[1]
    speed = (4.75, 1.85)
    for frame in (1, scene.frame_end):
        delta = (frame - 1) * scene.render.fps_base / scene.render.fps
        channel.default_value = (-speed[0] * delta, -speed[1] * delta, 0.0)
        channel.keyframe_insert('default_value', frame=frame)
    for curve in tree.animation_data.action.fcurves:
        for pt in curve.keyframe_points:
            pt.interpolation = 'LINEAR'
    noise = node('TexNoise', -795)
    noise.inputs['Scale'].default_value = 0.00116
    noise.inputs['Detail'].default_value = 4.6
    noise.inputs['Roughness'].default_value = 0.498
    noise.inputs['Distortion'].default_value = 0.153
    tree.links.new(shift.outputs[0], noise.inputs['Vector'])
    ramp = node('ValToRGB', -517)
    for v, a, value in zip(ramp.color_ramp.elements, (0.405, 0.664), (0.992, 0.259)):
        v.position = a
        v.color = (value, value, value, 1)
    ramp.color_ramp.interpolation = 'EASE'
    tree.links.new(noise.outputs['Fac'], ramp.inputs[0])
    clear = node('BsdfTransparent', -196)
    tree.links.new(ramp.outputs[0], clear.inputs[0])
    tree.links.new(clear.outputs[0], node('OutputMaterial', 56).inputs[0])
    return dict(layer_height_m=2060, velocity_m_s=list(speed), initial_frame=1, final_frame=scene.frame_end)


def streets(scene, folder):
    meta = json.loads((folder / 'Streets.json').read_bytes())
    path = folder / 'Streets.png'
    if (
        sha256(path.read_bytes()).hexdigest() != meta['sha256']
        or meta['bounds'] != [-2680, -1712, 2440, 3408]
        or meta['source_sha256'] != sha256((BASE / 'streets.json').read_bytes()).hexdigest()
        or meta['origin'] != [684449.8279712782, 3554970.995896871]
    ):
        raise ValueError('Rebuild the aerial coverage raster with the current map')
    sheet = bpy.data.images.load(str(path.resolve()), check_existing=False)
    if tuple(sheet.size) != (5120, 5120) or sheet.depth != 32 or sheet.alpha_mode != 'STRAIGHT':
        raise ValueError('Expected a 1 m RGBA grid with unassociated colour')
    # Both distant materials sample the same north-up 16 km regional atlas.
    # Blender reads UV from the bottom left. The PNG row origin is top left.
    west, south, east, north = meta['bounds']
    indices = []
    for key in ('rural', 'hills'):
        mat = bpy.data.materials['xl_mat_' + key]
        if mat.library or mat.get('pbr') != 'cover':
            raise ValueError('Use the existing regional materials on the local campus surface')
        tree = mat.node_tree
        (old,) = [
            n
            for n in tree.nodes
            if n.type == 'TEX_IMAGE' and n.image and n.image.name.startswith('cover.png')
        ]
        before = [e.to_socket for e in old.outputs['Color'].links]
        if not before:
            raise ValueError('Missing regional colour input')
        uv = old.inputs['Vector'].links[0].from_socket
        scale = tree.nodes.new('ShaderNodeVectorMath')
        scale.operation = 'MULTIPLY'
        scale.location = (-1610, 1007)
        scale.inputs[1].default_value = (16000 / (east - west), 16000 / (north - south), 1)
        tree.links.new(uv, scale.inputs[0])
        move = tree.nodes.new('ShaderNodeVectorMath')
        move.operation = 'ADD'
        move.location = (-1382, 1007)
        move.inputs[1].default_value = (
            -(8000 + west) / (east - west),
            -(8000 + south) / (north - south),
            0,
        )
        tree.links.new(scale.outputs[0], move.inputs[0])
        painter = tree.nodes.new('ShaderNodeTexImage')
        painter.image = sheet
        painter.interpolation = 'Linear'
        painter.extension = 'CLIP'
        painter.location = (-1069, 1007)
        tree.links.new(move.outputs[0], painter.inputs[0])
        mix = tree.nodes.new('ShaderNodeMixRGB')
        mix.location = (-703, 741)
        tree.links.new(painter.outputs['Alpha'], mix.inputs[0])
        tree.links.new(old.outputs['Color'], mix.inputs[1])
        tree.links.new(painter.outputs['Color'], mix.inputs[2])
        for socket in before:
            tree.links.new(mix.outputs[0], socket)
        indices.append(mat.name)
    return dict(distant_surface=indices, raster=meta['sha256'], bounds=meta['bounds'])
