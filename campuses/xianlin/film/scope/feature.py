"""Assemble 雨过仙林 from four 10-bit editions or re-expose the same 31 shots in 3D."""

import argparse
import json
from pathlib import Path
import subprocess as sp
import sys

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import kinetic
import overture
import program
import stills
from program import digest
from transfer import inspect, publish
from fidelity import compare

# A roll letter, a shot, and optionally a shorter out point. Use Magic
# from the single continuous dolly. Other editions also have a Magic.
REELS = ('sequence', 'after', 'rain', 'sunset')
EDIT = (
    'A Sunrise',
    'A Stroke',
    'A Gate',
    'A Morning',
    'A Axis',
    'A Steel',
    'A Letter 84',
    'A Shelves',
    'B Blackboard',
    'B Atrium',
    'B Sishan',
    'B Theatre',
    'B Terra',
    'A Planet',
    'B Crane',
    'A Song',
    'B Reed',
    'B Window',
    'C Sign',
    'C Curb',
    'C Pavilion',
    'C Rainwater',
    'C Amber',
    'A Canal',
    'D Magic',
    'A Water',
    'B Canteen',
    'B Home',
    'B Await',
    'B Cab',
    'A Quiet',
)
FPS = 24
W, H = 2048, 858


def read(path):
    return json.loads(path.read_bytes())


def write(path, data):
    with path.open('x', encoding='utf-8') as out:
        json.dump(data, out, ensure_ascii=False, allow_nan=False, separators=(',', ':'))


def plan(sources):
    docs = {}
    for roll, kind in zip('ABCD', REELS, strict=True):
        source = sources[roll] / 'edit/cut.json'
        data = read(source)
        expected = HERE / (kind + '.json')
        if data['plan'] != digest(expected) or data['fps'] != FPS or data['format'] != 'RGB48LE':
            raise ValueError(f'Expected {kind} cut on {roll}')
        # The source clock drives rain, character motion and sound.
        a = 0
        for i, (c, shot) in enumerate(zip(data['cuts'], read(expected), strict=True)):
            b = a + shot['frames']
            if (c['start'], c['end'], c['name']) != (a + 1, b, shot['name']) or any(
                (f['source'], f['cut'], f['frame']) != (shot['first'] + j, i, a + j + 1)
                for j, f in enumerate(data['frames'][a:b])
            ):
                raise ValueError('Unexpected picture cues on ' + roll)
            a = b
        if a != len(data['frames']):
            raise ValueError('Incomplete cut ' + roll)
        docs[roll] = data
    if len({(d['cache'], d['source']) for d in docs.values()}) != 1:
        raise ValueError('Use cuts from a single campus build')
    cuts = []
    frames = []
    for j, spec in enumerate(EDIT):
        reel, name, *out = spec.split()
        (part,) = [s for s in docs[reel]['cuts'] if s['name'] == name]
        a, b = part['start'] - 1, part['end']
        n = int(out[0]) if out else b - a
        if not 0 < n <= b - a:
            raise ValueError('Invalid trim at ' + name)
        cuts.append(dict(name=name, start=len(frames) + 1, end=len(frames) + n, reel=reel, first=a + 1))
        for f in docs[reel]['frames'][a : a + n]:
            frames.append(dict(f, cut=j, frame=len(frames) + 1))
    if len(frames) != 90 * FPS or len(set(c['name'] for c in cuts)) != len(cuts):
        raise ValueError('Review feature length or chapter names')
    links = {r: digest(root / 'edit/cut.json') for r, root in sources.items()}
    return dict(
        series='雨过仙林', cuts=cuts, frames=frames, links=links, format='RGB48LE', fps=FPS, aspect=[W, H]
    )


def camera_negative(tour, sources, sheet, target):
    """Splice verified cameras and world transforms, not colour-graded footage."""
    base = read(tour / 'edit/cut.json')
    source = digest(tour / 'edit/cut.xl')
    cache = digest(tour / 'scene/cache/stage.json')
    cast = None
    poses = {}
    for roll, kind in zip('ABCD', REELS, strict=True):
        root = sources[roll] / 'edit'
        raw = read(root / 'cut.json')
        # Re-evaluate the full original dolly, even for a short in/out range.
        # Trimming a shot before computing focus or track changes the lens path.
        spec = read(HERE / (kind + '.json'))
        cuts, frames, _ = program.programme(base, spec)
        if (
            raw['frames'] != frames
            or raw['cuts'] != cuts
            or digest(root / 'cut.json') != sheet['links'][roll]
        ):
            raise ValueError('Changed lens path on ' + roll)
        _, keys, motion, _ = stills.choose(tour, root, list(range(1, 1 + len(frames))), False)
        if cast is not None and cast != keys:
            raise ValueError('Different actor order on ' + roll)
        cast = keys
        poses[roll] = motion

    blocks = []
    for shot in sheet['cuts']:
        first = shot['first'] - 1
        length = shot['end'] - shot['start'] + 1
        blocks.append(poses[shot['reel']][first : first + length])
    target.mkdir()
    program.reel.write(target / 'cut.xl', sheet['frames'], cast, np.concatenate(blocks))
    write(target / 'cut.json', dict(sheet, source=source, cache=cache, sensor_mm=36))
    # Check the spliced file as a fresh camera roll against the original tour,
    # including shot indices, time, weather flags and each actor's 3x4 matrix.
    stills.choose(tour, target, list(range(1, 1 + len(sheet['frames']))), False)


def prepare(dest, sources, tour=None):
    sheet = plan(sources)
    dest.mkdir(exist_ok=False)
    write(dest / 'cut.json', sheet)
    if tour is not None:
        camera_negative(tour, sources, sheet, dest / 'edit')
    overture.record(sheet, dest / 'mix.wav')
    sp.run(
        [sys.executable, '-I', HERE.parent / 'normalize.py', dest / 'mix.wav', dest / 'master.wav'],
        check=True,
    )
    sp.run(
        [
            'ffmpeg',
            '-nostdin',
            '-v',
            'error',
            '-xerror',
            '-n',
            '-i',
            dest / 'master.wav',
            '-c:a',
            'flac',
            '-compression_level',
            '8',
            dest / 'music.flac',
        ],
        check=True,
    )
    write(dest / 'audio.json', {f: digest(dest / f) for f in ('cut.json', 'music.flac', 'master.wav')})


def sources_for_print(paths, sheet):
    pictures = {}
    manifests = {}
    for name, path in paths.items():
        movie = path / 'publish/Scope-10.mp4'
        record = read(movie.with_name('release.json'))
        doc = read(path / 'edit/cut.json')
        if record['edit'] != sheet['links'][name] or inspect(movie, doc, True, True) != record['master']:
            raise ValueError('Wrong master on reel ' + name)
        if record['master']['width'] < W:
            raise ValueError('No upscaling. Render at least 2048 pixels wide')
        pictures[name] = movie
        manifests[name] = record['master']
    return pictures, manifests


def strength(shot):
    # Water drops and fast moving axles do not track a rigid surface. Let
    # the in-camera exposure stand. Magic uses oversampling on the input.
    if shot in ('Magic', 'Water', 'Cab', 'Await', 'Sign', 'Curb', 'Pavilion', 'Rainwater', 'Amber'):
        return 0.0
    return 0.78


def take(path, c, amount, size=(W, H)):
    width, height = size
    count = c['end'] - c['start'] + 1
    # All source shots start at a checked keyframe. Seek half a frame
    # early to avoid rounding the fractional timestamp up to the next PTS.
    source_time = max(0, c['first'] - 1.5) / FPS
    cmd = [
        'ffmpeg',
        '-nostdin',
        '-v',
        'error',
        '-xerror',
        '-ss',
        str(source_time),
        '-threads',
        '1',
        '-i',
        path,
        '-map',
        '0:v:0',
        '-filter_threads',
        '1',
        '-vf',
        f'zscale=w={width}:h={height}:filter=spline36',
        '-frames:v',
        str(count),
        '-pix_fmt',
        'yuv420p10le',
        '-threads',
        '1',
        '-fps_mode',
        'passthrough',
        '-f',
        'rawvideo',
        'pipe:1',
    ]
    with sp.Popen(cmd, stdout=sp.PIPE) as reader:
        try:
            yield from kinetic.process(reader.stdout, width, height, count, amount)
            if reader.stdout.read(1) or reader.wait():
                raise ValueError('Unexpected end of shot ' + c['name'])
        finally:
            reader.stdout.close()
            if reader.poll() is None:
                reader.terminate()


def expose(rolls, sheet, master, out):
    # Preserve cadence and the limited range BT.709 signal. The source
    # pieces are already developed for display.
    # Tag the raw pipe on input as well as output. Otherwise FFmpeg may
    # infer another YUV matrix and convert already-developed pixel values.
    width, height = sheet['aspect']
    levels = [
        '-colorspace',
        'bt709',
        '-color_trc',
        'bt709',
        '-color_primaries',
        'bt709',
        '-color_range',
        'tv',
    ]
    beats = ','.join(str((c['start'] - 1) / FPS) for c in sheet['cuts'])
    cmd = [
        'ffmpeg',
        '-nostdin',
        '-n',
        '-v',
        'error',
        '-xerror',
        '-threads',
        '1',
        '-f',
        'rawvideo',
        '-pix_fmt',
        'yuv420p10le',
        '-s',
        f'{width}x{height}',
        '-framerate',
        str(FPS),
        *levels,
        '-i',
        'pipe:0',
        '-i',
        master,
        '-map',
        '0:v:0',
        '-map',
        '1:a:0',
        '-c:a',
        'aac',
        '-b:a',
        '256k',
        '-c:v',
        'libx264',
        '-crf',
        '13',
        '-threads',
        '2',
        '-preset',
        'slow',
        '-g',
        '48',
        '-force_key_frames',
        beats,
        '-x264-params',
        'colorprim=bt709:transfer=bt709:colormatrix=bt709',
        *levels,
        '-movflags',
        '+faststart',
        out,
    ]
    cv2.setNumThreads(1)
    with sp.Popen(cmd, stdin=sp.PIPE) as sink:
        try:
            for c in sheet['cuts']:
                print(c['name'], c['start'], c['end'], flush=True)
                for frame in take(rolls[c['reel']], c, strength(c['name']), sheet['aspect']):
                    sink.stdin.write(frame)
        finally:
            sink.stdin.close()
        if sink.wait():
            raise ValueError('Feature encoder failed')


def print_film(dest, paths):
    edit = dest / 'cut.json'
    sheet = plan(paths)
    pcm = dest / 'master.wav'
    if sheet != read(edit) or read(dest / 'audio.json') != {
        f: digest(dest / f) for f in ('cut.json', 'music.flac', 'master.wav')
    }:
        raise ValueError('Changed edit or soundtrack')
    pictures, manifests = sources_for_print(paths, sheet)
    write(
        dest / 'sources.json',
        dict(inputs=manifests, filter={c['name']: strength(c['name']) for c in sheet['cuts']}),
    )
    film = dest / 'Picture.mp4'
    expose(pictures, sheet, pcm, film)
    publish(edit, film, dest / 'publish', 15)
    write(dest / 'metrics.json', compare(edit, dest / 'publish'))
    sp.run(
        [
            sys.executable,
            '-I',
            HERE.parent / 'screen.py',
            dest / 'publish/Scope.mp4',
            edit,
            dest / 'screen',
            '--stride',
            '24',
        ],
        check=True,
    )


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode', choices=('prepare', 'print'))
    for key in ('dest', *REELS):
        p.add_argument(key, type=Path)
    p.add_argument('--tour', type=Path, help='Also build a 3D camera roll for material and lighting work')
    args = p.parse_args()
    if args.tour and args.mode != 'prepare':
        p.error('Use --tour when preparing the feature')
    src = {r: getattr(args, k) for r, k in zip('ABCD', REELS, strict=True)}
    if args.mode == 'prepare':
        prepare(args.dest, src, args.tour)
    else:
        print_film(args.dest, src)
