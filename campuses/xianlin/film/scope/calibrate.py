"""Small independent test of the 24 fps edit, motion limits and BT.709 pipe.

Raw YUV loses its metadata in transit. Incorrectly tagging just the
output can make FFmpeg transform values even with a lossless codec.
"""

from io import BytesIO
import json
from pathlib import Path
import subprocess as sp
import sys
from tempfile import TemporaryDirectory

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from feature import expose, take
from kinetic import process
from transfer import publish
from fidelity import compare


SIZE = (384, 160)
N = SIZE[0] * SIZE[1]
TICK = 3 * N
FF = ['ffmpeg', '-nostdin', '-n', '-v', 'error', '-xerror', '-threads', '1', '-filter_threads', '1']


def decode(path):
    return sp.check_output(
        [
            *FF,
            '-i',
            path,
            '-map',
            '0:v:0',
            '-pix_fmt',
            'yuv420p10le',
            '-threads',
            '1',
            '-f',
            'rawvideo',
            '-',
        ]
    )


def planes(raw):
    return np.frombuffer(raw, '<u2').reshape(-1, TICK // 2).astype(np.int32)


def motion(source):
    def run(raw):
        return b''.join(process(BytesIO(raw), *SIZE, len(raw) // TICK, 0.78))

    cv2.setNumThreads(1)
    a = run(source[: TICK * 24])
    if (
        a[:-TICK] != run(source[: TICK * 25])[: -2 * TICK]
        or a[2 * TICK :] != run(source[TICK : TICK * 24])[TICK:]
    ):
        raise ValueError('Temporal filter propagated across a missing neighbour')
    still = source[:TICK] * 4
    if run(still) != still or run(still[:TICK]) != still[:TICK]:
        raise ValueError('Still signal changed')
    error = abs(planes(a) - planes(source[: TICK * 24]))
    if not 0 < error[:, :N].max() <= 13 or error[:, N:].max() > 8:
        raise ValueError('Motion correction exceeded the 10-bit bounds')


def run(folder):
    test = folder / 'test.mp4'
    tone = folder / 'test.wav'
    sp.run(
        [
            *FF,
            '-f',
            'lavfi',
            '-i',
            'testsrc2=duration=3:size=384x160:rate=24',
            '-pix_fmt',
            'yuv420p10le',
            '-c:v',
            'libx264',
            '-threads',
            '1',
            '-crf',
            '11',
            '-force_key_frames',
            '1.04166666,2',
            '-colorspace',
            'bt709',
            '-color_trc',
            'bt709',
            '-color_primaries',
            'bt709',
            '-color_range',
            'tv',
            test,
        ],
        check=True,
    )
    sp.run(
        [
            *FF,
            '-f',
            'lavfi',
            '-i',
            'sine=frequency=522:duration=1:sample_rate=48000',
            '-ac',
            '2',
            '-c:a',
            'pcm_s24le',
            tone,
        ],
        check=True,
    )
    raw = decode(test)
    motion(raw)
    cuts = [
        dict(start=1, end=11, first=26, name='Await', reel='A'),
        dict(start=12, end=24, first=1, name='Cab', reel='A'),
    ]
    sheet = dict(
        cuts=cuts,
        aspect=SIZE,
        series='仙林 · 输出校验',
        frames=list(range(1, 25)),
        format='RGB48LE',
        fps=24,
    )
    expected = raw[25 * TICK : 36 * TICK] + raw[: 13 * TICK]
    if expected != b''.join(frame for cut in cuts for frame in take(test, cut, 0, SIZE)):
        raise ValueError('Source frame interval shifted during seeking')
    video = folder / 'test-edit.mp4'
    expose({'A': test}, sheet, tone, video)
    original = planes(expected)
    actual = planes(decode(video))
    for i, row in enumerate(actual):
        if np.argmin(abs(original - row).mean(axis=1)) != i:
            raise ValueError('Wrong frame at ' + str(i + 1))
    y, u, v = np.split(actual - original, [N, N * 5 // 4], axis=1)
    for d in (y, u, v):
        mae = abs(d).mean()
        bias = abs(d.mean(axis=1)).max()
        print('10-bit mean absolute error', round(mae, 3), 'max frame bias', round(bias, 3))
        if mae > 5 or bias > 1.5:
            raise ValueError('Review raw input colour matrix and range')
    path = folder / 'cut.json'
    path.write_text(json.dumps(sheet), encoding='utf-8')
    publish(path, video, folder / 'publish', 15)
    print('Delivery check', compare(path, folder / 'publish')['total'])


if __name__ == '__main__':
    with TemporaryDirectory() as temp:
        run(Path(temp))
