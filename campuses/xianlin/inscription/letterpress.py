"""Study the two different archive signs and the three vertical hall letters.

All photographs, local tracing marks and derived geometry stay in the owner's
workspace. The relief crosses an edge in the school panorama. Intersect rays
with both cube planes before measuring the metal strokes.
"""

import argparse
import hashlib
import json
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'campus'))
from epigraphy import mask_geometry, encode

ARCHIVES = 'https://dawww.nju.edu.cn/images/default/26ad370b5eaf47bda12553c5deb5d7b.jpg'
IMAGES = {
    'archive.jpg': '06f2da24cc6255171d69826b59255f388b115412634ca2788306a06caad46e3c',
    '3-05_l3_f_1_2.jpg': 'd085357d5c4e3b9b6890dfd0a6e153f5d22badce71e16bcec2fe7a05f774b4a1',
    '3-05_l3_u_5_2.jpg': '01e33240a2d32dd78249244b7ce85f8f5735088f414c5abbf851bec18f673b6d',
}


def photo(root, name):
    path = root / name
    if hashlib.sha256(path.read_bytes()).hexdigest() != IMAGES[name]:
        raise ValueError('Check the capture and its use terms before continuing: ' + name)
    return cv.imread(str(path), cv.IMREAD_COLOR)


def rectify(image, quad, width, height):
    target = np.float32([(0, 0), (width, 0), (width, height), (0, height)])
    transform = cv.getPerspectiveTransform(np.float32(quad), target)
    return cv.warpPerspective(image, transform, (width, height), flags=cv.INTER_CUBIC)


def frames(folder):
    raw = photo(folder, 'archive.jpg')
    if raw.shape[:2] != (2268, 4032):
        raise ValueError('Check camera orientation')
    # The two nameplates are on different planes. The eaves project ~3.72 m
    # beyond the brickwork of the portal. Fit them separately.
    low = np.float32([(58, 136), (880, 150), (879, 324), (59, 283)]) * 1230 / 920 + [2000, 1000]
    room = rectify(raw, low, 3510, 640)[86:540, 620:2824]
    edge = np.float32([(374, 416), (772, 390), (772, 470), (374, 486)]) * 1800 / 1100 + [1510, 0]
    top = rectify(raw, edge, 2056, 330)
    # Full front-face coordinates. Negative y goes above the upper edge.
    y, x = np.mgrid[-300:220:0.5, 430:836:0.5].astype('f')
    f = photo(folder, '3-05_l3_f_1_2.jpg')
    u = photo(folder, '3-05_l3_u_5_2.jpg')

    def sample(tile, i, j):
        return cv.remap(tile, i, j, cv.INTER_CUBIC, borderMode=cv.BORDER_REPLICATE)

    # Use rays through pixel centres. The upper tile spans row 2048:2560.
    c = 1279.5
    ratio = 1280 / (c - y)
    a = sample(f, x - 512, y)
    b = sample(u, c + (x - c) * ratio - 512, c + 1280 * ratio - 2048)
    hall = np.where((y < -0.5)[:, :, None], b, a)
    teach = rectify(hall, [(190, 82), (530, 212), (499, 1017), (155, 900)], 392, 998)
    return {'room': room, 'top': top, 'teach': teach}


def blur(a, sigma):
    return cv.GaussianBlur(np.float32(a), (0, 0), sigma)


def disc(diameter):
    return cv.getStructuringElement(cv.MORPH_ELLIPSE, (diameter, diameter))


def clean(mask, minimum, closing, opening, hole):
    out = cv.morphologyEx(np.uint8(mask), cv.MORPH_CLOSE, disc(closing))
    out = cv.morphologyEx(out, cv.MORPH_OPEN, disc(opening))
    for value, area in [(1, minimum), (0, hole)]:
        _, labels, stats, _ = cv.connectedComponentsWithStats(np.uint8(out == value))
        tiny = stats[:, cv.CC_STAT_AREA] < area
        tiny[0] = False
        out[tiny[labels]] = 1 - value
    return out


def fields(plates):
    # Reflective characters on red brick. Weight the blue and green channels
    # to retain the warmer faces but ignore the mortar and their cast shadows.
    b, g, r = map(np.float32, cv.split(plates['room']))
    signal = blur(g * 0.62 + b * 0.38 - (r - g) * 0.64, 1.78)

    def lower(t):
        return clean(signal > t, 428, 5, 5, 211)

    room = lower(40)
    room[:, :470] = lower(35)[:, :470]
    room[:, 1600:] = lower(42)[:, 1600:]

    b, g, r = map(np.float32, cv.split(plates['top']))
    top = np.uint8((r - g < 22) & (r - b < 33) & (g > 113))
    region = np.zeros_like(top)
    for x1, x2, y in [(51, 432, 322), (872, 1230, 319), (1679, 2023, 319)]:
        region[:y, x1:x2] = 1
    top &= region
    # Exclude the edge of the canopy and two support rods.
    for a, b, c, d in [
        (304, 330, 0, 205),
        (311, 330, 240, 431),
        (276, 312, 949, 960),
        (207, 284, 935, 958),
        (312, 330, 850, 1663),
        (306, 330, 1718, 1749),
        (311, 330, 1669, 2056),
    ]:
        top[a:b, c:d] = 0
    top = clean(top, 850, 5, 14, 280)

    im = plates['teach']
    _, g, r = map(np.float32, cv.split(im))
    v = np.float32(cv.cvtColor(im, cv.COLOR_BGR2GRAY)) * 0.6 + r * 0.35 + g * 0.05
    # Bright metal above a darker reveal. Reject wall courses outside
    # the three signs before extracting the connected raised components.
    smooth = blur(v, 2.45)
    score = (smooth - blur(v, 21)) + 0.16 * (smooth - np.roll(smooth, -24, 0))
    teach = score > 3.7
    for a, b, c, d in [
        (0, 30, 0, 392),
        (0, 998, 0, 35),
        (0, 998, 355, 392),
        (0, 170, 285, 392),
        (288, 357, 0, 392),
        (564, 693, 266, 392),
        (630, 692, 0, 392),
        (715, 784, 318, 392),
        (825, 885, 286, 392),
        (957, 998, 0, 392),
    ]:
        teach[a:b, c:d] = False
    return {'room': room, 'top': top, 'teach': clean(teach, 530, 9, 12, 318)}


def retouch(masks, path):
    # Keep small local corrections outside the public distribution.
    # A positive width adds a stroke, a negative width separates highlights.
    patches = {k: [] for k in masks}
    if path:
        patches = json.loads(path.read_text(encoding='utf-8'))
    if patches.keys() != masks.keys():
        raise ValueError('Expected room, top and teach')
    output = {}
    for k, m in masks.items():
        a = m.copy()
        for width, *pts in patches[k]:
            xy = np.asarray(pts, dtype=np.int32).reshape(-1, 2)
            if (
                not isinstance(width, int)
                or abs(width) > 24
                or len(xy) < (2 if width else 3)
                or (xy < 0).any()
                or (xy >= np.array(m.shape[::-1])).any()
            ):
                raise ValueError(('Review tracing mark', k, width))
            if width:
                cv.polylines(a, [xy], False, int(width > 0), abs(width))
            else:
                cv.fillPoly(a, [xy], 0)
        delta = np.count_nonzero(m != a) / np.count_nonzero(m)
        if delta > 0.24:
            raise ValueError(('Too much retouching. Review the capture and mask.', k, delta))
        print('Tracing', k, 'changed pixels / initial ink', round(delta, 5), flush=True)
        output[k] = clean(blur(255 * a, 2.35 if k == 'room' else 3.1) > 129, 218, 3, 6, 86)
    return output


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('photos', type=Path)
    cli.add_argument('out', type=Path)
    cli.add_argument('--brush', type=Path)
    a = cli.parse_args()
    cv.setNumThreads(1)
    images = frames(a.photos)
    raw = fields(images)
    marks = retouch(raw, a.brush)
    a.out.mkdir(exist_ok=False)
    data = {}

    def write(name, key, label, y0, y1):
        ink = marks[name][y0:y1]
        if ink[0].any() or ink[-1].any() or ink[:, 0].any() or ink[:, -1].any():
            raise ValueError('Check complete stroke coverage: ' + key)
        contour = mask_geometry(ink, 72, tol=1.05)
        if not contour.is_valid or contour.is_empty:
            raise ValueError('Invalid contour ' + key)
        shape = encode([contour])[0]
        data[key] = {
            'text': label,
            'source': ARCHIVES if name != 'teach' else 'https://vr.nju.edu.cn/ · xl-3-05',
            'geometry': shape,
        }
        for suffix, value in [
            ('', images[name][y0:y1]),
            ('_mask', ink * 255),
            ('_initial', raw[name][y0:y1] * 255),
        ]:
            if not cv.imwrite(str(a.out / (key + suffix + '.png')), value):
                raise OSError('Cannot save proof')
        print(key, label, len(shape['faces']), round(shape['width'] / shape['height'], 3))

    write('room', 'archive', '南京大学档案馆', 0, 454)
    write('top', 'eaves', '淮安楼', 0, 330)
    for key, text, y0, y1 in [
        ('thought', '思', 0, 315),
        ('good', '善', 315, 652),
        ('hall', '堂', 652, 998),
    ]:
        write('teach', key, text, y0, y1)
    result = dict(
        captures=IMAGES,
        brush=hashlib.sha256(a.brush.read_bytes()).hexdigest() if a.brush else None,
        plates=data,
    )
    (a.out / 'mounted.json').write_text(
        json.dumps(result, ensure_ascii=False, allow_nan=False, separators=(',', ':')), encoding='utf8'
    )


if __name__ == '__main__':
    main()
