"""Check metric sampling on one lab-sized instance and a scale-applied twin.

Run with the original unmodified Surfaces.blend. This calibration does not
depend on private files or on the campus. The wall uses a measured instance
transform from the model and a CC0 brick finish for visible mortar spacing.
"""

import argparse
import json
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import atelier
import metric
import nodes
import studio


def rig(threads):
    scene = bpy.data.scenes.new('Comparison')
    bpy.context.window.scene = scene
    world = bpy.data.worlds.new('Studio')
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes.get('Background').inputs['Color'].default_value = (0.136, 0.157, 0.202, 1)
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 12
    scene.cycles.use_denoising = True
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.max_bounces = 3
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = threads
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 312
    scene.render.resolution_percentage = 100
    image = scene.render.image_settings
    image.file_format = 'PNG'
    image.color_depth = '16'
    image.color_mode = 'RGB'
    bpy.ops.object.camera_add(location=(0, -5, 0))
    cam = bpy.context.object
    studio.look(cam)
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = 3.54
    scene.camera = cam
    studio.light('Softbox', (-2.73, -1.63, 1.916), (2.23, 0.97), 193, (1, 0.864, 0.717))
    studio.light('Side', (2.3, -0.64, -0.47), (0.65, 1.543), 47, (0.697, 0.874, 1))
    return scene


def expose(scene, path):
    scene.render.filepath = str(path)
    if bpy.ops.render.render(write_still=True) != {'FINISHED'}:
        raise RuntimeError('Cannot render ' + path.name)
    image = bpy.data.images.load(str(path), check_existing=False)
    image.colorspace_settings.name = 'Non-Color'
    w, h = image.size
    if (w, h) != (1280, 312):
        raise ValueError('Unexpected plate size')
    pixels = np.empty((h, w, 4), dtype='f')
    image.pixels.foreach_get(pixels.ravel())
    bpy.data.images.remove(image)
    # Ignore the surround and subpixel coverage of the geometry boundary.
    return pixels[18:-18, 56:-56, :3].copy() * 255


def run(src, out, threads):
    if bpy.ops.wm.open_mainfile(filepath=str(src), load_ui=False, use_scripts=False) != {'FINISHED'}:
        raise ValueError('Cannot open material studio')
    nodes.check()
    (brick,) = (m for m in bpy.data.materials if m.get('xl_finish') == 'Brickwork' and m.asset_data)
    material = brick.copy()
    scene = rig(threads)
    scale = 5.171
    corners = np.array([[-0.325, 0, -0.384], [0.325, 0, -0.384], [0.325, 0, 0.384], [-0.325, 0, 0.384]])

    def add(name, geo):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(geo.tolist(), [], [(0, 1, 2, 3)])
        mesh.materials.append(material)
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        scene.collection.objects.link(obj)
        return obj

    wall = add('Shared bay', corners)
    wall.scale.x = scale
    other = wall.copy()
    scene.collection.objects.link(other)
    other.location.x = 6
    other.scale.x = 1
    applied = add('Fixed reference', corners * [scale, 1, 1])
    result = metric.map_meshes({material: 'Brickwork'}, nodes.RECIPES)
    if result['shared_scale'] != 1 or result['shared_users'] != 2 or wall.data != other.data:
        raise ValueError('Expected one shared mesh and one separate grid')
    out.mkdir(parents=True, exist_ok=False)
    applied.hide_render = True
    before = expose(scene, out / 'Before.png')
    atelier.apply_scale()
    if atelier.check_scale() != 1:
        raise ValueError('Check the shared basis')
    corrected = expose(scene, out / 'After.png')
    wall.hide_render = True
    applied.hide_render = False
    known = expose(scene, out / 'Applied.png')
    old, now = (float(np.abs(img - known).mean()) for img in (before, corrected))
    if not (0 <= now < 0.2 * old and now < 3.0):
        raise ValueError(f'Inspect the three renders. RGB errors {old} / {now}')
    details = dict(
        scale=scale, width_m=scale * 0.65, height_m=0.768, before_mae255=old, after_mae255=now, **result
    )
    (out / 'Gauge.json').write_text(json.dumps(details, indent=2) + '\n')
    print(details)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('studio', type=Path)
    p.add_argument('out', type=Path)
    p.add_argument('--threads', type=int, default=4)
    args = p.parse_args(sys.argv[sys.argv.index('--') + 1 :])
    if not 1 <= args.threads <= 256:
        p.error('Invalid thread count')
    run(args.studio.resolve(strict=True), args.out.resolve(), args.threads)
