"""Generate an original UV/PBR marker and test GLB and embedded FBX in Blender 4.5.

Run once per build: .venv-bpy/bin/python -I tools/texture_check.py -- "$run"
"""
import json
from pathlib import Path
import struct
import sys
import zlib

import bpy
import bmesh
import numpy as np


ID = "shared_prop_marker_01"
LOD0, LOD1, COL = (ID + suffix for suffix in ("_lod0", "_lod1", "_col_01"))
SIZE = 256


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def png(path, rgb):
    """RGB8, no view transform. First array row represents bottom UV edge."""
    def chunk(key, value):
        return (struct.pack(">I", len(value)) + key + value
                + struct.pack(">I", zlib.crc32(key + value)))

    header = struct.pack(">2I5B", SIZE, SIZE, 8, 2, 0, 0, 0)
    raw = b''.join(b'\0' + row.tobytes() for row in rgb[::-1])
    path.write_bytes(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', header)
                     + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b''))


def maps():
    y, x = np.indices((SIZE, SIZE))
    u = (x + (y // 32 % 2) * 32) % 64
    v = y % 32
    distance = np.minimum.reduce([u, 63-u, v, 31-v])
    height = np.clip(distance - 1, 0, 3) / 3
    dy, dx = np.gradient(height)
    normal = np.stack([-dx, -dy, np.ones_like(dx)], axis=-1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    variation = (y // 32 * 37 + ((x - u) % SIZE) * 5) % 31
    color = np.where((distance < 2)[..., None], [202, 189, 162],
                     [164, 75, 41] + variation[..., None])
    rough = np.where(distance < 2, 225, 125 + variation * 2)
    return {"Base Color": color.astype('uint8'),
            "Normal": np.rint(127.5 + normal * 127.5).astype('uint8'),
            "Roughness": np.repeat(rough[..., None], 3, axis=-1).astype('uint8')}


def material(folder, pixels):
    mat = bpy.data.materials.new("shared_mat_brick_01")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    link = mat.node_tree.links.new
    shader = nodes['Principled BSDF']
    for i, (key, array) in enumerate(pixels.items()):
        path = folder / (key.replace(' ', '') + '.png')
        png(path, array)
        tex = nodes.new('ShaderNodeTexImage')
        tex.location = (-920, 370 - 320*i)
        tex.image = bpy.data.images.load(str(path))
        tex.image.colorspace_settings.name = 'sRGB' if key == 'Base Color' else 'Non-Color'
        source = tex.outputs['Color']
        if key == 'Normal':
            normal = nodes.new('ShaderNodeNormalMap')
            normal.location = (-540, -100)
            link(source, normal.inputs['Color'])
            source = normal.outputs['Normal']
        link(source, shader.inputs[key])
    return mat


def extrude(root, name, profile, mat=None):
    count = len(profile)
    verts = [(x, y, z) for y in (-.4, .4) for x, z in profile]
    faces = [list(range(count)), list(reversed(range(count, count*2)))]
    for i in range(count):
        j = (i + 1) % count
        faces.append([i, count+i, count+j, j])
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    if mat:
        mesh.materials.append(mat)
        uv = mesh.uv_layers.new(name="UVMap")
        for face in mesh.polygons:
            # Tile projection in metres, using one UV set for all three maps.
            for i in face.loop_indices:
                x, y, z = mesh.vertices[mesh.loops[i].vertex_index].co
                if abs(face.normal.y) > .5:
                    coords = (x, z)
                else:
                    coords = (y, z if abs(face.normal.x) > .5 else x)
                uv.data[i].uv = tuple(c / 1.6 for c in coords)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = root
    return obj


def create(folder, pixels):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1
    anchor = bpy.data.objects.new(ID, None)
    scene.collection.objects.link(anchor)
    anchor.location = (2, 3, 0)
    mat = material(folder, pixels)
    base = [(-1.2, 0), (1.2, 0)]
    extrude(anchor, LOD0, base + [(1.2, .97), (1.12, 1.05), (.36, 1.05), (.02, 1.6),
                                  (-1.12, 1.6), (-1.2, 1.52)], mat)
    low = extrude(anchor, LOD1, base + [(1.2, 1.05), (-1.2, 1.6)], mat)
    collider = extrude(anchor, COL, base + [(1.2, 1.6), (-1.2, 1.6)])
    collider.display_type = 'WIRE'
    bpy.context.view_layer.update()
    low.hide_render = collider.hide_render = True
    require('FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(folder / 'marker.blend'),
                                                       relative_remap=True), "blend save failed")
    low.hide_render = collider.hide_render = False


def geometry():
    """Canonicalize oriented triangles; preserve per-corner UV/normal association."""
    bpy.context.view_layer.update()
    objects = bpy.context.scene.objects
    require(set(objects.keys()) == {ID, LOD0, LOD1, COL}, "Unexpected hierarchy")
    root = objects[ID]
    require(root.type == 'EMPTY' and root.parent is None, "Invalid anchor")
    require(np.allclose(root.matrix_world.translation, [2, 3, 0], atol=1e-5), "Anchor moved")
    result = {}
    for name, count in ((LOD0, 28), (LOD1, 12), (COL, 12)):
        obj = objects[name]
        require(obj.parent == root and obj.type == 'MESH', f"{name}: parenting")
        mesh = obj.data
        require(len(mesh.loop_triangles) == count, f"{name}: triangle count")
        require(len(mesh.uv_layers) == int(name != COL), f"{name}: UV set count")
        require(len(mesh.materials) == int(name != COL), f"{name}: material slots")
        if name != COL:
            require(obj.active_material.name == "shared_mat_brick_01", f"{name}: material")
        keys = {}
        transform = obj.matrix_world
        direction = transform.to_3x3().inverted().transposed()
        for tri in mesh.loop_triangles:
            corners = []
            require(tri.area > 1e-7, f"{name}: zero area")
            for loop in tri.loops:
                local = mesh.vertices[mesh.loops[loop].vertex_index].co
                point = tuple(transform @ local)
                normal = direction @ mesh.corner_normals[loop].vector
                require(abs(normal.length - 1) < 1e-4, f"{name}: invalid normal")
                uv = tuple(mesh.uv_layers.active.data[loop].uv) if name != COL else ()
                corners.append((tuple(np.round(local, 5)), (*point, *normal, *uv)))
            # Cyclic rotations are equivalent. Reversals are not.
            first = corners.index(min(corners))
            ordered = corners[first:] + corners[:first]
            key = tuple(c[0] for c in ordered)
            require(key not in keys, f"{name}: duplicate triangle")
            keys[key] = [c[1] for c in ordered]
        values = np.array([keys[k] for k in sorted(keys)])
        points = values[:, :, :3].reshape(-1, 3)
        require(np.allclose(points.min(axis=0), [.8, 2.6, 0], atol=1e-5)
                and np.allclose(points.max(axis=0), [3.2, 3.4, 1.6], atol=1e-5),
                f"{name}: world bounds")
        if name != COL:
            uv_edges = values[:, 1:, 6:] - values[:, :1, 6:]
            require(np.min(np.abs(np.linalg.det(uv_edges))) > 1e-8, f"{name}: collapsed UV")
        result[name] = (sorted(keys), values)
    return result


def compare(source):
    result = {}
    for name, (keys, values) in geometry().items():
        original, expected = source[name]
        require(keys == original, f"{name}: topology/winding")
        error = np.abs(values - expected)
        position = float(error[:, :, :3].max())
        uv = float(error[:, :, 6:].max()) if name != COL else 0
        chord = np.linalg.norm(error[:, :, 3:6], axis=2).max()
        angle = float(np.degrees(2 * np.arcsin(chord / 2)))
        require(position < 1e-4 and uv < 1e-5 and angle < .1,
                f"{name}: position={position}, UV={uv}, normal={angle}")
        result[name] = dict(triangles=len(keys), max_m=position, max_uv=uv,
                            max_normal_deg=angle)
    return result


def source_of(socket, kind, output):
    require(len(socket.links) == 1, f"{socket.name}: missing link")
    link = socket.links[0]
    require(link.from_node.type == kind and link.from_socket.name == output,
            f"{socket.name}: expected {kind}.{output}, got {link.from_node.type}.{link.from_socket.name}")
    return link.from_node


def check_texture(shader, key, reference, fmt):
    socket = shader.inputs[key]
    channel = "RGB"
    if key == "Normal":
        normal = source_of(socket, 'NORMAL_MAP', 'Normal')
        require(normal.space == 'TANGENT' and normal.inputs['Strength'].default_value == 1
                and not normal.inputs['Strength'].is_linked, "normal strength/space")
        socket = normal.inputs['Color']
    elif key == 'Roughness' and fmt == 'glb':
        split = source_of(socket, 'SEPARATE_COLOR', 'Green')
        require(split.mode == 'RGB', "roughness channel")
        socket = split.inputs['Color']
        channel = 'G'
    node = source_of(socket, 'TEX_IMAGE', 'Color')
    require(not node.inputs['Vector'].is_linked and node.extension == 'REPEAT', "UV mapping")
    image = node.image
    require(image and tuple(image.size) == (SIZE, SIZE), "missing or wrong-size PNG")
    if fmt != 'source':
        require(len(image.packed_files) == 1, "not embedded")
        require(image.packed_file.data.startswith(b'\x89PNG\r\n\x1a\n'), "not PNG")
    space = image.colorspace_settings.name
    require(space == ('sRGB' if key == "Base Color" else 'Non-Color'), f"colorspace {space}")
    rgba = np.empty((SIZE, SIZE, 4), dtype=np.float32)
    image.pixels.foreach_get(rgba.ravel())
    rgb = rgba[..., :3]
    require(not image.is_float, 'Expected byte PNG texels')
    values = np.rint(rgb * 255)
    if channel == 'G':
        values, reference = values[..., 1], reference[..., 1]
    delta = float(np.abs(values - reference).max())
    require(delta == 0, f"max pixel difference {delta}/255")
    return dict(space=space, channel=channel, max_pixel_error=delta,
                packed=bool(image.packed_file))


def inspect(pixels, fmt):
    material = bpy.context.scene.objects[LOD0].active_material
    output = next(n for n in material.node_tree.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
    shader = source_of(output.inputs['Surface'], 'BSDF_PRINCIPLED', 'BSDF')
    return {key: check_texture(shader, key, ref, fmt) for key, ref in pixels.items()}


def main():
    run = Path(sys.argv[sys.argv.index('--') + 1]).resolve(strict=True)
    out = run / 'textures'
    out.mkdir()
    stage = out / 'stage'
    stage.mkdir()
    pixels = maps()
    create(stage, pixels)
    source = geometry()
    report = dict(blender=bpy.app.version_string, anchor_m=[2, 3, 0], size_m=[2.4, .8, 1.6],
                  source=inspect(pixels, 'source'), formats={})
    for fmt in ('glb', 'fbx'):
        folder = out / fmt
        folder.mkdir()
        filename = str(folder / ('marker.' + fmt))
        if fmt == 'glb':
            status = bpy.ops.export_scene.gltf(filepath=filename, export_format='GLB',
                                               export_tangents=True)
        else:
            status = bpy.ops.export_scene.fbx(filepath=filename, path_mode='COPY',
                                              embed_textures=True, bake_anim=False)
        require('FINISHED' in status, f"{fmt}: export failed")

    # Remove the original file paths from reach while keeping the source
    # bundle together. Each input folder contains only its exported file.
    bpy.ops.wm.read_factory_settings(use_empty=True)
    stage.rename(out / 'source')
    for fmt in ('glb', 'fbx'):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        path = out / fmt / ('marker.' + fmt)
        result = dict(bytes=path.stat().st_size, passed=False)
        report['formats'][fmt] = result
        try:
            require(list(path.parent.iterdir()) == [path] and not bpy.data.images, "not isolated")
            if fmt == 'glb':
                status = bpy.ops.import_scene.gltf(filepath=str(path))
            else:
                status = bpy.ops.import_scene.fbx(filepath=str(path), use_image_search=False)
            require('FINISHED' in status, "import failed")
            result['geometry'] = compare(source)
            result['textures'] = inspect(pixels, fmt)
            result['passed'] = True
        except Exception as exc:
            result['failure'] = str(exc)
    report['passed'] = all(r['passed'] for r in report['formats'].values())
    report['limitations'] = [
        "Only the named meshes and hierarchy survive; implement LOD/collider behavior in each engine.",
        "FBX labels roughness as shininess. This Blender roundtrip does not verify other importers.",
        "Normal PNG and corner normals checked; engine tangent basis and rendered shading not tested.",
    ]
    (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    print(json.dumps(report, indent=2))
    require(report['passed'], "Texture roundtrip failed; see textures/report.json")


if __name__ == '__main__':
    main()
