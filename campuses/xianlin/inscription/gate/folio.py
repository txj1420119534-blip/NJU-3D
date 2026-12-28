"""Build a small standalone viewer from the two locally released inscription GLBs.

The ordinary edition reads the user's selected file(s) and sits beside the
nine plates. --embed includes both exact GLBs for an offline, single file
edition. Neither output belongs in Git.
"""

import argparse
import base64
import gzip
import hashlib
import html
import json
from pathlib import Path
import struct
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'campus'))
import tablets

BANDS = {
    'xl_NanjingUniversity': ('南門', '南京大學', tablets.TILT),
    'xl_WestNJU': ('西門 · 外', '南京大學', 0.0),
    'xl_CentralUniversity': ('西門 · 內', '國立中央大學', 0.0),
}


def centres(s, data, node):
    """Use the intervals between the actual strokes. Never re-typeset the lettering."""
    name = node['name']
    label, text, tilt = BANDS[name]
    count = len(text)
    [p] = s['meshes'][node['mesh']]['primitives']
    attr = s['accessors'][p['attributes']['POSITION']]
    view = s['bufferViews'][attr['bufferView']]
    if (
        attr['type'] != 'VEC3'
        or attr['componentType'] != 5126
        or 'byteStride' in view
        or 'sparse' in attr
        or 'matrix' in node
    ):
        raise ValueError(name)
    raw = np.frombuffer(
        data,
        dtype='<f4',
        count=attr['count'] * 3,
        offset=view.get('byteOffset', 0) + attr.get('byteOffset', 0),
    )
    x, y, z, w = node['rotation']
    if x or z or 'scale' in node or abs(w * w + y * y - 1) > 1.0e-5:
        raise ValueError('Unexpected frame')
    v = (
        raw.reshape(-1, 3)
        @ np.array([[1 - 2 * y * y, 0, -2 * y * w], [0, 1, 0], [2 * y * w, 0, 1 - 2 * y * y]])
        + node['translation']
    )
    abscissa = np.sort(v[:, 0])
    gaps = np.diff(abscissa)
    edges = np.where(gaps > 0.18)[0]
    if len(edges) != count - 1:
        raise ValueError('Ambiguous pen intervals')
    # Through the reverse side camera, smaller GLB X appears further RIGHT.
    # Both west arrays therefore use increasing model X in reading order.
    bound = (abscissa[edges] + abscissa[edges + 1]) * 0.5
    reverse = name == 'xl_CentralUniversity'
    sign = -1 if reverse else 1
    angle = np.arctan(tilt)
    c, t = np.cos(angle), np.sin(angle)
    basis = np.array([[1, 0, 0], [0, c, -t * sign], [0, t, c * sign]])

    def box(points):
        b = points @ basis.T
        lo, hi = b.min(0), b.max(0)
        eye = ((lo + hi) * 0.5) @ basis
        return dict(target=eye.round(6).tolist(), extent=(hi - lo).round(6).tolist())

    letters = []
    groups = np.searchsorted(bound, v[:, 0])
    for i, glyph in enumerate(text):
        part = v[groups == i]
        dims = box(part)
        if not 0.16 < dims['extent'][0] < 1.8 or not 0.004 < dims['extent'][2] < 0.12:
            raise ValueError((glyph, dims))
        letters.append(dict(label=glyph, **dims))
    return dict(
        name=name, label=label, text=text, angle=float(angle), reverse=reverse, letters=letters, **box(v)
    )


def layout(root, key):
    def read(suffix):
        return json.loads((root / (key + suffix + '.json')).read_bytes())

    source, report, checks = map(read, ['', '-readback', '-validator'])
    blob = (root / (key + '.glb')).read_bytes()
    sha = hashlib.sha256(blob).hexdigest()
    if not all(m['sha256'] == sha for m in (source, report, checks)):
        raise ValueError('Use the two verified GLB files')
    if any(checks['issues'][k] for k in ['numErrors', 'numWarnings']):
        raise ValueError('Review the Khronos check first')
    magic, version, n, j, kind = struct.unpack_from('<4sIII4s', blob)
    if (magic, version, n, kind) != (b'glTF', 2, len(blob), b'JSON'):
        raise ValueError('GLB header')
    s = json.loads(blob[20 : 20 + j])
    if len(s['images']) != 15 or any('uri' in it for it in s['images']):
        raise ValueError('Use embedded PBR maps')
    data = memoryview(blob)[28 + j :]
    rows = {node['name']: centres(s, data, node) for node in s['nodes'] if node['name'] in BANDS}
    expected = set(list(BANDS)[:1] if key == 'South' else list(BANDS)[1:])
    if set(rows) != expected:
        raise ValueError('The lettering is incomplete')
    return blob, dict(bytes=n, sha256=sha, tri=source['total'], rows=rows)


def generate(a):
    info = {}
    chunks = []
    for key in ['South', 'West']:
        blob, info[key] = layout(a.models, key)
        if a.embed:
            bits = base64.b64encode(gzip.compress(blob, compresslevel=4, mtime=0)).decode()
            chunks.append(f'<script type="application/octet-stream" id="blob{key}">{bits}</script>')
    doc = (HERE / 'folio.html').read_text()
    values = {
        '<!--BLOB-->': '\n'.join(chunks),
        '<!--LICENCE-->': html.escape(a.notice.read_text()),
        '/*META*/null': json.dumps(
            info, ensure_ascii=False, allow_nan=False, separators=(',', ':')
        ).replace('<', '\\u003c'),
        '/*PROGRAM*/': (HERE / 'folio.js').read_text(),
    }
    for k, v in values.items():
        if doc.count(k) != 1:
            raise ValueError(k)
        doc = doc.replace(k, v)
    with a.out.open('x', encoding='utf8') as f:
        f.write(doc)
    print('Gates', sum(x['tri'] for x in info.values()), 'triangles', a.out.stat().st_size, 'bytes')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('models', type=Path)
    cli.add_argument('notice', type=Path)
    cli.add_argument('out', type=Path)
    cli.add_argument('--embed', action='store_true')
    generate(cli.parse_args())
