"""Ray trace all directions at selected film and survey stations.

Only reads a *finished* tour preparation. The stations can be rendered in
any number of passes with the same inputs. Each file is decoded and hashed
before its receipt is published. Camera numbers are one-based.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import time

import numpy as np
from PIL import Image, features

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import reel


def digest(src):
    with src.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write_new(dst, data):
    with dst.open('x', encoding='utf8') as stream:
        json.dump(data, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write('\n')


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def environment(movie):
    if not (movie / 'edit.ok').is_file():
        raise ValueError('Use a checked tour preparation')
    stage = movie / 'scene/cache'
    tex = movie / 'resources'
    return [stage / 'stage.xl', tex / 'layers.xl', tex / 'look.xl', stage / 'fill.xl', tex / 'spray.xl']


def camera_bank(base, assembly):
    """Apply the same registration as studio.py and cinema.py exactly once."""
    cams = read(base)
    if assembly is not None:
        sys.path.insert(0, str(HERE.parents[1] / 'campus'))
        import alignment

        district = assembly / 'landscape'
        table = read(district / 'grid/pads.json')
        if tuple(table.get('library_shift_m', ())) != alignment.OFFSET:
            raise ValueError('Mismatched Du Xia placement')
        library = alignment.metadata(read(assembly / 'buildings/library/library.json'))
        views = [{'du_' + k: v for k, v in library['cameras'].items()}]
        views[0].get('du_dusk', {}).update(mood='dusk')
        views.extend(
            read(district / name)
            for name in [
                'garden/cameras.json',
                'residence/cameras.json',
                'east/cameras.json',
                'registered.json',
                'avenue/cameras.json',
                'south/view.json',
            ]
        )
        for batch in views:
            shared = set(cams) & set(batch)
            if shared:
                raise ValueError('Two sources for ' + str(sorted(shared)))
            cams.update(batch)
    return cams


def select_frames(source, view_file, itinerary, assembly=None):
    cinema = read(source / 'edit/cut.json')
    frames = cinema['frames']
    cameras = camera_bank(view_file, assembly)
    binary = source / 'edit/cut.xl'
    # Retain the exact world matrices for cars, rolling stock, and people.
    with binary.open('rb') as tape:
        magic, n, m = struct.unpack('<8sII', tape.read(16))
        if magic != b'XLreel01' or n != len(frames) or m > 5000 or n * m > 18000000:
            raise ValueError('Unexpected tour')
        tape.seek(n * 96, 1)
        ids = np.fromfile(tape, dtype='<u4', count=m).tolist()
        origin = tape.tell()
        if len(ids) != m or binary.stat().st_size != origin + n * m * 48:
            raise ValueError('Incomplete actor data')
        entries, shots, world = [], [], []
        for district, group in itinerary.items():
            for row in group:
                position, name, description = row[:3]
                options = row[3].copy() if len(row) > 3 else {}
                named = isinstance(position, str)
                number = 0 if named else position - 1
                if not (0 <= number < n):
                    raise ValueError('Unknown frame ' + str(position))
                if named and position not in cameras:
                    raise ValueError(f'Missing {position}, check --assembly and --views')
                shot = (cameras[position] if named else frames[number]).copy()
                if named:
                    shot.update(actors=False, t=0.0)
                else:
                    if shot.get('frame') != position:
                        raise ValueError('Movie frame numbering changed')
                # A nearby branch can cover the back half of a sphere even
                # when the planar photograph has an unobstructed view. Keep
                # the calibrated camera and the film intact. Offsets refer
                # only to the named panorama, in the campus grid.
                if 'offset_m' in options:
                    delta = np.asarray(options.pop('offset_m'), dtype=float)
                    if not named or delta.shape != (3,) or not np.isfinite(delta).all():
                        raise ValueError('A three-axis offset requires a named view')
                    shot['eye'] = (np.asarray(shot['eye']) + delta).tolist()
                    aim = np.subtract(shot['aim'], shot['eye'])
                    if np.linalg.norm(aim[:2]) < 0.01:
                        raise ValueError('The shifted view needs a horizontal direction')
                shot['aperture'] = 0.0
                vector = np.subtract(shot['aim'], shot['eye'])
                yaw = math.degrees(math.atan2(vector[0], vector[1]))
                pitch = math.degrees(math.atan2(vector[2], np.linalg.norm(vector[:2])))
                settings = dict(yaw=yaw, pitch=pitch, fov=80.0)
                for key in settings:
                    settings[key] = round(options.pop(key, settings[key]), 4)
                if set(options) - {'ev', 'haze', 'indoor'}:
                    raise ValueError('Unknown stop options ' + str(options))
                shot.update(options)
                shots.append(shot)
                tape.seek(origin + number * m * 48)
                world.append(np.fromfile(tape, dtype='<f4', count=m * 12).reshape(m, 3, 4))
                entries.append(
                    dict(
                        number=len(entries) + 1,
                        district=district,
                        name=name,
                        description=description,
                        source=position,
                        camera=position if named else cinema['cuts'][shot['cut']]['name'],
                        eye=np.round(shot['eye'], 4).tolist(),
                        **settings,
                    )
                )
    if len({s['name'] for s in entries}) != len(entries):
        raise ValueError('Nonunique station names')
    return entries, shots, ids, world


def prepare(args):
    root = args.folder
    inputs = environment(args.movie)
    points, views, ids, poses = select_frames(args.movie, args.views, read(args.stops), args.assembly)
    files = [*inputs, args.engine, args.movie / 'edit/cut.xl']
    fingerprint = dict(
        sha256={f.name: digest(f) for f in files},
        images=[reel.encode(f, i).hex() for i, f in enumerate(views)],
        sources=[p['source'] for p in points],
        width=args.width,
        spp=args.spp,
        quality=args.quality,
        version=1,
    )
    camera = root / 'views.xl'
    plan = root / 'plan.json'
    if plan.exists():
        saved = read(plan)
        if saved != dict(fingerprint, reel=digest(camera)):
            raise ValueError('Use a fresh destination for different rendering inputs')
        if read(root / 'stations.json') != points:
            raise ValueError('The stop list changed')
    else:
        root.mkdir(parents=True, exist_ok=False)
        reel.write(camera, views, ids, poses)
        write_new(root / 'stations.json', points)
        write_new(plan, dict(fingerprint, reel=digest(camera)))
    return inputs, camera, points


def verified(folder, index):
    name = f'{index:03d}'
    info = folder / (name + '.json')
    if not info.is_file():
        return False
    image = folder / (name + '.webp')
    meta = read(info)
    if meta['number'] != index or meta['hash'] != digest(image):
        raise ValueError('Changed panorama ' + name)
    return True


def texture(folder, number, dim, data, quality):
    out = folder / f'{number:03d}.webp'
    temp = out.with_suffix('.part.webp')
    if out.exists():
        # An interruption may leave an installed picture without a receipt.
        out.rename(folder / f'{number:03d}.unconfirmed-{time.time_ns()}.webp')
    if temp.exists():
        temp.rename(folder / f'{number:03d}.partial-{time.time_ns()}.webp')
    with Image.frombytes('RGB', dim, data) as image:
        image.save(temp, quality=quality, method=4)
    with Image.open(temp) as check:
        check.load()
        if check.size != dim or check.mode != 'RGB':
            raise ValueError('Invalid frame')
    temp.rename(out)
    return out


def trace(args):
    if not features.check('webp'):
        raise RuntimeError('This Pillow build lacks WebP')
    sources, camera, stops = prepare(args)
    requested = args.select or list(range(1, len(stops) + 1))
    if len(requested) != len(set(requested)) or not set(requested) <= set(range(1, len(stops) + 1)):
        raise ValueError('Select distinct one-based station numbers')
    jobs = [i for i in requested if not verified(args.folder, i)]
    if not jobs:
        print(f'All {len(requested)} requested stations verified')
        return
    begin = time.monotonic()
    cmd = [args.engine, *sources, camera, str(args.width), str(args.spp), *(str(i - 1) for i in jobs)]
    dim = (args.width, args.width // 2)
    size = 3 * dim[0] * dim[1]
    env = dict(os.environ, OMP_NUM_THREADS=str(args.threads))
    # Streetlights are indexed lazily at the first low-light stop, which may
    # follow several daylight stops or start a resumed run. Only that exact
    # diagnostic can precede a receipt. Never skip an unexpected line.
    with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env) as proc:
        try:
            first = proc.stderr.readline().decode()
            if not first.startswith('Embree loaded '):
                raise RuntimeError(first)
            print(first.strip(), flush=True)
            for number in jobs:
                raw = proc.stdout.read(size)
                line = proc.stderr.readline().decode().strip()
                if re.fullmatch(r'Outdoor lamps: [0-9]+ heads in [0-9]+ x [0-9]+ bins', line):
                    print(line, flush=True)
                    line = proc.stderr.readline().decode().strip()
                match = re.fullmatch(r'nearest ([\d.]+) nadir ([\d.]+) index (\d+) seconds ([\d.]+)', line)
                if len(raw) != size or not match or int(match[3]) != number - 1:
                    raise RuntimeError(f'Failed at {number} ' + line)
                path = texture(args.folder, number, dim, raw, args.quality)
                del raw
                data = dict(
                    number=number,
                    hash=digest(path),
                    bytes=path.stat().st_size,
                    nearest_m=float(match[1]),
                    nadir_m=float(match[2]),
                    seconds=float(match[4]),
                )
                write_new(path.with_suffix('.json'), data)
                print(
                    f'{number:03d} {stops[number - 1]["name"]} {line} elapsed {time.monotonic() - begin:.1f}',
                    flush=True,
                )
            if proc.stdout.read(1) or proc.wait() != 0:
                raise RuntimeError('Unexpected renderer output or status')
        except BaseException:
            if proc.poll() is None:
                proc.kill()
            raise


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('movie', type=Path)
    cli.add_argument('folder', type=Path)
    cli.add_argument('--engine', type=Path, required=True)
    cli.add_argument('--stops', type=Path, default=HERE / 'stops.json')
    cli.add_argument(
        '--assembly', type=Path, help='Matching campus build, including the local camera tables'
    )
    cli.add_argument('--views', type=Path, default=HERE.parents[1] / 'campus/views.json')
    cli.add_argument('--select', nargs='+', type=int)
    cli.add_argument('--width', type=int, default=6144)
    cli.add_argument('--spp', type=int, default=6)
    cli.add_argument('--threads', type=int, default=4)
    cli.add_argument('--quality', type=int, default=91)
    options = cli.parse_args()
    if not (
        1 <= options.quality <= 100
        and 256 <= options.width <= 8192
        and not options.width % 16
        and 1 <= options.spp <= 128
        and 1 <= options.threads <= 256
    ):
        cli.error('Check quality, width, sampling and thread limits')
    trace(options)
