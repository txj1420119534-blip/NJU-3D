"""Render a fixed-camera light study from an existing Xianlin tour preparation."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import solar
import reel

VIEWS = ('Inscription', 'L10', 'L23H', 'Gym2025')


def inputs(movie):
    for name in ('compiler', 'resources', 'scene', 'edit'):
        if not (movie / (name + '.ok')).is_file():
            raise ValueError('Prepare the campus film first')
    return [
        movie / name
        for name in (
            'compiler/bin/motion',
            'scene/cache/stage.xl',
            'resources/layers.xl',
            'resources/look.xl',
            'scene/cache/fill.xl',
        )
    ]


def prepare(args):
    cams = reel.read(HERE.parents[1] / 'campus/views.json')
    step = args.interval
    dates = []
    for date in solar.DATES:
        marks = solar.daylight(date, step)
        if args.proof:
            marks = [i for i in marks if i['minute'] in (480, 720, 960)]
        dates.append(dict(date=date, marks=marks))
    frames = []
    settings = {}
    for view in VIEWS:
        src = cams[view]
        settings[view] = {
            k: src[k] for k in ('eye', 'aim', 'lens', 'shift', 'roll_rad', 'aspect') if k in src
        }
        for day in dates:
            for mark in day['marks']:
                el = mark['elevation']
                # Astronomical sun geometry. HDR colour, haze and exposure are
                # a repeatable art direction, not observations of these days.
                colour = max(0, 1 - (el - 18) / 19) if el >= 18 else 1 + min(1, (18 - el) / 13)
                ev = 0.30 + 0.24 * max(0, (17 - el) / 14)
                frames.append(
                    dict(
                        settings[view],
                        view=view,
                        day=colour,
                        bearing=mark['bearing'],
                        elevation=el,
                        ev=ev,
                        t=2.0,
                        date=day['date'],
                        minute=mark['minute'],
                    )
                )
    w = args.width
    return dict(
        width=w,
        height=w * 9 // 16,
        spp=args.samples,
        proof=args.proof,
        interval=step,
        grid=solar.GRID,
        lat=solar.LAT,
        lon=solar.LON,
        dates=dates,
        cameras=settings,
        frames=frames,
    )


def sha(file):
    h = sha256()
    with file.open('rb') as f:
        while buf := f.read(4 << 20):
            h.update(buf)
    return h.hexdigest()


def valid(root, i, w, h):
    path = root / f'{i:03}.webp'
    if not path.exists():
        return False
    if sha(path) != path.with_suffix('.sha256').read_text().strip():
        raise ValueError('Changed frame ' + str(i))
    with Image.open(path) as im:
        if im.size != (w, h) or im.format != 'WEBP':
            raise ValueError('Frame format')
        im.load()
    return True


def render(args):
    files = inputs(args.movie)
    spec = prepare(args)
    spec['sha256'] = {
        p.name: sha(p)
        for p in files
        + [Path(reel.__file__), Path(__file__), HERE / 'solar.py', HERE.parents[1] / 'campus/views.json']
    }
    root = args.folder
    w, h = spec['width'], spec['height']
    total = len(spec['frames'])
    plan = root / 'plan.json'
    path = root / 'sun.xl'
    if plan.exists():
        if (
            not path.is_file()
            or spec != reel.read(plan)
            or sha(path) != path.with_suffix('.sha256').read_text().strip()
        ):
            raise ValueError('Different tour, sampling or lighting. Start a separate study.')
    else:
        root.mkdir(parents=True)
        reel.write(path, spec['frames'])
        path.with_suffix('.sha256').write_text(sha(path) + '\n')
        plan.write_text(json.dumps(spec, ensure_ascii=False, indent=1))
    start = next((i for i in range(total) if not valid(root, i, w, h)), total)
    if start == total:
        print('Complete', total)
        return
    stop = min(start + args.limit, total) if args.limit else total
    command = [*files, path, str(w), str(h), str(start), str(stop), '1', str(args.samples), '0']
    begin = time.monotonic()
    with subprocess.Popen(
        command, stdout=subprocess.PIPE, env=dict(os.environ, OMP_NUM_THREADS=str(args.threads))
    ) as engine:
        try:
            for i in range(start, stop):
                buf = engine.stdout.read(w * h * 3)
                if len(buf) != w * h * 3:
                    raise RuntimeError('Short image ' + str(i))
                src = Image.frombytes('RGB', (w, h), buf)
                path = root / f'{i:03}.webp'
                temp = path.with_suffix('.part')
                src.save(temp, 'WEBP', quality=92, method=4)
                if path.exists():
                    raise FileExistsError(path)
                path.with_suffix('.sha256').write_text(sha(temp) + '\n')
                temp.rename(path)
                if not valid(root, i, w, h):
                    raise RuntimeError('Missing image')
                if i % 6 == 0 or i + 1 == stop:
                    print(
                        'frame',
                        i + 1,
                        'of',
                        total,
                        spec['frames'][i]['view'],
                        round(time.monotonic() - begin, 1),
                        flush=True,
                    )
            if engine.stdout.read(1) or engine.wait() != 0:
                raise RuntimeError('Unexpected renderer termination')
        finally:
            if engine.poll() is None:
                engine.terminate()


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('movie', type=Path)
    p.add_argument('folder', type=Path)
    p.add_argument('--width', type=int, default=1152)
    p.add_argument('--samples', type=int, choices=(1, 2, 4, 8, 16), default=4)
    p.add_argument('--threads', type=int, default=2)
    p.add_argument('--interval', type=int, choices=(15, 30, 60), default=30)
    p.add_argument('--proof', action='store_true', help='Three solar angles for each camera and date')
    p.add_argument('--limit', type=int, help='Maximum additional images for this invocation')
    a = p.parse_args()
    if a.threads < 1 or a.width % 16 or not 256 <= a.width <= 4096 or (a.limit and a.limit < 1):
        p.error('Use positive counts and a supported width divisible by 16')
    render(a)
