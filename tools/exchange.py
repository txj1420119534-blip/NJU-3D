"""Round-trip the generated North sample and a small asymmetric reference asset.

Use Blender in background mode with --python-exit-code 1. This test targets
static meshes with one Principled material each, no skinning or modifiers.
"""
import json
from pathlib import Path
import sys
from time import perf_counter

import bpy
import numpy as np


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def fresh_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    bpy.context.scene.unit_settings.scale_length = 1.0


def fixture():
    fresh_scene()
    root = bpy.data.objects.new("Anchor", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = (4, 5, 0)

    def box(name, parent, offset, size, color, roughness):
        bpy.ops.mesh.primitive_cube_add(size=1)
        obj = bpy.context.object
        obj.name, obj.parent, obj.location = name, parent, offset
        for vert in obj.data.vertices:
            vert.co = tuple(c * s for c, s in zip(vert.co, size))
        mat = bpy.data.materials.new("M_" + name)
        mat.use_nodes = True
        inputs = mat.node_tree.nodes['Principled BSDF'].inputs
        inputs['Base Color'].default_value = (*color, 1)
        inputs['Roughness'].default_value = roughness
        obj.data.materials.append(mat)
        return obj

    base = box("Base", root, (0, 0, .5), (2, 3, 1), (.4, .4, .4), .8)
    box("North", base, (0, 1.25, 1), (.5, .5, 1), (.03, .08, .8), .5)
    box("East", base, (.875, -.25, .75), (.25, .5, .5), (.8, .03, .03), .3)


def triples(elements, key, dtype=np.float32):
    values = np.empty((len(elements), 3), dtype=dtype)
    elements.foreach_get(key, values.ravel())
    return values


def geometry(mesh, stats):
    # GLB splits vertices on normal/UV seams. Compare triangle corners by
    # unique local position, preserving winding but ignoring cyclic order.
    vertices = triples(mesh.vertices, 'co')
    ids = triples(mesh.loop_triangles, 'vertices', np.int32)
    require(len(ids) and np.isfinite(vertices).all(), f"{mesh.name}: invalid mesh")
    points, indices = np.unique(vertices, axis=0, return_inverse=True)
    triangles = indices.ravel()[ids]
    a, b, c = points[triangles].transpose(1, 0, 2)
    areas = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    require(np.all(areas > 1e-10), f"{mesh.name}: degenerate triangles")
    normals = triples(mesh.corner_normals, 'vector')
    require(len(normals) == len(mesh.loops)
            and np.allclose(np.linalg.norm(normals, axis=1), 1, atol=1e-4),
            f"{mesh.name}: invalid corner normals")

    # Count diagnostics after welding within this object, not across objects.
    starts = triangles.ravel()
    ends = triangles[:, [1, 2, 0]].ravel()
    edges = np.minimum(starts, ends) * len(points) + np.maximum(starts, ends)
    _, inverse, counts = np.unique(edges, return_inverse=True, return_counts=True)
    balance = np.bincount(inverse, weights=np.sign(starts - ends))
    stats['boundary_edges'] += int(np.sum(counts == 1))
    overused = int(np.sum(counts > 2))
    if overused:
        stats.setdefault('overused_by_mesh', {})[mesh.name] = overused
        stats['overused_edges'] += overused
    stats['same_direction_pairs'] += int(np.sum((counts == 2) & (balance != 0)))
    stats['vertices'] += len(vertices)
    stats['triangles'] += len(ids)
    stats['polygons'] += len(mesh.polygons)
    stats['min_triangle_m2'] = min(float(areas.min()), stats['min_triangle_m2'])
    first = np.argmin(triangles, axis=1)[:, None]
    order = (first + np.arange(3)) % 3
    ordered = np.take_along_axis(triangles, order, axis=1)
    sorted_ids = np.lexsort(ordered.T)
    loops = triples(mesh.loop_triangles, "loops", np.int32)
    corners = np.take_along_axis(loops, order, axis=1)
    return points, ordered[sorted_ids], normals[corners[sorted_ids]]


def snapshot():
    bpy.context.view_layer.update()
    scene = bpy.context.scene
    require(scene.unit_settings.scale_length == 1, "Expected metres")
    stats = dict(vertices=0, triangles=0, polygons=0, boundary_edges=0, overused_edges=0,
                 same_direction_pairs=0, min_triangle_m2=float("inf"), objects=len(scene.objects))
    parents, matrices, surfaces, materials = {}, {}, {}, {}
    bounds = []
    for obj in scene.objects:
        if obj.type in {'LIGHT', 'CAMERA'}:
            continue
        require(obj.type in {'EMPTY', 'MESH'} and not obj.modifiers, f"Unsupported: {obj.name}")
        parents[obj.name] = obj.parent.name if obj.parent else None
        matrix = np.array(obj.matrix_world)
        require(np.isfinite(matrix).all() and np.linalg.det(matrix) > 0, obj.name)
        matrices[obj.name] = matrix
        if obj.type == 'EMPTY':
            continue
        mesh = obj.data
        require(len(mesh.materials) == 1, f"{obj.name}: expected one material")
        material = mesh.materials[0]
        bsdf = next(n for n in material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        inputs = bsdf.inputs
        materials[material.name] = (*inputs['Base Color'].default_value,
                                    inputs['Roughness'].default_value,
                                    inputs['Metallic'].default_value)
        pts, tris, normals = geometry(mesh, stats)
        world = pts @ matrix[:3, :3].T + matrix[:3, 3]
        bounds.extend((world.min(axis=0), world.max(axis=0)))
        surfaces[obj.name] = (material.name, world, tris, normals)
    stats.update(meshes=len(surfaces), materials=len(materials),
                 min_m=np.min(bounds, axis=0).tolist(), max_m=np.max(bounds, axis=0).tolist())
    return stats, parents, matrices, surfaces, materials


def compare(reference, actual):
    stats, parents, matrices, surfaces, materials = actual
    _, ref_parents, ref_matrices, ref_surfaces, ref_materials = reference
    require(parents == ref_parents, "Object names or hierarchy changed")
    require(surfaces.keys() == ref_surfaces.keys(), "Meshes changed")
    require(materials.keys() == ref_materials.keys(), "Material names changed")
    for name, mat in materials.items():
        require(np.allclose(mat, ref_materials[name], atol=1e-4, rtol=0),
                f"{name}: PBR values differ: {mat} vs {ref_materials[name]}")
    for name, matrix in matrices.items():
        require(np.allclose(matrix, ref_matrices[name], atol=1e-4, rtol=0),
                f"{name}: world transform changed")
    worst = normal_error = 0
    for name, (mat, world, tris, normals) in surfaces.items():
        ref_mat, ref_world, ref_tris, ref_normals = ref_surfaces[name]
        require(mat == ref_mat, f"{name}: different material")
        require(np.array_equal(tris, ref_tris), f"{name}: topology or winding changed")
        require(world.shape == ref_world.shape, f"{name}: missing or extra vertices")
        delta = float(np.abs(world - ref_world).max())
        require(delta <= 1e-4, f"{name}: coordinate drift {delta} m")
        worst = max(worst, delta)
        chord = np.linalg.norm(normals - ref_normals, axis=2).max()
        angle = float(np.degrees(2 * np.arcsin(min(1., chord / 2))))
        require(angle <= 1., f"{name}: local corner normal changed by {angle:.4f} degrees")
        normal_error = max(normal_error, angle)
    stats['max_corner_normal_degrees'] = normal_error
    stats['max_abs_coordinate_error_m'] = worst


def export(path):
    if path.suffix == '.fbx':
        # Preserve polygons. Forced exporter triangulation can change diagonals.
        status = bpy.ops.export_scene.fbx(
            filepath=str(path), object_types={'MESH', 'EMPTY'}, bake_anim=False,
            apply_unit_scale=True, axis_forward='-Z', axis_up='Y', use_triangles=False)
    else:
        mode = 'GLB' if path.suffix == '.glb' else 'GLTF_SEPARATE'
        status = bpy.ops.export_scene.gltf(filepath=str(path), export_format=mode, export_yup=True)
    require('FINISHED' in status and path.stat().st_size > 0, f"Cannot export {path}")
    if path.suffix == '.gltf':
        # Independently inspect the fixture's Y-up translations in the file:
        # a matching importer could conceal a wrong export axis.
        data = json.loads(path.read_text(encoding='utf8'))
        actual = {node['name']: node['translation'] for node in data['nodes']}
        expected = {"Anchor": [4, 0, -5], "Base": [0, .5, 0],
                    "North": [0, 1, -1.25], "East": [.875, .75, .25]}
        require(actual == expected, f"Unexpected glTF axis mapping: {actual}")


def load(path):
    fresh_scene()
    importer = bpy.ops.import_scene.fbx if path.suffix == '.fbx' else bpy.ops.import_scene.gltf
    require('FINISHED' in importer(filepath=str(path)), f"Cannot read {path}")


def main():
    require(bpy.app.background, "Use a separate background Blender process")
    folder = Path(sys.argv[sys.argv.index('--') + 1]).resolve(strict=True)
    out = folder / "exchange"
    out.mkdir()  # Never overwrite an earlier inspection.
    report = {"blender": bpy.app.version_string}

    def measure(label, start, stats=None):
        data = stats or {}
        data['elapsed_s'] = round(perf_counter() - start, 3)
        if sys.platform == 'linux':
            import resource
            data['process_peak_rss_kib'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        report[label] = data
        print("Exchange", label, data)

    for name, formats in [('north', ['glb', 'fbx']), ('fixture', ['glb', 'gltf', 'fbx'])]:
        start = perf_counter()
        if name == 'north':
            status = bpy.ops.wm.open_mainfile(filepath=str(folder / 'north.blend'),
                                              load_ui=False, use_scripts=False)
            require('FINISHED' in status, "Cannot open north.blend")
        else:
            fixture()
        source = snapshot()
        if name == 'fixture':
            require(source[0]['min_m'] == [3, 3.5, 0] and source[0]['max_m'] == [5, 6.5, 2],
                    "Incorrect fixture bounds")
        measure(name + '_source', start, source[0])
        paths = []
        for ext in formats:
            filename = name + '.' + ext
            if filename == 'north.glb':
                paths.append(folder / filename)  # Verify the generator's own GLB.
                continue
            path = out / filename
            start = perf_counter()
            export(path)
            measure('export_' + filename, start, {'bytes': path.stat().st_size})
            paths.append(path)
        for path in paths:
            start = perf_counter()
            load(path)
            current = snapshot()
            compare(source, current)
            measure('import_' + path.name, start, current[0])

    (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    print("Exchange checks passed", out)


if __name__ == '__main__':
    main()
