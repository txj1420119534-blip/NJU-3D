"""Bake the editable Xianlin finish groups to a small PBR swatch GLB.

The ordinary Cycles shaders stay authoritative. This is a controlled transfer
test on flat, metre-scaled coupons, independent of all campus geometry.
"""

import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import nodes
import studio
from metric import METRES, read


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def sheet():
    bpy.ops.mesh.primitive_plane_add(size=1)
    me = bpy.context.object.data
    base = me.uv_layers.active
    base.name = 'Bake'
    coords = read(base.data, 'uv', 2, 'f')
    me.uv_layers.new(name=METRES)
    me.uv_layers['Bake'].active_render = True
    me.uv_layers.active = me.uv_layers['Bake']
    return bpy.context.object, coords


def lobes(bs):
    """glTF scalar extensions from a solid-colour finish coupon.

    The Blender exporter takes the Sheen Tint literally when Weight is
    nonzero. glTF has no sheen weight. Bake its effect into the tint once.
    """
    values = {}

    def scalar(key):
        slot = bs.inputs[key]
        if slot.is_linked:
            raise ValueError('Expected a constant ' + key)
        return float(slot.default_value)

    if coat := scalar('Coat Weight'):
        values['KHR_materials_clearcoat'] = dict(
            clearcoatFactor=coat, clearcoatRoughnessFactor=scalar('Coat Roughness')
        )
    if weight := scalar('Sheen Weight'):
        tint = bs.inputs['Sheen Tint']
        if tint.is_linked:
            raise ValueError('Unexpected sheen map')
        values['KHR_materials_sheen'] = dict(
            sheenColorFactor=[weight * k for k in tint.default_value[:3]],
            sheenRoughnessFactor=scalar('Sheen Roughness'),
        )
    if strength := scalar('Anisotropic'):
        if scalar('Anisotropic Rotation') != 0:
            raise ValueError('Brush must follow positive U')
        values['KHR_materials_anisotropy'] = dict(anisotropyStrength=strength)
    return values


def generate(mat, obj, coords, folder, size):
    """Three passes. No baked light or camera transform in the bitmaps."""
    role = mat['xl_finish']
    tree = mat.node_tree
    nt = tree.nodes
    link = tree.links.new
    top = nt['Principled BSDF']
    out = nt['Material Output'].inputs['Surface']
    group = top.inputs['Normal'].links[0].from_node.node_tree
    span = np.array(group['xl_repeat_m'], dtype='f')
    uv = obj.data.uv_layers
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    obj.scale = (float(span[0]), float(span[1]), 1.0)
    uv[METRES].data.foreach_set('uv', (coords * span).ravel())
    obj.data.update()
    bpy.context.view_layer.update()
    ink = nt.new('ShaderNodeEmission')
    pack = nt.new('ShaderNodeCombineColor')
    # glTF metallicRoughnessTexture. Small-scale occlusion is already
    # accounted for in the dye. Leave red at one, with no occlusionTexture.
    pack.inputs[0].default_value = 1
    link(top.inputs['Roughness'].links[0].from_socket, pack.inputs[1])
    link(top.inputs['Metallic'].links[0].from_socket, pack.inputs[2])
    target = nt.new('ShaderNodeTexImage')
    meta = dict(period_m=list(map(float, span)), channels={}, extensions=lobes(top))
    for key, slot in (
        ('Base', top.inputs['Base Color'].links[0].from_socket),
        ('MR', pack.outputs[0]),
        ('Normal', None),
    ):
        name = f'{role}_{key}'
        image = bpy.data.images.new(
            name, size, size, alpha=False, float_buffer=False, is_data=key != 'Base'
        )
        target.image = image
        nt.active = target
        if slot is not None:
            link(slot, ink.inputs['Color'])
            link(ink.outputs[0], out)
        else:
            link(top.outputs[0], out)
        result = bpy.ops.object.bake(
            type='NORMAL' if slot is None else 'EMIT',
            margin=0,
            normal_space='TANGENT',
            normal_g='POS_Y',
            use_clear=True,
            target='IMAGE_TEXTURES',
            uv_layer='Bake',
        )
        if result != {'FINISHED'}:
            raise RuntimeError('Bake failed for ' + name)
        pixels = np.empty(size * size * 4, dtype='f')
        image.pixels.foreach_get(pixels)
        pixels = pixels.reshape(-1, 4)
        if pixels.min() < 0 or not np.isfinite(pixels).all() or pixels[:, 3].min() < 0.99:
            raise ValueError('Missing or invalid pixels for ' + name)
        avg = pixels[:, :3].mean(axis=0, dtype='d')
        if (
            (key == 'MR' and (pixels[:, 0].min() < 0.998 or avg[1] < 0.05 or avg[1] > 0.99))
            or (key == 'Base' and min(avg) < 0.001)
            or (key == 'Normal' and (avg[2] < 0.735 or max(abs(avg[:2] - 0.5)) > 0.094))
        ):
            raise ValueError(f'Unexpected {key} data for {role} {avg}')
        path = folder / (name + '.png')
        image.file_format = 'PNG'
        image.filepath_raw = str(path)
        image.save()
        meta['channels'][key] = dict(mean=list(avg), sha256=digest(path))
        target.image = None
        bpy.data.images.remove(image)
    nt.remove(target)
    nt.remove(pack)
    nt.remove(ink)
    return meta


def bake(src, folder, size, threads, only):
    if bpy.ops.wm.open_mainfile(filepath=str(src), load_ui=False, use_scripts=False) != {'FINISHED'}:
        raise RuntimeError('Cannot open verified material studio')
    nodes.check()
    mats = {m['xl_finish']: m for m in bpy.data.materials if m.asset_data}
    if set(mats) != studio.CHIPS.keys() or bpy.data.libraries:
        raise ValueError('Use a packed studio, not an edited project')
    scene = bpy.data.scenes.new('Bake')
    bpy.context.window.scene = scene
    scene.render.engine = 'CYCLES'
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = threads
    scene.cycles.samples = 1
    scene.cycles.use_denoising = False
    scene.cycles.use_adaptive_sampling = False
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.color_depth = '8'
    obj, coords = sheet()
    records = {}
    for role in only or studio.CHIPS:
        records[role] = generate(mats[role], obj, coords, folder, size)
        print('Baked', role, records[role], flush=True)
    return records


def portable(folder, role, extensions):
    mat = bpy.data.materials.new(role)
    mat.use_nodes = True
    nt = mat.node_tree.nodes
    link = mat.node_tree.links.new
    bs = nt.get('Principled BSDF')

    if coat := extensions.get('KHR_materials_clearcoat'):
        bs.inputs['Coat Weight'].default_value = coat['clearcoatFactor']
        bs.inputs['Coat Roughness'].default_value = coat['clearcoatRoughnessFactor']
    if fibre := extensions.get('KHR_materials_sheen'):
        bs.inputs['Sheen Weight'].default_value = 1.0
        bs.inputs['Sheen Tint'].default_value = (*fibre['sheenColorFactor'], 1.0)
        bs.inputs['Sheen Roughness'].default_value = fibre['sheenRoughnessFactor']
    if brush := extensions.get('KHR_materials_anisotropy'):
        bs.inputs['Anisotropic'].default_value = brush['anisotropyStrength']

    def bitmap(key, y):
        img = nt.new('ShaderNodeTexImage')
        img.location = (-860, y)
        img.image = bpy.data.images.load(str(folder / f'{role}_{key}.png'))
        img.image.colorspace_settings.name = 'sRGB' if key == 'Base' else 'Non-Color'
        img.extension = 'REPEAT'
        return img.outputs[0]

    link(bitmap('Base', 420), bs.inputs['Base Color'])
    rgb = nt.new('ShaderNodeSeparateColor')
    rgb.location = (-480, -38)
    link(bitmap('MR', 0), rgb.inputs[0])
    for i, name in ((1, 'Roughness'), (2, 'Metallic')):
        bs.inputs[name].default_value = 1.0
        link(rgb.outputs[i], bs.inputs[name])
    bump = nt.new('ShaderNodeNormalMap')
    bump.location = (-490, -342)
    link(bitmap('Normal', -402), bump.inputs['Color'])
    link(bump.outputs[0], bs.inputs['Normal'])
    return mat


def inspect(obj):
    """All triangle corners in object space, with UVs and shading normals."""
    m = obj.data
    m.calc_loop_triangles()
    loops = read(m.loop_triangles, 'loops', 3).reshape(-1)
    verts = read(m.loops, 'vertex_index')[loops]
    xyz = read(m.vertices, 'co', 3, 'f')[verts]
    normals = read(m.corner_normals, 'vector', 3, 'f')[loops]
    tex = read(m.uv_layers.active.data, 'uv', 2, 'f')[loops]
    return (np.asarray(obj.matrix_world), np.concatenate([xyz, tex, normals], axis=1))


def export(out, slots):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    before = {}
    for index, (role, item) in enumerate(slots.items()):
        mat = portable(out / 'Textures', role, item['extensions'])
        first = index < 12
        obj = studio.tile(index if first else index - 12, mat, 4 if first else 5)
        obj.location.z += 0.316 if first else -0.474
        obj['repeat_m'] = item['period_m']
        uv = obj.data.uv_layers[METRES]
        coords = read(uv.data, 'uv', 2, 'f')
        coords /= np.asarray(item['period_m'], dtype='f')
        uv.data.foreach_set('uv', coords.ravel())
        uv.name = 'UVMap'
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        obj.modifiers.new('Triangles', 'TRIANGULATE')
        for name in list(obj.modifiers.keys()):
            if bpy.ops.object.modifier_apply(modifier=name) != {'FINISHED'}:
                raise RuntimeError('Modifier failed for ' + role)
        obj.select_set(False)
    bpy.context.view_layer.update()
    for obj in bpy.context.scene.objects:
        before[obj.name] = inspect(obj)
    path = out / 'Surfaces.glb'
    result = bpy.ops.export_scene.gltf(
        filepath=str(path),
        export_format='GLB',
        export_extras=True,
        export_materials='EXPORT',
        export_image_format='AUTO',
        export_normals=True,
        export_texcoords=True,
        export_tangents=True,
        export_yup=True,
    )
    if result != {'FINISHED'}:
        raise RuntimeError('Failed to export GLB')
    return path, before


def examine(path, slots):
    """Read the GLB rather than the nodes driving its exporter."""
    with path.open('rb') as f:
        magic, version, size, n, chunk = struct.unpack('<4sIII4s', f.read(20))
        if (magic, version, size, chunk) != (b'glTF', 2, path.stat().st_size, b'JSON'):
            raise ValueError('Invalid glTF header')
        d = json.loads(f.read(n))
        length, chunk = struct.unpack('<I4s', f.read(8))
        start = f.tell()
        if (
            chunk != b'BIN\0'
            or size - start != length
            or len(d['buffers']) != 1
            or 'uri' in d['buffers'][0]
        ):
            raise ValueError('Non-portable glTF')
        if (
            len(d['meshes']) != len(slots)
            or len(d['materials']) != len(slots)
            or {m['name'] for m in d['materials']} != slots.keys()
        ):
            raise ValueError('Unexpected material list')
        if any(s.get(axis, 10497) != 10497 for s in d.get('samplers', []) for axis in ('wrapS', 'wrapT')):
            raise ValueError('Expected repeating UVs on every baked texture')

        def vectors(index, size):
            accessor = d['accessors'][index]
            view = d['bufferViews'][accessor['bufferView']]
            if (
                accessor['componentType'] != 5126
                or 'sparse' in accessor
                or accessor['type'] != 'VEC' + str(size)
                or view['buffer'] != 0
            ):
                raise ValueError('Expected explicit float vectors')
            stride = view.get('byteStride', 4 * size)
            f.seek(start + view.get('byteOffset', 0))
            raw = f.read(view['byteLength'])
            return np.ndarray(
                (accessor['count'], size),
                dtype='<f',
                buffer=raw,
                offset=accessor.get('byteOffset', 0),
                strides=(stride, 4),
            )

        for mesh in d['meshes']:
            (prim,) = mesh['primitives']
            if not {'POSITION', 'TANGENT', 'NORMAL', 'TEXCOORD_0'} <= prim['attributes'].keys():
                raise ValueError('Missing tangent space')
            normal = vectors(prim['attributes']['NORMAL'], 3)
            tangent = vectors(prim['attributes']['TANGENT'], 4)
            a = tangent[:, :3]
            if (
                normal.shape != a.shape
                or not np.all(np.abs(tangent[:, 3]) == 1)
                or not np.allclose(np.linalg.norm(a, axis=1), 1, rtol=0, atol=3e-4)
                or not np.allclose(np.linalg.norm(normal, axis=1), 1, rtol=0, atol=3e-4)
                or not np.allclose((a * normal).sum(axis=1), 0, rtol=0, atol=3e-4)
            ):
                raise ValueError('Invalid tangent frame')
        for mat in d['materials']:
            p = mat['pbrMetallicRoughness']
            expected_lobes = slots[mat['name']]['extensions']
            for ext, expected in expected_lobes.items():
                actual = mat['extensions'][ext]
                if any(not np.allclose(actual[k], v, rtol=0, atol=2e-6) for k, v in expected.items()):
                    raise ValueError(f'Lost finish parameters {mat["name"]} / {ext}')
            if (
                not np.allclose(p.get('baseColorFactor', [1] * 4), 1)
                or mat['normalTexture'].get('scale', 1) != 1
            ):
                raise ValueError('Incorrect albedo or normal multiplier')
            if p.get('metallicFactor', 1) != 1 or p.get('roughnessFactor', 1) != 1:
                raise ValueError('Incorrect texture multiplier')
            for key, texture in (
                ('Base', p['baseColorTexture']),
                ('MR', p['metallicRoughnessTexture']),
                ('Normal', mat['normalTexture']),
            ):
                image = d['images'][d['textures'][texture['index']]['source']]
                item = d['bufferViews'][image['bufferView']]
                f.seek(start + item.get('byteOffset', 0))
                data = f.read(item['byteLength'])
                if image['mimeType'] != 'image/png' or 'uri' in image:
                    raise ValueError('Unexpected GLB texture')
                expected = slots[mat['name']]['channels'][key]
                expected['embedded'] = hashlib.sha256(data).hexdigest()
                if expected['embedded'] != expected['sha256']:
                    raise ValueError('Unexpected texture re-encode ' + mat['name'] + ' ' + key)
    return len(d['images'])


def ordered(corners):
    # glTF does not quantise this mesh. A triangle may be renumbered or
    # cyclically rotated. Match by its ordered corner positions so a flipped
    # winding or an extra copy of a triangle cannot pass a nearest-point test.
    def key(tri):
        return tuple(tri[:, :3].ravel())

    faces = []
    for tri in corners.reshape(-1, 3, 8):
        k = min(range(3), key=lambda i: tuple(tri[i, :3]))
        faces.append(np.roll(tri, -k, axis=0))
    return np.vstack(sorted(faces, key=key))


def verify(path, before):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if bpy.ops.import_scene.gltf(filepath=str(path), import_shading='NORMALS') != {'FINISHED'}:
        raise RuntimeError('Cannot reimport GLB')
    bpy.context.view_layer.update()
    objects = {obj.name: obj for obj in bpy.context.scene.objects}
    if objects.keys() != before.keys():
        raise ValueError('Lost objects')
    error = np.zeros(8)
    tris = 0
    for role, obj in objects.items():
        if obj.active_material.name != role:
            raise ValueError('Unexpected slot for ' + role)
        m, a = before[role]
        n, b = inspect(obj)
        if not np.allclose(m, n, atol=1e-6, rtol=0) or a.shape != b.shape:
            raise ValueError('Moved chip or lost faces for ' + role)
        tris += len(a) // 3
        delta = np.abs(ordered(a) - ordered(b))
        error = np.maximum(error, delta.max(axis=0))
    if not np.isfinite(error).all() or np.max(error[:5]) > 2e-5 or np.max(error[5:]) > 3e-4:
        raise ValueError(f'Position, texture coordinates or normal changed {error}')
    return dict(
        max_position_m=max(error[:3]), max_uv=max(error[3:5]), max_normal=max(error[5:]), triangles=tris
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('blend', type=Path)
    p.add_argument('out', type=Path)
    p.add_argument('--size', type=int, default=1024, choices=(128, 256, 512, 1024, 2048))
    p.add_argument('--threads', type=int, default=4)
    p.add_argument('--only', nargs='+', choices=studio.CHIPS)
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1 :])
    if not 1 <= a.threads <= 128 or a.only and len(set(a.only)) != len(a.only):
        p.error('Check threads and roles')
    out = a.out.resolve()
    source = a.blend.resolve(strict=True)
    out.mkdir(parents=True, exist_ok=False)
    folder = out / 'Textures'
    folder.mkdir()
    slots = bake(source, folder, a.size, a.threads, a.only)
    (out / 'Bakes.json').write_text(json.dumps(slots, indent=2) + '\n')
    (out / 'Credits.txt').write_text(nodes.credits(), encoding='utf-8')
    path, before = export(out, slots)
    count = examine(path, slots)
    stats = verify(path, before)
    details = dict(
        size=a.size,
        materials=len(slots),
        images=count,
        source=digest(source),
        glb=digest(path),
        version=bpy.app.version_string,
        **stats,
    )
    (out / 'Transfer.json').write_text(json.dumps(dict(details, slots=slots), indent=2) + '\n')
    print('Verified', details, flush=True)


if __name__ == '__main__':
    main()
