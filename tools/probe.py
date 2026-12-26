"""Offline Blender LTS smoke test for evaluated geometry, alpha, OIDN and USD."""
from pathlib import Path
import sys

import bpy
import numpy as np

out = Path(sys.argv[sys.argv.index("--") + 1]).resolve(strict=True) / "probe"
out.mkdir()
bpy.ops.wm.read_factory_settings(use_empty=True)
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.refresh_devices()
print("Cycles", [(device.type, device.name) for device in prefs.devices])
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
bpy.ops.mesh.primitive_cube_add(size=1)
obj = bpy.context.object
group = bpy.data.node_groups.new("box", 'GeometryNodeTree')
group.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type='NodeSocketGeometry')
cube = group.nodes.new("GeometryNodeMeshCube")
cube.inputs["Size"].default_value = (2, 3, 4)
group.links.new(cube.outputs[0], group.nodes.new("NodeGroupOutput").inputs[0])
mod = obj.modifiers.new("size", 'NODES')
mod.node_group = group
bpy.context.view_layer.update()
np.testing.assert_allclose(obj.dimensions[:], [2, 3, 4])
bpy.ops.object.modifier_apply(modifier=mod.name)
box = str(out / "box.usdc")
if 'FINISHED' not in bpy.ops.wm.usd_export(filepath=box, export_materials=False):
    raise RuntimeError("USD export failed")
bpy.ops.wm.read_factory_settings(use_empty=True)
if 'FINISHED' not in bpy.ops.wm.usd_import(filepath=box):
    raise RuntimeError("USD import failed")
scene = bpy.context.scene
[obj] = [o for o in scene.objects if o.type == "MESH"]
np.testing.assert_allclose(obj.dimensions[:], [2, 3, 4], atol=1e-5)
if len(obj.data.loop_triangles) != 12:
    raise RuntimeError("Unexpected cube topology")
bpy.ops.object.camera_add(location=(7, -10, 6))
cam = scene.camera = bpy.context.object
cam.rotation_euler = (-cam.location).to_track_quat('-Z', 'Y').to_euler()
scene.world = bpy.data.worlds.new("white")
scene.world.color = (1, 1, 1)
r = scene.render
r.engine = 'CYCLES'
r.resolution_x = r.resolution_y = 128
r.resolution_percentage = 100
r.film_transparent = True
r.image_settings.file_format = 'PNG'
r.image_settings.color_mode = 'RGBA'
r.filepath = str(out / "box.png")
scene.cycles.samples = 2
scene.cycles.device = 'CPU'
scene.cycles.use_denoising = True
scene.cycles.denoiser = 'OPENIMAGEDENOISE'
bpy.ops.render.render(write_still=True)
rgba = np.array(bpy.data.images.load(r.filepath).pixels[:]).reshape(128, 128, 4)
if rgba[0, 0, 3] != 0 or rgba[64, 64, 3] != 1 or rgba[64, 64, :3].max() == 0:
    raise RuntimeError("Incorrect alpha or empty render")
print("Geometry Nodes -> applied mesh -> USDC -> Cycles OIDN -> RGBA passed")
