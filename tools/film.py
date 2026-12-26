"""Render camera proofs, four stills or a five second move from a verified run."""
import json
from pathlib import Path
import resource
import sys
from time import perf_counter

import bpy
from mathutils import Vector

run, action = sys.argv[sys.argv.index("--") + 1:]
root = Path(run).resolve(strict=True)
if action not in ("proof", "stills", "frames"):
    raise ValueError("Choose proof, stills or frames")
dest = root / action
dest.mkdir()
bpy.ops.wm.open_mainfile(filepath=str(root / "north.blend"), load_ui=False, use_scripts=False)
scene = bpy.context.scene
r = scene.render
r.engine = 'CYCLES'
r.resolution_percentage = 100
r.image_settings.file_format = 'PNG'
r.image_settings.color_mode = 'RGB'
scene.cycles.device = 'CPU'
scene.cycles.use_denoising = True
scene.cycles.denoiser = 'OPENIMAGEDENOISE'
scene.cycles.samples = 12 if action == "stills" else 4
r.use_persistent_data = action != "stills"
r.fps = 24
scene.frame_end = 120


def render(name):
    start = perf_counter()
    path = dest / f"{name}.png"
    r.filepath = str(path)
    if 'FINISHED' not in bpy.ops.render.render(write_still=True):
        raise RuntimeError(f"Render failed for {name}")
    with (dest / 'timing.jsonl').open('a') as file:
        print(json.dumps(dict(name=name, seconds=round(perf_counter() - start, 3),
                              peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                              bytes=path.stat().st_size)), file=file)


if action == "stills":
    for view, ratio in [('overview', .663), ('lawn', .563), ('south', .489), ('east', .60)]:
        for col in scene.collection.children:
            if col.name[:2] in ('04', '05', '07'):
                col.hide_render = view in ('south', 'east')
        scene.camera = scene.objects[view]
        r.resolution_x = 792 if view == 'east' else 1200
        r.resolution_y = round(1200 * ratio)
        render(view)
else:
    cam = scene.objects["lawn"]
    scene.camera = cam
    r.resolution_x, r.resolution_y = 576, 324
    cam.data.lens = 20
    # A continuous eye-height dolly across the front path, turning toward the tower.
    for frame in ([1, 60, 120] if action == "proof" else range(1, 121)):
        scene.frame_set(frame)
        t = (frame - 1) / 119
        cam.location = (9 * (1 - t), -54 + 3 * t, 1.6)
        cam.rotation_euler = (Vector((0, -6, 15)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        render(f"{frame:04d}")
