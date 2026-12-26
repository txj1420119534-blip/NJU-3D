"""Verify the North Building sample in a fresh Blender process.

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tools/verify.py -- <directory>
"""
from array import array
import math
from pathlib import Path
import sys

import bpy


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def check_geometry(label):
    # Check the evaluated vertices, including instanced objects and modifiers.
    # Transformed bounding-box corners can overestimate the height of a roof.
    count = faces = 0
    top = -math.inf
    for inst in bpy.context.evaluated_depsgraph_get().object_instances:
        obj = inst.object
        if obj.type not in {"MESH", "CURVE", "SURFACE", "FONT"}:
            continue
        mesh = obj.data if obj.type == "MESH" else obj.to_mesh()
        try:
            if not mesh or not mesh.polygons:
                continue
            count += 1
            faces += len(mesh.polygons)
            world = inst.matrix_world
            for v in mesh.vertices:
                pos = world @ v.co
                if not all(map(math.isfinite, pos)):
                    raise RuntimeError(f"{label} has non-finite coordinates in {obj.name}")
                top = max(top, pos.z)
        finally:
            if obj.type != "MESH":
                obj.to_mesh_clear()
    require(count > 0 and faces > 0, f"{label} has no mesh faces")
    print(f"{label} | {count} objects | {faces} faces | max Z {top:.4f} m")
    require(abs(top - 32.225) <= 0.010, f"{label} top differs from +32.225 m by over 1 cm")


def check_png(path):
    with path.open("rb") as f:
        require(f.read(8) == b"\x89PNG\r\n\x1a\n", f"Invalid PNG header in {path.name}")
    img = bpy.data.images.load(str(path), check_existing=False)
    try:
        w, h = img.size
        require(w > 1 and h > 1, f"Invalid resolution for {path.name}")
        pixels = array("f", [0.0]) * len(img.pixels)
        require(len(pixels) == 4 * w * h, f"Could not decode {path.name}")
        img.pixels.foreach_get(pixels)
        # Compare each channel separately, ignoring fully transparent pixels.
        first = None
        for i in range(0, len(pixels), 4):
            if pixels[i + 3] == 0.0:
                continue
            if first is None:
                first = pixels[i:i+4]
            elif pixels[i:i+4] != first:
                break
        else:
            raise RuntimeError(f"{path.name} is blank or a single colour")
        print(f"{path.name} | {w} x {h} | non-uniform")
    finally:
        bpy.data.images.remove(img)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    require(len(args) == 1, "Pass the output directory after --")
    folder = Path(args[0]).expanduser().resolve(strict=True)
    bpy.context.preferences.filepaths.use_scripts_auto_execute = False
    status = bpy.ops.wm.open_mainfile(
        filepath=str(folder / "north.blend"), load_ui=False, use_scripts=False
    )
    require("FINISHED" in status, "Cannot reopen north.blend")
    scene = bpy.context.scene
    units = scene.unit_settings
    require(units.system == "METRIC" and units.length_unit in {"METERS", "ADAPTIVE"}
            and math.isclose(units.scale_length, 1.0), "Expected one metre per scene unit")
    cameras = sum(obj.type == "CAMERA" for obj in scene.objects)
    require(cameras >= 4, f"Expected at least four cameras, got {cameras}")
    print(f"Blender {bpy.app.version_string} | {cameras} cameras | metric")
    check_geometry("north.blend")
    for view in ("south", "east", "lawn", "overview"):
        check_png(folder / f"{view}.png")

    bpy.ops.wm.read_factory_settings(use_empty=True)
    require(not bpy.context.scene.objects, "Scene not cleared before GLB test")
    status = bpy.ops.import_scene.gltf(filepath=str(folder / "north.glb"))
    require("FINISHED" in status, "Cannot re-import north.glb")
    check_geometry("north.glb")
    print("North Building sample verification passed.")


if __name__ == "__main__":
    main()
