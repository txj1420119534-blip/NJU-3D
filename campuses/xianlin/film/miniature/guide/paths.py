"""Build route preferences from the same terrain used in the walkable model.

All real collision checks stay on the exact walking grid. The orthographic
index and the travel weights both use grid north. No external map or tiles.
"""

import argparse
import base64
import gzip
import hashlib
from io import BytesIO
import json
from pathlib import Path

import numpy as np
from PIL import Image
from rasterio.features import rasterize
from rasterio.transform import Affine
from scipy.ndimage import minimum_filter
import shapely as sh

# Priority increases down the list. Costs are dimensionless, in tenths.
# Walking on a sidewalk is preferable to going across a meadow or a field.
ZONES = (
    ('woodland', 63, 'acc7a8'),
    ('lawns', 43, 'c5d9b5'),
    ('sport', 49, 'd5c4ac'),
    ('field', 48, 'c0d4a9'),
    ('parking', 25, 'dedad3'),
    ('road', 23, 'c0bbaa'),
    ('paved', 15, 'fff9ee'),
    ('drive_kerb', 20, 'cfcbbe'),
    ('side', 10, 'fffaf0'),
    ('foot', 10, 'fffaf0'),
    ('trail', 11, 'fbf6ec'),
    ('quad', 16, 'f4e9d5'),
    ('intersection', 19, 'e0daca'),
    ('library_deck', 13, 'fff6de'),
    ('all_water', 10, '83b9be'),
    ('buildings', 60, '7b8981'),
)


def as_text(data):
    return base64.b64encode(data).decode('ascii')


def index_map(raw):
    # Convert cell centres to pixels. The browser fits the entire image over
    # the outer edges of the walking field, including the half-cell margins.
    h, w = raw.shape
    colors = ['e6e4d8', *(c for _, _, c in ZONES)]
    image = Image.fromarray(raw[::-1].copy())
    image.putpalette(bytes.fromhex(''.join(colors)))
    image = image.resize((round(w * 0.5), round(h * 0.5)), Image.Resampling.NEAREST)
    out = BytesIO()
    image.save(out, format='PNG', optimize=True)
    return out.getvalue()


def build(layers, meta, data):
    if meta['file'] != hashlib.sha256(data).hexdigest() or meta['encoding'] != 'row-delta-i16-cm':
        raise ValueError('Select the checked support field')
    step = meta['pitch']
    h, w = meta['h'], meta['w']
    if (w, h, step, meta['void']) != (4051, 5051, 0.4, -32768):
        raise ValueError('Recheck grid extents for a different campus')
    field = np.frombuffer(gzip.decompress(data), dtype='<i2').reshape(h, w).copy()
    np.cumsum(field, axis=1, dtype=np.int16, out=field)
    valid = field != meta['void']
    if valid.sum() != meta['report']['connected']:
        raise ValueError('The grid has changed')
    grid = json.loads(layers.read_bytes())
    classes = [(sh.from_wkb(grid[k]), i) for i, (k, _, _) in enumerate(ZONES, 1)]
    marking = rasterize(
        [(g, i) for g, i in classes if not g.is_empty],
        out_shape=(h, w),
        transform=Affine(step, 0, meta['x'] - 0.5 * step, 0, step, meta['y'] - 0.5 * step),
        dtype='uint8',
    )
    # The east gym terrace has a building footprint, but the modelled
    # exterior treads and upper paving have been checked in the GLB.
    # Keep wall/rail cells dark. Show traversable paving like the library.
    zones = {key: i for i, (key, _, _) in enumerate(ZONES, start=1)}
    marking[valid & (marking == zones['buildings'])] = zones['library_deck']
    costs = np.array([30, *(v for _, v, _ in ZONES)], 'u1')[marking]
    # Prefer broad, clear passages. Preserve narrow connections to bridges.
    for span, penalty in ((3, 22), (5, 7), (7, 2)):
        costs += np.where(minimum_filter(valid, size=span), 0, penalty).astype('u1')
    costs[~valid] = 0
    if not np.array_equal(costs > 0, valid) or costs.max() > 120:
        raise ValueError('Route preferences changed reachability')
    values = gzip.compress(costs.tobytes(), compresslevel=6, mtime=0)
    return dict(
        walking=meta['file'],
        glb=meta['glb'],
        layers=hashlib.sha256(layers.read_bytes()).hexdigest(),
        pixels=as_text(index_map(marking)),
        costs=as_text(values),
        version=1,
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('assembly', type=Path)
    p.add_argument('field', type=Path)
    p.add_argument('dest', type=Path)
    a = p.parse_args()
    data = build(
        a.assembly / 'landscape/grid/layers.json',
        json.loads(a.field.with_suffix('.json').read_bytes()),
        a.field.read_bytes(),
    )
    with a.dest.open('x') as out:
        json.dump(data, out, separators=(',', ':'))
    print('Verified walking and route grid', data['glb'], 'output bytes', a.dest.stat().st_size)


if __name__ == '__main__':
    main()
