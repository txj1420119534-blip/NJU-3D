"""Cycles swatches for the hammered face, gold paint, stonework and flutes."""

from pathlib import Path
import argparse
import json
import sys
import tempfile

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import transfer

sys.path[:0] = [str(transfer.INTERCHANGE), str(transfer.SITE / 'campus')]
import dye
import studio
import tablets


def swatch(material, site, tag):
    face = next(n for n in material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bump = next((n for n in material.node_tree.nodes if n.type == 'BUMP'), None)
    rise = 0.0
    if bump:
        rise = bump.inputs['Distance'].default_value * bump.inputs['Strength'].default_value
    rough = face.inputs['Roughness']
    rough = rough.default_value
    period = [0.98, 0.98]
    middle = 0.0
    y = 0.0
    pitch = 0.0
    if tag in ('leaf_gold', 'gilt'):
        period = [0.657, 0.657]
    elif tag == 'gate_wall':
        period = [1.528, 2.488]
        middle = tablets.CAP / 2.0
        y = tablets.WALL[0]
    elif tag == 'stone_838384':
        period = [2.586, 3.08]
        middle = tablets.HIGH * 0.5
        y = tablets.FRONT
        pitch = tablets.TILT
    elif tag == 'bush_hammer':
        period = [0.574, 0.574]
        middle = tablets.HIGH * 0.5
        y = tablets.FRONT
        pitch = tablets.TILT
    return dict(
        key=tag,
        base=list(material.diffuse_color[:3]),
        opacity=1.0,
        rough=rough,
        metal=face.inputs['Metallic'].default_value,
        emission=[0.0, 0.0, 0.0],
        intensity=0.0,
        rise=rise,
        period=period,
        middle=middle,
        front=y,
        tilt=pitch,
        frame=site,
        maps={},
    )


def card(scene, material, info, frame, scale):
    # The main material uses object coordinates on pre-positioned vertices.
    # Render a plane in the same frame. Vertical changes in the rain stain
    # remain aligned to the two copings, independent of the atlas position.
    tree = material.node_tree
    coord = tree.nodes.new('ShaderNodeAttribute')
    coord.attribute_name = 'Location'
    for n in list(tree.nodes):
        if n.type == 'TEX_COORD':
            for link in list(n.outputs['Object'].links):
                tree.links.new(coord.outputs['Vector'], link.to_socket)
    flat, bump, ob = dye.patch(scene, material, info, 0.5, 0.5, scale)
    where = ob.data.attributes.new('Location', 'FLOAT_VECTOR', 'POINT')
    for i, v in enumerate(ob.data.vertices):
        z = v.co.y + info['middle']
        y = info['front'] + z * info['tilt']
        q = (np.array([v.co.x, y, z]) @ transfer.basis(frame)) + frame['anchor_m']
        where.data[i].vector = q
    return flat, bump, ob


def bake(anchors, dest, size, samples, threads):
    if size not in (64, 128, 256, 512, 1024) or not 1 <= samples <= 64 or threads < 1:
        raise ValueError('Unexpected swatch settings')
    dest.mkdir()
    data = transfer.read(anchors)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    r = scene.render
    r.engine = 'CYCLES'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.pixel_filter_type = 'BOX'
    r.resolution_percentage = 100
    r.threads_mode = 'FIXED'
    r.threads = threads
    camera = bpy.data.cameras.new('Survey')
    camera.type = 'ORTHO'
    camera.ortho_scale = 1.0
    scene.camera = bpy.data.objects.new('Eye', camera)
    scene.collection.objects.link(scene.camera)
    scene.camera.location = (0.5, 0.5, 5)
    maker = studio.Surfaces()
    result = {}
    for site, q in data.items():
        for tag in sorted({k for block in q['parts'].values() for k in block['slots']}):
            if tag in result:
                raise ValueError('Name must specify one entrance ' + tag)
            mat = maker(tag)
            row = swatch(mat, site, tag)
            result[tag] = row
            if (
                row['rise']
                or next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
                .inputs['Base Color']
                .is_linked
            ):
                # Bound memory even at 1k for the full-height stone, using
                # smaller cells for low-frequency or near-uniform surfaces.
                side = size
                if size >= 256 and tag not in (
                    'bush_hammer',
                    'leaf_gold',
                    'gilt',
                    'stone_838384',
                    'gate_wall',
                ):
                    side = size // 2
                pad = side // 8
                width = side + 2 * pad
                flat, bump, ob = card(scene, mat, row, q, width / side)
                with tempfile.TemporaryDirectory(dir=dest) as w:
                    color = dye.sample(scene, Path(w), 'base', width)[:, :, :3]
                    if bump and bump.is_linked:
                        mat.node_tree.links.new(bump.links[0].from_socket, flat.inputs[0])
                        grit = dye.sample(scene, Path(w), 'height', width)[:, :, 0]
                    else:
                        grit = np.full((width, width), 0.5, dtype='f')
                    control = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs[
                        'Roughness'
                    ]
                    if control.is_linked:
                        mat.node_tree.links.new(control.links[0].from_socket, flat.inputs[0])
                        values = dye.sample(scene, Path(w), 'roughness', width)[:, :, 0]
                    else:
                        values = np.full((width, width), control.default_value, dtype='f')
                    dye.convert(dest, row, color, grit, pad, roughness=values)
                bpy.data.objects.remove(ob, do_unlink=True)
            print('Swatch', tag, row.get('edge', 0), len(row['maps']), flush=True)
    with (dest / 'materials.json').open('x', encoding='utf8') as f:
        json.dump(
            dict(anchors=transfer.sha(anchors), size=size, samples=samples, materials=result), f, indent=2
        )


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('anchors', type=Path)
    parser.add_argument('dest', type=Path)
    parser.add_argument('--size', type=int, default=512)
    parser.add_argument('--samples', type=int, default=8)
    parser.add_argument('--threads', type=int, default=2)
    bake(**vars(parser.parse_args()))
