"""Recover atlas measurements on named Blender objects without editing the master.

With the project's bpy interpreter or Blender 4.5 in background mode, run:
    python -I relocate.py Suzhou.blend proof/measures A.json B.json --save Study.blend
    python -I relocate.py Suzhou.blend proof/measures --audit --report results.json
The packed depths come from either the intermediate .z files or the sibling
index.html. The latter is treated as data. No JavaScript execution is needed.
"""
import argparse
import base64
from collections import Counter, defaultdict
from hashlib import file_digest, sha256
import json
import math
import mmap
from pathlib import Path
import re
import struct
import sys
import time
import zlib

import bpy
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree


def check(ok, why):
    if not ok:
        raise ValueError(why)


def digest(path):
    with path.open('rb') as f:
        return file_digest(f, 'sha256').hexdigest()


def load(path, limit=4 << 20):
    check(path.is_file() and path.stat().st_size <= limit, ('invalid JSON file', path))
    return json.loads(path.read_text(encoding='utf-8'))


def safe_key(name):
    check(re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*', name), 'unknown camera')


def decode(folder, name, meta):
    """Inflate one frame and reconstruct only needed pixels of each scanline."""
    safe_key(name)
    size = meta['bytes']
    path = folder / (name + '.z')
    check(1 <= size < 32 << 20, name)
    if path.is_file():
        check(path.stat().st_size == size, 'wrong depth file size')
        raw = path.read_bytes()
    else:
        with (folder.parent.parent / 'index.html').open('rb') as f:
            with mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as html:
                prefix = ('<script type="application/octet-stream" id="depth-' + name + '">').encode()
                i = html.find(prefix)
                check(i != -1, ('missing data in index.html', name))
                i += len(prefix)
                j = i + (size + 2) // 3 * 4
                check(html[j:j + 9] == b'</script>', 'incorrect depth block')
                raw = base64.b64decode(html[i:j], validate=True)
    check(len(raw) == size and sha256(raw).hexdigest() == meta['sha256'], name)
    w, h = meta['width'], meta['height']
    check(1 <= w <= 4096 and 1 <= h <= 4096, 'depth dimensions')
    n = w * h
    more = meta.get('precision')
    total = 8 * n
    if 'precision' in meta:
        check(isinstance(more, dict) and more['codec']=='SZ01-depth/2' and
              more['divisions']==254 and more['forward_bound_m']==.005 and
              type(more['exact']) is int and 0 <= more['exact'] <= n and
              type(more['first_code']) is int and 1 <= more['first_code'] <= 65536 and
              meta['secondary']==meta['raw_secondary'], 'precision metadata')
        total = 10 * n + more['exact'] * 12
    decoder = zlib.decompressobj()
    packed = decoder.decompress(raw, total + 1)
    check(len(packed) == total and decoder.eof and not decoder.unused_data, 'depth stream')
    exact = {}
    if more:
        previous = -1
        for q,a,b in struct.iter_unpack('<Iff', memoryview(packed)[10*n:]):
            check(previous < q < n and meta['base_m'] <= a <= meta['far_m'] and
                  meta['base_m'] <= b <= meta['far_m'] and a != b and
                  packed[8*n+q]==packed[9*n+q]==0, 'thin layer record')
            exact[q] = (a,b)
            previous = q

    def recover(pixel, through, with_bound=False):
        x, y = pixel
        check(type(x) is type(y) is int and 0 <= x < w and 0 <= y < h and
              type(through) is bool, 'invalid pixel selection')
        channels = []
        for j in range(4):
            start = (2 * j) * n + y * w
            end = start + x + 1
            val = (sum(packed[start:end]) + (sum(packed[n + start:n + end]) << 8)) & 65535
            channels.append(val if j < 2 else val ^ channels[j - 2])
        layer = 2 * int(through)
        placement, code = channels[layer:layer + 2]
        q = y * w + x
        different = channels[:2] != channels[2:] or q in exact
        check(placement > 0 and code > 0, 'sky/void cannot be selected')
        if q in exact:
            check(min(channels) > 0 and abs(channels[1]-channels[3]) <= 1,
                  'thin layer code')
            d, interval = exact[q][int(through)], 0.
        else:
            delta, divisions = 0, 1
            if more:
                if code >= more['first_code']:divisions = more['divisions']
                byte = packed[8*n+q] ^ (packed[9*n+q] if through else 0)
                delta = byte if byte < 128 else byte - 256
                check(delta != -128 and (not delta or divisions > 1), 'depth residual')
            d = meta['base_m'] * math.exp((code - 1 + delta/divisions) * meta['step'])
            interval = math.expm1(.5*meta['step']/divisions + 1.e-12)
            if more:check(d * interval <= .005, 'forward depth interval')
        eye, start, right, down = meta['basis']
        point = [eye[i] + d * (start[i] + x * right[i] + y * down[i]) for i in range(3)]
        out = placement, point, d, different
        return out + (math.dist(point,eye)*interval,) if with_bound else out
    return recover


def project(name, meta, graph):
    """Use the saved object's evaluated pose and Blender's own sensor fit."""
    safe_key(name)
    obj = bpy.context.scene.objects[name].evaluated_get(graph)
    check(obj.type == 'CAMERA' and obj.data.type == 'PERSP', name)
    w, h = meta['width'], meta['height']
    m = obj.calc_matrix_camera(graph, x=w, y=h, scale_x=1., scale_y=1.)
    m = m @ obj.matrix_world.normalized().inverted()

    def px(point):
        v = m @ Vector((*point, 1.))
        check(v.w > 0., 'point behind camera')
        return [(1. + v.x/v.w)*w*.5 - .5, (1. - v.y/v.w)*h*.5 - .5]
    return px


def objects(index):
    """Resolve by stable ID and zero-based placement, never by object order."""
    table = {}
    tally = Counter()
    for ob in bpy.context.scene.objects:
        if ob.type != 'MESH':
            continue
        token = ob.get('asset_id', '')
        m = re.fullmatch(r'suzhou_(?:bld|terrain|road|veg|prop)_(.+)_01', token)
        check(m and 'source_index' in ob, ('missing identity', ob.name))
        identity = m.group(1), ob['source_index']
        check(identity not in table, identity)
        table[identity] = ob
        tally[identity[0]] += 1
    check(tally == {p['key']: p['count'] for p in index['parts']}, 'placement inventory')
    return table


class Surface:
    """Read Blender's own triangle indices and the underlying ordered loops.

    Blender's single-precision BVH distance can be biased even on a flat
    surface. For example the long triangle at the running track has two
    sides over 143 m and a 0.765 m base. Keep the BVH measurement only as
    a diagnostic. Never increase the positional tolerance to fit it.

    The atlas uses A-C throughout. Blender can select B-D on a warped
    quad. Test the source hit against the A-C split of the *saved* polygon,
    then locate it on the triangles actually selected by Blender. Preserve
    both positions and the gap. Do not snap to a neighbouring plant.
    """
    block = 96

    def __init__(self, ob, graph, ordered=False):
        mesh = ob.evaluated_get(graph).data
        mesh.calc_loop_triangles()
        verts = np.empty((len(mesh.vertices), 3), np.float32)
        mesh.vertices.foreach_get('co', verts.ravel())
        count = len(mesh.loop_triangles)
        tri = np.empty((count, 3), np.int32)
        self.faces = np.empty(count, np.int32)
        mesh.loop_triangles.foreach_get('vertices', tri.ravel())
        mesh.loop_triangles.foreach_get('polygon_index', self.faces)
        self.changed = {}
        if ordered:
            begin = np.empty(len(mesh.polygons), np.int32)
            loops = np.empty(len(mesh.loops), np.int32)
            mesh.polygons.foreach_get('loop_start', begin)
            mesh.loops.foreach_get('vertex_index', loops)
            sizes = np.diff(np.append(begin, len(loops)))
            check(np.isin(sizes, [3, 4]).all(), 'expected triangles and quads')
            poly = np.arange(len(begin), dtype=np.int32)
            check(np.array_equal(self.faces, np.repeat(poly, sizes-2)), 'triangle order')
            # Match the two possible splits by the multiplicity of each
            # vertex, without making assumptions about winding or tri order.
            quads = poly[sizes == 4]
            if len(quads):
                first = begin[quads] - quads * 2
                corners = loops[begin[quads, None] + np.arange(4)]
                ids = first[:, None] + [0, 1]
                a = np.sort(tri[ids].reshape(-1, 6), axis=1)
                ac = np.sort(corners[:, [0, 1, 2, 0, 2, 3]], axis=1)
                bd = np.sort(corners[:, [0, 1, 3, 1, 2, 3]], axis=1)
                diff = np.any(a != ac, axis=1)
                check(np.array_equal(a[diff], bd[diff]), 'unrecognised diagonal')
                # Only store alternate triangles. Each record addresses the
                # exact polygon even when two or more leaves overlap.
                self.changed = {int(k): j for j, k in enumerate(quads[diff])}
                self.native = verts[tri[ids[diff]]]
                self.quads = verts[corners[diff]]
                tri[ids[diff]] = corners[diff][:, [[0, 1, 2], [0, 2, 3]]]
        self.tri = verts[tri]
        offset = np.arange(0, count, self.block)
        self.lo = np.minimum.reduceat(self.tri.min(1), offset, axis=0).astype('f8')
        self.hi = np.maximum.reduceat(self.tri.max(1), offset, axis=0).astype('f8')

    def nearest(self, matrix, point, radius):
        """Find within the acceptance radius, including edges and vertices."""
        p = np.asarray(point, dtype='f8')
        mat = np.asarray(matrix, dtype='f8')
        a = mat[:3, :3]
        origin = mat[:3, 3]
        inv = np.linalg.inv(a)
        q = inv @ (p - origin)
        pad = np.linalg.norm(inv, axis=1) * radius + 1.e-8
        def boxes(lo, hi):
            return np.all((lo <= q + pad) & (hi >= q - pad), axis=1)
        blocks = np.flatnonzero(boxes(self.lo, self.hi))
        ids = (blocks[:, None] * self.block + np.arange(self.block)).ravel()
        ids = ids[ids < len(self.faces)]
        tri = self.tri[ids].astype('f8')
        mask = boxes(tri.min(1), tri.max(1))
        check(mask.any(), ('outside triangle bounds', point, radius))
        ids = ids[mask]
        world = (tri[mask] @ a.T) + origin
        q, i, gap = self.closest(world, p)
        return q, int(self.faces[ids[i]]), gap

    @staticmethod
    def closest(world, p):
        u, v, w = world.transpose(1, 0, 2)
        def dot(l, r):
            return (l*r).sum(1)
        def edge(l, r):
            d = r - l
            t = dot(p-l, d) / np.maximum(dot(d, d), 1.e-26)
            return l + d * t.clip(0, 1)[:, None]
        n = np.cross(v-u, w-u)
        n2 = dot(n, n)
        valid = (n2 > 1.e-28)
        for l, r in ((u, v), (v, w), (w, u)):
            valid &= dot(n, np.cross(r-l, p-l)) >= 0.
        foot = p - n * (dot(n, p-u) / np.maximum(n2, 1.e-28))[:, None]
        candidates = np.stack((edge(u, v), edge(v, w), edge(w, u), foot), axis=1)
        errors = np.sum((candidates-p)**2, axis=2)
        errors[~valid, 3] = np.inf
        i, j = np.unravel_index(np.argmin(errors), errors.shape)
        return candidates[i, j].tolist(), int(i), float(np.sqrt(errors[i, j]))

    def pair(self, matrix, point, radius):
        ac, face, err = self.nearest(matrix, point, radius)
        check(err <= radius, ('off saved A-C surface', face, err, radius))
        if face not in self.changed:
            return ac, face, err, ac, err, 0.
        # Moving weight min(a, c) from A and C to B and D maps a point
        # of ABC or ACD onto ABD or BCD. This bounds the diagonal error by
        # half the norm of A+C-B-D, also for nonuniform instance scale.
        i = self.changed[face]
        m = np.asarray(matrix, dtype='f8')
        other = self.native[i] @ m[:3, :3].T + m[:3, 3]
        a, b, c, d = self.quads[i] @ m[:3, :3].T
        bound = np.linalg.norm((a+c)-(b+d)) * .5
        hit, _, gap = self.closest(other, np.asarray(point, dtype='f8'))
        _, _, delta = self.closest(other, np.asarray(ac, dtype='f8'))
        check(delta <= bound + 1.e-8 and gap <= delta + err + 1.e-8,
              ('diagonal transfer', face, delta, bound, gap, err))
        return ac, face, err, hit, gap, delta


def check_doc(doc, index, folder, table, graph):
    check(doc['schema'] == 'SZ01-surface-points/1' and
          doc['mesh_sha256'] == index['model'] and doc['scene_sha256'] == index['scene'],
          'wrong source scene or schema')
    camera = doc['camera']
    meta = index['frames'][camera]
    check(doc['lookup_sha256'] == meta['sha256'] and
          doc['size'] == [meta['width'], meta['height']], 'different camera gate')
    recover = decode(folder, camera, meta)
    px = project(camera, meta, graph)
    rows = {p['key']: p for p in index['parts']}
    values = []
    limits = []
    check(len(doc['points']) in (1, 2), 'expected A or A/B')
    for i, p in enumerate(doc['points']):
        identity = p['key'], p['source_index']
        check(p['mark'] == 'AB'[i] and type(identity[1]) is int, 'invalid ID')
        target = table[identity]
        row = rows[p['key']]
        matches = next((owners for end, owners in row['owners'] if identity[1] < end), [])
        num, xyz, depth, layered, bound = recover(p['pixel'], doc['through'], True)
        limits.append(bound)
        scale = math.hypot(*meta['basis'][2]) * depth
        check(p['placement'] == num == row['first'] + identity[1] and
              p['asset_id'] == target['asset_id'] and p['label'] == row['label']
              and p['layered'] is layered and p['assets'] == matches, ('placement', identity))
        check(math.dist(p['xyz_m'], xyz) < 1.e-7 and abs(p['forward_m']-depth) < 1.e-7
              and abs(p['pixel_m']-scale) < 1.e-8, ('depth disagreement', identity))
        residual = math.dist(px(xyz), p['pixel'])
        check(residual < .35, ('reprojection', camera, residual))
        # A logarithmic code stores forward depth, not Euclidean ray length.
        ray = math.dist(xyz, meta['basis'][0])
        limit = bound + .003 + ray * .000005
        surfaces = Surface(target, graph, ordered=True)
        ac, face, err, nearest, gap, delta = surfaces.pair(target.matrix_world, xyz, limit)
        values.append(dict(target=target.name, mark=p['mark'], pixel=p['pixel'], placement=num,
                           key=identity[0], source_index=identity[1], asset_id=target['asset_id'],
                           face=face, original_m=xyz, nearest_m=nearest, gap_m=gap,
                           bound_m=limit, reprojection_px=residual, pixel_m=scale,
                           source_m=ac, source_gap_m=err, diagonal_gap_m=delta,
                           split='BD' if face in surfaces.changed else 'AC or triangle'))
    if len(values) == 2:
        a, b = [v['original_m'] for v in values]
        v = [y-x for x, y in zip(a, b)]
        delta = doc['delta']
        check(math.dist(v, delta['xyz_m']) < 1.e-7
              and abs(math.hypot(*v) - delta['distance_m']) < 1.e-7
              and abs(math.hypot(*v[:2]) - delta['horizontal_m']) < 1.e-7, 'pair distance')
    else:
        check('delta' not in doc, 'unexpected pair')
    if 'quantisation' in doc:
        q=doc['quantisation']
        method=meta.get('precision',{}).get('codec','SZ01-log-depth/1')
        check(q['method']==method and len(q['points_m'])==len(limits) and
              all(math.isfinite(a) and abs(a-b)<1.e-9 for a,b in zip(q['points_m'],limits)),
              'depth interval')
        if len(limits)==2:
            total=0. if values[0]['pixel']==values[1]['pixel'] else sum(limits)
            check(abs(q['distance_m']-total)<1.e-9,'distance interval')
        else:
            check('distance_m' not in q,'unexpected pair interval')
    return dict(camera=camera, through=doc['through'], points=values)


def audit(index, folder, graph, table):
    """Cross-check raw and quantised hits with the reopened Blender geometry."""
    rows = {p['key']: p for p in index['parts']}
    grouped = defaultdict(list)
    frames = {}
    for name, meta in index['frames'].items():
        safe_key(name)
        witness = folder / (name + '.json')
        check(digest(witness) == meta['witnesses'], name)
        source = load(witness)
        check(len(source) == meta['matches'] >= 50, ('samples', name))
        values = dict(count=len(source), secondary=sum(p['pass_id'] for p in source),
                      screen_px=0., surface_m=0., compressed_m=0., near_m=0.,
                      diagonals=0, diagonal_m=0., native_m=0., native_quantised_m=0.)
        proj, recover = project(name, meta, graph), decode(folder, name, meta)
        for p in source:
            token = p['key'], p['source_index']
            pixel = p['x'], p['y']
            placement, xyz, depth, _, quant = recover(pixel, bool(p['pass_id']), True)
            check(placement == p['placement'] == rows[token[0]]['first'] + token[1], token)
            gap = math.dist(p['position'], xyz)
            bound = quant + .000002
            check(gap <= bound, ('quantisation error', name, token, gap))
            pixels = max(math.dist(f, pixel) for f in [proj(p['position']), proj(xyz)])
            values['screen_px'] = max(values['screen_px'], pixels)
            values['compressed_m'] = max(values['compressed_m'], gap)
            grouped[token].append((name, p['position'], xyz, depth, bound))
        check(values['screen_px'] < .35, ('projection check', name, values['screen_px']))
        frames[name] = values
        print('camera', name, len(source), round(values['screen_px'], 6), flush=True)
    # One set of actual Blender triangles and diagnostic BVH per prototype.
    by_mesh = defaultdict(list)
    diagnostics = dict(bvh_over_limit=0, bvh_m=0., worst=None, native_over_limit=[])
    for key, probes in grouped.items():
        ob = table[key]
        by_mesh[ob.data.name].append((ob, probes))
    for i, (mesh, instances) in enumerate(by_mesh.items()):
        tree = BVHTree.FromObject(instances[0][0], graph, deform=False, cage=False)
        precise = Surface(instances[0][0], graph, ordered=True)
        for ob, samples in instances:
            inv = ob.matrix_world.inverted()
            for name, pt, q, depth, bound in samples:
                limit = .003 + depth * .000005
                guess, _, face, _ = tree.find_nearest(inv @ Vector(pt))
                check(guess is not None and face >= 0, ('no face', mesh))
                fast = math.dist(ob.matrix_world @ guess, pt)
                _, face, a, _, ma, split = precise.pair(ob.matrix_world, pt, limit)
                _, face_q, b, _, mb, _ = precise.pair(ob.matrix_world, q, limit + bound)
                if ma > limit or mb > limit + bound:
                    check((ma <= limit or face in precise.changed) and
                          (mb <= limit + bound or face_q in precise.changed),
                          ('unexplained native distance', name, mesh, ma, mb))
                    diagnostics['native_over_limit'].append(dict(camera=name, mesh=mesh,
                        position=pt, face=face, quantised_face=face_q, saved_ac_m=a,
                        saved_bd_m=ma, displacement_m=split, limit_m=limit,
                        quantised_ac_m=b, quantised_bd_m=mb, quantised_limit_m=limit+bound))
                if fast >= limit:
                    diagnostics['bvh_over_limit'] += 1
                if fast > diagnostics['bvh_m']:
                    diagnostics.update(bvh_m=fast,worst=dict(camera=name, mesh=mesh,
                        position=pt, face=face, refined_m=a, limit_m=limit))
                r = frames[name]
                r['diagonals'] += int(face in precise.changed)
                r['diagonal_m'] = max(r['diagonal_m'], split)
                r['native_m'] = max(r['native_m'], ma)
                r['native_quantised_m'] = max(r['native_quantised_m'], mb)
                r['surface_m'] = max(r['surface_m'], a)
                r['near_m'] = max(r['near_m'], b)
        del tree, precise
        if i % 100 == 0:
            print('tested meshes', i+1, 'of', len(by_mesh), flush=True)
    report = dict(cameras=len(frames), meshes=len(by_mesh), instances=len(grouped),
                  samples=sum(r['count'] for r in frames.values()),
                  secondary=sum(r['secondary'] for r in frames.values()))
    report.update(diagonals=sum(r['diagonals'] for r in frames.values()),
                  native_over_limit=len(diagnostics['native_over_limit']))
    for k in ('screen_px', 'surface_m', 'compressed_m', 'near_m',
              'diagonal_m', 'native_m', 'native_quantised_m'):
        peak = max(frames, key=lambda name: frames[name][k])
        report[k] = dict(worst=peak, value=frames[peak][k])
    print(json.dumps(report), flush=True)
    return dict(**report, frames=frames, diagnostics=diagnostics)


def camera_checks(index, path, graph):
    """Also check every off-axis gate used in the survey UI.

    Geometry reports use continuous coordinates from the top-left corner.
    The atlas uses integer pixel centres. Account for the half pixel once.
    """
    data = load(path)
    check(all(data[k] == index[k] for k in ['model', 'scene', 'project']), 'survey version')
    cameras = {}
    for name, view in data['cameras'].items():
        info = index['frames'][name]
        check((view['width'], view['height']) == (info['width'], info['height']), name)
        proj = project(name, info, graph)
        rows = [p for g in view['studies'] for p in g['rows']]
        residuals = []
        alternatives = [a for p in rows for a in p.get('alternatives', [])]
        for row in rows + alternatives:
            pixel = [v + .5 for v in proj(row['world_m'])]
            residuals.append(math.dist(pixel, row['px']))
        peak = max(residuals)
        check(peak < .15, ('Blender pose disagrees with survey', name, peak))
        cameras[name] = dict(marks=len(rows), reprojection_px=peak)
        if alternatives:
            cameras[name]['comparisons'] = len(alternatives)
    count = sum(r['marks'] for r in cameras.values())
    extended = 'PondG14' in index['frames']
    check(count == data['stats']['observations'] == (498 if extended else 311)
          and len(cameras) == (16 if extended else 10),
          'survey gate coverage')
    check(sum(c.get('comparisons',0) for c in cameras.values())==(6 if extended else 0),
          'alternative corners')
    return dict(source=digest(path), count=count, cameras=cameras,
                maximum_px=max(c['reprojection_px'] for c in cameras.values()))


def mark_docs(docs):
    scene = bpy.context.scene
    layer = bpy.data.collections.new('91_atlas | 实渲取点')
    scene.collection.children.link(layer)
    layer.hide_render = True
    for n, doc in enumerate(docs, 1):
        title = f"{n:02d} {doc['camera']}"
        part = bpy.data.collections.new(title)
        layer.children.link(part)
        part['input_sha256'] = doc['input']
        part['camera_name'] = doc['camera']
        part['through'] = doc['through']
        doc['collection'] = part.name
        marks = []
        for p in doc['points']:
            name = title + ' · ' + p['mark'] + ' · ' + p['key']
            mark = bpy.data.objects.new(name, None)
            mark.empty_display_type = 'SPHERE'
            mark.empty_display_size = min(5., max(.095, p['pixel_m']*4.5))
            mark.show_in_front = mark.show_name = mark.hide_render = True
            target = scene.objects[p['target']]
            mark.parent = target
            mark.location = target.matrix_world.inverted() @ Vector(p['nearest_m'])
            for k, v in p.items():
                mark[k] = v
            part.objects.link(mark)
            p['marker'] = mark.name
            marks.append(mark)
        if len(marks) == 2:
            mesh = bpy.data.meshes.new(title + ' AB')
            vertices = [p['nearest_m'] for p in doc['points']]
            mesh.from_pydata(vertices, [(0, 1)], [])
            mesh.update()
            original = math.dist(*(p['original_m'] for p in doc['points']))
            span = math.dist(*vertices)
            edge = bpy.data.objects.new(title + f' · AB {span:.3f} m', mesh)
            edge['web_m'] = original
            edge['surface_at_import_m'] = span
            edge.hide_render = edge.show_in_front = True
            part.objects.link(edge)
            for j, mark in enumerate(marks):
                hook = edge.modifiers.new('End ' + 'AB'[j], 'HOOK')
                hook.object = mark
                hook.vertex_indices_set([j])
                # Cancel the whole rest pose of the underlying placement,
                # including any rotation or scale inherited by the marker.
                anchor = mark.parent.matrix_world @ Matrix.Translation(mark.location)
                hook.matrix_inverse = anchor.inverted()
            doc.update(segment=edge.name, web_m=original, surface_m=span)
    # Restore the exact aspect for the first selection in the *new* file.
    scene.camera = scene.objects[docs[0]['camera']]
    scene.render.resolution_x, scene.render.resolution_y = docs[0]['size']
    scene.render.resolution_percentage = 100
    bpy.context.view_layer.update()
    for ob in bpy.context.selected_objects:
        ob.select_set(False)
    for doc in docs:
        for p in doc['points']:
            ob = scene.objects[p['marker']]
            ob.select_set(True)
            bpy.context.view_layer.objects.active = ob
    return layer.name


def verify_layer(layer, docs, move=False):
    scene = bpy.context.scene
    coll = scene.collection.children[layer]
    check(coll.hide_render and len(coll.children) == len(docs), 'layer structure')
    ref = docs[0]['points'][0]
    if move:
        scene.objects[ref['marker']].location.x += .25
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    peak = 0.
    for doc in docs:
        members = coll.children[doc['collection']].objects
        line = None
        if 'segment' in doc:
            edge = members[doc['segment']]
            check(edge.hide_render and len(edge.modifiers) == 2, 'missing endpoints')
            line = edge.evaluated_get(graph)
        for i, p in enumerate(doc['points']):
            ob = members[p['marker']]
            check(ob.parent.name == p['target'] and ob.parent.get('source_index') == p['source_index']
                  and ob.parent.get('asset_id') == p['asset_id'] and ob.hide_render, 'unlinked marker')
            world = ob.matrix_world.translation
            if move and p is ref:
                check(math.dist(world, p['nearest_m']) > .015, 'endpoint did not move')
            else:
                peak = max(peak, math.dist(world, p['nearest_m']))
            if line is not None:
                tip = line.matrix_world @ line.data.vertices[i].co
                peak = max(peak, math.dist(world, tip))
    check(peak < .002, ('annotation link error', peak))
    return peak


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    parser.add_argument('measures', type=Path)
    parser.add_argument('files', type=Path, nargs='*')
    parser.add_argument('--audit', action='store_true', help='Check all saved surface witnesses')
    parser.add_argument('--calibration', type=Path, help='Check published survey observations')
    parser.add_argument('--report', type=Path)
    parser.add_argument('--save', type=Path, help='Write a new annotated copy and reopen it')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else None)
    check(bpy.app.background, 'use only a fresh background Blender process')
    check(args.files or args.audit or args.calibration, 'specify one or more selections, or --audit')
    check(not args.save or (args.files and args.save.suffix == '.blend'), 'select points to save')
    for dest in (args.save, args.report):
        if dest:
            check(not dest.exists() and not dest.is_symlink() and dest.parent.is_dir(),
                  ('use a new file in an existing folder', dest))
    if args.save and args.report:
        check(args.save.resolve() != args.report.resolve(), 'output paths must differ')
    start = time.perf_counter()
    folder = args.measures
    root = folder / 'index.json'
    index = load(root)
    check(digest(args.project) == index['project'], 'use the original Suzhou.blend of this edition')
    result = dict(project=index['project'], model=index['model'], scene=index['scene'],
                  index=digest(root), version=bpy.app.version_string)
    open_args = dict(load_ui=False, use_scripts=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.project.resolve()), **open_args)
    table = objects(index)
    graph = bpy.context.evaluated_depsgraph_get()
    print('reopened', len(table), 'placements', flush=True)
    if args.calibration:
        result['calibration'] = camera_checks(index, args.calibration, graph)
        print('observations', result['calibration']['count'],
              result['calibration']['maximum_px'], flush=True)
    if args.audit:
        result['audit'] = audit(index, folder, graph, table)
    docs = []
    for path in args.files:
        raw = load(path, 65536)
        doc = check_doc(raw, index, folder, table, graph)
        doc.update(input=digest(path), size=raw['size'])
        docs.append(doc)
        print(doc['camera'], [p['target'] for p in doc['points']], flush=True)
    result['selections'] = docs
    if args.save:
        layer = mark_docs(docs)
        result['before_save_m'] = verify_layer(layer, docs)
        check(not args.save.exists() and not args.save.is_symlink(), 'file exists')
        bpy.ops.wm.save_as_mainfile(filepath=str(args.save.resolve()), check_existing=True,
                                    compress=True, copy=True)
        del graph, table
        bpy.ops.wm.open_mainfile(filepath=str(args.save.resolve()), **open_args)
        result['readback_m'] = verify_layer(layer, docs)
        result['edited_in_memory_m'] = verify_layer(layer, docs, move=True)
        result['annotated'] = digest(args.save)
        check(digest(args.project) == result['project'], 'original has changed')
    result['seconds'] = round(time.perf_counter()-start, 3)
    if args.report:
        with args.report.open('x', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2, allow_nan=False)
            f.write('\n')
    print('complete', result['seconds'], 's', flush=True)


if __name__ == '__main__':
    main()
