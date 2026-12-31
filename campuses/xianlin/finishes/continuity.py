"""Find moments worth inspecting in the moving material studies.

Use 10-bit camera rushes. Align the previous and next crops to each interior
frame and report their disagreement with the current luma. This is a review
aid, not a flicker detector. Focus pulls, water, flashes and imperfect flow
also contribute. Never borrow across a cut, even for very short shots.
"""

import argparse
from collections import deque
import json
from pathlib import Path
import subprocess as sp
import sys
from types import SimpleNamespace

import cv2
import numpy as np

FILM = Path(__file__).resolve().parents[1] / 'film'
sys.path[:0] = [str(FILM / 'scope'), str(FILM)]
from encode import digest, probe, ranges
from kinetic import grid, sample


# Screen anchors for glint.json. Keep these windows fixed to avoid choosing a
# flattering tracked region after observing the residuals.
CENTRES = {
    'Sign': (0.786, 0.326),
    'Shelves': (0.274, 0.501),
    'Crane': (0.5, 0.526),
    'Canal': (0.395, 0.515),
    'Magic': (0.206, 0.454),
}


def window(shot, w, h):
    x, y = CENTRES[shot]
    width, height = 2 * round(0.085 * w), 2 * round(0.13 * h)
    if min(width, height) < 72:
        raise ValueError('Use at least 704 pixels of picture width')
    return (2 * round((x * w - width / 2) / 2), 2 * round((y * h - height / 2) / 2), width, height)


def frames(path, clip, settings, rect):
    """Decode cropped native Y only. Retain video range, divide by 4 for reporting."""
    count = clip['stop'] - clip['start']
    proof = json.loads(path.with_suffix('.json').read_bytes())
    if (
        not path.is_file()
        or path.is_symlink()
        or any(proof[k] != v for k, v in clip.items())
        or proof['bytes'] != path.stat().st_size
        or proof['hash'] != digest(path)
        or proof['format'] != probe(path, settings, count)
    ):
        raise ValueError('Unverified rush ' + path.name)
    x, y, w, h = rect
    cmd = [
        'ffmpeg',
        '-nostdin',
        '-v',
        'error',
        '-xerror',
        '-threads',
        '1',
        '-filter_threads',
        '1',
        '-i',
        path,
        '-map',
        '0:v:0',
        '-vf',
        f'crop={w}:{h}:{x}:{y},extractplanes=y',
        '-fps_mode',
        'passthrough',
        '-pix_fmt',
        'gray10le',
        '-f',
        'rawvideo',
        '-',
    ]
    with sp.Popen(cmd, stdout=sp.PIPE) as p:
        try:
            for n in range(clip['start'] + 1, clip['stop'] + 1):
                frame = p.stdout.read(w * h * 2)
                if len(frame) != w * h * 2:
                    raise ValueError('Truncated camera frame ' + str(n))
                yield n, np.frombuffer(frame, '<u2').reshape(h, w).astype('f') * 0.25
            if p.stdout.read(1) or p.wait():
                raise ValueError('Unexpected decoder length or error on ' + path.name)
        finally:
            if p.poll() is None:
                p.terminate()


def residual(rows):
    """Keep a rolling triplet. Compute each pair of flows just once."""
    buf = deque(maxlen=3)
    flows = deque(maxlen=2)
    est = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)
    est.setFinestScale(1)
    for n, y in rows:
        h, w = y.shape
        u = cv2.convertScaleAbs(y)
        if not buf:
            xy = grid(w, h)
            inside = np.zeros(y.shape, bool)
            inside[8:-8, 8:-8] = True
        else:
            if n != buf[-1][0] + 1 or y.shape != buf[-1][1].shape:
                raise ValueError('Non-contiguous exposure')
            v = buf[-1][2]
            flows.append((est.calc(v, u, None), est.calc(u, v, None)))
        buf.append((n, y, u))
        if len(buf) < 3:
            continue
        allow = inside.copy()
        mean = np.zeros_like(y)
        for neighbour, (forward, reverse) in [(buf[0], flows[0][::-1]), (buf[2], flows[1])]:
            target = xy + forward
            allow &= (
                (target[:, :, 0] >= 1)
                & (target[:, :, 1] >= 1)
                & (target[:, :, 0] < w - 2)
                & (target[:, :, 1] < h - 2)
            )
            error = forward + sample(reverse, target)
            allow &= cv2.magnitude(error[:, :, 0], error[:, :, 1]) < 1.0
            mean += 0.5 * sample(neighbour[1], target)
        area = float(allow.sum() / inside.sum())
        if not np.any(allow):
            raise ValueError(f'No comparable pixels at {n - 1}')
        diff = np.abs(buf[1][1] - mean)[allow]
        metrics = dict(
            frame=n - 1,
            coverage=round(area, 5),
            mae=round(float(diff.mean()), 5),
            p95=round(float(np.percentile(diff, 95)), 5),
        )
        yield metrics, [r[2] for r in buf]


def study(cut, rush, dest, only):
    sheet = json.loads(cut.read_bytes())
    plan = json.loads((rush / 'plan.json').read_bytes())
    cfg = SimpleNamespace(**plan['params'])
    expected = list(ranges(sheet['cuts'], cfg.chunk, cfg.overlap if cfg.temporal else 0))
    for job, ref in zip(plan['jobs'], expected, strict=True):
        if any(job[k] != v for k, v in ref.items()):
            raise ValueError('Unexpected file or segment boundaries')
    names = [c['name'] for c in sheet['cuts']]
    if (
        plan['inputs']['manifest'] != digest(cut)
        or not cfg.deep
        or cfg.fps != 24
        or sheet['fps'] != 24
        or len(sheet['frames']) != plan['total_frames']
        or expected[-1]['stop'] != plan['total_frames']
        or len(set(names)) != len(names)
        or not set(only or names) <= set(names) & set(CENTRES)
    ):
        raise ValueError('Use 10-bit rushes and their matching shot list')
    dest.mkdir()
    report = dict(edit=digest(cut), plan=digest(rush / 'plan.json'), size=[cfg.width, cfg.height], shots={})
    for c in sheet['cuts']:
        name = c['name']
        if only and name not in only:
            continue
        box = window(name, cfg.width, cfg.height)
        jobs = [j for j in plan['jobs'] if c['start'] <= j['stop'] <= c['end']]
        source = (row for j in jobs for row in frames(rush / j['file'], j, cfg, box))
        moments = []
        peak = None
        for row, imgs in residual(source):
            moments.append(row)
            if peak is None or row['mae'] > peak['mae']:
                peak = row
                plates = imgs
        if not moments or len(moments) != c['end'] - c['start'] - 1:
            raise ValueError('Need at least three frames of ' + name)
        # These are the unwarped luma crops. No residual or exposure mapping.
        path = dest / f'{name}-{peak["frame"]:04d}.png'
        if not cv2.imwrite(str(path), np.hstack(plates)):
            raise OSError(path)
        seams = {i for j in jobs[1:] for i in (j['start'], j['start'] + 1)}
        summary = dict(
            worst=peak,
            minimum_coverage=min(r['coverage'] for r in moments),
            median_mae=round(float(np.median([r['mae'] for r in moments])), 5),
            joins=[r for r in moments if r['frame'] in seams],
        )
        report['shots'][name] = dict(
            window=box,
            summary=summary,
            measurements=moments,
            files={j['file']: digest(rush / j['file']) for j in jobs},
        )
        print(name, len(moments), summary, flush=True)
    with (dest / 'Continuity.json').open('x') as f:
        json.dump(report, f, indent=2, allow_nan=False)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('cut', type=Path)
    p.add_argument('rushes', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--only', nargs='+', choices=list(CENTRES))
    a = p.parse_args()
    cv2.setNumThreads(1)
    study(a.cut, a.rushes, a.output, a.only)
