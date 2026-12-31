"""Matched digital stills. Real 3D samples, no temporal accumulation or shutter travel.

For a comparison, use the same 1-based frame list, pixel count and sample
count in separate runs. The travel renderer keeps its own lighting, geometry
and depth treatment. The sensor pose, time and moving objects are identical.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess as sp
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import reel
from program import digest


def choose(tour, cut, frames, travel):
    origin = tour / 'edit'
    sheet = reel.read(cut / 'cut.json')
    meta = reel.read(tour / 'scene/cache/stage.json')
    if (
        sheet.get('format') != 'RGB48LE'
        or sheet['source'] != digest(origin / 'cut.xl')
        or sheet['cache'] != digest(tour / 'scene/cache/stage.json')
    ):
        raise ValueError('The Scope sheet belongs to a different tour')
    if not frames:
        frames = [round((c['start'] + c['end']) / 2) for c in sheet['cuts']]
    if len(set(frames)) != len(frames) or not 1 <= min(frames) <= max(frames) <= len(sheet['frames']):
        raise ValueError('Choose distinct frames in the film')
    base = reel.read(origin / 'cut.json')
    selected = [sheet['frames'][j - 1] for j in frames]
    ids = np.asarray([f['source'] - 1 for f in selected])
    with (origin / 'cut.xl').open('rb') as src:
        magic, n, actors = struct.unpack('<8sII', src.read(16))
        if (
            magic != b'XLreel01'
            or len(base['frames']) != n
            or actors != len(meta['actors'])
            or min(ids) < 0
            or max(ids) >= n
        ):
            raise ValueError('Invalid source frame indices')
        raw = src.read(n * 96)
        keys = np.fromfile(src, '<u4', actors)
        if sorted(meta['actors'].values()) != sorted(keys):
            raise ValueError('Unexpected cast')
        matrix = np.memmap(src, mode='r', dtype='<f4', offset=src.tell(), shape=(n, actors, 3, 4))
        poses = matrix[ids]
    with (cut / 'cut.xl').open('rb') as f:
        mark, length, members = struct.unpack('<8sII', f.read(16))
        if mark != magic or length != len(sheet['frames']) or members != actors:
            raise ValueError('Invalid Scope reel')
        cooked = f.read(length * 96)
        if not np.array_equal(np.fromfile(f, '<u4', actors), keys):
            raise ValueError('Actor order changed in Scope')
        track = np.memmap(f, mode='r', dtype='<f4', offset=f.tell(), shape=(length, actors, 3, 4))
        if not np.array_equal(poses, track[np.asarray(frames) - 1]):
            raise ValueError('Actor poses changed in Scope')
    rows = []
    log = []
    for j, (number, idx, new) in enumerate(zip(frames, ids, selected, strict=True)):
        ref = base['frames'][idx]
        if (
            reel.encode(ref, idx) != raw[96 * idx : 96 * idx + 96]
            or new['frame'] != number
            or reel.encode(new, number - 1) != cooked[(number - 1) * 96 : number * 96]
        ):
            raise ValueError('Camera metadata has changed')
        shot = sheet['cuts'][new['cut']]
        if not shot['start'] <= number <= shot['end']:
            raise ValueError('Cut index mismatch')
        v = dict(new, cut=j)
        if travel:
            for key in (
                'ev',
                'day',
                'bearing',
                'elevation',
                'mood',
                'haze',
                'skylight',
                'sky_model',
                'dormant',
                'washed',
                'damp',
                'rain',
                'aperture',
                'focus',
            ):
                v.pop(key, None)
            for key in ('ev', 'day', 'bearing', 'elevation', 'mood', 'haze'):
                if key in ref:
                    v[key] = ref[key]
        geometry = reel.encode(v, j)[:60]
        if geometry != reel.encode(new, j)[:60]:
            raise ValueError('Eye, axes or field of view have changed')
        stamp = hashlib.sha256(geometry + struct.pack('<f', v['t']) + keys.tobytes() + poses[j].tobytes())
        rows.append(v)
        log.append(dict(frame=number, shot=shot['name'], camera=v, registration=stamp.hexdigest()))
    return rows, keys.tolist(), poses, log


def negative(pipe, path, w, h):
    """Keep the very same take in pre-AgX Linear Rec.709, upper-left first."""
    raw = pipe.read(w * h * 12)
    if len(raw) != w * h * 12:
        raise EOFError('Incomplete linear tap')
    rgb = np.frombuffer(raw, '<f4').reshape(h, w, 3)
    if not np.isfinite(rgb).all() or np.max(np.abs(rgb)) > 65504:
        raise ValueError('Cannot represent negative as half float')
    # Pre-round to nearest half. FFmpeg 7.1 can truncate on direct conversion.
    planes = rgb.transpose(2, 0, 1)[[1, 2, 0]].astype('<f2').astype('<f4').tobytes()
    ff = ['ffmpeg', '-v', 'error', '-nostdin', '-n', '-threads', '1']
    pixels = ['-f', 'rawvideo', '-pix_fmt', 'gbrpf32le']
    one = ['-frames:v', '1', '-threads', '1']
    codec = ['-c:v', 'exr', '-format', 'half', '-gamma', '1', '-compression', 'zip16']
    sp.run([*ff, *pixels, '-s', f'{w}x{h}', '-i', 'pipe:0', *one, *codec, path], input=planes, check=True)
    data = sp.check_output([*ff, '-i', path, *one, *pixels, 'pipe:1'])
    if data != planes:
        raise ValueError('OpenEXR changed RGB plane values')
    return dict(
        sha256=digest(path),
        bytes=path.stat().st_size,
        space='Linear Rec.709',
        bits=16,
        min=float(rgb.min()),
        max=float(rgb.max()),
    )


def plates(a):
    if not 128 <= a.width <= 8192 or not 1 <= a.samples <= 256 or not 1 <= a.threads <= 128:
        raise ValueError('Check width (128-8192), samples (1-256) and threads (1-128)')
    root = a.tour
    cache = root / 'scene/cache'
    maps = root / 'resources'
    travel = a.mode == 'travel'
    if getattr(a, 'materials', None) and travel:
        raise ValueError('Metric finishes require the Scope renderer')
    optical = getattr(a, 'optical', False)
    if optical and travel:
        raise ValueError('Optical reconstruction requires the Scope renderer')
    if a.linear and travel:
        raise ValueError('The travel renderer cannot expose a linear negative')
    geom = cache / 'stage.xl' if travel else a.geometry
    if not geom or not geom.is_file():
        raise ValueError('Supply the high-resolution stage from macro.py')
    rows, keys, poses, log = choose(root, a.cut, a.frames, travel)
    w, h = a.width, round(a.width * 858 / 2048)
    if getattr(a, 'framing', 'scope') == '16:9':
        if w % 16:
            raise ValueError('Choose a multiple of 16 pixels for 16:9')
        # Horizontal sensor size stays at 36 mm. Expose more height on
        # the same camera without stretching the projected geometry.
        h = w // 16 * 9
    name = 'motion' if travel else 'print'
    binary = a.engine or root / 'compiler/bin' / name
    dest = a.dest
    dest.mkdir(parents=True, exist_ok=False)
    reel.write(dest / 'single.xl', rows, keys, poses)
    evidence = dict(
        mode=a.mode,
        engine=digest(binary),
        size=[w, h],
        samples=a.samples,
        edit=digest(a.cut / 'cut.json'),
        frames=log,
        stage=digest(geom),
    )
    if not travel:
        # Equal cameras alone do not guarantee equal illumination or a
        # common finishing transform. Retain only content digests.
        evidence['resources'] = {
            path.name: digest(path)
            for path in (maps / 'layers.xl', maps / 'look.xl', cache / 'fill.xl', maps / 'spray.xl')
        }
    cmd = [
        binary.resolve(),
        geom,
        maps / 'layers.xl',
        maps / 'look.xl',
        cache / 'fill.xl',
        dest / 'single.xl',
        w,
        h,
        0,
        -1,
        1,
        a.samples,
        0,
        maps / 'spray.xl',
    ]
    if a.linear:
        cmd.insert(1, '--linear')
        evidence['look'] = digest(maps / 'look.xl')
    if getattr(a, 'materials', None):
        evidence['materials'] = digest(a.materials)
        cmd[1:1] = ['--materials', a.materials]
    if optical:
        cmd.insert(1, '--optical')
        evidence['optical'] = True
    depth = 8 if travel else 16
    form = 'rgb24' if travel else 'rgb48le'
    image = 'rgb24' if travel else 'rgb48be'
    env = dict(os.environ, OMP_NUM_THREADS=str(a.threads))
    with sp.Popen(list(map(str, cmd)), stdout=sp.PIPE, env=env) as p:
        try:
            for item in log:
                data = p.stdout.read(w * h * 3 * (depth // 8))
                if len(data) != w * h * 3 * (depth // 8):
                    raise EOFError('Incomplete RGB buffer')
                out = dest / f'{item["frame"]:06d}.png'
                sp.run(
                    [
                        'ffmpeg',
                        '-loglevel',
                        'error',
                        '-nostdin',
                        '-n',
                        '-threads',
                        '1',
                        '-f',
                        'rawvideo',
                        '-pix_fmt',
                        form,
                        '-s',
                        f'{w}x{h}',
                        '-i',
                        'pipe:0',
                        '-frames:v',
                        '1',
                        '-threads',
                        '1',
                        '-pix_fmt',
                        image,
                        '-compression_level',
                        '5',
                        out,
                    ],
                    input=data,
                    check=True,
                )
                with out.open('rb') as png:
                    header = png.read(26)
                if header[12:16] != b'IHDR' or struct.unpack('>IIBB', header[16:]) != (w, h, depth, 2):
                    raise ValueError('PNG precision or aspect changed')
                item.update(sha256=digest(out), bytes=out.stat().st_size, bits=depth)
                if a.linear:
                    item['negative'] = negative(p.stdout, out.with_suffix('.exr'), w, h)
                print(item['frame'], item['shot'], out, flush=True)
            if p.stdout.read(1) or p.wait():
                raise RuntimeError('Unexpected data or renderer failure')
        finally:
            if p.poll() is None:
                p.terminate()
    with (dest / 'stills.json').open('x', encoding='utf8') as stream:
        json.dump(evidence, stream, ensure_ascii=False, indent=2)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('tour', 'cut', 'dest'):
        parser.add_argument(arg, type=Path)
    parser.add_argument('--engine', type=Path)
    parser.add_argument('--geometry', type=Path)
    parser.add_argument('--materials', type=Path, help='Optional metric surface bank for Scope')
    parser.add_argument('--mode', choices=['travel', 'scope'], default='scope')
    parser.add_argument('--width', type=int, default=1536)
    parser.add_argument('--optical', action='store_true', help='Use quadratic reconstruction before grading')
    parser.add_argument('--framing', choices=['scope', '16:9'], default='scope')
    parser.add_argument('--samples', type=int, default=12)
    parser.add_argument('--threads', type=int, default=4)
    parser.add_argument('--frames', type=int, nargs='+')
    parser.add_argument('--linear', action='store_true', help='Also save the pre-display half-float EXR')
    plates(parser.parse_args())
