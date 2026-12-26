"""Inspect the generated North source without modifying its meshes or saving the scene.

.venv-bpy/bin/python -I tools/north_audit.py -- <fresh run directory>
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

import bpy
import numpy as np

# Isolated Python (-I) excludes the script directory. Share the round-trip
# test's exact-position, per-object weld and triangle/normal checks.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from exchange import geometry, require


def inspect_mesh(obj):
    mesh = obj.data
    require(not obj.modifiers and len(obj.material_slots) == 1, f"Expected static single-material mesh: {obj.name}")
    require(len(obj.users_collection) == 1, f"Ambiguous collection: {obj.name}")
    stats = Counter(meshes=1, overused_edges=0, min_triangle_m2=float("inf"))
    positions, _, _ = geometry(mesh, stats)
    del stats["min_triangle_m2"], stats["overused_by_mesh"]
    matrix = np.array(obj.matrix_world)
    require(np.isfinite(matrix).all(), f"Invalid transform: {obj.name}")
    stats.update(
        with_uv=int(bool(mesh.uv_layers)),
        with_uv1=int(len(mesh.uv_layers) >= 2),
        parented=int(bool(obj.parent)),
        origin_at_world_zero=int(np.allclose(matrix[:3, 3], 0, atol=1e-6)),
        origin_outside_local_bounds=int(np.any((positions.min(0) > 0) | (positions.max(0) < 0))),
        identity_world=int(np.allclose(matrix, np.eye(4), rtol=0, atol=1e-6)),
        nonpositive_determinant=int(np.linalg.det(matrix[:3, :3]) <= 0),
    )
    return stats


def inspect_materials(materials):
    types, constants = Counter(), {}
    for material in materials:
        nodes = material.node_tree.nodes if material.use_nodes else []
        types.update(node.type for node in nodes)
        for node in nodes:
            if node.type == "BSDF_PRINCIPLED" and not any(i.is_linked for i in node.inputs):
                constants[material.name] = {
                    key: round(node.inputs[key].default_value, 4)
                    for key in ("Roughness", "Metallic", "Alpha", "Transmission Weight")
                }
    return dict(count=len(materials), node_types=types, scene_images=len(bpy.data.images),
                unlinked_principled_inputs=constants)


def main():
    folder = Path(sys.argv[sys.argv.index("--") + 1]).resolve(strict=True)
    status = bpy.ops.wm.open_mainfile(filepath=str(folder / "north.blend"), load_ui=False, use_scripts=False)
    require("FINISHED" in status, "Could not open north.blend")
    totals, collections = Counter(), defaultdict(Counter)
    roof = {"tile": Counter(), "other": Counter()}
    roof_objects, issues, materials = {}, {}, set()
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        stats = inspect_mesh(obj)
        material = obj.material_slots[0].material
        require(material is not None, f"No material on {obj.name}")
        materials.add(material)
        collection = obj.users_collection[0].name
        collections[collection].update(stats)
        totals.update(stats)
        if collection == "03  Roofs":
            kind = "tile" if material.name == "tile" else "other"
            cost = {key: stats[key] for key in ("meshes", "vertices", "polygons", "triangles")}
            roof[kind].update(cost)
            roof_objects[obj.name] = cost
        edges = {k: stats[k] for k in ("boundary_edges", "overused_edges", "same_direction_pairs") if stats[k]}
        if edges:
            issues[obj.name] = edges
    require(all(roof.values()), "Expected North roof and tile objects")
    report = dict(blender=bpy.app.version_string, totals=totals, collections=collections,
                  roof=roof, roof_objects=roof_objects, welded_edge_issues=issues,
                  materials=inspect_materials(materials))
    with (folder / "north-audit.json").open("x", encoding="utf8") as f:
        json.dump(report, f, ensure_ascii=False, sort_keys=True, allow_nan=False)
        f.write("\n")
    print("North source", dict(totals))
    print("Roof", roof)


if __name__ == "__main__":
    main()
