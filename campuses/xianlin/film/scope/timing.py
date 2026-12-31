"""A self-contained colour timing room for Scope's actual scene-linear negatives."""

import argparse
import base64
import json
from pathlib import Path
import struct
import subprocess as sp
import sys

import numpy as np

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import album
from stock import digest


def display(path):
    with path.open('rb') as f:
        magic, n = struct.unpack('<8sI', f.read(12))
        if magic != b'XLlook01' or n != 65:
            raise ValueError('Use the 65³ AgX transform from grade.py')
        return np.fromfile(f, '<f4').reshape(n, n, n, 3)


def lut(path, count):
    with path.open('r', encoding='ascii') as f:
        header = [f.readline().strip() for _ in range(5)]
        if header[2:] != [
            f'LUT_3D_SIZE {count}',
            'DOMAIN_MIN 0.0 0.0 0.0',
            'DOMAIN_MAX 1.0 1.0 1.0',
        ]:
            raise ValueError('Use the .cube files produced by stock.py')
        return np.loadtxt(f, dtype='<f4').reshape(count, count, count, 3)


def read_negative(path, size):
    w, h = size
    data = sp.check_output(
        [
            'ffmpeg',
            '-v',
            'error',
            '-nostdin',
            '-xerror',
            '-threads',
            '1',
            '-i',
            path,
            '-frames:v',
            '1',
            '-threads',
            '1',
            '-f',
            'rawvideo',
            '-pix_fmt',
            'gbrpf32le',
            '-',
        ]
    )
    return np.frombuffer(data, '<f4').reshape(3, h, w)[[2, 0, 1]].transpose(1, 2, 0)


def texture(file, key, rgb):
    if not np.isfinite(rgb).all() or np.max(np.abs(rgb)) > 65504:
        raise ValueError('Invalid RGB data')
    # One tape per frame. Decode only the current image in the browser.
    file.write(f'<script type="application/octet-stream" id="{key}">')
    file.write(base64.b64encode(rgb.astype('<f2').tobytes()).decode('ascii'))
    file.write('</script>\n')


def records(sets, look_hash):
    result = []
    pixels = 0
    for folder in sets:
        book = json.loads((folder / 'stills.json').read_bytes())
        if book['mode'] != 'scope' or book['look'] != look_hash:
            raise ValueError('Use Scope stills with the same display transform')
        w, h = book['size']
        if not (128 <= w <= 4096 and h == round(w * 858 / 2048)):
            raise ValueError('Use Scope negatives up to 4096 pixels wide')
        for row in book['frames']:
            pixels += w * h
            path = folder / f'{row["frame"]:06}.exr'
            n = row['negative']
            if path.is_symlink() or n['space'] != 'Linear Rec.709' or digest(path) != n['sha256']:
                raise ValueError('Check the source of ' + str(path))
            if pixels > 24000000 or len(result) >= 16:
                raise ValueError('Choose fewer stills for one page')
            result.append((path, book, row))
    if not result:
        raise ValueError('Choose at least one frame')
    return result


def controls(data, row, look_hash, tables):
    """Accept only a recipe tied to this specific negative and display path."""
    if (
        data.get('id') != f'{row["shot"]}-{row["frame"]:06d}'
        or type(data.get('version')) is not int
        or data['version'] != 1
        or data.get('exr') != row['negative']['sha256']
        or data.get('agx') != look_hash
        or any(data['luts'][k]['sha256'] != tables[k]['sha256'] for k in ('Day', 'Night'))
    ):
        raise ValueError('Select a preset saved from the same EXR, AgX and day/night tables')
    values = [data[k] for k in ('exposureEV', 'warmth', 'strength', 'night', 'saturation')]
    for x, lo, hi in zip(values, (-2.5, -1, 0, 0, 0), (2.5, 1, 1, 1, 1.45), strict=True):
        if type(x) not in (int, float) or not lo <= x <= hi or round(x, 2) != x:
            raise ValueError('Invalid colour control')
    return values


def pack(look, cubes, output, sets, *, trims=None):
    frames = records(sets, digest(look))
    write(look, cubes, output, frames, trims=trims)


def write(look, cubes, output, frames, *, prints=None, trims=None):
    # A Cycles proof stores each beauty.exr beside its camera. Its display
    # copies live together in a separate folder with the running frame number.
    notes = (BASE.parents[1] / 'survey/NOTICE.txt').read_text(encoding='utf8')
    template = (BASE / 'timing.html').read_text(encoding='utf8')
    first, rest = template.split('<!--TAPES-->')
    before, last = rest.split('__LOOKS__')
    info = json.loads((cubes / 'stock.json').read_bytes())
    look_hash = digest(look)
    shots = []
    chosen = []
    if trims is not None:
        # Read and bind all presets before creating a large output file.
        for _, _, row in frames:
            if row['shot'] not in album.TITLES:
                raise ValueError('Unknown camera')
            conf = trims / f'{row["shot"]}-{row["frame"]:06d}.json'
            if conf.is_symlink() or conf.stat().st_size > 16384:
                raise ValueError('Use direct, compact camera presets')
            values = controls(json.loads(conf.read_bytes()), row, look_hash, info['tables'])
            chosen.append([round(x * 100) for x in values])
    with output.open('x', encoding='utf8') as f:
        f.write(first)
        texture(f, 'AgX', display(look))
        for key in ('Day', 'Night'):
            path = cubes / (key + '.cube')
            if digest(path) != info['tables'][key]['sha256']:
                raise ValueError('Changed LUT')
            texture(f, key, lut(path, info['size']))
        for i, (path, book, row) in enumerate(frames):
            w, h = book['size']
            title, place, _ = album.TITLES[row['shot']]
            cam = row['camera']
            shots.append(
                dict(
                    id=f'{row["shot"]}-{row["frame"]:06d}',
                    title=title,
                    place=place,
                    frame=row['frame'],
                    lens=cam['lens'],
                    stop=cam['lens'] * 0.0005 / cam['aperture'] if cam['aperture'] else None,
                    focus=cam['focus'],
                    light=cam['day'],
                    samples=book['samples'],
                    width=w,
                    height=h,
                    hash=row['negative']['sha256'],
                    preview=album.still(prints or path.parent, row, 16, [w, h]),
                )
            )
            texture(f, 'shot' + str(i), read_negative(path, (w, h)))
        f.write(before)
        doc = dict(shots=shots, notice=notes, grid=info['size'], agx=look_hash, tables=info['tables'])
        if chosen:
            doc['trims'] = chosen
        data = json.dumps(doc, ensure_ascii=False, allow_nan=False, separators=(',', ':'))
        f.write(data.replace('<', r'\u003c'))
        f.write(last)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('look', type=Path, help='resources/look.xl')
    p.add_argument('stock', type=Path, help='Result directory from stock.py')
    p.add_argument('output', type=Path, help='An offline HTML file')
    p.add_argument('stills', nargs='+', type=Path, help='One or more stills.py --linear directories')
    p.add_argument('--trims', type=Path, help='Directory of saved presets, one per shot and frame')
    a = p.parse_args()
    pack(a.look, a.stock, a.output, a.stills, trims=a.trims)
