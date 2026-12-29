"""Render the minute or a continuous walk without producing the 448 s feature first.

The film's original pose cache keeps people, traffic and fountain cues in
sync with their cameras. Only the shot indices used for TAA are renumbered.
The new directory references the source renderer and stage with symlinks.
"""

import argparse
from collections import Counter
import json
from pathlib import Path
import struct
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import chapters
import reel
import travel
from open_build import check_public, digest


CUTS = [
    ('RailFly', 1.25, 3.5),
    ('JinDaWalk', 1, 3.5),
    ('AxisToLibrary', 90, 4),
    ('du_mezzanine', 0.75, 3.5),
    ('du_mahogany', 1, 3.5),
    ('du_fins', 0.75, 3.5),
    ('StairsToLecture', 45, 3.5),
    ('Teach_court', 1, 3.5),
    ('Gym2025', 0.5, 3.5),
    ('JingwenRise', 1.5, 3.5),
    ('Life_Cheng', 1, 3),
    ('Astro', 1, 3.5),
    ('XXH_Channel', 0.5, 3),
    ('LotusBank', 0.5, 3.5),
    ('Afterglow', 7, 4),
    ('FountainHigh', 2, 3.5),
    ('XianlinNight', 3.5, 4),
]
CHAPTERS = [
    ('RailFly', '仙林大道 · 沿金大路入校'),
    ('AxisToLibrary', '二源广场 · 杜厦图书馆'),
    ('du_mahogany', '书架与临湖幕墙'),
    ('StairsToLecture', '公共教学楼'),
    ('Gym2025', '方肇周体育馆 · 敬文中心'),
    ('Life_Cheng', '从诚园到天文台'),
    ('XXH_Channel', '香雪海与藜照湖'),
    ('Afterglow', '日落、喷泉与夜景'),
]


def cache(path, edit):
    count = len(edit['frames'])
    with path.open('rb') as f:
        magic, frames, actors = struct.unpack('<8sII', f.read(16))
        if magic != b'XLreel01' or frames != count or not actors:
            raise ValueError('Use the animated tour from tour.sh prepare')
        for i, row in enumerate(edit['frames']):
            if f.read(96) != reel.encode(row, i):
                raise ValueError(f'Camera data disagrees with cut.json at frame {i + 1}')
        keys = np.fromfile(f, dtype='<u4', count=actors)
        if len(keys) != actors:
            raise ValueError('Truncated actor index')
        offset = f.tell()
    if path.stat().st_size != offset + count * actors * 48:
        raise ValueError('Incomplete actor transforms')
    return keys.tolist(), np.memmap(path, dtype='<f4', mode='r', offset=offset, shape=(count, actors, 3, 4))


def prepare(src, out, public, axis=False):
    if not all((src / (k + '.ok')).is_file() for k in ['compiler', 'resources', 'scene', 'edit']):
        raise ValueError('Complete tour.sh prepare first')
    if public is not None:
        check_public(src, public)
    timing = reel.read(src / 'edit/cut.json')
    if timing['fps'] != 24 or timing['aspect'] != [16, 9]:
        raise ValueError('Use the 24 fps Xianlin edit')
    keys, poses = cache(src / 'edit/cut.xl', timing)
    # Several independently moving people can share the same prototype.
    # Preserve its multiplicity in the stage and the original pose order.
    actors = reel.read(src / 'scene/cache/stage.json')['actors']
    if Counter(keys) != Counter(actors.values()):
        raise ValueError('Actor prototypes do not match the prepared stage')
    cut, spans = travel.entrance(timing) if axis else travel.conform(timing, CUTS)
    cut.update(aspect=timing['aspect'], sensor_mm=timing['sensor_mm'])
    chosen = np.array([i for start, stop in spans for i in range(start, stop)])
    frames = cut['frames']
    if len(chosen) != (3600 if axis else 1440) or any(
        fr['frame'] != int(i) + 1 or fr['source_frame'] != fr['frame']
        for i, fr in zip(chosen, frames, strict=True)
    ):
        raise ValueError('Unexpected source timing')
    poses_out = poses[chosen]
    out.mkdir(parents=True, exist_ok=False)
    for name in ['compiler', 'resources', 'scene']:
        (out / name).symlink_to((src / name).resolve(), target_is_directory=True)
    folder = out / 'edit'
    folder.mkdir()
    target = folder / 'cut.xl'
    reel.write(target, frames, keys, poses_out)
    (folder / 'cut.json').write_text(json.dumps(cut, ensure_ascii=False, allow_nan=False))
    keys2, pairs = cache(target, reel.read(folder / 'cut.json'))
    if keys != keys2 or not np.array_equal(pairs, poses_out):
        raise ValueError('Actor transforms failed readback')
    if axis:
        travel.entrance_titles(cut, folder / 'chapters')
    else:
        names = [
            (('GymVR' if key == 'Gym2025' and not any(c['name'] == key for c in cut['cuts']) else key), label)
            for key, label in CHAPTERS
        ]
        chapters.generate(cut, names, folder / 'chapters', comment='仙林一分钟 · 三维重建研究影像')
    (out / 'edit.ok').write_text(digest(target) + '  edit/cut.xl\n')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('film', type=Path)
    cli.add_argument('output', type=Path)
    cli.add_argument('--axis', action='store_true', help='Keep the full 150 s approach to the library')
    cli.add_argument(
        '--require-public', type=Path, metavar='BUILD', help='Check the parent build and film stamp'
    )
    a = cli.parse_args()
    prepare(a.film, a.output, a.require_public, a.axis)
