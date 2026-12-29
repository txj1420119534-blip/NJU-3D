"""Near study of the two trained pines in the winter reverse angle.

Work from the same six tiers and buds as planting.pruned_pine. These are
visual estimates at unchanged root positions; the pines are not surveyed.
"""

from math import radians
import numpy as np

BARK = ('willow_bark', 'twig')
LEAF = ('leaf_41532c', 'leaf_586533', 'leaf_798834')
FRAME = radians(17.7)
COS, SIN = np.cos(FRAME), np.sin(FRAME)
R = np.array([[COS, -SIN, 0], [SIN, COS, 0], [0, 0, 1]])
PLANE = np.array([-641.0, 573.0, -3.9])
TREES = (
    ((-5.967, 10.872, 0.917), (1.364, 1.315, 1.39), 0.665),
    ((6.477, 10.689, 0.852), (1.165, 1.166, 1.675), 0.209),
)


def geometry(v, f, mid, materials):
    slots = [materials.index(k) for k in BARK + LEAF]
    sizes = [196, 612, 2160, 2160, 2160]
    bins = [np.unique(f[mid == i]) for i in slots]
    if len(bins[0]) != 6 * sizes[0] or any(len(ids) != 12960 for ids in bins[2:]):
        raise ValueError('Expected the six original pines')
    mapping = np.full(len(v), -1, dtype='i')
    for j in range(2):
        for ids, size in zip(bins, sizes):
            mapping[ids[j * size : (j + 1) * size]] = j
    if not np.all(mapping[f] == mapping[f[:, :1]]):
        raise ValueError('Check the boundary of the pine selection')
    choice = mapping[f[:, 0]]
    roots = []
    for j, (xyz, factors, shear) in enumerate(TREES):
        root = np.array(xyz) @ R.T + PLANE
        local = (v - root) @ R
        if (
            np.abs(
                local[bins[0][j * 196 : j * 196 + 7]].mean(0) + [0, 0, (0.947 if j == 0 else 1.184) * 0.162]
            ).max()
            > 0.0002
        ):
            raise ValueError('Root changed')
        # Adjust the spread of the upper boughs, preserving ground contact.
        local[:, :2] += (
            np.minimum(1.0, np.clip(local[:, 2:3], 0.0, None) / 1.65) * np.array([0.685, 0.729]) * shear
        )
        local = (local * np.array(factors)) @ R.T
        woody = (choice == j) & np.isin(mid, slots[:2])
        keys, inds = np.unique(f[woody], return_inverse=True)
        stems = np.isin(mid, slots[2:]) & (choice == j)
        leaves, ids, shades = spray(j, local[f[stems]])
        if len(keys) != 808 or stems.sum() != 2160:
            raise ValueError('Unexpected stem or tuft count')
        trunk = local[keys]
        twigs = local[bins[1][j * 612 : (j + 1) * 612]].reshape(6, 102, 3)
        buds = twigs[:, 12:].reshape(54, 10, 3)[:, 5:].mean(axis=1)
        links, wire = petioles(buds, local[f[stems]])
        points = np.vstack([trunk, leaves, links])
        faces = np.vstack([inds.reshape(-1, 3), ids + len(keys), wire + len(keys) + len(leaves)])
        labels = np.r_[mid[woody], np.take(slots[2:], shades), np.full(len(wire), slots[1], dtype='i')]
        if not np.isfinite(points).all() or np.max(np.abs(points[:, :2])) > 3.4:
            raise ValueError('Check needle radii')
        roots.append((root, points, faces, labels))
    return choice < 0, roots


def petioles(buds, tri):
    """Bridge the jittered sprays back to the nearest woody terminal."""
    # Eight old fans meet at each new shoot. The old mesh is in campus
    # float32 metres, so they differ in XY by a few hundredths of a mm.
    heels = tri[:, :2].mean(1)
    pending = np.ones(len(heels), bool)
    end = []
    for i, p in enumerate(heels):
        if not pending[i]:
            continue
        match = np.sum((heels - p) ** 2, 1) < 0.0004**2
        if match.sum() != 8:
            raise ValueError('Expected a whorl of eight terminal sprays')
        pending[match] = False
        end.append(heels[match].mean(0))
    end = np.array(end)
    start = buds[np.argmin(np.sum((end[:, None] - buds) ** 2, 2), axis=1)]
    direction = end - start
    y = np.cross(direction, [0.0, 0.0, 1.0])
    y /= np.linalg.norm(y, axis=1, keepdims=True)
    z = np.cross(y, direction)
    z /= np.linalg.norm(z, axis=1, keepdims=True)
    # Outward face winding around the local stem.
    phi = np.arange(5) * 2 * np.pi / 5
    radial = y[:, None] * np.cos(phi)[:, None] + z[:, None] * np.sin(phi)[:, None]
    verts = np.concatenate([start[:, None] + 0.0062 * radial, end[:, None] + 0.0036 * radial], axis=1)
    loops = []
    for i in range(5):
        k = (i + 1) % 5
        loops.extend([(i, i + 5, k), (k, i + 5, k + 5)])
    loops.extend([(0, i, i + 1) for i in range(1, 4)])
    loops.extend([(5, i + 6, i + 5) for i in range(1, 4)])
    faces = np.arange(len(end))[:, None, None] * 10 + np.array(loops)
    return verts.reshape(-1, 3), faces.reshape(-1, 3)


def spray(seed, tri):
    rng = np.random.default_rng(87346 + seed)
    heel = (tri[:, 0] + tri[:, 1]) * 0.5
    tip = tri[:, 2]
    # Each of the old triangular sprays becomes a short lignified shoot
    # supporting a spiral of tapered needles around the shoot direction.
    forward = tip - heel
    axis = forward / np.linalg.norm(forward, axis=1, keepdims=True)
    u = np.cross(axis, [0, 0, 1])
    u /= np.linalg.norm(u, axis=1, keepdims=True)
    w = np.cross(u, axis)
    count = 19
    phase = np.arange(count) * 2.39996 + rng.uniform(0.0, 6.28, (len(heel), 1))
    radial = u[:, None] * np.cos(phase)[..., None] + w[:, None] * np.sin(phase)[..., None]
    across = np.cross(axis[:, None], radial)
    t = (np.arange(count) + rng.uniform(0.04, 0.94, phase.shape)) / count
    start = heel[:, None] + forward[:, None] * t[..., None] * 0.876
    radius = rng.uniform(0.047, 0.132, t.shape) * (1.22 - 0.745 * t)
    direction = radial * radius[..., None] + axis[:, None] * rng.uniform(0.075, 0.171, t.shape)[..., None]
    bend = radial * rng.uniform(0.004, 0.031, t.shape)[..., None]
    # The basal central needle doubles as the stem under the spiral.
    start[:, 0] = heel
    direction[:, 0] = forward
    bend[:, 0] = 0.0
    end = start + direction
    middle = start + 0.51 * direction + bend
    half = across * rng.uniform(0.0029, 0.0068, t.shape)[..., None]
    points = np.stack(
        [start - 0.24 * half, start + 0.24 * half, middle - half, middle + half, end], axis=-2
    )
    faces = np.array([[0, 1, 2], [2, 1, 3], [2, 3, 4]], dtype='i')
    ids = np.arange(t.size, dtype='i')[:, None, None] * 5 + faces[None]
    k = np.clip(np.floor(rng.uniform(0.0, 2.644, t.shape) + t * 0.52 - 0.135), 0, 2)
    return points.reshape(-1, 3), ids.reshape(-1, 3), np.repeat(k.astype('i'), 3)


def grow(scene):
    import studio

    obj = scene.objects['xl_Xiangxuehai_plants']
    mesh = obj.data
    v = np.empty((len(mesh.vertices), 3), dtype='f')
    f = np.empty((len(mesh.polygons), 3), dtype='i')
    mid = np.empty(len(f), dtype='i')
    smooth = np.empty(len(f), dtype='?')
    mesh.vertices.foreach_get('co', v.ravel())
    mesh.loops.foreach_get('vertex_index', f.ravel())
    mesh.polygons.foreach_get('material_index', mid)
    mesh.polygons.foreach_get('use_smooth', smooth)
    slots = {mat.name.removeprefix('xl_mat_'): mat for mat in mesh.materials}
    tags = list(slots)
    keep, adjacent = geometry(v, f, mid, tags)

    def plant(key, points, faces, shades, soft):
        a = dict(
            v=np.ascontiguousarray(points, dtype='f'),
            f=np.ascontiguousarray(faces, dtype='i'),
            mids=np.asarray(shades, dtype='i'),
            smooth=soft,
        )
        b = studio.new_mesh('xl_Pine_' + key, a, slots.__getitem__, dict(materials=tags))
        scene.collection.objects.link(b)
        return b

    ids, indices = np.unique(f[keep], return_inverse=True)
    plant('grounds', v[ids], indices.reshape(-1, 3), mid[keep], smooth[keep])
    inventory = []
    for j, (root, xyz, faces, shade) in enumerate(adjacent):
        tree = plant(str(j), xyz, faces, shade, np.zeros(len(shade), bool))
        tree.location = root
        studio.wind(tree, ('garden_west', 'garden_east')[j])
        inventory.append(dict(triangles=len(faces), base=root.tolist(), height_m=float(xyz[:, 2].max())))
    obj.hide_render = True
    obj.hide_set(True)
    return inventory
