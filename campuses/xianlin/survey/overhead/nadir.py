"""Render an orthographic model mosaic and two height readings per pixel.

Input is the immutable film cache, not a real flight or an elevation survey.
Retain the source notices with every derived product and keep private geometry
and imagery out of the public repository. Grid north is the top of the page.
"""

import argparse
from contextlib import ExitStack
from hashlib import sha256
import hashlib
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import time

import numpy as np
from PIL import Image
import rasterio as rio
from rasterio.enums import Resampling
from rasterio.transform import Affine
from rasterio.windows import Window

# Outer edges in campus coordinates. The surrounding commute and skyline
# extend beyond both the OSM boundary and the roof inventory.
BOUNDS = (-994, -640, 626, 1420)
STEP = 256
VOID = -32768
SOURCE = 'NJU-3D · Xianlin. Simulated geometry. © OpenStreetMap contributors, ODbL 1.0. See NOTICE.txt.'
HEIGHT = 'Relative to the Du Xia model datum. Not a site survey. No vertical EPSG code.'


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def member(name):
    # Model families, not ownership by a single OSM footprint. A few facade
    # submeshes share stairs, low walls and trim with the building geometry.
    if name.startswith(('xl_hero_mesh_ivy', 'xl_hero_mesh_hedge', 'xl_dx_guide')):
        return False
    if name.startswith('xl_Xiangxuehai'):
        return name.rsplit('_', 1)[-1] in ('annex', 'east', 'west', 'room', 'link', 'hall')
    return name.startswith(
        (
            'xianlin_bld_duxia_',
            'xl_dx_',
            'xl_hero_',
            'mesh_xl_',
            'xl_Shen_',
            'xl_Jingwen_',
            'xl_Chunpu_',
            'xl_ZuoDijiang_',
            'xl_Life_',
            'xl_Parcel_',
            'xl_Dining_Shelter',
            'xl_Caigentan_',
            'xl_SouthGatehouse',
            'xl_EastPortals',
            'xl_WestFlutes',
            'xl_WestLintel',
            'xl_athletics_dome',
            'xl_DuXiaInscription',
            'xl_WestNJU',
            'xl_CentralUniversity',
        )
    )


def setup(a):
    stage = a.movie / 'scene/cache'
    header = read(stage / 'stage.json')
    features = read(a.build / 'inputs/map/vectors.json')
    if features['crs'] != 'EPSG:32650' or features['origin_id'] != 'n1985941955':
        raise ValueError('Unexpected Xianlin datum')
    w, s, e, n = a.bounds
    if w >= e or s >= n or min(w, s) < -1000 or e > 968 or n > 1820:
        raise ValueError('Use an area within the campus working terrain')
    inputs = [
        a.binary,
        stage / 'stage.xl',
        a.movie / 'resources/layers.xl',
        a.movie / 'resources/look.xl',
        stage / 'fill.xl',
    ]
    if inputs[1].stat().st_size != header['bytes']:
        raise ValueError('Mismatched stage')
    config = dict(
        schema=1,
        bounds=a.bounds,
        ppm=a.ppm,
        spp=a.samples,
        rows=STEP,
        source=SOURCE,
        origin=features['origin'],
        crs=features['crs'],
        vertical=HEIGHT,
        above=384,
        light=[211.675821, 42.718],
        static_time=0,
        inputs=[digest(p) for p in inputs + [stage / 'stage.json', Path(__file__)]],
        names=header['prototype_names'],
    )
    flag = bytes(map(member, config['names']))
    if not any(flag) or len(flag) != header['prototypes']:
        raise ValueError('No selected buildings')
    out = a.work
    plan = out / 'plan.json'
    mask = out / 'structures.bin'
    if not out.exists():
        out.mkdir(parents=True)
        mask.write_bytes(flag)
        plan.write_text(json.dumps(config, indent=1, ensure_ascii=False) + '\n')
    if read(plan) != config or mask.read_bytes() != flag:
        raise ValueError('Changed inputs. Retain this proof and use a new directory.')
    return inputs + [mask], config


def undump(file, meta):
    raw = sp.check_output(['zstd', '-dcq', str(file)])
    if sha256(raw).hexdigest() != meta['sha256'] or len(raw) != meta['bytes']:
        raise ValueError('Damaged raster strip ' + file.name)
    return raw


def acquire(a):
    paths, plan = setup(a)
    w, s, e, n = a.bounds
    width, height = (e - w) * a.ppm, (n - s) * a.ppm
    end = height if a.limit is None else min(height, STEP * a.limit)
    todo = []
    for y in range(0, end, STEP):
        f = a.work / f'row{y:05d}.zst'
        receipt = f.with_suffix('.json')
        if receipt.is_file():
            if todo:
                raise ValueError('Unexpected hole in the sequence')
            undump(f, read(receipt))
        else:
            todo.append((y, f, receipt))
    if not todo:
        return
    args = [*map(str, paths), *map(str, (width, height, w, n, 1 / a.ppm, a.samples, todo[0][0], end, STEP))]
    env = dict(os.environ, OMP_NUM_THREADS=str(a.threads))
    begin = time.perf_counter()
    with sp.Popen(args, stdout=sp.PIPE, env=env) as p:
        try:
            for y, f, receipt in todo:
                size = min(height - y, STEP) * width * (11 if a.samples else 8)
                raw = p.stdout.read(size)
                if len(raw) != size:
                    raise RuntimeError('Short stream at row ' + str(y))
                meta = dict(row=y, sha256=sha256(raw).hexdigest(), bytes=len(raw))
                if not f.exists():
                    encoded = sp.check_output(['zstd', '-2', '-q', '-T1', '-c'], input=raw)
                    with f.open('xb') as fp:
                        fp.write(encoded)
                if undump(f, meta) != raw:
                    raise ValueError('Strip mismatch')
                meta['wall'] = time.perf_counter() - begin
                with receipt.open('x') as fp:
                    json.dump(meta, fp, indent=1)
        except BaseException:
            p.terminate()
            raise
        if p.wait() != 0:
            raise RuntimeError('Nadir renderer failed')


def outputs(a):
    info = read(a.work / 'plan.json')
    w, s, e, n = info['bounds']
    width, height = (e - w) * info['ppm'], (n - s) * info['ppm']
    res = 1 / info['ppm']
    x, y = info['origin']
    profile = dict(
        driver='GTiff',
        width=width,
        height=height,
        crs=info['crs'],
        tiled=True,
        blockxsize=256,
        blockysize=256,
        transform=Affine(res, 0, w + x, 0, -res, n + y),
    )
    for i in range(0, height, STEP):
        if not (a.work / f'row{i:05d}.json').is_file():
            raise ValueError('Missing strips')
    out = a.dest
    out.mkdir(parents=True)
    paths = [out / 'Heights.tif']
    has = info['spp'] > 0
    if has:
        paths.append(out / 'Campus.tif')
    names = info['names']
    selected = np.array([False] + [member(s) for s in names])
    levels = ['Static surface (cm)', 'Structure selection (cm)', 'Surface mesh ID', 'Structure mesh ID']
    used = roof = occluded = 0
    stats = []
    cells = []
    with rio.Env(GDAL_CACHEMAX=72 << 20), ExitStack() as files:
        ds = files.enter_context(
            rio.open(
                paths[0],
                'w',
                **profile,
                count=4,
                dtype='int16',
                nodata=VOID,
                compress='deflate',
                interleave='band',
                predictor=2,
            )
        )
        for i, name in enumerate(levels):
            ds.set_band_description(i + 1, name)
            if i < 2:
                ds.set_band_unit(i + 1, 'cm')
        ds.update_tags(
            AREA_OR_POINT='Point',
            vertical=HEIGHT,
            source=SOURCE,
            shot='Parallel vertical centre ray, no mobile actors.',
        )
        if has:
            rgb = files.enter_context(
                rio.open(
                    paths[1],
                    'w',
                    **profile,
                    count=3,
                    dtype='uint8',
                    compress='jpeg',
                    jpeg_quality=94,
                    photometric='YCBCR',
                )
            )
            rgb.update_tags(
                AREA_OR_POINT='Area',
                source=SOURCE,
                shot='Synthetic colour. Grid north up. Sample count ' + str(info['spp']),
            )
        for y0 in range(0, height, STEP):
            f = a.work / f'row{y0:05d}.zst'
            meta = read(f.with_suffix('.json'))
            raw = undump(f, meta)
            rows = min(height - y0, STEP)
            box = Window(0, y0, width, rows)
            offset = width * rows * 3 if has else 0
            if has:
                rgb.write(
                    np.frombuffer(raw, 'u1', count=offset).reshape(rows, width, 3).transpose(2, 0, 1),
                    window=box,
                )
            tile = np.frombuffer(raw, '<i2', offset=offset).reshape(rows, width, 4).transpose(2, 0, 1)
            surface, structure, top, part = tile
            if (top < 0).any() or top.max() > len(names) or (part < 0).any() or part.max() > len(names):
                raise ValueError('Unknown mesh ID')
            gap = top == 0
            if gap.any():
                v, u = np.nonzero(gap)
                if len(cells) + len(u) > 30000:
                    raise ValueError('Too many voids. Check the terrain extent first.')
                cells.extend(zip((v + y0).tolist(), u.tolist()))
            hit = part > 0
            if (
                ((structure == VOID) != ~hit).any()
                or ((surface == VOID) != gap).any()
                or (hit & gap).any()
                or (selected[part] != hit).any()
            ):
                raise ValueError('Unexpected model level or selection')
            diff = np.where(hit, structure.astype('i4') - surface, 0)
            # Isolated shared edges of coplanar faces are counted in this
            # direction as well. Do not silently clamp the original profiles.
            stats.append(
                dict(
                    row=y0,
                    anomalies=int((diff > 1).sum()),
                    max_cm=int(max(0, diff.max())),
                )
            )
            used += int(surface.size)
            roof += int(hit.sum())
            occluded += int((hit & (diff < -10)).sum())
            ds.write(tile, window=box)
        for dataset, method in [(ds, Resampling.nearest)] + ([(rgb, Resampling.average)] if has else []):
            factors = [m for m in (2, 4, 8, 16) if min(width, height) // m >= 128]
            if factors:
                dataset.build_overviews(factors, method)
    lo, hi = 32768, -32768
    with rio.open(paths[0]) as surface:
        if surface.transform != profile['transform'] or surface.crs.to_epsg() != 32650:
            raise ValueError('Coordinates shifted')
        for y0 in range(0, height, STEP):
            a0 = surface.read(window=Window(0, y0, width, min(height - y0, STEP)))
            valid = a0[0][a0[2] > 0]
            if len(valid):
                lo = min(lo, int(valid.min()))
                hi = max(hi, int(valid.max()))
            f = a.work / f'row{y0:05d}.zst'
            raw = undump(f, read(f.with_suffix('.json')))
            if a0.transpose(1, 2, 0).tobytes() != raw[-a0.nbytes :]:
                raise ValueError('GeoTIFF changed a level or mesh ID')
    if hi < lo:
        raise ValueError('No model pixels within bounds')
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import edges

    gaps = edges.data(a.movie, info, cells)
    report = out / 'Gaps.json'
    report.write_text(json.dumps(gaps, indent=1, ensure_ascii=False) + '\n')
    paths.append(report)
    receipt = dict(
        void_px=len(cells),
        void_touching=gaps['touching'],
        void_over_1cm=gaps['over_1cm'],
        sha256={p.name: digest(p) for p in paths},
        total_px=used,
        structure_px=roof,
        over_structure_10cm=occluded,
        range_cm=[lo, hi],
        excess_cm=max(s['max_cm'] for s in stats),
        excess_pixels=sum(s['anomalies'] for s in stats),
        bands=levels,
        note='Prototype IDs count from 1 in names. 0 marks a missed ray in either mesh band. Heights in cm, -32768 is nodata.',
        **info,
    )
    if has:
        with rio.open(paths[1]) as src:
            if src.transform != profile['transform'] or src.crs.to_epsg() != 32650:
                raise ValueError('Colour grid shifted')
            f = min(1.0, 2048 / max(width, height))
            im = src.read(out_shape=(3, round(height * f), round(width * f)), resampling=Resampling.average)
            Image.fromarray(im.transpose(1, 2, 0)).save(out / 'View.jpg', quality=94, subsampling=0)
    (out / 'Nadir.json').write_text(json.dumps(receipt, indent=1, ensure_ascii=False) + '\n')
    print({k: v for k, v in receipt.items() if k != 'names' and k != 'inputs'})


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    modes = cli.add_subparsers(dest='action', required=True)
    shoot = modes.add_parser('render')
    for k in ('binary', 'build', 'movie', 'work'):
        shoot.add_argument(k, type=Path)
    shoot.add_argument('--samples', type=int, default=4, help='0 for profiles only')
    shoot.add_argument('--ppm', type=int, choices=[1, 2, 4, 8], default=4)
    shoot.add_argument('--threads', type=int, default=2)
    shoot.add_argument('--limit', type=int, help='First N strips for a short test')
    shoot.add_argument(
        '--bounds', type=int, nargs=4, default=list(BOUNDS), metavar=('LEFT', 'BOTTOM', 'RIGHT', 'TOP')
    )
    bake = modes.add_parser('assemble')
    bake.add_argument('work', type=Path)
    bake.add_argument('dest', type=Path)
    bake.add_argument('--movie', type=Path, help='Frozen film directory for the ground-miss cross-check')
    a = cli.parse_args()
    if a.action == 'render':
        if not 0 <= a.samples <= 32 or a.threads <= 0 or (a.limit is not None and a.limit < 1):
            cli.error('Invalid workload')
        acquire(a)
    else:
        outputs(a)


if __name__ == '__main__':
    main()
