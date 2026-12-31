"""Standalone derivative of publicway.py's street library for Blender 4.5.

Open only a standalone street.blend and its tree inventory. Create a new
folder, retain the original object and mesh names for future linking, and
change only the stem faces and the first set of raised bark patches. Do not
mutate the campus assembly or its linked source file.
"""
from pathlib import Path
import argparse
import hashlib
import json
import math
import sys
import zipfile
import bpy
import numpy as np


UV = 'G06_Platanus'
PATTERN = ('BaseColor_sRGB', 'UE_ORM', 'NormalGL')


def immutable(mesh):
    """Fingerprint coordinates, topology, and shape keys independently of materials."""
    digest = hashlib.sha256()
    def add(seq, prop, kind, size):
        a = np.empty(len(seq)*size, dtype=kind)
        seq.foreach_get(prop, a)
        digest.update(a.tobytes())
    add(mesh.vertices, 'co', np.float32, 3)
    add(mesh.loops, 'vertex_index', np.int32, 1)
    add(mesh.polygons, 'loop_start', np.int32, 1)
    add(mesh.polygons, 'loop_total', np.int32, 1)
    if mesh.shape_keys is None or len(mesh.shape_keys.key_blocks) != 3:
        raise ValueError('Expected wind keys')
    for block in mesh.shape_keys.key_blocks:
        digest.update(block.name.encode('utf8'))
        add(block.data, 'co', np.float32, 3)
    return digest.hexdigest()


def make_bark(images):
    mat = bpy.data.materials.new(UV)
    mat.use_nodes = True
    graph = mat.node_tree
    nodes = graph.nodes
    link = graph.links.new
    nodes.clear()
    def node(kind, x, y):
        n = nodes.new('ShaderNode' + kind)
        n.location = (x, y)
        return n
    out = node('OutputMaterial', 630, 300)
    brdf = node('BsdfPrincipled', 280, 300)
    link(brdf.outputs['BSDF'], out.inputs['Surface'])
    uv = node('UVMap', -920, 40)
    uv.uv_map = UV
    textures = []
    for j, image in enumerate(images):
        tex = node('TexImage', -670, 440-j*330)
        tex.image = image
        tex.extension = 'REPEAT'
        link(uv.outputs['UV'], tex.inputs['Vector'])
        textures.append(tex.outputs['Color'])
    link(textures[0], brdf.inputs['Base Color'])
    split = node('SeparateColor', -270, 100)
    split.mode = 'RGB'
    link(textures[1], split.inputs[0])
    link(split.outputs[1], brdf.inputs['Roughness'])
    link(split.outputs[2], brdf.inputs['Metallic'])
    # Leave occlusion separate. Cycles traces its own indirect lighting.
    normal = node('NormalMap', -260, -240)
    normal.space = 'TANGENT'
    normal.uv_map = UV
    link(textures[2], normal.inputs['Color'])
    link(normal.outputs[0], brdf.inputs['Normal'])
    return mat


def clear_flakes():
    mat = bpy.data.materials.new(UV+'_hidden_flakes')
    mat.use_nodes = True
    graph = mat.node_tree
    graph.nodes.clear()
    out = graph.nodes.new('ShaderNodeOutputMaterial')
    glass = graph.nodes.new('ShaderNodeBsdfTransparent')
    glass.location = (-240, 0)
    graph.links.new(glass.outputs[0], out.inputs['Surface'])
    return mat


def check_layout(mesh, ref):
    n = 17
    count = 9*n
    stop = count + 11*ref['flakes']
    if len(ref['nodes']) != count or len(mesh.vertices) <= stop:
        raise ValueError(mesh.name)
    err = max(math.dist(mesh.vertices[i].co, p) for i, p in enumerate(ref['nodes']))
    if not math.isfinite(err) or err > 0.00002:
        raise ValueError((mesh.name, 'control mismatch', err))
    quads, flakes = {}, []
    cap = False
    for poly in mesh.polygons:
        vs = tuple(poly.vertices)
        if min(vs) >= stop:
            continue
        if max(vs) < count:
            if vs == tuple(range(count-n, count)):
                cap = True
                continue
            i, j = divmod(vs[0], n)
            b = i*n + (j+1) % n
            if (len(vs) != 4 or i >= 8 or (i, j) in quads or
                    vs != (i*n+j, b, b+n, (i+1)*n+j)):
                raise ValueError((mesh.name, 'quad', vs))
            quads[i, j] = poly.index
        else:
            group, r = divmod(vs[0]-count, 11)
            if (len(vs) != 3 or r or not (0 <= group < ref['flakes']) or
                    not 1 <= vs[1]-vs[0] <= 10 or vs[2] != vs[0]+1+(vs[1]-vs[0]) % 10):
                raise ValueError((mesh.name, 'flake', vs))
            flakes.append(poly.index)
    if not cap or len(quads) != 136 or len(flakes) != 10*ref['flakes']:
        raise ValueError((mesh.name, 'trunk assignment'))
    return err, quads, flakes


def apply(mesh, index, fields, bark, invisible):
    seed = (3*index) % 8
    ref = fields['treeControls'][seed]
    if ref['seed'] != seed or mesh.library or UV in mesh.uv_layers:
        raise ValueError((mesh.name, 'unmodified local tree expected'))
    fingerprint = immutable(mesh)
    err, quads, flakes = check_layout(mesh, ref)
    slot = len(mesh.materials)
    mesh.materials.append(bark)
    mesh.materials.append(invisible)
    old = mesh.uv_layers.active
    active_render = next((q.name for q in mesh.uv_layers if q.active_render), None)
    name = old.name if old else None
    uv = mesh.uv_layers.new(name=UV, do_init=False)
    # Every tree has a different azimuth so shared maps do not line up.
    offset = ((seed*0.38196601125) % 1.0)
    rows = [1-(fields['top']-z)/fields['span'] for z in fields['ringHeights']]
    for (i, j), key in quads.items():
        face = mesh.polygons[key]
        face.material_index = slot
        for loop, x, y in zip(face.loop_indices, (j, j+1, j+1, j), (i, i, i+1, i+1)):
            uv.data[loop].uv = (x/17+offset, rows[y])
    for key in flakes:
        mesh.polygons[key].material_index = slot+1
    if name is not None:
        mesh.uv_layers.active_index = mesh.uv_layers.find(name)
    if active_render:
        mesh.uv_layers[active_render].active_render = True
    mesh.update()
    return dict(mesh=mesh.name, seed=seed, slot=slot, unchanged=fingerprint,
                controls_error_m=err, quads=len(quads), hidden=len(flakes), offset=offset)


def main(folder, pack, dest):
    source = folder/'street.blend'
    trees = json.loads((folder/'street.json').read_text(encoding='utf8'))['trees']
    if not 1 <= len(trees) <= 8 or not source.is_file() or dest.exists():
        raise ValueError('Expected street library, inventory and a fresh output folder')
    with zipfile.ZipFile(pack) as z:
        if (len(z.namelist()) != 8 or sum(q.file_size for q in z.infolist()) > 139_000_000
                or z.testzip() is not None):
            raise ValueError('Platanus.zip')
        fields = json.loads(z.read('manifest.json'))
        if (fields['N'] != 17 or fields['id'] != UV or fields['width'] != 2048 or
                fields['height'] != 3072 or fields['surface'] != 60922):
            raise ValueError('Use the 2048 master')
        dest.mkdir()
        for name in PATTERN:
            with (dest/(name+'.png')).open('xb') as f:
                f.write(z.read(name+'.png'))
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
    if bpy.data.libraries or any(q.name.startswith(UV) for q in bpy.data.materials):
        raise ValueError('Expected an unlinked standalone library')
    images = []
    for name in PATTERN:
        im = bpy.data.images.load(str(dest/(name+'.png')), check_existing=False)
        im.colorspace_settings.name = 'sRGB' if not images else 'Non-Color'
        if tuple(im.size) != (2048, 3072):
            raise ValueError(name)
        im.name = UV+'_'+name
        im.pack()
        images.append(im)
    mats = (make_bark(images), clear_flakes())
    records = [apply(bpy.data.meshes[t['name']], i, fields, *mats) for i, t in enumerate(trees)]
    out = dest/'street.blend'
    if out.exists():
        raise FileExistsError(out)
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True, relative_remap=True)
    bpy.ops.wm.open_mainfile(filepath=str(out), load_ui=False, use_scripts=False)
    for name in PATTERN:
        if not bpy.data.images[UV+'_'+name].packed_file:
            raise ValueError('Unpacked map '+name)
    for r in records:
        m = bpy.data.meshes[r['mesh']]
        if UV not in m.uv_layers or immutable(m) != r['unchanged']:
            raise ValueError((m.name, 'geometry or keys'))
        if m.materials[r['slot']].name != UV:
            raise ValueError((m.name, 'material'))
        for j, k in enumerate(('quads', 'hidden')):
            if sum(poly.material_index == r['slot']+j for poly in m.polygons) != r[k]:
                raise ValueError((m.name, k))
    with (dest/'sleeve-check.json').open('x', encoding='utf8') as f:
        json.dump(records, f, indent=2)
    print('Checked', out, len(records))


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    for opt in ('folder', 'pack', 'dest'):
        cli.add_argument(opt, type=Path)
    args = cli.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:])
    main(args.folder.resolve(), args.pack.resolve(), args.dest.resolve())
