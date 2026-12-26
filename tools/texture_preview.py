"""Render the saved source and the two independent imports under identical light."""
from pathlib import Path
import sys

import bpy
from mathutils import Vector

root = Path(sys.argv[sys.argv.index("--") + 1]).resolve(strict=True) / "textures"
out = root / "previews"
out.mkdir()


def point_at(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()


for kind in ("source", "glb", "fbx"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    stem = root / kind / "marker"
    if kind == "source":
        bpy.ops.wm.open_mainfile(filepath=str(stem.with_suffix(".blend")), load_ui=False, use_scripts=False)
    elif kind == "glb":
        bpy.ops.import_scene.gltf(filepath=str(stem.with_suffix(".glb")))
    else:
        bpy.ops.import_scene.fbx(filepath=str(stem.with_suffix(".fbx")), use_image_search=False)

    scene = bpy.context.scene
    if len(bpy.data.images) != 3 or any(tuple(im.size) != (256, 256) for im in bpy.data.images):
        raise RuntimeError(f"{kind}: broken texture reference")
    for obj in scene.objects:
        obj.hide_render = not obj.name.endswith("_lod0")
    bpy.ops.mesh.primitive_plane_add(size=120, location=(2, 3, -.002))
    scene.world = bpy.data.worlds.new("Studio")
    scene.world.color = (.45, .5, .58)
    bpy.ops.object.light_add(type='AREA', location=(-1, .8, 5))
    key = bpy.context.object
    key.data.energy = 480
    key.data.shape = 'DISK'
    key.data.size = 2.3
    point_at(key, (2, 3, .75))
    bpy.ops.object.camera_add(location=(4.85, -2.3, 2.75))
    scene.camera = camera = bpy.context.object
    camera.data.lens = 62
    point_at(camera, (2, 3, .77))
    r = scene.render
    r.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 12
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    r.resolution_percentage = 100
    r.resolution_x, r.resolution_y = 576, 384
    r.image_settings.file_format = 'PNG'
    r.filepath = str(out / (kind + ".png"))
    if 'FINISHED' not in bpy.ops.render.render(write_still=True):
        raise RuntimeError(f"Render failed: {kind}")
