"""Tile a checked model orthophoto, and validate the offline atlas edition."""

import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image

INDEX = 'Nadir/map.json'
EDGE = 1024
PAD = 2


def signature(src):
    with src.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def layout(bounds, density):
    west, south, east, north = bounds
    w, h = round((east - west) * density), round((north - south) * density)
    if density not in [1, 2, 4, 8] or min(w, h) <= 0 or max(w, h) > 32768:
        raise ValueError('Unexpected tile coverage')
    for v in range(0, h, EDGE):
        for u in range(0, w, EDGE):
            x = max(0, u - PAD)
            y = max(0, v - PAD)
            x1 = min(w, u + EDGE + PAD)
            y1 = min(h, v + EDGE + PAD)
            yield dict(
                file=f'{v // EDGE:02d}-{u // EDGE:02d}.webp',
                box=[x, y, x1 - x, y1 - y],
                crop=[u - x, v - y, min(EDGE, w - u), min(EDGE, h - v)],
            )


def verify(root, origin):
    folder = root / 'Nadir'
    manifest = root / INDEX
    if folder.is_symlink() or manifest.is_symlink():
        raise ValueError('Non-portable tile index')
    data = json.loads(manifest.read_bytes())
    if data['crs'] != 'EPSG:32650' or list(origin) != data['origin']:
        raise ValueError('Projection differs from atlas')
    grid = list(layout(data['bounds'], data['ppm']))
    if grid != data['tiles']:
        raise ValueError('Mismatched tile edges')
    files = {'Overview.webp': data['overview']}
    files.update((t['file'], t['box'][2:]) for t in grid)
    if set(folder.iterdir()) != {manifest, *(folder / k for k in files)}:
        raise ValueError('Unexpected files in Nadir')
    for k, expected in files.items():
        path = folder / k
        if path.is_symlink() or signature(path) != data['hashes'][k]:
            raise ValueError('Changed tile ' + k)
        with Image.open(path) as im:
            if im.format != 'WEBP' or list(im.size) != expected:
                raise ValueError('Wrong image dimensions ' + k)
            im.load()
    info = {k: data[k] for k in ('bounds', 'ppm', 'tiles')}
    if 'profiles' in data:
        info['profiles'] = data['profiles']
    if data['overview'] != [data['bounds'][k + 2] - data['bounds'][k] for k in range(2)]:
        raise ValueError('Unexpected overview size')
    return info


def profiles(source, header):
    data = json.loads((source / 'Inventory.json').read_bytes())
    if data['sha256']['Heights.tif'] != header['sha256']['Heights.tif'] or (
        data['bounds'] != header['bounds'] or data['ppm'] != header['ppm']
    ):
        raise ValueError('Inventory and mosaic are from different grids')
    out = {}
    for group in data['working_footprints']:
        base = group['working']
        fields = {k: base[k] for k in ('fraction', 'median_above_m', 'samples', 'void')}
        if group['ref'] == 'w1584012239':
            fields['steps'] = base['structure_0_to_180cm']
            fields['low'] = base['low_median_m']
        if 'original' in group:
            fields['before'] = group['original']['fraction']
        ids = group['map_refs'].split()
        for key in ids:
            if key in out:
                raise ValueError('Duplicate underlying building')
            out[key] = dict(fields, merged=len(ids) > 1)
    return out


def make(source, root):
    import rasterio as rio
    from rasterio.windows import Window
    from rasterio.enums import Resampling

    folder = root / 'Nadir'
    folder.mkdir(parents=True)
    index = json.loads((source / 'Nadir.json').read_bytes())
    tif = source / 'Campus.tif'
    if signature(tif) != index['sha256'][tif.name]:
        raise ValueError('Changed raster')
    density = index['ppm']
    west, south, east, north = index['bounds']
    x, y = index['origin']
    data = {k: index[k] for k in ('bounds', 'ppm', 'origin', 'crs', 'source', 'light', 'spp')}
    data['tiles'] = list(layout(index['bounds'], density))
    data['hashes'] = {}
    if (source / 'Inventory.json').is_file():
        data['profiles'] = profiles(source, index)

    def save(name, bands):
        path = folder / name
        im = Image.fromarray(bands.transpose(1, 2, 0))
        im.save(path, quality=91, method=4)
        data['hashes'][name] = signature(path)
        return im.size

    with rio.Env(GDAL_CACHEMAX=48 << 20), rio.open(tif) as src:
        if (
            src.crs.to_epsg() != 32650
            or (src.width, src.height) != ((east - west) * density, (north - south) * density)
            or src.transform != rio.Affine(1 / density, 0, x + west, 0, -1 / density, y + north)
        ):
            raise ValueError('Misregistered preview')
        small = src.read(out_shape=(3, north - south, east - west), resampling=Resampling.average)
        data['overview'] = save('Overview.webp', small)
        for t in data['tiles']:
            save(t['file'], src.read(window=Window(*t['box'])))
    with (root / INDEX).open('x') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    preview = verify(root, index['origin'])
    print('Verified', len(preview['tiles']), 'tiles at', preview['ppm'], 'pixels per metre')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path)
    p.add_argument('edition', type=Path)
    a = p.parse_args()
    make(a.source, a.edition)
