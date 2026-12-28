"""Materialise the assembly transform and export a stand-alone, editable Du Xia in glTF.

All changes take place in a fresh, unsaved Blender process. The source is
the library of this exact assembly. Keep the wall lettering private.
"""

import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import time

import bpy
from mathutils import Matrix
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / 'campus')]
from dye import digest
import tangents
from alignment import OFFSET

NAME = 'XL_DuXia'
PREFIX = NAME + '_Part_'


def get(seq, key, n=1, t='f'):
    arr = np.empty(len(seq) * n, dtype=t)
    seq.foreach_get(key, arr)
    return arr if n == 1 else arr.reshape(-1, n)


def create_mesh(name, points, faces, uv, slots, mids, sizes=None):
    # Keep Blender's original loop tessellation even for concave profiles.
    m = bpy.data.meshes.new(name)
    for mat in slots:
        m.materials.append(mat)
    n = len(mids)
    if sizes is None:
        sizes = np.full(n, 3, dtype='i')
    offsets = np.cumsum(sizes, dtype='i') - sizes
    if not np.isin(sizes, [3, 4]).all() or sizes.sum() != faces.size:
        raise ValueError('Expected triangles or quads for tangent generation')
    m.vertices.add(len(points))
    m.loops.add(int(sizes.sum()))
    m.polygons.add(n)
    m.vertices.foreach_set('co', np.ascontiguousarray(points, dtype='f').ravel())
    m.loops.foreach_set('vertex_index', np.ascontiguousarray(faces, dtype='i').ravel())
    m.polygons.foreach_set('loop_start', offsets)
    m.polygons.foreach_set('material_index', np.ascontiguousarray(mids, dtype='i').ravel())
    m.update(calc_edges=True)
    # The low-level polygons.add() path otherwise shades every face smooth
    # in 4.5, including shelves, mullions, metal letters and box corners.
    m.shade_flat()
    attr = m.uv_layers.new(name='UV0', do_init=False)
    attr.data.foreach_set('uv', np.ascontiguousarray(uv, dtype='f').ravel())
    if len(m.loop_triangles) != int(sizes.sum()) - 2 * n or m.validate(
        verbose=False, clean_customdata=False
    ):
        raise ValueError('Invalid source surface ' + name)
    return m


def split_mesh(mesh, chart, reference=None):
    if mesh.shape_keys or len(mesh.uv_layers) != 1 or np.any(get(mesh.polygons, 'use_smooth', 1, '?')):
        raise ValueError('New topology or smoothing in ' + mesh.name)
    pts = get(mesh.vertices, 'co', 3)
    # Let MikkTSpace see the original quads. Splitting very long, thin
    # thresholds before tangent generation can leave one zero tangent.
    # Only n-gons need to be split, using the source tessellation.
    sizes = get(mesh.polygons, 'loop_total', 1, 'i')
    keep = sizes <= 4
    triangles = get(mesh.loop_triangles, 'loops', 3, 'i')
    parents = get(mesh.loop_triangles, 'polygon_index', 1, 'i')
    split = ~keep[parents]
    loops = np.concatenate((np.flatnonzero(np.repeat(keep, sizes)), triangles[split].ravel()))
    faces = np.concatenate((np.flatnonzero(keep), parents[split]))
    lengths = np.concatenate((sizes[keep], np.full(split.sum(), 3, dtype='i')))
    indices = get(mesh.loops, 'vertex_index', 1, 'i')[loops]
    source_normals = get(mesh.corner_normals, 'vector', 3)[loops]
    slots = list(mesh.materials)
    mat = get(mesh.polygons, 'material_index', 1, 'i')
    ids = np.repeat(mat, sizes)
    periods = np.array([chart[m.name]['period'] for m in slots], 'f')
    converted = np.array([0.5 if chart[m.name]['maps'] else 0.0 for m in slots], 'f')
    fitted = get(mesh.uv_layers[0].data, 'uv', 2) / periods[ids] + converted[ids, None]
    uv = fitted[triangles]
    # In the unlikely event of a degenerate projection, reject the asset.
    # Do not silently substitute a flat normal or (0,0) for that triangle.
    v = uv[:, 1] - uv[:, 0]
    u = uv[:, 2] - uv[:, 0]
    det = v[:, 0] * u[:, 1] - v[:, 1] * u[:, 0]
    if not np.isfinite(uv).all() or np.any(np.abs(det) < 1e-13):
        raise ValueError(('Degenerate UV mapping', mesh.name, int((np.abs(det) < 1e-13).sum())))
    name = mesh.name
    mesh.name = 'source_' + name[:54]
    result = create_mesh(name, pts, indices, fitted[loops], slots, mat[faces], lengths)

    # Thin non-planar profiles can differ by several degrees when the
    # loop triangle rather than the unsplit polygon determines its normal.
    def discrepancy():
        return float(np.max(np.abs(get(result.corner_normals, 'vector', 3) - source_normals)))

    error = discrepancy()
    if error > 0.0004:
        result.normals_split_custom_set(source_normals)
        result.update()
        error = discrepancy()
    if not error < 0.001 or np.any(get(result.polygons, 'use_smooth', 1, '?')):
        raise ValueError(('Source corner normal changed', name, error))
    result['source_normal_error'] = error
    if reference is not None:
        reference[name] = source_normals
    return result


def plaque(path, group):
    meta = json.loads(path.with_suffix('.json').read_text())
    if meta['name'] != 'DuXiaInscription' or set(meta['materials']) != {'steel', 'inlay'}:
        raise ValueError('Unexpected screen inscription')
    with np.load(path, allow_pickle=False) as asset:
        points = asset['v']
        faces = asset['f']
        mids = asset['mids']
        if np.any(asset['smooth']):
            raise ValueError('Review smoothing on the inscription')
    # The plate has already been positioned by the campus constructor.
    # It is mapped back before joining siblings on the original frame.
    points = (points - np.asarray(OFFSET)).astype('f')
    tri = points[faces]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    sel = np.abs(n).argmax(axis=1)[:, None]
    uv = np.stack(
        (np.where(sel == 0, tri[:, :, 1], tri[:, :, 0]), np.where(sel == 2, tri[:, :, 1], tri[:, :, 2])),
        axis=-1,
    )
    slots = []
    for key in meta['materials']:
        mat = bpy.data.materials.new(NAME + '_' + key)
        slots.append(mat)
        mat.use_nodes = True
        p = mat.node_tree.nodes.get('Principled BSDF')
        base = (0.49, 0.54, 0.59, 1.0) if key == 'steel' else (0.80, 0.74, 0.61, 1.0)
        p.inputs['Base Color'].default_value = base
        p.inputs['Metallic'].default_value = 0.61
        p.inputs['Roughness'].default_value = 0.28
    m = create_mesh(NAME + '_Title', points, faces, uv, slots, mids)
    obj = bpy.data.objects.new(m.name, m)
    group.objects.link(obj)
    return obj


def material(m, row, folder):
    m.use_nodes = True
    g = m.node_tree
    g.nodes.clear()

    def new(typ, x, y):
        node = g.nodes.new('ShaderNode' + typ)
        node.location = (x, y)
        return node

    def texture(key, y):
        nonlocal coord
        item = row['maps'][key]
        path = folder / item['file']
        if not path.is_file() or path.parent != folder or digest(path) != item['sha256']:
            raise ValueError('Missing or stale map ' + key)
        im = bpy.data.images.load(str(path.resolve()), check_existing=False)
        im.colorspace_settings.name = 'sRGB' if key == 'base' else 'Non-Color'
        t = new('TexImage', -660, y)
        t.image = im
        if coord is None:
            coord = new('UVMap', -940, 120)
            coord.uv_map = 'UV0'
        g.links.new(coord.outputs[0], t.inputs[0])
        return t.outputs[0]

    coord = None
    out = new('OutputMaterial', 380, 270)
    p = new('BsdfPrincipled', 0, 270)
    g.links.new(p.outputs[0], out.inputs[0])
    for key, value in [
        ('Base Color', (*row['base'], 1.0)),
        ('Roughness', row['rough']),
        ('Metallic', row['metal']),
        ('Alpha', row['opacity']),
        ('Emission Color', (*row['emission'], 1.0)),
        ('Emission Strength', row['intensity']),
    ]:
        p.inputs[key].default_value = value
    if row['opacity'] < 0.999:
        m.surface_render_method = 'BLENDED'
    # All source elements are closed. A two-sided approximation is useful
    # for translucent panes. Other surfaces keep their geometric winding.
    m.use_backface_culling = row['opacity'] >= 0.999
    if row['maps']:
        g.links.new(texture('base', 480), p.inputs['Base Color'])
        normal = new('NormalMap', -300, -247)
        normal.inputs['Strength'].default_value = row['normal_scale']
        normal.uv_map = 'UV0'
        g.links.new(texture('normal', -245), normal.inputs['Color'])
        g.links.new(normal.outputs[0], p.inputs['Normal'])
        separate = new('SeparateColor', -262, 137)
        g.links.new(texture('mr', 120), separate.inputs[0])
        g.links.new(separate.outputs['Green'], p.inputs['Roughness'])
        g.links.new(separate.outputs['Blue'], p.inputs['Metallic'])


def prepare(assembly, folder, with_sign, reference=None):
    source = assembly / 'buildings/library/library.blend'
    meta = json.loads((folder / 'swatches.json').read_text())
    if meta['source'] != digest(source):
        raise ValueError('Swatches do not belong to this library')
    chart = meta['materials']
    bpy.ops.wm.open_mainfile(filepath=str(source.resolve()), load_ui=False)
    s = bpy.context.scene
    if s.unit_settings.scale_length != 1.0:
        raise ValueError('Expected metric scale')
    root = bpy.data.collections['XL_Library']
    objects = list(root.all_objects)
    if not all(
        o.type == 'MESH' and not o.parent and not o.modifiers and not o.hide_render and not o.animation_data
        for o in objects
    ):
        raise ValueError('Review the new static geometry or hierarchy')
    original = {o.data for o in objects}
    elements = {m for a in original for m in a.materials}
    if any(m.name not in chart for m in elements):
        raise ValueError('Missing library finish')
    layouts = {m: split_mesh(m, chart, reference) for m in sorted(original, key=lambda m: m.name)}
    for ob in objects:
        ob.data = layouts[ob.data]
    for m in sorted(elements, key=lambda m: m.name):
        material(m, chart[m.name], folder)
    if with_sign:
        group = bpy.data.collections.new('Du Xia | Inscription')
        root.children.link(group)
        objects.append(plaque(assembly / 'landscape/gates/DuXiaInscription.npz', group))

    def marker(name):
        obj = bpy.data.objects.new(name, None)
        root.objects.link(obj)
        return obj

    anchor = marker(NAME)
    anchor.location = OFFSET
    sections = {}
    for obj in objects:
        if len(obj.users_collection) != 1:
            raise ValueError('Ambiguous building section')
        key = obj.users_collection[0].name.removeprefix('Du Xia | ').replace(' ', '_')
        if key not in sections:
            sections[key] = marker(PREFIX + key)
            sections[key].parent = anchor
        obj.parent = sections[key]
        obj.matrix_parent_inverse = Matrix.Identity(4)
    bpy.context.view_layer.update()

    def include(obj):
        obj.select_set(True)

    bpy.ops.object.select_all(action='DESELECT')
    for obj in [*objects, anchor, *sections.values()]:
        include(obj)
    bpy.context.view_layer.objects.active = anchor
    selected = set(bpy.context.selected_objects)
    if selected != {*objects, anchor, *sections.values()}:
        raise ValueError('Incomplete selection')
    meshes = Counter(ob.data for ob in objects)
    report = dict(
        root=NAME,
        source_normal_error=max(m['source_normal_error'] for m in layouts.values()),
        source_corners=sum(len(m.loop_triangles) * 3 for m in layouts.values()),
        source_loops=sum(len(m.loops) for m in layouts.values()),
        custom_normals=sum(m.has_custom_normals for m in layouts.values()),
        source=meta['source'],
        seconds_start=time.monotonic(),
        sign=with_sign,
        offset=list(OFFSET),
        materials=sorted({m.name for g in meshes for m in g.materials}),
        meshes=len(meshes),
        objects=len(objects),
        sections=len(sections),
        version=bpy.app.version_string,
        unique=sum(len(g.loop_triangles) for g in meshes),
        expanded=sum(len(g.loop_triangles) * count for g, count in meshes.items()),
    )
    return objects, report


def export(a):
    start = time.monotonic()
    a.dest.mkdir(exist_ok=False)
    objects, report = prepare(a.assembly, a.maps, a.sign)
    dest = a.dest / 'DuXia.glb'
    staging = a.dest / 'intermediate.glb'
    print('Preparing', report['meshes'], 'meshes for', len(objects), 'objects', flush=True)
    report['setup_seconds'] = report.pop('seconds_start') - start
    status = bpy.ops.export_scene.gltf(
        filepath=str(staging.resolve()),
        export_format='GLB',
        use_selection=True,
        export_yup=True,
        export_materials='EXPORT',
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_animations=False,
        export_attributes=False,
        export_lights=False,
        export_cameras=False,
        export_vertex_color='NONE',
        export_apply=False,
        export_image_format='AUTO',
    )
    if status != {'FINISHED'}:
        raise ValueError(status)
    report['tangent_derivatives'] = tangents.complete(staging)
    staging.rename(dest)
    report.update(sha256=digest(dest), bytes=dest.stat().st_size, seconds=time.monotonic() - start)
    with (a.dest / 'source.json').open('x') as o:
        json.dump(report, o, ensure_ascii=False, allow_nan=False, indent=1)
    print('Exported', report['objects'], report['expanded'], report['bytes'], report['seconds'], flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('assembly', 'maps', 'dest'):
        parser.add_argument(arg, type=Path)
    parser.add_argument(
        '--sign',
        action='store_true',
        help='Local use only. Include the metal inscription from this assembly',
    )
    try:
        export(parser.parse_args())
    finally:
        bpy.ops.wm.read_factory_settings(use_empty=True)
