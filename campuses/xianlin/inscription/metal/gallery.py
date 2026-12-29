"""Publish a self-contained, private proof from the checked GLBs and optional comparison plates."""

import argparse
import base64
import hashlib
import io
import json
from pathlib import Path
import struct
import numpy as np
from PIL import Image


def read(path):
    return json.loads(path.read_text())


def image(path):
    with Image.open(path) as source, io.BytesIO() as buffer:
        source.thumbnail((2680, 1560), Image.Resampling.LANCZOS)
        source.convert('RGB').save(buffer, format='JPEG', quality=94, subsampling=0)
        return 'data:image/jpeg;base64,' + base64.b64encode(buffer.getvalue()).decode('ascii')


def edge(raw):
    """The fallback uses only the outer boundary of the measured front faces, including holes."""
    end = 20 + struct.unpack_from('<I', raw, 12)[0]
    doc = json.loads(raw[20:end])
    runs = []
    for mesh in doc['meshes']:
        a = mesh['primitives'][0]['attributes']['POSITION']
        view = doc['bufferViews'][doc['accessors'][a]['bufferView']]
        p = np.frombuffer(raw, '<f4', view['byteLength'] // 4, end + 8 + view['byteOffset']).reshape(
            -1, 3, 3
        )
        caps = p[p[:, :, 2].min(axis=1) > 0.0179, :, :2]
        if not len(caps):
            raise ValueError('Empty cap')
        sides = set()
        for tri in caps:
            a, b, c = (tuple(t) for t in tri)
            for u, v in ((a, b), (b, c), (c, a)):
                if (v, u) in sides:
                    sides.remove((v, u))
                elif (u, v) in sides:
                    raise ValueError('Two front faces cover the same edge')
                else:
                    sides.add((u, v))
        graph = {}
        for a, b in sorted(sides):
            graph.setdefault(a, []).append(b)
        while graph:
            start = point = next(iter(graph))
            line = []
            while True:
                line.append('%.6f,%.6f' % (point[0], -point[1]))
                after = graph[point].pop()
                if not graph[point]:
                    del graph[point]
                point = after
                if point == start:
                    break
            runs.append('M' + ' '.join(line) + 'Z')
    return ''.join(runs)


def checks(folder, key):
    scores = read(folder / 'scores.json')
    out = []
    for letter in ['thought', 'good', 'hall'] if key == 'hall' else [key]:
        value = scores[letter]
        if value['reopened_iou'] <= max(0.91, value['original_iou']):
            raise ValueError('Unverified contour')
        out.append(dict(photo=image(folder / (letter + '.png')), **value))
    return out


def classroom(folder, key):
    doc = read(folder / 'score.json')
    ids = range(3) if key == 'teaching' else range(3, 6)
    result = []
    for i in ids:
        row = doc['measures'][i]
        current = next(item for item in row['tests'] if item['threshold'] == 18)
        if not current['metal'] > current['normalized_type'] or row['letter'] != '教学楼思源楼'[i]:
            raise ValueError('Check the six reconstructed teaching glyphs')
        result.append(
            dict(
                photo=image(folder / f'{i}.png'),
                original_iou=current['normalized_type'],
                reopened_iou=current['metal'],
            )
        )
    return result


def pair(folder, key, extra, *, teaching=False):
    a, b, src = ('before', 'after', 'manifest.json') if extra else ('old', 'new', 'stations.json')
    if teaching:
        a, b = 'before', 'after'
        manifest = read(folder / 'mount.json')
        key = 'north' if key == 'teaching' else 'east'
        p, q = [manifest[v]['views'][key] for v in (a, b)]
        checkpoints = ('camera', 'sun', 'frame', 'lens')
    else:
        manifest = read(folder / src)
        p, q = manifest[a][key], manifest[b][key]
        checkpoints = ('eye', 'sun', 'size', 'lens') if extra else ('camera', 'sun', 'size', 'lens')
    if any(p[c] != q[c] for c in checkpoints) or p['sha256'] == q['sha256']:
        raise ValueError(('Views do not match', key))

    def source(tag, expected):
        path = folder / tag / (key + '.png')
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected['sha256']:
            raise ValueError(('Image digest', tag, key))
        return image(path)

    return [source(a, p), source(b, q)]


def compose(args):
    root = args.input
    catalog = read(root / 'reliefs.json')
    files = {}
    raw = {}
    status = read(root / 'reimport.json')
    for key, h in catalog['sha256'].items():
        glb = (root / (key + '.glb')).read_bytes()
        if hashlib.sha256(glb).hexdigest() != h or status[key]['max_mm'] > 0.1:
            raise ValueError('Unverified file ' + key)
        raw[key] = glb
        files[key] = base64.b64encode(glb).decode('ascii')
    for plate in catalog['plates']:
        key = plate['id']
        plate['path'] = edge(raw[key])
        if key in ('teaching', 'siyuan'):
            if args.teaching:
                plate['control'] = classroom(args.teaching[0], key)
                plate['pair'] = pair(args.teaching[1], key, False, teaching=True)
            elif args.scores or args.cycles:
                raise ValueError('Provide matching --teaching comparison and render directories')
            continue
        extra = key in ('archive', 'eaves', 'hall')
        if args.scores:
            plate['control'] = checks(args.scores[int(extra)], key)
        if args.cycles:
            plate['pair'] = pair(args.cycles[int(extra)], key, extra)
    data = json.dumps(
        dict(**catalog, files=files), ensure_ascii=False, separators=(',', ':'), allow_nan=False
    )
    template = Path(__file__).with_name('gallery.html').read_text()
    with args.page.open('x') as stream:
        stream.write(template.replace('/*packet*/null', data.replace('<', '\\u003c')))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('input', type=Path)
    cli.add_argument('page', type=Path)
    cli.add_argument('--scores', nargs=2, type=Path, metavar=('SIX', 'THREE'))
    cli.add_argument('--cycles', nargs=2, type=Path, metavar=('SIX', 'THREE'))
    cli.add_argument('--teaching', nargs=2, type=Path, metavar=('PROOF', 'MOUNT'))
    compose(cli.parse_args())
