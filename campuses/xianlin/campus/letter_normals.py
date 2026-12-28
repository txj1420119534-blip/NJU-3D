"""Reduce origin-dependent roundoff on the seven fine gate relief meshes.

Use metre-grid pivots so that the round trip is exact on the stored float32
points. Use the oriented triangle edges in float64 for the face normals.
The two sanded faces are angle-weighted only over incident smooth polygons.
"""

import hashlib
import numpy as np

SITES = {
    'West': (('WestLintel', 'WestFlutes', 'WestNJU', 'CentralUniversity'), (-819.0, 386.0, 0.0)),
    'South': (('FourTablets', 'SouthGranite', 'NanjingUniversity'), (71.0, -430.0, 0.0)),
}
PIVOTS = {key: np.array(pivot) for names, pivot in SITES.values() for key in names}


def get(seq, key, width, kind='f'):
    arr = np.empty(len(seq) * width, dtype=kind)
    seq.foreach_get(key, arr)
    return arr.reshape(-1, width)


def geometry(me):
    p = get(me.vertices, 'co', 3)
    f = get(me.loops, 'vertex_index', 1, 'i').reshape(-1, 3)
    if len(me.polygons) != len(f) or (get(me.polygons, 'loop_total', 1, 'i') != 3).any():
        raise ValueError('Expected original triangle topology')
    smooth = get(me.polygons, 'use_smooth', 1, '?').ravel()
    return p, f, smooth


def exact(p, f, smooth):
    def unit(x):
        length = np.linalg.norm(x, axis=1)
        if not (np.isfinite(length).all() and length.min() > 1.0e-13):
            raise ValueError('Null or invalid surface normal')
        return x / length[:, None]

    tri = p.astype('d')[f]
    normal = unit(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]))
    corner = np.repeat(normal[:, None, :], 3, axis=1)
    if smooth.any():
        # These smooth regions have no marked interior creases and no
        # disjoint fans at a shared vertex. Reject a branching boundary.
        group = f[smooth]
        edges = np.column_stack((group.ravel(), group[:, [1, 2, 0]].ravel())).astype('int64')
        codes = edges.min(1) * len(p) + edges.max(1)
        unique, count = np.unique(codes, return_counts=True)
        border = unique[count == 1]
        if count.max() > 2 or (np.bincount(np.r_[border // len(p), border % len(p)]) > 2).any():
            raise ValueError('Smooth face with a branching boundary')
        points = tri[smooth]
        sums = np.zeros((len(p), 3))
        for i in range(3):
            a = points[:, (i + 1) % 3] - points[:, i]
            b = points[:, (i + 2) % 3] - points[:, i]
            angle = np.arctan2(np.linalg.norm(np.cross(a, b), axis=1), np.einsum('ij,ij->i', a, b))
            np.add.at(sums, group[:, i], angle[:, None] * normal[smooth])
        visible = np.unique(group)
        sums[visible] = unit(sums[visible])
        corner[smooth] = sums[group]
    return corner.reshape(-1, 3)


def adjust(mesh, key):
    if mesh.has_custom_normals or mesh.users != 1:
        raise ValueError('Keep any prior edits to ' + key)
    pivot = PIVOTS[key]
    p, f, smooth = geometry(mesh)
    goal = exact(p, f, smooth)
    before = get(mesh.corner_normals, 'vector', 3)
    error = np.max(abs(before - goal), axis=1)
    local = np.ascontiguousarray(p - pivot, dtype='f')
    if not np.array_equal(local + pivot, p):
        raise ValueError('Would lose precision in ' + key)
    mesh.vertices.foreach_set('co', local.ravel())
    mesh.update()
    mesh.normals_split_custom_set(goal)
    mesh.update()
    after = get(mesh.corner_normals, 'vector', 3)
    drift = float(np.max(abs(after - goal)))
    print(
        'Corner check',
        key,
        len(p),
        round(float(error.max()), 7),
        int((error > 0.001).sum()),
        round(drift, 7),
        flush=True,
    )
    if not np.isfinite(drift) or drift > 0.001:
        raise ValueError(('Corner normal not preserved', key, drift))
    return dict(
        points=len(p),
        corners=len(f) * 3,
        source_error=float(error.max()),
        over_001=int((error > 0.001).sum()),
        normal_error=drift,
        xyz=hashlib.sha256(p.tobytes()).hexdigest(),
        basis=pivot.tolist(),
    )


def retain_texture(mesh, key, corrected):
    """Keep dirt, gold and stone grain anchored to their original coordinates."""
    for index, base in enumerate(mesh.materials):
        if base.library or not base.use_nodes:
            raise ValueError('Review shared gate material ' + base.name)
        pivot = PIVOTS[key]
        label = tuple(pivot)
        pair = (base, label)
        if pair in corrected:
            mesh.materials[index] = corrected[pair]
            continue
        if not any(n.type == 'TEX_COORD' and n.outputs['Object'].is_linked for n in base.node_tree.nodes):
            continue
        # A shader shared with another object at the old origin needs its own offset.
        mat = base if base.users == 1 else base.copy()
        if mat != base:
            mesh.materials[index] = mat
        corrected[pair] = mat
        graph = mat.node_tree
        for coord in list(graph.nodes):
            if coord.type != 'TEX_COORD':
                continue
            pin = coord.outputs['Object']
            wires = list(pin.links)
            if not wires:
                continue
            if coord.object is not None:
                raise ValueError('Unexpected coordinate source ' + mat.name)
            node = graph.nodes.new('ShaderNodeVectorMath')
            node.name = 'Site pivot'
            node.operation = 'ADD'
            node.location = tuple(coord.location)
            node.inputs[1].default_value = label
            coord.location.x -= 199
            graph.links.new(pin, node.inputs[0])
            for wire in wires:
                graph.links.new(node.outputs[0], wire.to_socket)


def apply(scene):
    from mathutils import Matrix

    packet = {}
    corrected = {}
    for key, pivot in PIVOTS.items():
        ob = scene.objects['xl_' + key]
        if ob.library or ob.parent or ob.matrix_world != Matrix.Identity(4) or ob.animation_data:
            raise ValueError('Check authored gate transform ' + key)
        packet[key] = adjust(ob.data, key)
        ob.location = pivot
        retain_texture(ob.data, key, corrected)
    return packet


def confirm(scene, packet):
    from mathutils import Matrix

    for key, pivot in PIVOTS.items():
        ob = scene.objects['xl_' + key]
        if not ob.data.has_custom_normals or ob.matrix_world != Matrix.Translation(pivot):
            raise ValueError('Gate placement changed ' + key)
        p, f, smooth = geometry(ob.data)
        digest = hashlib.sha256(np.ascontiguousarray(p + pivot, dtype='f').tobytes()).hexdigest()
        if packet[key]['xyz'] != digest:
            raise ValueError('World space position changed ' + key)
        error = get(ob.data.corner_normals, 'vector', 3) - exact(p, f, smooth)
        if not np.isfinite(error).all() or np.max(abs(error)) > 0.001:
            raise ValueError('Normals did not survive reopening ' + key)
        print('Reopened gate', key, len(f), round(float(np.max(abs(error))), 7), flush=True)
