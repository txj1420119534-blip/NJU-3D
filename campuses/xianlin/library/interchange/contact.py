"""Photograph the source or a fresh GLB import using exactly the same studio.

The GLB contains no light rig or cameras. Add only the source camera/light
collections and the review plane for this test. Leave both assets untouched.
"""

import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'campus'))
from alignment import OFFSET


def test(a):
    source = a.assembly / 'buildings/library/library.blend'
    card = json.loads(source.with_suffix('.json').read_text())
    if not 1 <= a.samples <= 4096 or not 64 <= a.width <= 8192:
        raise ValueError('Camera settings')
    if not set(a.shots) <= set(card['cameras']) or len(set(a.shots)) != len(a.shots):
        raise ValueError('Use distinct camera keys from library.json')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.unit_settings.system = 'METRIC'
    s.unit_settings.scale_length = 1.0
    light_keys = [card['lights'], card['views'], card['sun']]
    if a.glb:
        edition = 'glTF'
        file = a.glb
        if bpy.ops.import_scene.gltf(
            filepath=str(file.resolve()), merge_vertices=False, import_shading='NORMALS'
        ) != {'FINISHED'}:
            raise ValueError('Import failed')
        if (
            not bpy.data.objects.get('XL_DuXia')
            or (bpy.data.objects['XL_DuXia'].location - Vector(OFFSET)).length > 1e-5
        ):
            raise ValueError('Expected the standalone GLB in project coordinates')
        if any(o.type not in ('MESH', 'EMPTY') for o in s.objects):
            raise ValueError('Unexpected cameras or light sources')
    else:
        edition = 'Blender'
        file = source
        light_keys.append(card['root'])
    with file.open('rb') as f:
        sha = hashlib.file_digest(f, 'sha256').hexdigest()
    with bpy.data.libraries.load(str(source.resolve()), link=False) as (src, dst):
        if not set(light_keys) <= set(src.collections):
            raise ValueError('Missing study collections')
        # bpy rewrites the assigned list in place on exit. Retain the string
        # keys so the source root is distinguished from the three light rigs.
        dst.collections = light_keys.copy()
        dst.worlds = ['XL Studio']
    for k, col in zip(light_keys, dst.collections, strict=True):
        if col is None or col.name != k:
            raise ValueError(f'Expected the registered collection {k}, got {col}')
        s.collection.children.link(col)
        if k != card['root'] and any(o.type not in ('LIGHT', 'CAMERA') for o in col.all_objects):
            raise ValueError(f'The lighting rig {k} contains geometry')
        if k == card['root'] and sum(o.type == 'MESH' for o in col.all_objects) != card['objects']:
            raise ValueError('Unexpected mesh count in library source')
        for o in col.all_objects:
            if o.parent is None:
                o.location += Vector(OFFSET)
    # The east title is a separate assembly component, not part of the
    # permanent interior library. Include it in both sides of a local test.
    if not a.glb and a.sign:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from handoff import plaque

        title = plaque(a.assembly / 'landscape/gates/DuXiaInscription.npz', s.collection)
        title.location += Vector(OFFSET)
    title = s.objects.get('XL_DuXia_Title')
    if a.sign and title is None:
        raise ValueError('Requested an inscription but the GLB does not have one')
    if sum(o.type == 'MESH' for o in s.objects) != card['objects'] + int(title is not None):
        raise ValueError('Unexpected number of scene meshes')
    title_faces = len(title.data.polygons) if title else 0
    s.world = dst.worlds[0]
    tex = s.world.node_tree.nodes.new('ShaderNodeTexSky')
    tex.sky_type = 'NISHITA'
    tex.sun_disc = False
    tex.sun_elevation = 0.79
    tex.sun_rotation = -0.49
    tex.dust_density = 2.4
    bg = s.world.node_tree.nodes['Background']
    s.world.node_tree.links.new(tex.outputs['Color'], bg.inputs[0])
    bg.inputs[1].default_value = 0.30
    # A neutral receiver defines the doorstep and keeps the test independent
    # of the outdoors assets absent in the standalone file.
    bpy.ops.mesh.primitive_plane_add(size=3200.0, location=(0, 0, -0.071))
    plane = bpy.context.object
    plane.name = 'Temporary studio ground'
    mat = bpy.data.materials.new('Temporary studio matte')
    mat.use_nodes = True
    p = mat.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value = (0.38, 0.36, 0.308, 1.0)
    p.inputs['Roughness'].default_value = 0.68
    plane.data.materials.append(mat)
    bpy.context.view_layer.update()
    s.render.engine = 'CYCLES'
    s.cycles.samples = a.samples
    s.cycles.sample_clamp_indirect = 5.0
    s.cycles.max_bounces = 6
    s.cycles.transparent_max_bounces = 16
    s.cycles.diffuse_bounces = 3
    s.cycles.glossy_bounces = 3
    s.cycles.seed = 2009
    s.cycles.use_adaptive_sampling = False
    s.cycles.use_denoising = True
    s.cycles.denoiser = 'OPENIMAGEDENOISE'
    s.render.threads_mode = 'FIXED'
    s.render.threads = a.threads
    s.render.use_persistent_data = True
    s.render.resolution_x = a.width
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_depth = '8'
    s.render.image_settings.color_mode = 'RGB'
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - Medium High Contrast'
    a.dest.mkdir(exist_ok=False)
    for key in a.shots:
        cam = bpy.data.objects['xl_dx_' + key]
        q = card['cameras'][key]
        if cam.type != 'CAMERA' or (cam.location - Vector(OFFSET) - Vector(q['eye'])).length > 0.0002:
            raise ValueError('Unexpected camera frame ' + key)
        x, y = q.get('size', [16, 9])
        s.camera = cam
        s.render.resolution_y = round(a.width * y / x)
        s.view_settings.exposure = a.ev
        path = a.dest / (key + '.png')
        s.render.filepath = str(path.resolve())
        origin = time.monotonic()
        bpy.ops.render.render(write_still=True)
        stats = dict(
            view=key,
            format=edition,
            title_faces=title_faces,
            asset=sha,
            camera=[list(v) for v in cam.matrix_world],
            lens=cam.data.lens,
            shift=[cam.data.shift_x, cam.data.shift_y],
            width=s.render.resolution_x,
            height=s.render.resolution_y,
            samples=a.samples,
            ev=a.ev,
            seconds=round(time.monotonic() - origin, 3),
        )
        with path.with_suffix('.json').open('x') as f:
            json.dump(stats, f, indent=1, allow_nan=False)
        print('Photographed', edition, key, stats['seconds'], flush=True)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('assembly', type=Path)
    cli.add_argument('dest', type=Path)
    cli.add_argument('shots', nargs='+')
    cli.add_argument('--glb', type=Path)
    cli.add_argument(
        '--sign',
        action='store_true',
        help='Local studio only. Include the east title in Blender or require it in the GLB.',
    )
    cli.add_argument('--width', type=int, default=960)
    cli.add_argument('--samples', type=int, default=8)
    cli.add_argument('--threads', type=int, default=2)
    cli.add_argument('--ev', type=float, default=0.0)
    try:
        test(cli.parse_args())
    finally:
        bpy.ops.wm.read_factory_settings(use_empty=True)
