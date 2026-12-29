"""Measure the luma cost of the web encode. The reference is the 10-bit release.

The comparison is between decoded frames, in limited-range BT.709 Y' code values.
It cannot tell whether the artistic lighting, geometry or motion is believable.
"""

import argparse
import json
import math
from pathlib import Path
import re
import statistics
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
from program import digest
from transfer import inspect


def read_values(path, key, total):
    rows = path.read_text().splitlines()
    if len(rows) != total:
        raise ValueError(f'Expected {total} frames in {path.name}')
    values = []
    for i, line in enumerate(rows, 1):
        fields = dict(re.findall(r'(\w+):([^\s(]+)', line))
        number = float(fields[key])
        if i != int(fields['n']) or math.isnan(number) or number < 0:
            raise ValueError(f'Unexpected {key} on frame {i}')
        values.append(number)
    return values


def summarize(error, ssim, start, end):
    a = error[start - 1 : end]
    b = ssim[start - 1 : end]
    if not 1 <= start <= end <= len(error):
        raise ValueError('Shot extends outside the edit')

    def psnr(mse):
        # FFmpeg rounds mse_y to two decimal places. When that rounds to
        # zero, leave the ratio undefined instead of emitting JSON Infinity.
        return round(10 * math.log10(1023**2 / mse), 3) if mse else None

    return dict(
        frames=len(b),
        luma_ssim_min=round(min(b), 6),
        luma_ssim_mean=round(statistics.mean(b), 6),
        luma_psnr_min_db=psnr(max(a)),
        luma_psnr_db=psnr(statistics.mean(a)),
        worst_luma_ssim_frame=start + b.index(min(b)),
        worst_luma_psnr_frame=start + a.index(max(a)),
    )


def compare(cut, folder):
    source = json.loads((folder / 'release.json').read_bytes())
    if digest(cut) != source['edit']:
        raise ValueError('Use the edit list matching release.json')
    sheet = json.loads(cut.read_bytes())
    n = len(sheet['frames'])
    data = {'edit': source['edit']}
    cmd = ['ffmpeg', '-nostdin', '-v', 'error', '-xerror', '-filter_complex_threads', '1']
    for label, name in [('master', 'Scope-10.mp4'), ('web', 'Scope.mp4')]:
        path = folder / name
        actual = inspect(path, sheet, label == 'master', True)
        if actual != source[label] or actual['width'] != source['master']['width']:
            raise ValueError(f'Picture changed after release: {name}')
        cmd += ['-threads', '1', '-i', str(path.resolve())]
        data[label] = actual['sha256']
    graph = (
        '[0:v]settb=AVTB,setpts=PTS-STARTPTS,split[ref][ref2];'
        '[1:v]settb=AVTB,setpts=PTS-STARTPTS,format=yuv420p10le,split[test][test2];'
        '[test][ref]psnr=stats_file=p.log[p];[test2][ref2]ssim=stats_file=s.log[s]'
    )
    with TemporaryDirectory() as tmp:
        subprocess.run(
            cmd + ['-filter_complex', graph, '-map', '[p]', '-map', '[s]', '-an', '-f', 'null', '-'],
            check=True,
            cwd=tmp,
        )
        errors = read_values(Path(tmp, 'p.log'), 'mse_y', n)
        ssim = read_values(Path(tmp, 's.log'), 'Y', n)
    data['total'] = summarize(errors, ssim, 1, n)
    data['by_cut'] = [
        dict(name=c['name'], **summarize(errors, ssim, c['start'], c['end'])) for c in sheet['cuts']
    ]
    return data


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('cut', type=Path)
    p.add_argument('published', type=Path)
    p.add_argument('output', type=Path)
    a = p.parse_args()
    if a.output.exists():
        p.error('Choose a new JSON report path')
    result = compare(a.cut, a.published)
    with a.output.open('x') as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write('\n')
    print(result['total'])
