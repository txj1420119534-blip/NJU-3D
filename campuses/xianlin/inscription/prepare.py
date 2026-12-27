"""Rectify six house signs. Input photos and derived curves stay in private storage."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'campus')]
from epigraphy import check, encode, mask_geometry
from pins import GYM, PANOS


# Existing object key, library stem, literal plaque label, source, four facade marks
# clockwise from top left, rectified working size, BGR channel and threshold.
SIGNS = {
    'society': ('humanities', '社会学院', '7-05_f_3',
                [(141,117), (710,178), (707,282), (141,225)], (1840,368), 1, 169),
    'pan': ('landmarks', '电子科学与工程学院', '2-04_l_4',
            [(412,217), (1530,247), (1530,351), (412,325)], (3392,312), 2, 182),
    'zhu': ('landmarks', '地球科学与工程学院', '2-05_l_4',
            [(487,577), (1988,453), (1992,583), (490,695)], (3760,305), 2, 194),
    'kunshan': ('landmarks', '地理与海洋科学学院', '2-06_f_4',
                [(95,162), (1165,447), (1164,550), (91,279)], (3610,325), 2, 165),
    'south': ('landmarks', '左 涤 江 楼', '3-07_b_3',
              [(179,405), (545,451), (545,508), (176,466)], (1510,247), 1, 152),
    'gym': ('landmarks', '方肇周体育馆', 'commons',
            [(677,788), (910,785), (912,829), (677,831)], (1853,336), 1, 91),
}


def photo(folder, key, fetch):
    def read(name, url, sha):
        path = folder / name
        if fetch and not path.exists():
            raw = subprocess.check_output([
                'curl', '-fsSL', '--proto', '=https', '--retry', '1',
                '--max-time', '40', '--max-filesize', '16000000',
                '-A', 'NJU-3D study (https://github.com/txj1420119534-blip/NJU-3D)', url])
            check(raw, sha, name)
            with path.open('xb') as stream:
                stream.write(raw)
        data = check(path.read_bytes(), sha, name)
        return cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)

    if key == 'commons':
        return read('commons.jpg', *GYM)
    scene, face, level = key.split('_')
    specs = PANOS[key]
    rows, cols, _ = zip(*specs)
    canvas = np.zeros(((max(rows)-min(rows)+1)*512, (max(cols)-min(cols)+1)*512, 3), np.uint8)
    for row, col, sha in specs:
        r, c = (f'{v:02}' if level == '4' else str(v) for v in (row, col))
        url = (f'https://vr.nju.edu.cn/static/krpano/panos/xl-{scene}.tiles/'
               f'{face}/l{level}/{r}/l{level}_{face}_{r}_{c}.jpg')
        tile = read(f'{key}_{row}_{col}.jpg', url, sha)
        x, y = (col-min(cols))*512, (row-min(rows))*512
        canvas[y:y+512, x:x+512] = tile
    return canvas


def cube_fit(key, corners, size):
    """Recover relative scale on a vertical sign in a level 90° cube face."""
    if key not in PANOS:
        return corners, size
    rows, cols, _ = zip(*PANOS[key])
    half = {'3': 1280, '4': 2432}[key.split('_')[-1]]
    centre = half - (np.array((min(cols), min(rows))) - 1)*512
    a, b, c, d = np.float64(corners) - centre
    left, right = (a+d)/2, (b+c)/2
    if abs(right[1]) < .05*half or left[1]*right[1] <= 0:
        raise ValueError('Horizon too close for a stable depth ratio')
    # Rays through the end points of the horizontal centre line must land
    # at equal elevations. Fix the left depth to one focal length.
    ratio = left[1] / right[1]
    width = np.hypot(left[0]-right[0]*ratio, half*(1-ratio))
    height = max(d[1]-a[1], (c[1]-b[1])*ratio)
    ly, ry = np.array([0, height/2]), np.array([0, height/ratio/2])
    quad = np.array([left-ly, right-ry, right+ry, left+ly]) + centre
    return quad, (round(width/height*size[1]), size[1])


def trace(image, key, corners, size, channel, threshold):
    corners, size = cube_fit(key, corners, size)
    w, h = size
    dst = np.float32([(0,0), (w,0), (w,h), (0,h)])
    matrix = cv2.getPerspectiveTransform(np.float32(corners), dst)
    rect = cv2.warpPerspective(image, matrix, size, flags=cv2.INTER_CUBIC)
    # Remove single-pixel sensor and JPEG artifacts at the working resolution.
    smooth = cv2.GaussianBlur(rect[:, :, channel], (7, 7), 1.35)
    mask = np.uint8(smooth >= threshold)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    keep = np.flatnonzero(stats[:, cv2.CC_STAT_AREA] >= 48)
    mask = np.uint8(np.isin(labels, keep[keep != 0]))
    if n < 2 or mask[0].any() or mask[-1].any() or mask[:, 0].any() or mask[:, -1].any():
        raise ValueError('Crop touches an ink stroke')
    return rect, mask, encode([mask_geometry(mask, 32, tol=1.15)])[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('references', type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('--fetch', action='store_true')
    args = parser.parse_args()
    cv2.setNumThreads(1)
    if args.fetch:
        args.references.mkdir(parents=True, exist_ok=True)
    args.out.mkdir(parents=True, exist_ok=False)
    rows = {}
    for key, (library, label, source, *settings) in SIGNS.items():
        rect, mask, geom = trace(photo(args.references, source, args.fetch), source, *settings)
        cv2.imwrite(str(args.out / f'{key}.png'), rect)
        cv2.imwrite(str(args.out / f'{key}_mask.png'), mask * 255)
        rows[key] = dict(label=label, library=library, source=source, geometry=geom)
        print(key, source, label, len(geom['faces']), 'islands')
    with (args.out / 'outlines.json').open('x') as stream:
        json.dump(rows, stream, ensure_ascii=False, separators=(',', ':'))


if __name__ == '__main__':
    main()
