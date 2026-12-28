"""Geometry frames for the south and west lettering. No glyph data."""

import hashlib
import json
from math import cos, radians, sin
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SITE = HERE.parents[1]
INTERCHANGE = SITE / 'library' / 'interchange'
GROUPS = {
    'South': ('SouthGranite', 'FourTablets', 'NanjingUniversity'),
    'West': ('WestLintel', 'WestFlutes', 'WestNJU', 'CentralUniversity'),
}


def read(p):
    return json.loads(p.read_bytes())


def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def basis(row):
    yaw = radians(row['yaw_deg'])
    return np.array([[cos(yaw), sin(yaw), 0], [-sin(yaw), cos(yaw), 0], [0, 0, 1]], dtype='d')


def landmarks(site, dest):
    """Read the exact frames from the same site code as the gate generator."""
    import sys

    sys.path.insert(0, str(SITE / 'campus'))
    from ground import SOUTH, WEST

    pads = read(site / 'grid/pads.json')['levels']
    record = {}
    for name, frame in [('South', SOUTH), ('West', WEST)]:
        origin = [*frame[:2], pads['gate_' + name.lower()]]
        parts = {}
        for tag in GROUPS[name]:
            data = site / 'gates' / (tag + '.npz')
            meta = read(data.with_suffix('.json'))
            if not meta['triangles'] or tag != meta['name'] or meta['group'] != name:
                raise ValueError('Expected a titled entrance ' + tag)
            parts[tag] = dict(source=sha(data), faces=meta['triangles'], slots=meta['materials'])
        record[name] = dict(anchor_m=origin, yaw_deg=frame[2], parts=parts)
    with dest.open('x', encoding='utf8') as f:
        json.dump(record, f, indent=2)


def source(folder, name, part):
    px = folder / 'gates' / (name + '.npz')
    if sha(px) != part['source']:
        raise ValueError('Gate source changed ' + name)
    with np.load(px, allow_pickle=False) as d:
        arrays = {k: d[k] for k in ('f', 'v', 'mids', 'smooth')}
    n = part['faces']
    if len(arrays['f']) != n or any(len(arrays[k]) != n for k in ('mids', 'smooth')):
        raise ValueError('Face mismatch ' + name)
    return arrays


if __name__ == '__main__':
    import sys

    landmarks(*map(Path, sys.argv[1:]))
