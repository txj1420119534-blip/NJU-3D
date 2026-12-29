"""Embed a checked display model in a single offline page. No user-supplied scripts or remote fetches."""

import argparse
import csv
import math
from pathlib import Path
import base64
import gzip
import html
import json
import hashlib
import struct

import numpy as np


def locations(assembly):
    featured = [
        ('all', '仙林校区', None, (-172, 247, 14), 2425.0, 11.0, 66.0),
        ('main', '南门与二源广场', '南门', (35, -261, 7), 456.0, 10.0, 36.0),
        ('name', '南门 · 四块题名石', '校名', (71.22, -430.35, -3.12), 25.6, -9.88, 10.0),
        ('du', '杜厦图书馆', '杜厦', (-9, 19, 9), 205.0, 23.0, 31.0),
        ('lake', '藜照湖与东岸', '藜照湖', (56, 11, 4), 224.0, -54.0, 31.0),
        ('wx', '西门与理科组团', '西门', (-743, 410, 7), 272.0, 69.0, 28.0),
        ('class', '公共教学楼群', '教学楼', (-75, -218, 7), 258.0, -23.0, 41.0),
        ('hall', '方肇周体育馆和田径场', '体育馆', (-296, -191, 6), 467.0, -28.0, 42.0),
        ('camp', '生活区与食堂', '生活区', (-463, 49, 6), 445.0, -57.0, 41.0),
        ('look', '左涤江天文台', '天文台', (29, 898, 74), 169.0, -22.0, 29.0),
        ('lotus', '香雪海与亭廊', '香雪海', (-641, 578, 1), 132.0, -28.0, 43.0),
        ('xing', '星云楼与美术馆', None, (239, 66, 10), 197.0, -29.0, 27.0),
        ('jw', '敬文学生活动中心', None, (-216, -33, 18), 236.0, 25.0, 32.0),
        ('museum', '沈小平楼', None, (-179, 70, 8), 127.0, 19.0, 34.0),
        ('chunpu', '淳朴亭', None, (-414.69, 515.6, 13.12), 48.0, -19.0, 38.0),
        ('parcel', '菜根潭旁楼宇', None, (-314, 45, 3), 132.0, 12.0, 30.0),
        ('weather', '大气观测平台', None, (-224, 499, 36), 115.0, -19.0, 26.0),
        ('lg', '北部教学与院系', None, (15, 533, 19), 508.0, -34.0, 45.0),
        ('entry', '仙林大道与地铁', None, (35, -560, 7), 387.0, 29.0, 33.0),
    ]
    out = [
        dict(id=i, name=n, short=s, centre=c, distance=d, azimuth=a, tilt=t)
        for i, n, s, c, d, a, t in featured
    ]
    groups = json.loads((assembly / 'buildings/groups.json').read_text())['groups']
    levels = json.loads((assembly / 'landscape/grid/pads.json').read_text())['levels']
    for group in groups:
        base = {levels[i] for i in group['level_ids'] if i in levels}
        if not base:
            continue
        key = group['key']
        wide = key in (
            'environment',
            'chemistry',
            'life',
            'engineering',
            'conference',
            'track2',
            'sports2',
            'experiment',
            'res26_27',
            'pool',
            'dorm28',
        )
        north = key.startswith('res') or key == 'dorm28'
        target = [*map(float, group['anchor']), min(base) + (14 if north else 8)]
        out.append(
            dict(
                id='g-' + key,
                name=group['name'],
                centre=target,
                distance=309.0 if wide else (196.0 if north else 159.0),
                azimuth=33.0,
                tilt=36.0,
            )
        )
    return out


def outdoor(stations):
    points = {}
    with Path(__file__).with_name('outside.csv').open(newline='', encoding='utf8') as src:
        rows = csv.reader(src)
        if next(rows) != ['id', 'x_m', 'y_m', 'azimuth_deg', 'pitch_down_deg']:
            raise ValueError('Outdoor coordinates changed')
        for key, *numbers in rows:
            x, y, a, b = map(float, numbers)
            if key in points or not all(math.isfinite(t) for t in (x, y, a, b)) or not -75 <= b <= 78:
                raise ValueError('Duplicate or invalid approach ' + key)
            points[key] = [x, y, a, b]
    if set(points) != {row['id'] for row in stations}:
        raise ValueError('Every station needs one selected ground view')
    return points


def letter_views(path, card, model):
    """Aim at the 11 metal installations and the campus names in their own mounting planes.

    The optional relief exchange carries item centres in campus metres. Unrelated
    or older scenes can have the same object names. Check each cluster against
    both the dimensions and the actual triangle counts before indexing it.
    """
    if card.get('public_campus'):
        raise ValueError('Keep the local lettering study separate from the public scene')
    gltf = json.loads(model[20 : 20 + struct.unpack_from('<I', model, 12)[0]])
    parts = {p['name'].partition('_')[2]: p for p in card['placements']}
    stations = []
    floor = {}

    def bounds(names, triangles=None):
        boxes = []
        count = 0
        for name in names:
            row = parts[name]
            mesh = gltf['meshes'][row['mesh']]
            if mesh['name'] != row['name'] or row['n'] != 1:
                raise ValueError('Ambiguous letter placement ' + name)
            for prim in mesh['primitives']:
                count += gltf['accessors'][prim['indices']]['count']
            boxes.append(row['bounds'])
        if triangles is not None and count != 3 * triangles:
            raise ValueError('Rebuild the walk and reliefs from the same lettering edition')
        return np.min(boxes, axis=(0, 1)), np.max(boxes, axis=(0, 1))

    # Horizontal setback and lateral offset in metres from the mounting.
    # The browser lands on the same connected 0.4 m field as a regular walk.
    # Five previous straight approaches ended behind tree crowns at eye level.
    stand = {
        'pan': (6.154, 0.206),
        'zhu': (10.521, -0.011),
        'gym': (10.694, 0.449),
        'eaves': (11.695, 0.059),
        'siyuan': (9.491, 0.031),
        'south': (7.7, 0.0),
        'society': (8.6, 0.0),
        'environment_end': (9.625, 0.0),
        'environment_roof': (25.418, 0.047),
        'chemistry_west': (28.539, 3.257),
    }

    def place(key, name, centre, width, height, heading, tilt, setback=None):
        x, y, z = map(float, centre)
        # Centre the sign above the lower controls. Near eye level, preserve
        # the normal of the masonry face rather than looking straight down.
        uid = 'ink-' + key
        if uid in floor or not 0.1 < min(width, height) <= max(width, height) < 40:
            raise ValueError('Duplicate or unscaled letter view ' + key)
        distance = max(4.45, width * 1.36, height * 2.44)
        stations.append(
            dict(
                id=uid,
                name='题字 · ' + name,
                centre=(x, y, z - distance * 0.075),
                plate=[round(float(width), 5), round(float(height), 5)],
                distance=round(distance, 4),
                azimuth=round(heading, 5),
                tilt=tilt,
            )
        )
        yaw = math.radians(heading)
        setback, lateral = stand.get(key, (setback or max(18.0, width * 2.5), 0.0))
        floor[uid] = [
            round(x - math.sin(yaw) * setback + math.cos(yaw) * lateral, 3),
            round(y - math.cos(yaw) * setback - math.sin(yaw) * lateral, 3),
            round(heading, 5),
            0,
        ]

    # South tablets span four separate blocks running along the 9.88 degree
    # tangent. Frame the individual letters, keeping all four in the overview.
    a, b = bounds(['xl_NanjingUniversity'])
    u = np.array([math.cos(math.radians(9.88)), math.sin(math.radians(9.88)), 0.0])
    for j, name in enumerate('南京大學'):
        at = (a + b) * 0.5 + u * ((j - 1.5) * 6.52794)
        place('stone' + str(j + 1), '南门「' + name + '」', at, 2.5, 2.35, -6.5, 12, 8.35)
    for key, label, mesh, heading, tilt, dist in [
        ('outside', '西门外侧', 'WestNJU', 71.652, -4, 8.45),
        ('inside', '西门内侧', 'CentralUniversity', -108.348, -4, 6.24),
        ('du', '杜厦图书馆', 'DuXiaInscription', -9.88, -6, 16.5),
    ]:
        a, b = bounds(['xl_' + mesh])
        place(key, label, (a + b) * 0.5, np.linalg.norm((b - a)[:2]), b[2] - a[2], heading, tilt, dist)

    plates = json.loads(path.read_text(encoding='utf8'))['plates']
    required = {
        'archive',
        'eaves',
        'society',
        'hall',
        'teaching',
        'siyuan',
        'south',
        'gym',
        'pan',
        'zhu',
        'kunshan',
    }
    if len(plates) != len(required) or {p['id'] for p in plates} != required:
        raise ValueError('Use the eleven-plate version of reliefs.json')
    for p in plates:
        key = p['id']
        names = []
        for obj in p['names']:
            prefix, _, suffix = obj.removeprefix('xl_').partition('_sign')
            names.append(
                'mesh_' + obj
                if key in ('archive', 'eaves', 'society')
                else 'xl_hero_letters_' + prefix + suffix
            )
        a, b = bounds(names, p['triangles'])
        centre, normal = np.array(p['mounting_m']), np.array(p['out'])
        width, height, depth = p['extent_m']
        if not (
            np.linalg.norm(centre - (a + b) * 0.5) < 0.25
            and np.isclose(np.linalg.norm(normal), 1.0)
            and abs(normal[2]) < 0.01
            and abs(height - (b[2] - a[2])) < 0.01
            and abs(width - np.linalg.norm((b - a)[:2])) < max(0.09, depth)
        ):
            raise ValueError('Letter mounting changed ' + key)
        azimuth = math.degrees(math.atan2(-normal[0], -normal[1]))
        # The west-facing sign on Pan is behind two tree crowns. Look down
        # from above their tips, retaining the actual planting and sign plane.
        tilt = 26 if key == 'pan' else -5
        place(key, p['title'], centre, width, height, azimuth, tilt)
    for key, label, size, yaw in [
        ('environment_end', '环境学院竖题', 4, 72.23),
        ('environment_roof', '环境学院横题', 4, -17.77),
        ('chemistry_west', '南京大学化学楼', 7, 72.50),
    ]:
        a, b = bounds(['xl_relief_' + key + '_' + str(i + 1) for i in range(size)])
        place(key, label, (a + b) * 0.5, np.linalg.norm((b - a)[:2]), b[2] - a[2], yaw, -4)
    return stations, floor


def predict_lanes(model, public=False):
    """Reversibly filter the display GLB before gzip. No coordinate quantisation.

    The campus writer emits one tightly packed view per accessor. Differences
    between *bits* of adjacent floats preserve signed zero and all mantissa
    bits. Small signed deltas are zigzagged and corresponding byte lanes are
    brought together. Keep raw colours, the directory and alignment padding.
    """
    magic, version, length, size, kind = struct.unpack_from('<4sIII4s', model)
    if (magic, version, length, kind) != (b'glTF', 2, len(model), b'JSON'):
        raise ValueError('Expected a display GLB')
    table = json.loads(model[20 : 20 + size])
    if public != bool(table['extras'].get('public_campus')):
        raise ValueError('Mismatched display editions')
    base = 28 + size
    if struct.unpack_from('<I4s', model, base - 8) != (len(model) - base, b'BIN\x00'):
        raise ValueError('Expected one buffer')
    out = bytearray(model)
    cursor = base
    allowed = {
        ('VEC3', 5126): (3, 4),
        ('VEC4', 5121): (4, 1),
        ('SCALAR', 5123): (1, 2),
        ('SCALAR', 5125): (1, 4),
    }
    for a in table['accessors']:
        v = table['bufferViews'][a['bufferView']]
        components, width = allowed[(a['type'], a['componentType'])]
        start = base + v.get('byteOffset', 0)
        n = a['count']
        end = start + n * components * width
        if (
            n < 1
            or start < cursor
            or end > len(model)
            or end - start != v['byteLength']
            or v['buffer']
            or 'byteStride' in v
            or 'sparse' in a
            or a.get('byteOffset', 0)
        ):
            raise ValueError('Display buffer layout changed')
        cursor = end
        if width == 1:
            continue
        signed = np.frombuffer(model, dtype='<i' + str(width), count=n * components, offset=start).reshape(
            n, components
        )
        delta = np.diff(signed, axis=0, prepend=np.zeros_like(signed[:1]))
        codes = (delta << 1) ^ (delta >> (8 * width - 1))
        lanes = codes.astype(signed.dtype, copy=False).view('u1')
        out[start:end] = lanes.T.tobytes()
    return out


def routes(template, args, pack, trail):
    route = json.loads(args.paths.read_bytes())
    if route['version'] != 1 or route['glb'] != pack['sha256'] or route['walking'] != trail['file']:
        raise ValueError('Routes must use this exact camera grid and model')
    layers = args.assembly / 'landscape/grid/layers.json'
    if route['layers'] != hashlib.sha256(layers.read_bytes()).hexdigest():
        raise ValueError('Landscape layers have changed')
    n = trail['w'] * trail['h']
    raw = gzip.decompress(base64.b64decode(route['costs'], validate=True))
    if len(raw) != n:
        raise ValueError('Invalid route cost array size')
    weights = np.frombuffer(raw, dtype='u1')
    heights = np.frombuffer(gzip.decompress(args.field.read_bytes()), dtype='<i2').copy()
    rows = heights.reshape(trail['h'], trail['w'])
    np.cumsum(rows, axis=1, dtype=np.int16, out=rows)
    if not np.array_equal(heights == trail['void'], weights == 0) or weights.max() > 120:
        raise ValueError('Routes changed the connected area')
    pixels = base64.b64decode(route['pixels'], validate=True)
    if not pixels.startswith(b'\x89PNG\r\n\x1a\n'):
        raise ValueError('Invalid map image')
    pack['paths'] = {k: route[k] for k in ('costs', 'pixels')}

    folder = Path(__file__).with_name('guide')
    interface = ''
    if args.inside:
        room = json.loads(args.inside.read_bytes())
        data = base64.b64decode(room['rows'], validate=True)
        if (
            room['glb'] != route['glb']
            or room['walk'] != route['walking']
            or room['sha256'] != hashlib.sha256(data).hexdigest()
            or room['gate']['delta_mm'] > 8
            or room['checks']['treads'] != 30
            or len(room['checks']['flights']) != 16
            or len(room['stops']) != 17
        ):
            raise ValueError('Update the Du Xia floor and entrance check')
        pack['inside'] = room
        shared = folder.parents[2] / 'library/interchange/aisles.js'
        interface = (
            shared.read_text(encoding='utf8')
            + '\n'
            + (folder / 'inside.js').read_text(encoding='utf8')
            + '\n'
        )
        interface += 'rooms = libraryWalk(A.inside);\n'
    worker = (folder / 'routing.js').read_text(encoding='utf-8')
    markup = (folder / 'guide.html').read_text(encoding='utf-8')
    parts = {
        '/*ROUTE_UI*/': interface + (folder / 'nav.js').read_text(encoding='utf-8'),
        '/*ROUTE_STYLE*/': (folder / 'guide.css').read_text(encoding='utf-8'),
        '<!--ROUTE_MAP-->': markup + '<script id="solver" type="text/plain">' + worker + '</script>',
    }
    for key, part in parts.items():
        if template.count(key) != 1:
            raise ValueError('Missing guide template slot')
        template = template.replace(key, part)
    return template


def compile_page(args):
    model = args.glb.read_bytes()
    card = json.loads(args.glb.with_suffix('.json').read_text())
    if hashlib.sha256(model).hexdigest() != card['sha256']:
        raise ValueError('Mismatched scene')
    template = Path(__file__).with_name('screen.html').read_text()
    for marker, name in [
        ('/*LAKE*/', 'lake.js'),
        ('/*GROVE*/', 'grove.js'),
        ('/*WEATHER*/', 'weather.js'),
        ('<!--ATMOSPHERE-->', 'weather.html'),
    ]:
        if template.count(marker) != 1:
            raise ValueError('Weather template marker')
        template = template.replace(marker, Path(__file__).with_name(name).read_text(encoding='utf8'))
    public = bool(card.get('public_campus'))
    if public:
        # Reject restricted names in either the geometry or its index.
        # Omit the unused private lettering LOD rule in the public viewer
        # so a recipient can audit both HTML and GLB with the same check.
        banned = (
            'private_ink',
            'xl_NanjingUniversity',
            'xl_WestNJU',
            'xl_CentralUniversity',
            'xl_DuXiaInscription',
            'xl_relief_',
        )
        directory_end = 20 + int.from_bytes(model[12:16], 'little')
        names = model[20:directory_end].decode('utf-8')
        labels = [p['name'] for p in card['placements']]
        if any(k in names or any(k in n for n in labels) for k in banned):
            raise ValueError('Private inscription in public miniature')
        template = template.replace('_private_ink|', '')
        template = template.replace('校园外观研究 · 内部复核', '校园外观研究 · 公开模型')
        template = template.replace('请保留数据署名并限于内部研究。', '复用前请查看资料与许可。')
    pack = dict(
        stations=locations(args.assembly),
        bounds=[dict(n=a['n'], group=a['group'], bounds=a['bounds']) for a in card['placements']],
        panes=card.get('panes'),
        bytes=len(model),
        sha256=card['sha256'],
        frame=card['frame'],
        tri=card['total']['faces'],
    )
    if args.field:
        trail = json.loads(args.field.with_suffix('.json').read_text())
        data = args.field.read_bytes()
        if trail['glb'] != card['sha256'] or trail['file'] != hashlib.sha256(data).hexdigest():
            raise ValueError('Walking field does not match this miniature')
        if trail['encoding'] != 'row-delta-i16-cm':
            raise ValueError('Unexpected walking grid encoding')
        if len(gzip.decompress(data)) != 2 * trail['w'] * trail['h']:
            raise ValueError('Walking field shape')
        pack['ground'] = {k: trail[k] for k in ('x', 'y', 'pitch', 'w', 'h', 'void')}
        pack['ground']['starts'] = outdoor(pack['stations'])
        pack['ground']['samples'] = base64.b64encode(data).decode('ascii')
    if args.inside and not args.paths:
        raise ValueError('Indoor connections require the outdoor planner')
    if args.paths:
        if not args.field:
            raise ValueError('Routes require --field')
        template = routes(template, args, pack, trail)
    if args.reliefs:
        special, starts = letter_views(args.reliefs, card, model)
        pos = next(i for i, view in enumerate(pack['stations']) if view['id'].startswith('g-'))
        pack['stations'][pos:pos] = special
        if args.field:
            pack['ground']['starts'].update(starts)
    encoded = json.dumps(pack, ensure_ascii=False, separators=(',', ':'), allow_nan=False).replace(
        '<', '\\u003c'
    )
    if not all(template.count(m) == 1 for m in ('/*SCENE*/null', '<!--NOTICE-->', '<!--EMBED-->')):
        raise ValueError('Template markers')
    prefix, suffix = template.split('<!--EMBED-->')
    prefix = prefix.replace('<!--NOTICE-->', html.escape(args.notice.read_text()))
    suffix = suffix.replace('/*SCENE*/null', encoded)
    if '<!--NOTICE-->' in suffix or '/*SCENE*/null' in prefix:
        raise ValueError('Template order changed')
    if args.locations:
        with args.locations.open('x', encoding='utf8') as file:
            json.dump(pack['stations'], file, ensure_ascii=False, allow_nan=False, indent=2)
    archive = gzip.compress(predict_lanes(model, public), compresslevel=6, mtime=0)
    with args.dest.open('xb') as f:
        f.write(prefix.encode())
        f.write(base64.b64encode(archive))
        f.write(suffix.encode())
    print(args.dest, args.dest.stat().st_size, len(archive), len(pack['stations']))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('glb', type=Path)
    p.add_argument('assembly', type=Path)
    p.add_argument('notice', type=Path)
    p.add_argument('dest', type=Path)
    p.add_argument('--locations', type=Path, help='Write the same locations for optional atlas links')
    p.add_argument('--field', type=Path, help='Optional camera support grid from trails.py')
    p.add_argument(
        '--reliefs', type=Path, help='Add local inscription close-ups from the 11-plate reliefs.json'
    )
    p.add_argument('--inside', type=Path, help='Optional library connection from guide/library.py')
    p.add_argument('--paths', type=Path, help='Optional walking map from guide/paths.py')
    compile_page(p.parse_args())
