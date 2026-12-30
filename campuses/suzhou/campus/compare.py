"""Pair two sets of rendered views only if the camera and image gates match."""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image


def pair(a, b, shots, dest, width, engine):
    data = [json.loads((folder / 'site' / 'campus.json').read_text()) for folder in (a, b)]
    if data[0]['frame'] != data[1]['frame']:
        raise ValueError('Mismatched coordinate frames')
    sets = [folder / engine for folder in (a, b)]
    if engine == 'cycles':
        reports = [{r['view']: r for r in map(json.loads, (base / 'renders.jsonl').read_text().splitlines())}
                   for base in sets]
    else:
        reports = [json.loads((base / 'run.json').read_text()) for base in sets]
        for k in ('width', 'height', 'spp', 'motion', 'sun', 'ambient', 'exposure'):
            assert reports[0][k] == reports[1][k], k
    if dest.exists():
        raise FileExistsError(dest)
    sheet = None
    for row, key in enumerate(shots):
        # A corrected place name can keep the original camera gate.
        before, after = [{k:v for k,v in doc['cameras'][key].items() if k != 'label'}
                         for doc in data]
        assert before == after, key
        if engine == 'cycles':
            for k in ('samples', 'width', 'solar', 'solar_diameter', 'exposure', 'denoise'):
                assert reports[0][key].get(k) == reports[1][key].get(k), (key, k)
        for col, base in enumerate(sets):
            suffix = 'png' if engine == 'cycles' else reports[col].get('stills','png')
            if suffix not in ('png','jpg'):
                raise ValueError(suffix)
            path = base / (key + '.' + suffix)
            with Image.open(path) as im:
                if sheet is None:
                    src = im.size
                    h = round(width * im.height / im.width)
                    sheet = Image.new('RGB', (2 * width + 4, len(shots) * (h + 4) - 4), '#fcfaf7')
                assert im.size == src
                sheet.paste(im.convert('RGB').resize((width, h), Image.Resampling.LANCZOS),
                            (col * (width + 4), row * (h + 4)))
            print(key, col, hashlib.sha256(path.read_bytes()).hexdigest())
    with dest.open('xb') as f:
        sheet.save(f, format='JPEG', optimize=True, quality=91, subsampling=0)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('before', type=Path)
    ap.add_argument('after', type=Path)
    ap.add_argument('dest', type=Path)
    ap.add_argument('shots', nargs='+')
    ap.add_argument('--width', type=int, default=600)
    ap.add_argument('--engine', choices=['views', 'cycles'], default='cycles')
    args = ap.parse_args()
    pair(args.before, args.after, args.shots, args.dest, args.width, args.engine)
