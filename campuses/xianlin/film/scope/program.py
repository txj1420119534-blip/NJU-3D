"""Build the independent Scope camera programme from the Xianlin travel cut.

Every exposure uses the real actor transforms and animation time of a source
frame. The route, lighting, shutter and optics can change without repacking
the geometry, rerigging the actors or modifying the editable campus.
"""

import argparse
import hashlib
import json
from math import atan2, cos, degrees, hypot, radians, sin
from pathlib import Path
import struct
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import reel

FPS = 24
GATE = [2048, 858]


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def lerp(value, weight):
    if isinstance(value, (int, float)):
        return value
    a, b = value
    return a * (1.0 - weight) + b * weight


def view(shot, prototype, delta):
    """Move along the master spline, or use a new track about its middle."""
    base = shot['camera'] if 'camera' in shot else prototype
    pick = ('eye', 'aim', 'roll_rad', 'shift', 'lens', 'actors', 'indoor', 'fountain')
    result = {k: base[k] for k in pick if k in base}
    v = np.subtract(result['aim'], result['eye'])
    yaw = atan2(v[0], v[1])
    pitch = atan2(v[2], hypot(*v[:2]))
    eye = np.array(result['eye'], float)
    u = delta / (shot['frames'] - 1)
    w = 0.403 * u + 0.597 * u * u * (3.0 - 2.0 * u)
    if 'track' in shot:
        dx, dy, dz = np.array(shot['track']) * (w - 0.5)
        eye += [dx * cos(yaw) + dy * sin(yaw), dy * cos(yaw) - dx * sin(yaw), dz]
    yaw += radians(lerp(shot.get('pan', 0), w))
    pitch += radians(lerp(shot.get('tilt', 0), w))
    unit = np.array([sin(yaw) * cos(pitch), cos(yaw) * cos(pitch), sin(pitch)])
    if abs(degrees(pitch)) >= 89:
        raise ValueError('Camera too close to the vertical')
    result['eye'] = eye.tolist()
    result['aim'] = (eye + unit * np.linalg.norm(v)).tolist()
    if 'lens' in shot:
        result['lens'] = lerp(shot['lens'], w)
    for k in ('ev', 'day', 'bearing', 'elevation', 'haze'):
        result[k] = lerp(shot[k], w)
    for k in ('indoor', 'actors', 'fountain', 'damp', 'skylight', 'rain', 'sky_model', 'dormant', 'washed'):
        if k in shot:
            result[k] = shot[k]
    if shot.get('rain'):
        if (
            shot['rain'] is not True
            or result.get('indoor')
            or abs(result.get('shift', [0.0, 0.0])[0]) > 1.0
            or abs(result.get('shift', [0.0, 0.0])[1]) > 1.0
            or not 16.0 <= result['lens'] <= 120.0
        ):
            raise ValueError('Use an outdoor lens between 16 and 120 mm with at most one frame of shift')
        result['damp'] = True
    # Pull focus in reciprocal metres, i.e. approximately linear lens travel.
    foc = shot['focus']
    s = float(np.clip((u - 0.19) / 0.64, 0.0, 1.0))
    result['focus'] = (
        1.0 / lerp([1.0 / f for f in foc], s * s * (3.0 - 2.0 * s)) if isinstance(foc, list) else foc
    )
    result['aperture'] = 0.0005 * result['lens'] / shot['stop']
    if not (
        0.0 < result['focus'] < 10000 and 0.0 < result['aperture'] < 0.1 and 5.0 <= result['lens'] < 300
    ):
        raise ValueError('Invalid lens in ' + shot['name'])
    return result


def programme(cut, shots):
    if cut['fps'] != FPS or cut['sensor_mm'] != 36:
        raise ValueError('Require the original frame rate and film back')
    cuts = []
    rows = []
    indices = []
    used = set()
    for j, shot in enumerate(shots):
        count = shot['frames']
        if type(count) is not int or not 2 <= count < 960 or shot['name'] in used:
            raise ValueError('Invalid length or duplicate name')
        used.add(shot['name'])
        start = shot['first'] - 1
        if not 0 <= start <= len(cut['frames']) - count:
            raise ValueError('Source interval outside the travel cut')
        cuts.append(dict(start=len(rows) + 1, end=len(rows) + count, name=shot['name']))
        for k in range(count):
            i = start + k
            src = cut['frames'][i]
            if cut['cuts'][src['cut']]['name'] != shot['from']:
                raise ValueError('Check the source range and shot name for ' + shot['name'])
            ref = cut['frames'][start + count // 2] if shot.get('rig') == 'slider' else src
            row = view(shot, ref, k)
            row.update(t=src['t'], cut=j, frame=len(rows) + 1, source=i + 1)
            rows.append(row)
            indices.append(i)
    return cuts, rows, indices


def build(edit, cache, dest, plan, boards):
    spec = reel.read(plan)
    cut = reel.read(edit / 'cut.json')
    cuts, rows, source = programme(cut, spec)
    series = spec[0].get('series')
    covers = [s['name'] for s in spec if s.get('cover')]
    if series is not None and (
        not isinstance(series, str) or not series.strip() or len(series) > 32 or not series.isprintable()
    ):
        raise ValueError('Choose a short single-line title')
    if len(covers) > 1 or any('series' in s for s in spec[1:]):
        raise ValueError('Give the first shot the title and choose at most one cover')
    model = reel.read(cache / 'stage.json')
    with (edit / 'cut.xl').open('rb') as f:
        marker, n, components = struct.unpack('<8sII', f.read(16))
        if marker != b'XLreel01' or n != len(cut['frames']) or components != len(model['actors']):
            raise ValueError('Use the matching campus edit and cache')
        raw = f.read(n * 96)
        if any(reel.encode(cut['frames'][i], i) != raw[i * 96 : (i + 1) * 96] for i in source):
            raise ValueError('Source camera data differs from the compiled version')
        meshes = np.fromfile(f, '<u4', components).tolist()
        if sorted(meshes) != sorted(model['actors'].values()):
            raise ValueError('Actor index mismatch')
        offsets = f.tell()
    dest.mkdir(exist_ok=False, parents=True)
    poses = np.memmap(edit / 'cut.xl', offset=offsets, shape=(n, components, 3, 4), dtype='<f4', mode='r')
    selected = poses[source]
    if not np.isfinite(selected).all():
        raise ValueError('Invalid actor pose')
    reel.write(dest / 'cut.xl', rows, meshes, selected)
    for take in boards:
        if take < 0 or take > 1:
            raise ValueError('Provide the position within each shot in [0,1]')
        ids = [round(c['start'] - 1 + (c['end'] - c['start']) * take) for c in cuts]
        picks = [rows[i] for i in ids]
        reel.write(dest / f'strip-{round(take * 100):03d}.xl', picks, meshes, selected[ids])
    sheet = dict(
        aspect=GATE,
        sensor_mm=36,
        fps=FPS,
        cuts=cuts,
        frames=rows,
        format='RGB48LE',
        source=digest(edit / 'cut.xl'),
        plan=digest(plan),
        cache=digest(cache / 'stage.json'),
    )
    if series:
        sheet['series'] = series
    if covers:
        sheet['cover'] = covers[0]
    with (dest / 'cut.json').open('x', encoding='utf8') as out:
        json.dump(sheet, out, separators=(',', ':'), ensure_ascii=False, allow_nan=False)
    print('Seconds', len(rows) / FPS, 'shots', len(cuts), 'resolution', GATE)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('edit', type=Path)
    p.add_argument('cache', type=Path)
    p.add_argument('dest', type=Path)
    p.add_argument('--plan', type=Path, default=HERE / 'sequence.json')
    p.add_argument('--strip', type=float, nargs='+', default=[])
    a = p.parse_args()
    build(a.edit, a.cache, a.dest, a.plan, a.strip)
