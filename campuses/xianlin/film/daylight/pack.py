"""Verify the Sun study receipts and embed independent photographs for offline use."""

import argparse
import base64
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import study


def compact(data):
    return json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')


def pack(root, notice, dest):
    plan = study.reel.read(root / 'plan.json')
    settings = argparse.Namespace(
        width=plan['width'], samples=plan['spp'], interval=plan['interval'], proof=plan['proof']
    )
    record = study.prepare(settings)
    if record != {k: v for k, v in plan.items() if k != 'sha256'}:
        raise ValueError('Camera / solar record changed')
    for file in [
        HERE / 'solar.py',
        HERE / 'study.py',
        Path(study.reel.__file__),
        HERE.parents[1] / 'campus/views.json',
    ]:
        if plan['sha256'][file.name] != study.sha(file):
            raise ValueError('Source changed ' + file.name)
    frames = record.pop('frames')
    images = {}
    for i, f in enumerate(frames):
        if not study.valid(root, i, record['width'], record['height']):
            raise ValueError('Missing photograph ' + str(i))
        name = '/'.join([f['view'], f['date'], str(f['minute'])])
        image = (root / f'{i:03}.webp').read_bytes()
        images[name] = base64.b64encode(image).decode('ascii')
    if len(images) != len(frames):
        raise ValueError('Duplicate view')
    record['credit'] = notice.read_text('utf-8')
    record['images'] = images
    pattern = (HERE / 'sun.html').read_text('utf-8')
    if pattern.count('%%LIGHT%%') != 1 or dest.suffix.lower() != '.html':
        raise ValueError('Expected the Sun HTML template and an .html file')
    text = pattern.replace('%%LIGHT%%', compact(record))
    with dest.open('x', encoding='utf-8') as f:
        f.write(text)
    print('Packed', len(images), 'images', dest.stat().st_size, 'bytes', study.sha(dest))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('folder', 'notice', 'output'):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    pack(a.folder, a.notice, a.output)
