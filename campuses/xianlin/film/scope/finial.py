"""Mount a removable casting in place of the distant east-pavilion finial."""

from pathlib import Path
import struct
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'garden'))
import pinion

PAVILION = 'xl_Xiangxuehai_east'
NAME = 'XL · East pavilion'
CHASED = 1 << 22


def install(source, output, nv, nt, flags, palette):
    # The garden builder appends the old seat and crane last in tiles.finial.
    # Reject a changed mount instead of deleting everything above its elevation.
    if flags != 512 or nv <= 974 or nt <= 1784:
        raise ValueError('Expected the original pavilion with smooth normals')
    v = np.fromfile(source, '<f4', nv * 3).reshape(-1, 3)
    f = np.fromfile(source, '<u4', nt * 3).reshape(-1, 3)
    tag = np.fromfile(source, '<u4', nt)
    n = np.fromfile(source, '<i2', nv * 3).reshape(-1, 3)
    materials = [m['name'].removeprefix('xl_mat_') for m in palette]
    first, begin = nv - 974, nt - 1784
    old, counts = np.unique(tag[begin:] & 0x7FFFFFFF, return_counts=True)
    expected = {'gilt': 72, 'brass_old': 1288, 'bronze': 344, 'grit_55545a': 80}
    if (
        len(n) != nv
        or f[:begin].max() >= first
        or f[begin:].min() < first
        or f[begin:].max() != nv - 1
        or dict(zip((materials[i] for i in old), counts, strict=True)) != expected
    ):
        raise ValueError('Cannot isolate the original roof ornaments')
    ring = v[first : first + 6].astype(float)
    origin = ring.mean(axis=0)
    offset = ring[0] - origin
    theta = np.arctan2(offset[1], offset[0])
    c, s = np.cos(theta), np.sin(theta)
    basis = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
    shape, faces, keys, normals = pinion.casting()
    shape = (shape @ basis + origin).astype('<f4')
    distance = np.linalg.norm(shape[:6] - ring, axis=1)
    if (
        distance.max() > 0.00016
        or not np.isfinite(shape).all()
        or abs(shape[:, 2].max() - v[first:, 2].max()) > 0.008
    ):
        raise ValueError('Mount or peak of the crane no longer agrees')
    a, b, c = shape[faces].astype(float).transpose(1, 0, 2)
    if np.linalg.norm(np.cross(b - a, c - a), axis=1).min() < 1.0e-12:
        raise ValueError('Detail smaller than float precision at this seat')
    smooth = np.asarray([materials.index(k) for k in keys], dtype='<u4') | (1 << 31)
    output.write(struct.pack('<III', first + len(shape), begin + len(faces), flags | CHASED))
    np.vstack((v[:first], shape)).astype('<f4').tofile(output)
    np.vstack((f[:begin], faces + first)).astype('<u4').tofile(output)
    np.r_[tag[:begin], smooth].astype('<u4').tofile(output)
    np.vstack((n[:first], np.rint(normals @ basis * 32766))).astype('<i2').tofile(output)
    print(PAVILION, 'close casting', len(faces), 'triangles, seat mismatch (mm)', distance.max() * 1000)


def fixture(source):
    """Locate the six-point ring in the linked Blender object."""
    from mathutils import Matrix

    me = source.data
    if source.parent or source.matrix_world != Matrix.Identity(4) or not me.library:
        raise ValueError('Expected the original east pavilion in the linked campus')
    nv, nt = len(me.vertices), len(me.polygons)
    tail = np.array([v.co[:] for v in me.vertices[nv - 974 :]])
    index = np.empty(nt, dtype=np.int32)
    me.polygons.foreach_get('material_index', index)
    tags, counts = np.unique(index[-1784:], return_counts=True)
    slots = {me.materials[i].name.removeprefix('xl_mat_'): n for i, n in zip(tags, counts, strict=True)}
    if slots != {'gilt': 72, 'brass_old': 1288, 'bronze': 344, 'grit_55545a': 80}:
        raise ValueError('The original pavilion cap has changed')
    loops = np.empty(len(me.loops), dtype=np.int32)
    me.loops.foreach_get('vertex_index', loops)
    if len(loops) != nt * 3 or loops[: -1784 * 3].max() >= nv - 974 or loops[-1784 * 3 :].min() < nv - 974:
        raise ValueError('The seat shares vertices with the roof')
    return tail


def prepare(root):
    """Make only the pavilion mesh local. Leave a separately editable bird."""
    import bmesh
    import crane
    import practicals

    src = root.all_objects[PAVILION]
    ring = fixture(src)[:6]
    new = practicals.copy_of(src)
    new.data = src.data.copy()
    edit = bmesh.new()
    try:
        edit.from_mesh(new.data)
        edit.verts.ensure_lookup_table()
        bmesh.ops.delete(edit, geom=list(edit.verts)[-974:], context='VERTS')
        edit.to_mesh(new.data)
    finally:
        edit.free()
    if new.data.validate():
        raise ValueError('Unexpected edits to the roof')
    new.data.update()
    group = practicals.override(root, {src: new})
    group.name = NAME
    bird = crane.assemble()
    bird.location = np.mean(ring, axis=0)
    x, y, _ = ring[0] - bird.location
    bird.rotation_euler.z = np.arctan2(y, x)
    group.objects.link(bird)
    return group


def verify(root, group):
    """Check that the old target was removed but no original geometry was lost."""
    import practicals

    src = root.all_objects[PAVILION]
    old = fixture(src)
    bird = group.objects['XL_Xiangxuehai_East_Crane']
    (house,) = [v for v in group.all_objects if v.get(practicals.SOURCE) == PAVILION]
    result = (set(root.all_objects) - {src}) | {bird, house}
    if (
        set(group.all_objects) != result
        or len(house.data.vertices) != len(src.data.vertices) - 974
        or len(house.data.polygons) != len(src.data.polygons) - 1784
        or len(bird.data.polygons) != 63540
        or len(bird.data.vertices) != 32212
        or len(bird.data.materials) != 6
        or house.matrix_world != src.matrix_world
        or bird.parent
        or len(bird.constraints)
    ):
        raise ValueError('The bird or the roof has changed')
    points = np.array([bird.matrix_basis @ v.co for v in bird.data.vertices])
    error = np.linalg.norm(points[:6] - old[:6], axis=1).max()
    if (
        not np.isfinite(points).all()
        or error > 0.00016
        or abs(points[:, 2].max() - old[:, 2].max()) > 0.008
    ):
        raise ValueError('Floating finial')
    return dict(triangles=len(bird.data.polygons), seat_error_m=float(error))
