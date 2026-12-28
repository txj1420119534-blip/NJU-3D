"""Swap selected sign meshes in a fresh copy. Reopen and compare with the input."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
import bmesh
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'landmarks'))
from kit import uv0


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def snapshot(selected):
    """Cover mesh reuse, collection membership, poses, geometry, material slots and UVs."""
    scene = bpy.context.scene
    shape = {}
    for m in bpy.data.meshes:
        if m.name in selected:
            continue
        digest = hashlib.sha256()
        attrs = [(m.vertices, 'co', 3, np.float32),
                 (m.loops, 'vertex_index', 1, np.int32),
                 (m.polygons, 'loop_total', 1, np.int32),
                 (m.polygons, 'material_index', 1, np.int32)]
        for layer in m.uv_layers:
            attrs.append((layer.data, 'uv', 2, np.float32))
        for data, key, channels, dtype in attrs:
            buf = np.empty(len(data)*channels, dtype=dtype)
            data.foreach_get(key, buf)
            digest.update(buf)
        shape[m.name] = digest.hexdigest()
    entries = {o.name: (o.data.name, tuple(o.data.materials.keys()), tuple(o.data.uv_layers.keys()),
                        o.get('label'), tuple(sorted(c.name for c in o.users_collection)),
                        o.parent.name if o.parent else None, np.round(np.array(o.matrix_world), 6).tolist())
               for o in scene.objects}
    groups = {c.name: tuple(sorted(c.children.keys())) for c in bpy.data.collections}
    return shape, entries, groups, tuple(sorted(scene.collection.children.keys()))


def bounds(mesh):
    a = np.empty(len(mesh.vertices)*3, np.float32)
    mesh.vertices.foreach_get('co', a)
    p = a.reshape(-1, 3).astype(np.float64)
    lo, hi = p.min(axis=0), p.max(axis=0)
    return (lo+hi)/2, hi-lo


def extrude(mesh, geom, width_factor, height_factor=1.):
    """Build closed islands from CCW cap triangles, using each free edge once."""
    centre, extent = bounds(mesh)
    extent[0] *= width_factor
    extent[1] *= height_factor
    vertices, faces = [], []
    for part in geom['faces']:
        ends, index, tris = set(), {}, []
        for tri in part['triangles']:
            a, b, c = [index.setdefault(tuple(p), len(index)) for p in tri]
            (u,v), (x,y), (i,j) = tri
            if (x-u)*(j-v) < (y-v)*(i-u):
                b, c = c, b
            tris.append((a,b,c))
            for start, end in ((a,b), (b,c), (c,a)):
                if (end,start) in ends:
                    ends.remove((end,start))
                else:
                    ends.add((start,end))
        offset = len(vertices)
        top = offset + len(index)
        for z in (-.5, .5):
            for x, y in index:
                vertices.append(centre + extent * [x/geom['width'], y/geom['height'], z])
        for a, b, c in tris:
            faces.extend(((offset+c, offset+b, offset+a), (top+a, top+b, top+c)))
        faces.extend((offset+a, offset+b, top+b, top+a) for a, b in sorted(ends))
    mesh.clear_geometry()
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    if mesh.validate():
        raise ValueError(('Invalid triangle mesh', mesh.name))
    uv0(mesh)
    new_centre, new_extent = bounds(mesh)
    if max(np.max(abs(new_centre-centre)), np.max(abs(new_extent-extent))) > 1e-5:
        raise ValueError(('Sign moved', mesh.name))


def check(mesh):
    bm = bmesh.new()
    bm.from_mesh(mesh)
    try:
        if any(not (e.is_manifold and e.is_contiguous) for e in bm.edges) or bm.calc_volume(signed=True) <= 0:
            raise ValueError(('Not a closed outward solid', mesh.name))
    finally:
        bm.free()
    a = np.empty(len(mesh.loop_triangles), np.float32)
    mesh.loop_triangles.foreach_get('area', a)
    if not np.isfinite(a).all() or a.min() <= 1.e-9 or not mesh.uv_layers.get('UV0'):
        raise ValueError((mesh.name, a.min()))
    return float(a.min())


def cap(ob):
    m = ob.data
    c, _ = bounds(m)
    triangles = []
    for t in m.loop_triangles:
        v = [m.vertices[i].co for i in t.vertices]
        if all(p.z > c[2] for p in v):
            triangles.append([(p.x*ob.scale.x, p.y*ob.scale.y) for p in v])
    return triangles


def find(row, key):
    ob = bpy.context.scene.objects.get('xl_'+key+'_sign')
    if ob is None or ob.type != 'MESH' or ob.get('label') != row['label'] or ob.data.users != 1:
        raise ValueError(('Missing label or unexpected source mesh', key, row['label']))
    return ob


def refresh_totals(manifest):
    if 'triangles' in manifest:
        least = float('inf')
        for group in manifest['groups']:
            collection = bpy.data.collections[group['collection']]
            if len(collection.objects) != group['objects']:
                raise ValueError('Collection membership changed')
            total = 0
            for ob in collection.objects:
                a = np.empty(len(ob.data.loop_triangles), np.float32)
                ob.data.loop_triangles.foreach_get('area', a)
                total += len(a)
                least = min(least, float(a.min()))
            group['triangles'] = total
        manifest['triangles'] = sum(g['triangles'] for g in manifest['groups'])
        manifest['min_area'] = least


def update(src, out, rows, keep_width):
    target = out / src.name
    if target.exists() or target.is_symlink():
        raise FileExistsError(target)
    index_file = src.with_suffix('.json')
    manifest = json.loads(index_file.read_text())
    before = sha(src)
    bpy.ops.wm.open_mainfile(filepath=str(src), load_ui=False, use_scripts=False)
    if manifest['source_sha256'] != bpy.context.scene['source_sha256']:
        raise ValueError('Source inventory mismatch')
    selected = {find(row,key).data.name for key,row in rows.items()}
    unchanged = snapshot(selected)
    stats, proof = {}, {}
    for key, row in rows.items():
        ob = find(row, key)
        proof[key] = dict(original=cap(ob))
        dims = list(ob.dimensions)
        geom = row['geometry']
        factor = min(1., geom['width']/geom['height']*dims[1]/dims[0])
        if keep_width:
            factor = 1.
        stats[key] = dict(label=row['label'], ref=row['source'], original_dims=dims,
                          original_triangles=len(ob.data.loop_triangles))
        extrude(ob.data, geom, factor)
        check(ob.data)
    bpy.context.view_layer.update()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True, check_existing=True, copy=True)
    bpy.ops.wm.open_mainfile(filepath=str(target), load_ui=False, use_scripts=False)
    if before != sha(src) or snapshot(selected) != unchanged:
        raise ValueError(('Source, pose, slots or non-sign mesh changed', src.name))
    for key, row in rows.items():
        ob = find(row, key)
        proof[key]['reopened'] = cap(ob)
        stats[key].update(min_area=check(ob.data), dims=list(ob.dimensions),
                          triangles=len(ob.data.loop_triangles))
    refresh_totals(manifest)
    with target.with_suffix('.json').open('x') as stream:
        json.dump(manifest, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    return dict(sha256=sha(target), source_sha256=before, signs=stats,
                unchanged_objects=len(unchanged[1])-len(rows), unchanged_meshes=len(unchanged[0]),
                collections=len(unchanged[2])), proof


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('outlines', type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('libraries', type=Path, nargs='+')
    parser.add_argument('--keep-width', action='store_true')
    args = parser.parse_args()
    outlines = json.loads(args.outlines.read_text())
    args.out.mkdir(parents=True, exist_ok=False)
    report, proof = {}, {}
    credits = [
        "Private visual study. Do not publish as a font or branding asset.",
        "Nanjing University panoramas at https://vr.nju.edu.cn/ (selected tile hashes in pins.py).",
        "Gym facade detail from KrUDSO4, 南大仙林体育馆, 2010-06-03, cropped, rectified and traced.",
        "https://commons.wikimedia.org/wiki/File:南大仙林体育馆.jpg",
        "Photograph and derivatives of the photograph under CC BY-SA 3.0.",
        "https://creativecommons.org/licenses/by-sa/3.0/",
        "No separate clearance for underlying lettering is implied."
    ]
    for src in args.libraries:
        rows = {k:v for k,v in outlines.items() if v['library'] == src.stem}
        if not rows or src.stem in report:
            raise ValueError(('Missing sign metadata or repeated source', src.stem))
        print(src.stem, list(rows), flush=True)
        report[src.stem], caps = update(src.resolve(), args.out.resolve(), rows, args.keep_width)
        proof.update(caps)
    (args.out/'credits.txt').write_text('\n'.join(credits)+'\n')
    with (args.out/'audit.json').open('x') as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
    with (args.out/'caps.json').open('x') as stream:
        json.dump(proof, stream, separators=(',', ':'))


if __name__ == '__main__':
    main()
