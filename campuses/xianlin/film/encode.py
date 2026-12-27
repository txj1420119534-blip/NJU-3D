"""Interruptible CPU film render. Each range carries an input fingerprint.

    python3 encode.py cache/stage.xl layers.xl look.xl cache/fill.xl reel.xl reel.json \
        work --engine bin/motion --plume spray.xl --sound path/to/mix.wav
"""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import resource
import shutil
import subprocess as sp
import time

VERSION = 1


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def save(path, value):
    t = path.with_suffix(path.suffix + '.partial')
    t.write_text(json.dumps(value, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    t.replace(path)


def utc():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def probe(path, settings, n):
    meta = json.loads(sp.check_output([
        'ffprobe', '-hide_banner', '-v', 'error', '-select_streams', 'v:0',
        '-count_frames', '-show_streams', '-of', 'json', str(path)
    ]))
    track = meta['streams'][0]
    expected = [settings.width, settings.height, n, 'h264', 'yuv420p', str(settings.fps)+'/1']
    actual = [track['width'], track['height'], int(track['nb_read_frames']),
              track['codec_name'], track['pix_fmt'], track['avg_frame_rate']]
    if actual != expected:
        raise RuntimeError(f'{path}: {actual} != {expected}')
    return actual


def cpu():
    v = resource.getrusage(resource.RUSAGE_CHILDREN)
    return v.ru_utime + v.ru_stime


def encode(a, job, folder):
    n = job['stop'] - job['start']
    warm = job['start'] - job['render_from']
    name = job['file']
    clip = folder / name
    receipt = clip.with_suffix('.json')
    if receipt.exists() and clip.exists():
        report = json.loads(receipt.read_text())
        if report['hash'] != digest(clip):
            raise RuntimeError(f'Clip changed. Inspect and move it before retrying: {clip}')
        print(f'Checked {name} ({n})', flush=True)
        return
    if shutil.disk_usage(folder).free < 768*1024**2:
        raise OSError('Leave at least 768 MiB free for rendering')
    part = folder / ('partial-'+name)
    render = [str(a.engine.resolve()), str(a.stage), str(a.maps), str(a.grade), str(a.light), str(a.movie),
              str(a.width), str(a.height), str(job['render_from']), str(job['stop']),
              '1', str(job.get('spp', a.spp)), str(int(a.temporal))]
    if a.plume:
        render.append(str(a.plume))
    # Convert full-range AgX display RGB to limited-range BT.709 once.
    video = ['ffmpeg', '-hide_banner', '-nostdin', '-v', 'warning', '-y', '-f', 'rawvideo',
             '-pix_fmt', 'rgb24', '-video_size', f'{a.width}x{a.height}', '-framerate', str(a.fps),
             '-i', 'pipe:0', '-vf', f'trim=start_frame={warm},setpts=PTS-STARTPTS,'
             'scale=out_color_matrix=bt709:in_range=full:out_range=limited:flags=lanczos+accurate_rnd,format=yuv420p',
             '-an', '-fps_mode', 'cfr', '-r', str(a.fps), '-c:v', 'libx264', '-crf', str(a.crf), '-preset', 'medium', '-threads', '2',
             '-g', str(a.fps*2), '-colorspace', 'bt709', '-color_trc', 'bt709', '-color_primaries', 'bt709',
             '-movflags', '+faststart', str(part)]
    start = time.monotonic()
    used = cpu()
    print(f'{utc()} render {name} frame {job["start"]+1} to {job["stop"]} + {warm}', flush=True)
    with clip.with_suffix('.log').open('ab', buffering=0) as f:
        with sp.Popen(render, stdout=sp.PIPE, stderr=f, env=dict(os.environ, OMP_NUM_THREADS=str(a.threads))) as proc:
            try:
                with sp.Popen(video, stdin=proc.stdout, stderr=f) as enc:
                    proc.stdout.close()
                    e = enc.wait()
                ret = proc.wait()
                if ret or e:
                    raise RuntimeError(f'{name}: renderer={ret} encoder={e}')
            finally:
                if proc.poll() is None:
                    proc.terminate()
    fmt = probe(part, a, n)
    wall = time.monotonic()-start
    report = dict(**job, hash=digest(part), format=fmt, finished=utc(),
                  bytes=part.stat().st_size, seconds=wall,
                  child_cpu_seconds=cpu()-used)
    part.replace(clip)
    save(receipt, report)
    print(f'{utc()} verified {name} in {wall:.2f}s ({wall/n:.3f}s/frame)', flush=True)


def ranges(cuts, chunk, overlap):
    stop = 0
    for i, section in enumerate(cuts):
        first = int(section['start'])-1
        last = int(section['end'])
        if stop != first or last <= first:
            raise ValueError(f'Cuts are not contiguous at {first}')
        label = re.sub('[^a-zA-Z0-9_-]', '', section['name'])
        for j, start in enumerate(range(first, last, chunk)):
            stop = min(start+chunk, last)
            yield dict(file=f'{i:03d}-{label}-{j:03d}.mp4', start=start, stop=stop,
                       render_from=max(first, start-overlap))


def extra_samples(jobs, manifest, options, rate, base):
    """Increase spatial sampling for the finest patterns, at clip boundaries.

    A duration covers complete chunks starting before that offset. Keeping it
    in the job plan guarantees that a changed selection cannot reuse footage.
    """
    by_name = {c['name']: c for c in manifest['cuts']}
    for item in options:
        name, sep, seconds = item.partition('=')
        if name not in by_name:
            raise ValueError('Unknown shot '+name)
        cut = by_name[name]
        start = cut['start'] - 1
        end = start + round(float(seconds)*rate) if sep else cut['end']
        if not start < end <= cut['end']:
            raise ValueError('Invalid shot duration '+item)
        for job in jobs:
            if start <= job['start'] < end:
                job['spp'] = base*2


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ('stage','maps','grade','light','movie','manifest','work'):
        p.add_argument(arg, type=Path)
    p.add_argument('--engine', type=Path, required=True)
    p.add_argument('--plume',type=Path)
    p.add_argument('--sound',type=Path)
    p.add_argument('--dest',type=Path)
    for name, default in dict(width=1920, height=1080, spp=2, crf=15, threads=4, chunk=192,
                              overlap=16, fps=24).items():
        p.add_argument('--'+name, type=int, default=default)
    p.add_argument('--temporal', action=argparse.BooleanOptionalAction, default=True)
    p.add_argument('--double', nargs='+', default=[], metavar='SHOT[=SECONDS]',
                   help='Use twice the samples on selected shots or on their first chunks')
    p.add_argument('--select', type=int, nargs='+', help='Only render these zero-based job indices')
    a = p.parse_args()
    if a.chunk<=0 or a.spp<=0 or a.width%2 or a.height%2 or min(a.threads,a.width,a.height)<=0 or a.overlap<0:
        p.error('Invalid render parameters')
    manifest = json.loads(a.manifest.read_text())
    jobs = list(ranges(manifest['cuts'],a.chunk,a.overlap if a.temporal else 0))
    extra_samples(jobs, manifest, a.double, a.fps, a.spp)
    total = jobs[-1]['stop']
    if not a.work.exists():
        a.work.mkdir(parents=True)
    plan = dict(version=VERSION, inputs={k:digest(v) for k,v in vars(a).items()
                                       if isinstance(v,Path) and k not in ('work','dest','sound')},
                params={k:v for k,v in vars(a).items() if isinstance(v,(int,bool))},
                jobs=jobs, total_frames=total, duration=total/a.fps)
    path = a.work/'plan.json'
    if path.exists():
        if json.loads(path.read_text()) != plan:
            raise ValueError('Changed render inputs. Pick a new work directory.')
    elif list(a.work.iterdir()):
        raise ValueError('Expected a new, empty work directory')
    else:
        save(path,plan)
    print(f'{len(jobs)} segments / {total} frames / {total/a.fps:.3f}s',flush=True)
    ids = range(len(jobs)) if a.select is None else a.select
    for i in ids:
        encode(a,jobs[i],a.work)
    if not a.dest or a.select:
        return
    if a.dest.exists():
        raise FileExistsError(a.dest)
    a.dest.parent.mkdir(exist_ok=True,parents=True)
    listing = a.work/'playlist.txt'
    listing.write_text(''.join(f"file '{j['file']}'\n" for j in jobs))
    segment = a.dest.with_suffix('.partial.mp4')
    c = ['ffmpeg','-v','warning','-hide_banner','-nostdin','-y','-f','concat','-safe','1','-i',str(listing)]
    if a.sound:
        c += ['-i',str(a.sound),'-map','0:v:0','-map','1:a:0','-c:a','aac','-b:a','256k']
    c += ['-c:v','copy','-movflags','+faststart',str(segment)]
    sp.run(c,check=True)
    probe(segment,a,total)
    segment.replace(a.dest)
    print(json.dumps(dict(hash=digest(a.dest), file=a.dest.name, bytes=a.dest.stat().st_size)))


if __name__ == '__main__':
    main()
