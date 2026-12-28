"""Select an architectural display LOD in metres. Keep campus XY and roof controls."""

import math
import zlib
import numpy as np


def kind_of(name):
    if name.startswith(('xl_tree_', 'xl_maple_', 'xl_wash_tree_')):
        return 'trees'
    if name.startswith(('xl_low_', 'xl_prune', 'xl_hedge', 'xl_shrub')):
        return 'bushes'
    if name.startswith(
        (
            'xl_lotus',
            'xl_iris',
            'xl_viola',
            'xl_reed',
            'xl_tufts',
            'xl_ruby',
            'xl_scarlet',
            'xl_silver',
            'xl_marigold',
            'xl_grass',
            'xl_plane_litter',
            'xl_bike',
            'xl_ebike',
            'xl_bin',
            'xl_bench',
            'xl_boulder',
        )
    ):
        return 'herbs'
    if name.startswith('xl_Skyline'):
        return 'horizon'
    if name.startswith(('xl_Ground', 'xl_DistantHills')):
        return 'terrain'
    if name.startswith('xl_Water_'):
        return 'water'
    if name.startswith(
        (
            'xl_FourTablets',
            'xl_NanjingUniversity',
            'xl_DuXiaInscription',
            'xl_WestLintel',
            'xl_WestNJU',
            'xl_CentralUniversity',
            'xl_relief_',
        )
    ):
        return 'inscriptions'
    if name.startswith(('xl_car', 'xl_avenue', 'xl_mall', 'xl_EMU', 'xl_Banner')):
        return 'street'
    if name.startswith(('xianlin_bld_duxia_01_', 'xl_dx_guide')):
        # The Du Xia walk enters this collection from the campus. Desks,
        # book stacks and signs are both visual cues and physical obstacles.
        return 'library'
    if name.startswith('xl_Xiangxuehai'):
        return 'garden'
    if name.startswith(('xl_Shore', 'xl_Library_Quay', 'xl_Span_')):
        return 'shore'
    if name.startswith(('xl_hero_mesh_res_', 'xl_hero_mesh_tower')):
        return 'flats'
    if name.startswith('xl_hero_mesh_ivy'):
        return 'interior'
    if name.startswith(('xl_hero', 'mesh_xl_')):
        return 'facades'
    return 'landmarks'


def signature(text):
    return zlib.crc32(text.encode()) & 0xFFFFFFFF


def bounds(v):
    return v.min(axis=0), v.max(axis=0)


def near_sites(p, kind):
    """Keep a 2.3 km context for buildings. Thin only the outer forest."""
    tx = p['tx']
    name = p['name']
    if kind in ('herbs', 'interior') or not len(tx):
        return tx[:0]
    if kind not in ('trees', 'bushes', 'horizon', 'street'):
        return tx
    low, high = bounds(p['v'])
    pos = tx[:, :3, :3] @ ((low + high) * 0.5) + tx[:, :, 3]
    x, y = pos[:, 0], pos[:, 1]
    dist = np.maximum.reduce((-x - 882, x - 486, y - 974, -y - 543))
    if kind == 'trees':
        # Far woodland is an indication of mass and tone, not a tree registry.
        far = '_far' in name
        rng = np.random.default_rng(signature(name) + 291)
        chance = np.where(dist < 0, 0.57 if far else 1.0, np.where(dist < 157, 0.34, 0.088))
        keep = (dist < 412) & (rng.random(len(x)) < chance)
    elif kind == 'horizon':
        keep = dist < 237.0
    elif kind == 'bushes':
        keep = (np.abs(x) < 120.0) & (y > -480.0) & (y < 159.0)
    else:
        keep = dist < 158.0
    return tx[keep]


def crown(p, palette):
    """Use the source species' bounds, actual local pivot, tint and transform."""
    v = p['v']
    name = p['name']
    lo, hi = bounds(v)
    wide = (hi - lo) * 0.5
    tree = kind_of(name) == 'trees'
    pine = 'cedar' in name or 'dawn' in name
    distant = '_far' in name
    pts = []
    faces = []
    n = 5 if distant or not tree else (7 if pine else 8)
    rng = np.random.default_rng(signature(name))
    center = (hi + lo) * 0.5

    def ring(r, h, twist, noise):
        ids = []
        for j in range(n):
            t = twist + j * (math.tau / n)
            k = r * rng.uniform(0.89, 1.064)
            ids.append(len(pts))
            pts.append(
                (
                    center[0] + math.cos(t) * k * wide[0],
                    center[1] + math.sin(t) * k * wide[1],
                    lo[2] + 2 * wide[2] * (h + rng.uniform(-noise, noise)),
                )
            )
        return ids

    def disk(h):
        pts.append((*center[:2], lo[2] + h * wide[2] * 2))
        return [len(pts) - 1] * n

    def bridge(a, b):
        for k in range(n):
            j = (k + 1) % n
            if a[k] != a[j]:
                faces.append([a[k], a[j], b[k]])
            if b[j] != b[k]:
                faces.append([b[j], b[k], a[j]])

    if tree and not distant:
        col1 = ring(0.053, 0.0, 0.0, 0.0)
        col2 = ring(0.036, 0.54, 0.0, 0.0)
        bridge(col1, col2)
    trunk = len(faces)
    if tree:
        low = disk(0.15 if pine else 0.257)
        mid = ring(0.96, 0.354 if pine else 0.57, 0.17, 0.057)
        if not pine and not distant:
            sub = ring(0.677, 0.345, -0.21, 0.023)
            bridge(low, sub)
            low = sub
        bridge(low, mid)
        if not distant:
            cap = ring(0.62 if pine else 0.794, 0.684 if pine else 0.811, 0.62, 0.048)
            bridge(mid, cap)
            mid = cap
        bridge(mid, disk(1.0))
    else:
        mid = ring(1.0, 0.49, 0.19, 0.052)
        bridge(disk(0.0), mid)
        bridge(mid, disk(1.0))
    points = np.array(pts, 'f')
    faces = np.array(faces, 'i')
    ids, counts = np.unique(p['ids'], return_counts=True)
    c = palette[ids[np.argsort(-counts)[:4]]]
    tint = np.mean(c, axis=0)
    brightness = (points[faces, 2].mean(1) - lo[2]) / (hi[2] - lo[2])
    rgb = np.clip(
        tint[None, :] * (0.48 + brightness[:, None] * 0.85) * rng.uniform(0.86, 1.112, (len(faces), 1)),
        0.004,
        1.0,
    )
    rgb[:trunk] = (0.12, 0.076, 0.041)
    return points, faces, rgb


def fuse(v, f, d):
    """Cluster fine wave crests in the overview version."""
    q = np.floor((v - v.min(axis=0)) / d + 0.5).astype('i')
    key = (q[:, 0].astype('i8') * 200000 + q[:, 1]) * 200000 + q[:, 2]
    _, take, lookup = np.unique(key, return_index=True, return_inverse=True)
    return v[take], lookup[f].astype('i')


def complete(key):
    """These assemblies depend on small faces even at ordinary street distances."""
    if key.startswith('mesh_xl_') and '_sign' in key:
        return True
    return key.startswith(
        (
            # Captions and letters must keep counters and stems as well as the
            # large strokes. These names are also used by the unsigned build.
            'xl_hero_letters_',
            'xl_hero_pan_vertical_',
            'xl_hero_shaw_letter_',
            'xl_EMU_station_signs',
            'xl_cycle_bay_sign',
            'xl_Median_Strokes',
            # In particular, a face-area threshold would remove the pavilion's
            # stone bases and leave holes between its rafters.
            'xl_Chunpu_',
            'xl_WestFlutes',
            'xl_WestBoundary',
            'xl_SouthGatehouse',
            'xl_SouthPedestrian',
            'xl_SouthGranite',
            # Keep whole actors in the chosen instant. No partial wheels or limbs.
            'xl_Walker',
            'xl_ShuttleRun',
            'xl_SaloonRun',
        )
    )


def reduce(p, kind, palette, types):
    key = p['name']
    if kind in ('trees', 'bushes'):
        return crown(p, palette)
    v, f, ids = p['v'], p['f'], p['ids']
    if kind == 'inscriptions':
        # Preserve all strokes, inner counters and engraved returns. Even a
        # 5 mm cluster on these outlines can collapse opposite bevels.
        return v, f, palette[ids]
    if kind == 'library':
        # Keep each prototype once, with identical triangles in the
        # interactive, GLB and support-grid copies. A per-face cutoff would
        # remove the tree canopy, cabinet sides, calligraphy and stair rails.
        return v, f, palette[ids]
    if kind == 'water':
        v, f = fuse(v, f, 0.81)
    if kind == 'terrain':
        return v, f, palette[ids]
    a, b, c = v[f].transpose(1, 0, 2)
    norm = np.cross(b - a, c - a)
    area = 0.5 * np.sqrt((norm * norm).sum(1))
    mode = types[ids]
    h = {
        'flats': 0.39,
        'facades': 0.155,
        'landmarks': 0.131,
        'shore': 0.012,
        'garden': 0.009,
        'water': 0.0,
        'inscriptions': 0.0,
        'street': 0.089,
        'horizon': 2.13,
    }[kind]
    if p['moving']:
        h = 0.099
    if key.startswith(
        (
            'xl_Banner',
            'xl_EMU_station',
            'xl_Lake_',
            'xl_Jingwen',
            'xl_WestBoundary',
            'xl_SouthGate',
            'xl_Entrance',
        )
    ):
        h = 0.019
    if '_glass_f' in key or '_ashlar_f' in key:
        h = 0.041
    if not p['moving']:
        if key.startswith(('xl_hero_mesh_conference', 'xl_hero_mesh_gym', 'mesh_xl_')):
            h = min(h, 0.052)
        if key.endswith('_portal') or key.startswith(
            (
                'xl_Life_',
                'xl_Parcel_',
                'xl_Shen_Xiaoping',
                'xl_ZuoDijiang',
                'xl_XingyunApproach',
                'xl_Median_',
                'xl_Views_From_The_Water',
                'xl_LibraryKerbside',
                'xl_GateRoadworks',
                'xl_FlagCourt',
                'xl_Banner',
            )
        ):
            h = min(h, 0.005)
    if key.startswith(('xl_car_', 'xl_EMU_')):
        h = min(h, 0.012)
    if complete(key):
        h = 0.0
    # Preserve small glazing panels and shadows under overhangs. Very small
    # unconnected trim vanishes at 1:2000. This is display geometry only.
    keep = (
        (area >= h)
        | ((mode == 2) & (area > 0.11))
        | ((mode == 5) & (area > 1.1e-5))
        | ((mode == 4) & (area > 1e-5))
    )
    if key == 'xl_hero_mesh_gym':
        # A 1.65 m horizontal handrail on the east landing has smaller
        # triangles than its sloping neighbours. Dropping those segments
        # also opened a path between lanes in the ground clearance test.
        keep |= area >= 0.00016
    if key.startswith('xl_athletics_'):
        # Keep thin pitch lines and the many horizontal pieces of curved
        # running lanes. A global area threshold erased the entire markings.
        keep |= (area > 0.00016) & (np.abs(norm[:, 2]) >= 1.996 * area)
    keep &= area > 2.0e-10
    if not keep.any():
        return None
    return v, f[keep], palette[ids[keep]]
