"""Measure the two 16-bit Cycles boards and compare round trips offline.

Use the project Python (OpenCV and Pillow). The camera basis below projects
a measurement rectangle onto each coupon from studio.board. Compare the
planar face separately from the curved shoulder. These are *image* errors in
display space. A match does not gauge realism or engine compatibility.
"""

from pathlib import Path
import io
import sys
import json
import base64
import hashlib
import argparse
import cv2 as cv
from PIL import Image
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from recipes import CHIPS

names = dict(
    Wood='木纹与清漆层',
    Lacquer='颜料下的木纹',
    Bronze='氧化斑与金属底色',
    Louvres='横向拉丝纹理',
    Gate='砂粒与气孔',
    Brickwork='灰缝与砖角',
    Lime='薄灰的颗粒',
    Terrazzo='磨面与骨料边界',
    Covers='织物色差',
    Fabric='细纱方向与绒光',
    Hide='表面压纹',
    Gold='亮带宽度与金面斑点',
    Brushed='发丝纹与高光方向',
    Ground='浅划痕',
    Stone='阴影内的颗粒',
    Plinth='表面水痕',
    Terracotta='陶土气孔',
    Tablet='粗凿面',
    Bitumen='路面骨料',
    Paper='纸浆细纹',
    Linoleum='胶面高光',
    Facade='板材颗粒',
)


def luminance(v):
    return v[:, :, 0] * 0.0722 + v[:, :, 1] * 0.7152 + v[:, :, 2] * 0.2126


def ssim(x, y):
    def blur(a):
        return cv.GaussianBlur(a, (11, 11), 1.5)

    m, n = blur(x), blur(y)
    v, w, t = blur(x * x) - m * m, blur(y * y) - n * n, blur(x * y) - m * n
    a, b = 6.5025, 58.5225
    return (2 * m * n + a) * (2 * t + b) / (m * m + n * n + a) / (v + w + b)


def boxes(w, h, cols, j):
    scale = w / (1.89 if cols == 4 else 2.32)
    front = np.array([0.075, -3.3, 0.318])
    front /= np.linalg.norm(front)
    right = np.cross([0, 0, 1], front)
    right /= np.linalg.norm(right)
    up = np.cross(front, right)

    def project(x, y, z):
        return round(w / 2 + np.dot(right, (x, y, z)) * scale), round(h / 2 - np.dot(up, (x, y, z)) * scale)

    row, col = divmod(j, cols)
    x, z = (col - (cols - 1) / 2) * 0.448, ((1 if cols == 4 else 0.5) - row) * 0.316

    def bounds(a, b, t):
        u, v = project(x + a, 0, z + t)
        r, s = project(x + b, 0, z - t)
        if not (0 < u < r < w and 0 < v < s < h):
            raise ValueError('Frame cannot fit the board')
        return u, v, r, s

    return dict(
        plate=bounds(-0.215, 0.215, 0.151),
        front=bounds(-0.199, 0.138, 0.127),
        lip=bounds(0.145, 0.202, 0.127),
    )


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def load_pair(panel, columns):
    with Image.open(panel) as p:
        spp = int(p.info['cycles.ViewLayer.samples'])
    im = cv.imread(str(panel), cv.IMREAD_UNCHANGED)
    if im is None or im.dtype != np.uint16 or im.ndim != 3 or im.shape[2] != 3:
        raise ValueError('Expected a 16-bit RGB render from Cycles')
    h, w = im.shape[:2]
    if h != round(w * (9 if columns == 4 else 5) / 16) or not 320 <= w <= 8192 or spp < 1:
        raise ValueError('Wrong framing or sample count')
    return (w, spp), im


def preview(region):
    rgb = np.rint(region[:, :, ::-1].astype('f') / 257).astype('u1')
    out = io.BytesIO()
    Image.fromarray(rgb).save(out, 'WEBP', lossless=True, method=3, exact=True)
    out.seek(0)
    if not np.array_equal(np.asarray(Image.open(out).convert('RGB')), rgb):
        raise RuntimeError('Changed preview')
    return 'data:image/webp;base64,' + base64.b64encode(out.getvalue()).decode()


def measure(first, second):
    err = float(np.abs(first - second).mean())
    quality = float(ssim(luminance(first), luminance(second)).mean())
    return round(err, 4), round(quality, 4)


def compare(studio, panels):
    items = list(CHIPS)
    source = sha(studio / 'Surfaces.blend')
    records = {}
    for folder, render in panels:
        receipt = json.loads((folder / 'Transfer.json').read_bytes())
        fingerprint = sha(folder / 'Surfaces.glb')
        if receipt['source'] != source or receipt['glb'] != fingerprint:
            raise ValueError('Use the same studio, GLB and receipt as in catalogue.py')
        if list(receipt['slots']) != items or receipt['materials'] != len(items):
            raise ValueError('Both full boards are needed')
        size = receipt['size']
        if not isinstance(size, int) or size in records:
            raise ValueError('Use distinct integer bake resolutions')
        records[size] = receipt, render
    order = sorted(records, reverse=True)
    if len(order) > 2:
        raise ValueError('Compare one or two bakes at a time')
    origin = []
    tiers = [dict(size=k, sha=records[k][0]['glb'], samples=[]) for k in order]
    settings = None
    for key, cols, section in (('Surfaces', 4, items[:12]), ('Architecture', 5, items[12:])):
        file = key + '.png'
        chosen, ref = load_pair(studio / file, cols)
        if settings and chosen != settings:
            raise ValueError('The two boards should have the same width and sample count')
        settings = chosen
        for k, tier in zip(order, tiers, strict=True):
            receipt, render = records[k]
            given, trial = load_pair(render / file, cols)
            if given != settings:
                raise ValueError('Changed width or sample count on ' + key)
            for j, name in enumerate(section):
                period = receipt['slots'][name]['period_m']
                if period != records[order[0]][0]['slots'][name]['period_m']:
                    raise ValueError('Changed coverage of ' + name)
                area = boxes(*ref.shape[1::-1], cols, j)

                def crop(im, part):
                    x, y, r, s = area[part]
                    return im[y:s, x:r]

                if k == order[0]:
                    origin.append(
                        dict(
                            title=CHIPS[name][0],
                            key=name,
                            caption=names[name],
                            period=period,
                            image=preview(crop(ref, 'plate')),
                        )
                    )
                row = dict(image=preview(crop(trial, 'plate')))
                for part in ('front', 'lip'):
                    u, v = [crop(im, part).astype('f') * (255 / 65535) for im in (ref, trial)]
                    err, q = measure(u, v)
                    if part == 'front':
                        row.update(front=err, ssim=q)
                    else:
                        row.update(edge=err, edgeSSIM=q)
                tier['samples'].append(row)
            del trial
        del ref
    print('Width and sample count', settings)
    for tier in tiers:
        means = {
            k: round(float(np.mean([x[k] for x in tier['samples']])), 4)
            for k in ('front', 'ssim', 'edge', 'edgeSSIM')
        }
        print(tier['size'], means)
    return dict(origin=origin, tiers=tiers)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('studio', type=Path)
    p.add_argument('page', type=Path)
    p.add_argument(
        '--pair', nargs=2, type=Path, action='append', metavar=('TRANSFER', 'REHANG'), required=True
    )
    a = p.parse_args()
    cv.setNumThreads(1)
    data = compare(a.studio, a.pair)
    text = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(',', ':')).replace(
        '<', r'\u003c'
    )
    template = Path(__file__).with_suffix('.html').read_text(encoding='utf8')
    with a.page.open('x', encoding='utf8') as f:
        f.write(template.replace('/*INPUT*/', text))
    print(a.page.name, sha(a.page))


if __name__ == '__main__':
    main()
