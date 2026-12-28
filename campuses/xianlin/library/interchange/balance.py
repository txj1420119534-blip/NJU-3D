"""Check matching cameras in Du Xia contact proofs. Compare unscaled AgX PNGs."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

MATCH = ('view', 'title_faces', 'camera', 'lens', 'shift', 'width', 'height', 'samples', 'ev')


def read(path):
    return json.loads(path.read_bytes())


def load(directory, name, edition, expected):
    note = read(directory / (name + '.json'))
    if note['asset'] != expected or note['format'] != edition or note['view'] != name:
        raise ValueError(f'Unexpected input in {directory} / {name}')
    path = directory / (name + '.png')
    with path.open('rb') as file:
        # Pillow can silently return 8-bit RGB for a 16-bit PNG.
        prefix = file.read(26)
        if prefix[12:16] != b'IHDR' or prefix[24:26] not in (bytes((8, 2)), bytes((8, 6))):
            raise ValueError(f'Use the original 8-bit RGB contact render in {path}')
        file.seek(0)
        digest = hashlib.file_digest(file, 'sha256').hexdigest()
    with Image.open(path) as image:
        if image.format != 'PNG' or image.size != (note['width'], note['height']):
            raise ValueError(f'Wrong image size or format in {path}')
        if image.mode not in ('RGB', 'RGBA'):
            raise ValueError(f'Expected RGB or RGBA pixels in {path}')
        if image.mode == 'RGBA' and image.getchannel('A').getextrema() != (255, 255):
            raise ValueError(f'Choose a common opaque background first for {path}')
        data = np.asarray(image.convert('RGB'), dtype=np.int16)
    return note, data, digest


def measure(record, source, imported, name):
    if not name or any(c in name for c in './\\'):
        raise ValueError('Use a view identifier')
    a, original, left = load(source, name, 'Blender', record['source'])
    b, result, right = load(imported, name, 'glTF', record['sha256'])
    for key in MATCH:
        if key not in a or key not in b:
            raise ValueError(f'{name} lacks {key}. Render both sides with contact.py')
        if a[key] != b[key]:
            raise ValueError(f'{name} differs on {key}')
    if (
        not isinstance(a['title_faces'], int)
        or a['title_faces'] < 0
        or bool(a['title_faces']) != record['sign']
    ):
        raise ValueError(f'{name} should match the inscription setting in source.json')
    # Widen before subtraction. One observation per pixel with equal RGB weights.
    delta = abs(original - result).mean(axis=2)
    return dict(
        view=name,
        width=a['width'],
        height=a['height'],
        samples=a['samples'],
        title_faces=a['title_faces'],
        source_image=left,
        imported_image=right,
        mae=round(float(delta.mean()), 3),
        p95=round(float(np.percentile(delta, 95)), 3),
    )


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('manifest', type=Path, help='The source.json from handoff.py')
    cli.add_argument('source', type=Path)
    cli.add_argument('imported', type=Path)
    cli.add_argument('views', nargs='+')
    args = cli.parse_args()
    if len(set(args.views)) != len(args.views):
        cli.error('Choose distinct views')
    record = read(args.manifest)
    rows = [measure(record, args.source, args.imported, v) for v in args.views]
    print(
        json.dumps(
            dict(library=record['source'], glb=record['sha256'], pictures=rows),
            indent=2,
            ensure_ascii=False,
            allow_nan=False,
        )
    )


if __name__ == '__main__':
    main()
