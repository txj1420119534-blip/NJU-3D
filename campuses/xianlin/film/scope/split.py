"""A moving comparison on the same time grid. Upper image is the travel render.

Re-use the matched-plate camera checks but keep the original cut numbers so
temporal accumulation resets at a shot boundary and never in its middle.
"""

import argparse
import hashlib
import json
from pathlib import Path
from fractions import Fraction
import sys
import tempfile
import subprocess as sp

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import reel
from stills import choose
from program import digest
from transfer import inspect


def settings(plan, film):
    p = plan['params']
    if not (p['fps'] == 24 and p['temporal'] and p.get('deep') and p['width'] >= 960):
        raise ValueError('Expected a temporal Scope movie at 24 fps, 960 pixels wide or larger')
    # Match the basic sample count exactly, including double-sampled shots.
    groups = {c['name']: set() for c in film['cuts']}
    # Read the cut index rather than splitting filenames. Names may contain '-'.
    end = 0
    for job in plan['jobs']:
        if job['start'] != end or job['stop'] <= end:
            raise ValueError('Missing, overlapping or empty render range')
        c = film['cuts'][film['frames'][end]['cut']]
        end = job['stop']
        if end > c['end']:
            raise ValueError('Shot boundary inside a render range')
        groups[c['name']].add(job.get('spp', p['spp']))
    if end != len(film['frames']):
        raise ValueError('Incomplete job list')
    boost = []
    for name, counts in groups.items():
        if counts == {2 * p['spp']}:
            boost.append(name)
        elif counts != {p['spp']}:
            raise ValueError('Use one sampling rate across each shot')
    return p, boost


def prepare(tour, cut, pair):
    plan = reel.read(cut / 'picture/plan.json')
    edit = cut / 'edit'
    cache = tour / 'scene/cache'
    maps = tour / 'resources'
    inputs = dict(
        manifest=edit / 'cut.json',
        movie=edit / 'cut.xl',
        maps=maps / 'layers.xl',
        grade=maps / 'look.xl',
        light=cache / 'fill.xl',
        plume=maps / 'spray.xl',
    )
    for k, v in inputs.items():
        if plan['inputs'][k] != digest(v):
            raise ValueError('Review the inputs for ' + k)
    film = reel.read(inputs['manifest'])
    frames = range(1, plan['total_frames'] + 1)
    if len(frames) != len(film['frames']):
        raise ValueError('Frame count changed')
    p, boost = settings(plan, film)
    ref, keys, motion, log = choose(tour, edit, list(frames), True)
    for row, shot in zip(ref, film['frames'], strict=True):
        row['cut'] = shot['cut']
    meta = dict(
        cuts=film['cuts'],
        frames=ref,
        fps=24,
        format='RGB24',
        aspect=film['aspect'],
        edit=digest(inputs['manifest']),
        registration=hashlib.sha256(''.join(x['registration'] for x in log).encode()).hexdigest(),
    )
    pair.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=pair) as tmp:
        tmp = Path(tmp)
        reel.write(tmp / 'travel.xl', ref, keys, motion)
        (tmp / 'travel.json').write_text(json.dumps(meta, ensure_ascii=False, allow_nan=False))
        for name in ('travel.xl', 'travel.json'):
            if (pair / name).exists():
                if digest(pair / name) != digest(tmp / name):
                    raise ValueError('Mismatched control, use a new folder')
            else:
                (tmp / name).rename(pair / name)
    print(len(frames), 'registered steps', meta['registration'], flush=True)
    return p, boost, film


def check(path, frames, width, height):
    meta = json.loads(
        sp.check_output(
            [
                'ffprobe',
                '-v',
                'error',
                '-of',
                'json',
                '-show_streams',
                '-select_streams',
                'v:0',
                '-show_entries',
                'packet=pts',
                path,
            ]
        )
    )
    (v,) = meta['streams']
    if (v['width'], v['height'], v['pix_fmt']) != (width, height, 'yuv420p') or v['color_space'] != 'bt709':
        raise ValueError('Check the split format')
    clock = Fraction(v['time_base']) * 24
    stamps = sorted(p['pts'] for p in meta['packets'])
    if len(stamps) != frames or any(t * clock != i for i, t in enumerate(stamps)):
        raise ValueError('Missing or retimed frames')


def published(cut, film, p):
    after = cut / 'publish/Scope.mp4'
    info = reel.read(cut / 'publish/release.json')
    if info['edit'] != digest(cut / 'edit/cut.json') or info['web']['sha256'] != digest(after):
        raise ValueError('Use the published movie for this edit')
    check(after, len(film['frames']), p['width'], p['height'])
    inspect(after, film, False, True)
    return after


def stack(pair, cut, film, p, dest):
    title = film.get('series', '仙林一日') + ' · 同机位动态对照'
    old = pair / 'travel.mp4'
    after = published(cut, film, p)
    w, h = p['width'], p['height']
    count = len(film['frames'])
    check(old, count, w, h)

    def mark(label):
        return (
            "drawtext=font='Noto Sans CJK SC':text='"
            + label
            + "':fontsize="
            + str(max(17, round(w * 0.016)))
            + ':box=1:boxcolor=0x081726@0.71:boxborderw=10:fontcolor=0xfaf6eb:x=31:y=30'
        )

    # A quiet 8-pixel gutter. Both trims use the full native sensor.
    graph = f'[0:v]{mark("漫游版")},pad=iw:ih+8:0:0:0x0d1215[top];[1:v]{mark("电影版")}[bottom];[top][bottom]vstack=inputs=2[out]'
    key = ','.join(str((c['start'] - 1) / 24) for c in film['cuts'])
    sp.run(
        [
            'ffmpeg',
            '-v',
            'error',
            '-xerror',
            '-nostdin',
            '-n',
            '-filter_complex_threads',
            '1',
            '-threads',
            '1',
            '-i',
            old,
            '-threads',
            '1',
            '-i',
            after,
            '-filter_complex',
            graph,
            '-map',
            '[out]',
            '-map',
            '1:a:0',
            '-map_metadata',
            '1',
            '-map_chapters',
            '1',
            '-metadata',
            'title=' + title,
            '-c:v',
            'libx264',
            '-crf',
            '15',
            '-preset',
            'medium',
            '-threads',
            '2',
            '-force_key_frames',
            key,
            '-g',
            '48',
            '-pix_fmt',
            'yuv420p',
            '-x264-params',
            'colorprim=bt709:transfer=bt709:colormatrix=bt709',
            '-c:a',
            'copy',
            '-movflags',
            '+faststart',
            dest,
        ],
        check=True,
    )
    check(dest, count, w, 2 * h + 8)
    inspect(dest, film, False, True, stacked=True)
    stamp = dict(
        before=digest(old),
        after=digest(after),
        pairs=count,
        original_stage=reel.read(pair / 'picture/plan.json')['inputs']['stage'],
        film_stage=reel.read(cut / 'picture/plan.json')['inputs']['stage'],
        registration=reel.read(pair / 'travel.json')['registration'],
        file=digest(dest),
    )
    with (dest.parent / 'check.json').open('x') as out:
        json.dump(stamp, out, indent=2)


def render_reference(a, p, boost, dest):
    maps = a.tour / 'resources'
    cache = a.tour / 'scene/cache'
    args = [
        sys.executable,
        '-I',
        HERE.parent / 'encode.py',
        cache / 'stage.xl',
        maps / 'layers.xl',
        maps / 'look.xl',
        cache / 'fill.xl',
        a.pair / 'travel.xl',
        a.pair / 'travel.json',
        a.pair / 'picture',
        '--engine',
        a.tour / 'compiler/bin/motion',
        '--plume',
        maps / 'spray.xl',
        '--dest',
        dest,
        '--threads',
        str(a.threads),
    ]
    for key in ('spp', 'width', 'height', 'chunk', 'overlap', 'fps', 'crf'):
        args += ['--' + key, str(p[key])]
    if boost:
        args += ['--double', *boost]
    sp.run(args, check=True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('tour', type=Path)
    ap.add_argument('cut', type=Path)
    ap.add_argument('pair', type=Path)
    ap.add_argument('--threads', type=int, default=4)
    ap.add_argument('--prepare-only', action='store_true')
    a = ap.parse_args()
    p, boost, film = prepare(a.tour, a.cut, a.pair)
    if a.prepare_only:
        raise SystemExit()
    if a.threads < 1:
        ap.error('Give at least one thread')
    for name in ('Compare.mp4', 'check.json'):
        if (a.pair / name).exists():
            raise FileExistsError(a.pair / name)
    published(a.cut, film, p)
    with tempfile.TemporaryDirectory(dir=a.pair) as tmp:
        root = Path(tmp)
        # Let the encoder authenticate its inputs and every reusable clip,
        # including after an interrupted mux or filter graph failure.
        render_reference(a, p, boost, root / 'travel.mp4')
        old = a.pair / 'travel.mp4'
        if old.exists():
            if digest(old) != digest(root / 'travel.mp4'):
                raise ValueError('Changed travel movie. Choose a new folder.')
        else:
            (root / 'travel.mp4').rename(old)
        stack(a.pair, a.cut, film, p, root / 'Compare.mp4')
        for name in ('Compare.mp4', 'check.json'):
            (root / name).rename(a.pair / name)
