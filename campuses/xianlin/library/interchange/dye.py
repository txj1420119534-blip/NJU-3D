"""Bake Du Xia's in-file finishes as portable, wrapping material samples.

Use Blender Python in a new process. A Cycles orthographic render into linear
EXR measures the original procedural Base Color and Height sockets. Blocks use
the original UV convention of one unit per metre. Windows and angle-dependent
effects are handled separately by the interchange model. The source is never saved.
"""

import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import struct
import tempfile
import time
import zlib

import bpy
import numpy as np


def digest(p):
    with p.open('rb') as f:
        return sha256(f.read()).hexdigest()


def write_png(dest, colours):
    """Keep normal and MR maps free of any view transform, profiles or gamma."""

    def chunk(key, payload):
        return (
            struct.pack('>I', len(payload)) + key + payload + struct.pack('>I', zlib.crc32(key + payload))
        )

    h, w, ch = colours.shape
    assert ch == 3 and colours.dtype == np.uint8
    data = np.zeros((h, 1 + 3 * w), dtype=np.uint8)
    data[:, 1:] = colours[::-1].reshape(h, 3 * w)
    with dest.open('xb') as f:
        f.write(b'\x89PNG\r\n\x1a\n')
        f.write(chunk(b'IHDR', struct.pack('>2I5B', w, h, 8, 2, 0, 0, 0)))
        f.write(chunk(b'IDAT', zlib.compress(data.tobytes(), 5)))
        f.write(chunk(b'IEND', b''))
    return digest(dest)


def metadata(m):
    nodes = m.node_tree.nodes
    p = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED').inputs
    height = next((n for n in nodes if n.type == 'BUMP'), None)
    tiled = next((n for n in nodes if n.type == 'TEX_BRICK'), None)
    name = m.name.removeprefix('xianlin_mat_duxia_').removesuffix('_01')
    if not name.isidentifier() or m.name != 'xianlin_mat_duxia_' + name + '_01':
        raise ValueError('Unexpected finish ' + m.name)
    # Use the actual preview alpha of this source edition. The portable
    # material uses straight alpha in place of the camera-dependent ray mix.
    rgb = list(p['Base Color'].default_value[:3])
    emission = list(p['Emission Color'].default_value[:3])
    strength = p['Emission Strength'].default_value
    mtr = dict(
        key=name,
        base=rgb,
        opacity=float(m.diffuse_color[3]),
        rough=p['Roughness'].default_value,
        metal=p['Metallic'].default_value,
        emission=emission,
        intensity=strength,
        period=[1.0, 1.0],
        rise=0.0,
        maps={},
        kind='solid',
    )
    if height:
        mtr['rise'] = height.inputs['Distance'].default_value * height.inputs['Strength'].default_value
    if not p['Base Color'].is_linked and not height:
        return mtr
    if tiled:
        scale = tiled.inputs['Scale'].default_value
        w = tiled.inputs['Brick Width'].default_value / scale
        h = tiled.inputs['Row Height'].default_value / scale
        mtr.update(kind='stone', period=[w * 2, h * (4 if h < 0.8 else 2)])
    elif name in (
        'oak',
        'lightwood',
        'walnut',
        'boards2',
        'boards',
        'boards3',
        'joinery',
        'cognac',
        'latte',
        'honey',
        'vein',
    ):
        mtr.update(kind='fibre', period=[2.4, 1.25])
    else:
        mtr.update(kind='plain', period=[1.6, 1.6])
    return mtr


def patch(scene, material, row, x, y, scale):
    # Preserve metric UV on trim, tile, etc. For object-space noise sample a
    # planar swatch through the 3D volume at (U,V,V), exposing the Z grain.
    w, h = (v * scale for v in row['period'])
    pts = [(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)]
    obj = bpy.data.meshes.new('Swatch')
    obj.from_pydata(pts, [], [(0, 1, 2, 3)])
    layer = obj.uv_layers.new()
    for uv, q in zip(layer.data, pts):
        uv.uv = q[:2]
    obj.materials.append(material)
    ob = bpy.data.objects.new(row['key'], obj)
    scene.collection.objects.link(ob)
    ob.location = (x, y, 0)
    ob.scale = (1 / w, 1 / h, 1)
    graph = material.node_tree
    nodes = graph.nodes
    for n in tuple(nodes):
        if n.type != 'TEX_COORD':
            continue
        for pin in ('Object', 'Generated'):
            links = tuple(n.outputs[pin].links)
            if not links:
                continue
            project = nodes.new('ShaderNodeSeparateXYZ')
            combine = nodes.new('ShaderNodeCombineXYZ')
            graph.links.new(n.outputs['UV'], project.inputs[0])
            for i, j in enumerate((0, 1, 1)):
                graph.links.new(project.outputs[j], combine.inputs[i])
            for link in links:
                graph.links.new(combine.outputs[0], link.to_socket)
    material.cycles.emission_sampling = 'NONE'
    output = next(n for n in nodes if n.type == 'OUTPUT_MATERIAL')
    flat = nodes.new('ShaderNodeEmission')
    graph.links.new(flat.outputs[0], output.inputs['Surface'])
    base = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color']
    if base.is_linked:
        graph.links.new(base.links[0].from_socket, flat.inputs[0])
    else:
        flat.inputs[0].default_value = base.default_value
    bump = next((n.inputs['Height'] for n in nodes if n.type == 'BUMP'), None)
    return flat, bump, ob


def sample(scene, temp, tag, side):
    r = scene.render
    r.resolution_x = r.resolution_y = side
    r.image_settings.file_format = 'OPEN_EXR'
    r.image_settings.color_depth = '32'
    r.image_settings.color_mode = 'RGB'
    r.filepath = str(temp / (tag + '.exr'))
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(r.filepath, check_existing=False)
    q = np.empty(side * side * 4, 'f')
    im.pixels.foreach_get(q)
    bpy.data.images.remove(im)
    q = q.reshape(side, side, 4)
    if not np.isfinite(q).all() or q[:, :, 3].min() < 0.9999:
        raise ValueError('Missing pixels')
    return q


def stitch(pattern, pad):
    # Raised cosine crossfade of the translated overlap. Adjacent tile
    # samples stay adjacent in the source instead of duplicating a border.
    q = pattern
    u = 0.5 - 0.5 * np.cos((np.arange(2 * pad, dtype='f') + 0.5) * np.pi / (2 * pad))
    for axis in range(2):
        t = np.moveaxis(q, axis, 0)
        n = len(t) - 2 * pad
        z = u.reshape(2 * pad, *([1] * (t.ndim - 1)))
        fade = z * t[: 2 * pad] + (1 - z) * t[-2 * pad :]
        q = np.moveaxis(np.concatenate((fade[pad:], t[2 * pad : n], fade[:pad])), 0, axis)
    return q


def convert(dest, row, base, grit, pad, *, roughness=None):
    def store(key, arr):
        img = np.rint(np.clip(arr, 0, 1) * 255).astype('u1')
        if not np.isfinite(arr).all() or img.shape != (edge, edge, 3):
            raise ValueError('Missing channel ' + key)
        name = row['key'] + '_' + key + '.png'
        row['maps'][key] = dict(
            file=name, sha256=write_png(dest / name, img), mean=img.mean(axis=(0, 1)).round(4).tolist()
        )

    linear = stitch(base, pad).clip(0, 1)
    grain = stitch(grit, pad)
    edge = len(linear)
    row['edge'] = edge
    if np.mean(linear) < 0.00001:
        raise ValueError('Unlit tile ' + row['key'])
    srgb = np.where(linear > 0.0031308, np.power(linear, 1 / 2.4) * 1.055 - 0.055, linear * 12.92)
    store('base', srgb)
    # Slight unresolved roughness variation correlated with the same
    # microtexture. Red is 1.0 (no baked occlusion), G roughness, B metal.
    micro = grain - np.mean(grain)
    if roughness is None:
        rough = (row['rough'] + 0.28 * micro).clip(0.035, 1.0)
    else:
        # A measured scalar pass takes priority, e.g. rain beneath a coping.
        rough = stitch(roughness, pad).clip(0.0, 1.0)
        row['rough'] = float(rough.mean())
    store('mr', np.stack([np.ones_like(rough), rough, np.full_like(rough, row['metal'])], axis=-1))
    # Preserve the physical bump scale with glTF normalTexture.scale.
    # Encode a larger slope so that gently textured stone is not rounded flat.
    dx, dy = row['period']
    amplitude = 0.003
    du = (np.roll(grain, 1, 1) - np.roll(grain, -1, 1)) * (amplitude * edge / (2 * dx))
    dv = (np.roll(grain, 1, 0) - np.roll(grain, -1, 0)) * (amplitude * edge / (2 * dy))
    n = np.stack([du, dv, np.ones_like(du)], axis=-1)
    unit = n / np.linalg.norm(n, axis=-1, keepdims=True)
    row['normal_scale'] = row['rise'] / amplitude
    store('normal', unit * 0.5 + 0.5)


def main(a):
    if a.edge not in (64, 128, 256, 512) or not 1 <= a.samples <= 32:
        raise ValueError('Invalid patch settings')
    start = time.monotonic()
    a.dest.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(a.blend.resolve()), link=False) as (src, dst):
        dst.materials = [name for name in src.materials if name.startswith('xianlin_mat_duxia_')]
    mats = {m.name: m for m in dst.materials}
    if len(mats) < 90:
        raise ValueError('Expected a full library edition')
    card = {k: metadata(v) for k, v in mats.items()}
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.render.resolution_percentage = 100
    s.render.filter_size = 0.2
    s.cycles.samples = a.samples
    s.cycles.use_denoising = False
    s.cycles.use_adaptive_sampling = False
    s.cycles.pixel_filter_type = 'BOX'
    s.render.threads_mode = 'FIXED'
    s.render.threads = a.threads
    camera = bpy.data.cameras.new('Surface')
    camera.type = 'ORTHO'
    s.camera = bpy.data.objects.new('Eye', camera)
    s.collection.objects.link(s.camera)
    with tempfile.TemporaryDirectory(dir=a.dest) as directory:
        # Keep PNGs power-of-two for importers with mipmap constraints.
        # Bound EXR working sets independently of the number of finishes.
        for kind, ratio in [('plain', 1), ('fibre', 2), ('stone', 4)]:
            keys = [k for k, row in card.items() if row['kind'] == kind]
            edge = min(1024, a.edge * ratio)
            batch = max(1, 2048 // edge) ** 2
            group = keys
            for pos in range(0, len(group), batch):
                keys = group[pos : pos + batch]
                n = math.ceil(math.sqrt(len(keys)))
                pad = edge // 8
                step = edge + 2 * pad
                camera.ortho_scale = n
                s.camera.location = (n * 0.5, n * 0.5, 10)
                slots = []
                print('Baking', kind, len(keys), edge, flush=True)
                for i, key in enumerate(keys):
                    slots.append(patch(s, mats[key], card[key], i % n + 0.5, i // n + 0.5, step / edge))
                base = sample(s, Path(directory), kind + 'base', step * n)
                for flat, bump, ob in slots:
                    links = ob.data.materials[0].node_tree.links
                    for link in tuple(flat.inputs[0].links):
                        links.remove(link)
                    if bump and bump.is_linked:
                        links.new(bump.links[0].from_socket, flat.inputs[0])
                    else:
                        flat.inputs[0].default_value = (0.5, 0.5, 0.5, 1.0)
                grit = sample(s, Path(directory), kind + 'height', step * n)
                for i, key in enumerate(keys):
                    x, y = (i % n) * step, (i // n) * step
                    convert(
                        a.dest,
                        card[key],
                        base[y : y + step, x : x + step, :3],
                        grit[y : y + step, x : x + step, 0],
                        pad,
                    )
                    bpy.data.objects.remove(slots[i][2], do_unlink=True)
                del base, grit
    output = dict(
        source=digest(a.blend),
        version=bpy.app.version_string,
        edge=a.edge,
        samples=a.samples,
        materials=card,
    )
    with (a.dest / 'swatches.json').open('x') as f:
        json.dump(output, f, ensure_ascii=False, indent=1, allow_nan=False)
    print(
        'Finishes',
        len(mats),
        'tiles',
        sum(len(v['maps']) for v in card.values()),
        'seconds',
        time.monotonic() - start,
    )


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('blend', type=Path)
    cli.add_argument('dest', type=Path)
    cli.add_argument('--edge', type=int, default=256)
    cli.add_argument('--samples', type=int, default=3)
    cli.add_argument('--threads', type=int, default=2)
    try:
        main(cli.parse_args())
    finally:
        bpy.ops.wm.read_factory_settings(use_empty=True)
