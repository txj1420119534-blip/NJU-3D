"""Package a verified 10-bit Scope roll and a dithered browser copy, with credits.

The untouched 10-bit picture is remuxed. Both files carry the same AAC packets
and chapter marks. Keep the master, including the source plates, for grading.
"""

import argparse
from fractions import Fraction
import json
from pathlib import Path
import subprocess as sp
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from album import TITLES
from program import digest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from chapters import generate


def inspect(path, sheet, deep, with_chapters, *, stacked=False):
    # Read packets in display order, including every B-frame, and make sure
    # the assembled file has the right frame times after the last splice.
    probe = ['ffprobe', '-loglevel', 'error', '-of', 'json']
    metadata = json.loads(
        sp.check_output(probe + ['-show_streams', '-show_format', '-show_chapters', path])
    )
    (v,) = [s for s in metadata['streams'] if s['codec_type'] == 'video']
    (a,) = [s for s in metadata['streams'] if s['codec_type'] == 'audio']
    t = Fraction(v['time_base'])
    n = len(sheet['frames'])
    rate = sheet['fps']
    if rate != 24 or sheet['format'] != 'RGB48LE':
        raise ValueError('Use a Scope manifest')
    height = 2 * round(v['width'] * 858 / 4096)
    if stacked:
        height = 2 * height + 8
    stamp = json.loads(
        sp.check_output(probe + ['-select_streams', 'v:0', '-show_entries', 'packet=pts,flags', path])
    )
    frames = sorted((p['pts'], p['flags']) for p in stamp['packets'])
    if len(frames) != n or any(t * pts * rate != i for i, (pts, flag) in enumerate(frames)):
        raise ValueError('Frame timestamps are not on the original grid')
    if (
        v['codec_name'] != 'h264'
        or v['pix_fmt'] != ('yuv420p10le' if deep else 'yuv420p')
        or any(v.get(k) != 'bt709' for k in ['color_space', 'color_primaries', 'color_transfer'])
        or v.get('color_range') != 'tv'
        or v['height'] != height
        or Fraction(v['avg_frame_rate']) != rate
        or abs(float(v['duration']) - n / rate) > 0.0001
    ):
        raise ValueError('Unexpected picture format, cadence or signal levels')
    if (
        a['codec_name'] != 'aac'
        or a['channels'] != 2
        or int(a['sample_rate']) != 48000
        or abs(float(a['duration']) - n / rate) > 0.0214
        or abs(float(a['start_time'])) > 0.0001
    ):
        raise ValueError('Stereo soundtrack not aligned')
    if with_chapters:
        comment = metadata['format']['tags']['comment']
        if not all(s in comment for s in ['OpenStreetMap', 'WorldDEM-30', 'WorldCover']):
            raise ValueError('Missing map attribution')
        for cut, ch in zip(sheet['cuts'], metadata['chapters'], strict=True):
            if (
                abs(float(ch['start_time']) * rate - cut['start'] + 1) > 0.025
                or abs(float(ch['end_time']) * rate - cut['end']) > 0.025
                or ch['tags']['title'] != title(cut['name'])
                or 'K' not in frames[cut['start'] - 1][1]
            ):
                raise ValueError('Review chapter alignment and access points')
    return dict(
        file=path.name,
        bytes=path.stat().st_size,
        sha256=digest(path),
        width=v['width'],
        height=v['height'],
        frames=n,
        rate=rate,
        format=v['pix_fmt'],
        duration=float(v['duration']),
        audio=float(a['duration']),
        marks=len(metadata['chapters']),
    )


def title(name):
    words = TITLES.get(name)
    return words[1] + ' · ' + words[0] if words else name


def publish(cut, roll, dest, quality):
    sheet = json.loads(cut.read_bytes())
    check = inspect(roll, sheet, True, False)
    if not 12 <= quality <= 24:
        raise ValueError('Keep a high quality viewing copy')
    names = [[s['name'], title(s['name'])] for s in sheet['cuts']]
    series = sheet.get('series', '仙林一日')
    generate(sheet, names, dest, comment=series + ' · 南京大学仙林校区三维重建。画面与声景均为合成。')
    report = dict(edit=digest(cut), original=check)
    deep = dest / 'Scope-10.mp4'
    web = dest / 'Scope.mp4'
    args = [
        'ffmpeg',
        '-v',
        'error',
        '-xerror',
        '-nostdin',
        '-n',
        '-threads',
        '2',
        '-filter_threads',
        '2',
        '-i',
        roll,
        '-i',
        dest / 'chapters.ffmeta',
        '-map',
        '0:v:0',
        '-map',
        '0:a:0',
        '-map_metadata',
        '1',
        '-map_chapters',
        '1',
        '-metadata',
        'title=' + series,
        '-c:a',
        'copy',
        '-movflags',
        '+faststart',
    ]
    sp.run([*args, '-c:v', 'copy', deep], check=True)
    report['master'] = inspect(deep, sheet, True, True)
    # Keep the BT.709 matrix and limited signal range. Use actual error
    # diffusion when quantising back to 8 bits. Never tone map SDR twice.
    key = ','.join(str((s['start'] - 1) / 24) for s in sheet['cuts'])
    sp.run(
        [
            *args,
            '-vf',
            'zscale=dither=error_diffusion,format=yuv420p',
            '-c:v',
            'libx264',
            '-crf',
            str(quality),
            '-threads',
            '3',
            '-g',
            '48',
            '-preset',
            'slow',
            '-x264-params',
            'colorprim=bt709:transfer=bt709:colormatrix=bt709',
            '-force_key_frames',
            key,
            '-colorspace',
            'bt709',
            '-color_trc',
            'bt709',
            '-color_primaries',
            'bt709',
            '-color_range',
            'tv',
            web,
        ],
        check=True,
    )
    report['web'] = inspect(web, sheet, False, True)
    # The two editions must contain exactly the same soundtrack. Verify
    # stream hashes independently, not just the durations.
    for kind, files in [('a', [roll, deep, web]), ('v', [roll, deep])]:
        hashes = {
            sp.check_output(
                [
                    'ffmpeg',
                    '-v',
                    'error',
                    '-nostdin',
                    '-i',
                    f,
                    '-map',
                    '0:' + kind + ':0',
                    '-c',
                    'copy',
                    '-f',
                    'hash',
                    '-hash',
                    'sha256',
                    '-',
                ]
            )
            .decode()
            .strip()
            for f in files
        }
        if len(hashes) != 1:
            raise ValueError('Remux altered the source packets')
        report['packets_' + kind] = hashes.pop()
    with (dest / 'release.json').open('x') as f:
        json.dump(report, f, indent=2)
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['sheet', 'source', 'destination']:
        p.add_argument(name, type=Path)
    p.add_argument('--crf', type=int, default=15)
    a = p.parse_args()
    publish(a.sheet, a.source, a.destination, a.crf)
