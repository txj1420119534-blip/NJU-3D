"""CPU stress fixture with shared meshes. Run in fresh Linux bpy with -- <run dir>."""
from pathlib import Path
import resource
import sys
import time

import bpy
from mathutils import Vector


def place(collection, location):
    instance = bpy.data.objects.new(collection.name, None)
    instance.instance_type = "COLLECTION"
    instance.instance_collection = collection
    instance.location = location
    bpy.context.scene.collection.objects.link(instance)


def district(scene):
    block = bpy.data.collections.new("Block")
    for child in list(scene.collection.children):
        if not child.name.startswith("06 "):  # Exclude camera and light rig.
            block.children.link(child)
            scene.collection.children.unlink(child)
    tree = bpy.data.collections.new("Street tree")
    for obj in block.children["05  Trees"].objects:
        if obj.name.startswith("Tree 00 "):
            tree.objects.link(obj)
    trunk = tree.objects["Tree 00 · trunk"]
    # Pilot stores mesh vertices in site coordinates.
    corners = [trunk.matrix_world @ Vector(p) for p in trunk.bound_box]
    center = sum(corners, Vector()) / len(corners)
    tree.instance_offset = (center.x, center.y, 0)
    for i in range(-2, 3):
        for j in range(-2, 3):
            x, y = i * 120, j * 100
            place(block, (x, y + 17, 0))
            for side in (-53, 53):
                for k in range(20):
                    place(tree, (x + side, y - 47.5 + 5 * k, 0))
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, -0.1))
    ground = bpy.context.object
    ground.scale = (600, 500, 1)
    ground.data.materials.append(bpy.data.materials["path"])


def statistics():
    meshes = {}
    objects = trees = vertices = triangles = 0
    for item in bpy.context.evaluated_depsgraph_get().object_instances:
        obj = item.object
        if obj.type != "MESH":
            continue
        objects += 1
        trees += obj.name.startswith("Tree ") and obj.name.endswith("· trunk")
        mesh = obj.data
        if mesh.name not in meshes:
            meshes[mesh.name] = len(mesh.vertices), len(mesh.loop_triangles)
        n, t = meshes[mesh.name]
        vertices += n
        triangles += t
    if trees != 1850 or objects != 25 * 166 + 2 * 1000 + 1:
        raise RuntimeError(f"Unexpected population: {trees} trees, {objects} mesh objects")
    print(f"25 blocks, {trees} trees, {len(meshes)} shared/unique meshes, "
          f"{objects} evaluated meshes, {vertices} vertices, {triangles} triangles")


def main():
    start = time.perf_counter()
    folder = Path(sys.argv[sys.argv.index("--") + 1]).resolve(strict=True)
    output = folder / "district.png"
    if output.exists():
        raise FileExistsError(output)
    bpy.ops.wm.open_mainfile(filepath=str(folder / "north.blend"), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    district(scene)
    statistics()
    camera = scene.camera
    camera.location = (330, -690, 710)
    camera.rotation_euler = (-camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 810
    camera.data.clip_end = 2000
    scene.render.resolution_x, scene.render.resolution_y = 480, 384
    scene.render.resolution_percentage = 100
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 1
    scene.cycles.use_denoising = False
    scene.render.filepath = str(output)
    ready = time.perf_counter()
    if "FINISHED" not in bpy.ops.render.render(write_still=True) or not output.is_file():
        raise RuntimeError("District render failed")
    end = time.perf_counter()
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    print(f"Setup {ready-start:.2f}s, render {end-ready:.2f}s, peak RSS {rss:.1f} MiB, "
          f"{output.stat().st_size} B -> {output}")


if __name__ == "__main__":
    main()
