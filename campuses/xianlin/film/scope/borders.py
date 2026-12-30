"""Near-lawn and Viola level of detail for the front 13 metres of the southern gate."""

import numpy as np
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'campus'))
import mown
import laurel

PLANTS = ('xl_tufts_green', 'xl_viola', 'xl_viola_lilac')
SMOOTH = 1 << 31


def normals(xyz, faces):
    a, b, c = xyz[faces].transpose(1, 0, 2)
    n = np.cross(b - a, c - a)
    sizes = np.linalg.norm(n, axis=1, keepdims=True)
    if not np.isfinite(sizes).all() or sizes.min() < 1.0e-10:
        raise ValueError('Invalid foreground blade')
    n /= sizes
    smooth = np.zeros_like(xyz)
    for j in faces.T:
        np.add.at(smooth, j, n)
    smooth /= np.linalg.norm(smooth, axis=1, keepdims=True)
    agreement = (n * smooth[faces].mean(1)).sum(1)
    if not np.isfinite(agreement).all() or agreement.min() <= 0:
        raise ValueError('Flipped foreground normal')
    return np.rint(smooth * 32766).astype('<i2')


def mow(materials):
    """Reuse the 653 ribbons, RNG and material distribution of foreground.turf()."""
    data, tones = mown.turf()
    indices = []
    for tag in tones:
        hit = [i for i, item in enumerate(materials) if item['name'] == 'xl_mat_' + tag]
        if len(hit) != 1:
            raise ValueError('Missing tuft tone ' + tag)
        indices.append(hit[0])
    xyz = data['v'].astype('<f4')
    faces = data['f'].astype('<u4')
    labels = np.array(indices, dtype='<u4')[data['mids']] | SMOOTH
    return 512 | 2, (xyz, faces, labels, normals(xyz.astype(float), faces))


def blooms(packet, materials):
    """Recover the authored root, length, width and bend from each 7-point fan."""
    v, f, t, n = packet
    # campus/botany.py uses these two groups of four dyes.
    colours = {'442460', '674db2', '916fd6', 'b0a3ed', '4e289e', '5f4ac4', '755bd4', '8770f4'}
    index = [
        i for i, item in enumerate(materials) if item['name'] in {'xl_mat_petal_' + c for c in colours}
    ]
    picked = np.isin(t & (SMOOTH - 1), index)
    if np.sum(picked) != 270 or not np.all(t[picked] & SMOOTH):
        raise ValueError('Expected 45 coloured Viola petals')
    fans = f[picked].reshape(-1, 6, 3)
    if (
        not np.array_equal(fans[:, :, 0], np.roll(fans[:, :, 1], 1, axis=1))
        or np.ptp(fans[:, :, 2], axis=1).any()
        or np.ptp(t[picked].reshape(-1, 6), axis=1).any()
    ):
        raise ValueError('Unexpected Viola fan')
    knots = [(0.0, 0.0), (0.24, -0.75), (0.64, -1.0), (1.0, 0.0), (0.64, 1.0), (0.24, 0.75)]
    basis = np.array([[1.0, u, w, 0.32 * abs(w) - u * u] for u, w in knots] + [[1.0, 0.453, 0.0, 0.0]])
    net = v[np.column_stack((fans[:, :, 0], fans[:, 0, 2]))].astype(float)
    transform = np.linalg.pinv(basis) @ net
    if np.max(np.abs(basis @ transform - net)) > 1.0e-6:
        raise ValueError('Petal centreline changed. Recheck botany.spray().')
    # Follow the original axis with a broader rounded terminal lobe.
    # Each patch keeps its original instances, colour and tilt.
    u, z = np.meshgrid(
        [0.0, 0.115, 0.318, 0.562, 0.78, 0.91, 0.985, 1.0], np.linspace(-1.0, 1.0, 6), indexing='ij'
    )
    breadth = 0.046 + np.sin(np.pi * u) ** 0.51 * (0.576 + 0.757 * u)
    y = z * breadth
    bend = 0.393 * y * y - u * u + 0.073 * breadth**2 * u * np.cos(3 * np.pi * z)
    sections = np.stack((np.ones_like(u), u, y, bend), axis=-1).reshape(-1, 4)
    petals = (sections @ transform).reshape(-1, 3)
    count = u.size
    start = np.arange(count).reshape(u.shape)[:-1, :-1].reshape(-1, 1, 1)
    quilt = (start + np.array([[0, 6, 7], [0, 7, 1]])).reshape(-1, 3)
    triangles = (quilt[None, :, :] + count * np.arange(len(net))[:, None, None]).reshape(-1, 3)
    colors = np.repeat(t[picked][::6], len(quilt))
    # u between -1 and -1/8 distinguishes the Viola from the lily pad,
    # stem and open blossom in the same shader.
    uv = np.tile(np.stack((-1.0 + 0.875 * u, z), axis=-1).reshape(-1, 2)[quilt], (len(net), 1, 1))
    keep, old = np.unique(f[~picked], return_inverse=True)
    if np.intersect1d(keep, fans).size:
        raise ValueError('Viola fan shares a vertex with the rest of the plant')
    flags = 3 | 512 | 256 | 1024 | ((len(v) % 17) << 11)
    return flags, (
        np.vstack((v[keep], petals)).astype('<f4'),
        np.vstack((old.reshape(-1, 3), triangles + len(keep))).astype('<u4'),
        np.hstack((t[~picked], colors)).astype('<u4'),
        np.vstack((n[keep], normals(petals, triangles))).astype('<i2'),
        np.vstack((np.full(((~picked).sum(), 3, 2), -2.0), uv)).astype('<f4'),
    )


def install(f, out, names, materials, packets, count):
    # Append three prototype slots. Old actor and prop IDs stay valid.
    indices = np.fromfile(f, '<u4', count)
    frames = np.fromfile(f, '<f4', count * 12).reshape(-1, 3, 4)
    if len(frames) != count or indices.max() >= len(names) or not np.isfinite(frames).all():
        raise ValueError('Changed static placements')
    for i, tag in enumerate(PLANTS):
        if names.count(tag) != 1:
            raise ValueError('Missing ' + tag)
        slots = np.flatnonzero(indices == names.index(tag))
        selector = mown.selection if i == 0 else mown.region
        close = slots[selector(frames[slots, :, 3])]
        if not len(close):
            raise ValueError('Missing southern instances of ' + tag)
        mode, arrays = mow(materials) if i == 0 else blooms(packets[tag], materials)
        out.write(struct.pack('<III', len(arrays[0]), len(arrays[1]), mode))
        for array in arrays:
            array.tofile(out)
        indices[close] = len(names) + i
        print(tag, len(close), 'near instances at', len(arrays[1]), 'triangles each')
    if laurel.TREE in packets:
        trees = np.flatnonzero(indices == names.index(laurel.TREE))
        where = np.linalg.norm(frames[trees, :2, 3] - laurel.BASE, axis=1) < 0.12
        if where.sum() != 1:
            raise ValueError('Check the south-bank root')
        key = trees[where][0]
        arrays = laurel.crown(packets[laurel.TREE], materials, frames[key], normals)
        out.write(struct.pack('<III', len(arrays[0]), len(arrays[1]), laurel.FLAGS))
        for array in arrays:
            array.tofile(out)
        indices[key] = len(names) + len(PLANTS)
    indices.tofile(out)
    frames.tofile(out)
