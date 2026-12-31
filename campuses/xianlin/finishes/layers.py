"""Build a metric, linear-light surface atlas for a specific macro stage.

Input JPGs stay private. The archive binds its finish IDs to the evaluated
palette and is read-only. All other renderers still use the original maps.
"""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import io
import json
from pathlib import Path
import struct
import sys
import tempfile

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT.parent / 'campus')]
from recipes import FINISHES, KINDS, MANIFEST, SCANS, classify
from cache import verify


def fetch(folder, online):
    folder.mkdir(parents=True, exist_ok=True)
    jobs = [(folder / name, data, online) for key in SCANS for name, data in MANIFEST[key]['files'].items()]
    with ThreadPoolExecutor(max_workers=3) as pool:
        size = sum(pool.map(verify, jobs))
    print(f'{len(jobs)} verified 2K images, {size} bytes')


def slots(stage):
    # mirror macro.py's migration of old Duxia panes, including float rounding
    sys.path.insert(0, str(ROOT.parent / 'film/scope'))
    import macro

    rows = json.loads(stage.read_text())['materials']
    if not 0 < len(rows) <= 8192:
        raise ValueError('Check material slot count')
    fmt = struct.Struct('<8fii')
    old = io.BytesIO(struct.pack('<I', len(rows)) + b''.join(fmt.pack(*r['values']) for r in rows))
    out = io.BytesIO()
    macro.glazing(old, out, rows)
    expected = out.getvalue()
    names = []
    for row, values in zip(rows, fmt.iter_unpack(expected[4:]), strict=True):
        if not 0 <= values[8] < len(KINDS) or not np.isfinite(values[:8]).all():
            raise ValueError('Invalid material')
        names.append(classify(row['name'], KINDS[values[8]]))
    print(Counter(names), flush=True)
    return expected + bytes(FINISHES.index(s) for s in names)


def channels(folder, key):
    item = MANIFEST[key]
    src = {v['channel']: folder / k for k, v in item['files'].items()}

    rows = 2052 if key == 'rough_linen' else 2048

    def read(key, scalar=False):
        image = cv2.imread(str(src[key]), cv2.IMREAD_GRAYSCALE if scalar else cv2.IMREAD_COLOR)
        if image is None or image.shape[:2] != (rows, 2048):
            raise ValueError('Invalid scan size for ' + str(src[key]))
        if rows != 2048:
            # Preserve the entire repeat, including the last yarns, and
            # retain the original physical aspect in the UV transform.
            image = cv2.resize(image, (2048, 2048), interpolation=cv2.INTER_AREA)
        return (image if scalar else image[:, :, ::-1]).astype('f') / 255

    # Remove the original dye in linear light. Keep chromatic variation.
    rgb = read('colour')
    rgb = np.where(rgb > 0.04045, ((rgb + 0.055) / 1.055) ** 2.4, rgb / 12.92)
    avg = rgb.mean((0, 1), dtype=np.float64).astype('f')
    data = np.empty((2048, 2048, 8), dtype='f')
    data[:, :, :3] = np.minimum(rgb / avg, 255 / 64) * 64
    # A few of the photographed normal fields have a nonzero mean. Without
    # de-biasing, whole panels lean in the direction of the scanning light.
    normal = read('normal')[:, :, :2]
    data[:, :, 3:5] = 128 + (normal - normal.mean((0, 1), dtype=np.float64).astype('f')) * 255
    for i, k in enumerate(('height', 'roughness', 'cavity'), start=5):
        data[:, :, i] = read(k, True) * 255
    mean = data[:, :, 5:8].mean((0, 1), dtype=np.float64) / 255
    return data, (item['width_m'], item['height_m'], *mean)


def build(folder, stage, target, edge):
    if target.exists():
        raise FileExistsError(target)
    cv2.setNumThreads(1)
    info = slots(stage)
    with tempfile.TemporaryDirectory(dir=target.parent) as scratch:
        temp = Path(scratch) / 'atlas'
        with temp.open('xb') as f:
            f.write(b'XLfin003' + info)
            f.write(struct.pack('<I', len(SCANS)))
            for key in SCANS:
                data, info = channels(folder, key)
                f.write(struct.pack('<5fI', *info, edge))
                k = 2048
                # Average unquantized linear RGB, centred normals, roughness,
                # height and occlusion. Round only on the way out.
                while k:
                    if k <= edge:
                        np.clip(data, 0, 255, out=data)
                        np.rint(data).astype('u1').tofile(f)
                    k //= 2
                    if k:
                        # cv::INTER_AREA's fast path only supports <=4 planes.
                        data = (
                            data[::2, ::2] + data[::2, 1::2] + data[1::2, ::2] + data[1::2, 1::2]
                        ) * 0.25
                print(key, info[0], 'm', flush=True)
        target.hardlink_to(temp)
    print(target.stat().st_size, 'bytes')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder', type=Path)
    p.add_argument('--fetch', action='store_true', help='Download missing images from Poly Haven')
    p.add_argument('--stage', type=Path, help='scene/cache/stage.json from the current tour')
    p.add_argument('--output', type=Path)
    p.add_argument('--edge', type=int, choices=(512, 1024, 2048), default=2048)
    a = p.parse_args()
    if (a.stage is None) != (a.output is None):
        p.error('Supply --stage and --output together')
    fetch(a.folder, a.fetch)
    if a.stage:
        build(a.folder, a.stage, a.output, a.edge)
