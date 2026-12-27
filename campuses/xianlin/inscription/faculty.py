"""Prepare optional, private house lettering for the west science precinct.

Two different instances of 环境学院 occur at right angles. The lettering on
the 化学楼 is polished metal. Its highlights and its silhouette cannot be
recovered by the same threshold. Accept optional hand-measured variable-width
strokes in each of the seven rectified cells. No emblem artwork in the repo.
"""

import argparse
import json
from pathlib import Path
import sys

import cv2 as cv
import numpy as np
from scipy.interpolate import CubicSpline

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'campus'))
import shapely as sh
from epigraphy import check, encode, mask_geometry

# vr.nju.edu.cn/static/krpano/panos, from demo.xml
PINS = {
    'xl-5-07.tiles/r/l4/13/l4_r_13_01.jpg': '23ac976b8682801ea54b8de889347ef804a6b0590dcee34d5d00aa75e5e14a90',
    'xl-5-12.tiles/f/l3/1/l3_f_1_1.jpg': '4ca7c993cb38f925e68a2d0cb764106c98a79c3fa79dbb0bf3c92311aa93df1d',
    'xl-5-12.tiles/f/l3/1/l3_f_1_2.jpg': '40bd3b8e078febb48439c6d1084d916c87f5cf50bef6a3eaee756197cb2c3bc4',
    'xl-5-07.tiles/f/l4/11/l4_f_11_09.jpg': 'aee3f5efd34556d9e194b043a75836d024bb815958b1a66be3f80de2fe659b27',
    'xl-5-07.tiles/f/l4/11/l4_f_11_10.jpg': '38f4400096819c3d5c7d28ddaf66daecf655b507e37055ff1dacfec942ab9074',
    'xl-5-07.tiles/f/l4/11/l4_f_11_11.jpg': 'c06aef0c3f1b6fcf472fec9d586e553ba5eabc89524105087f5319b07eb5b778',
}


def warp(img, corners, w, h):
    mat = cv.getPerspectiveTransform(np.float32(corners), np.float32([[0, 0], [w, 0], [w, h], [0, h]]))
    return cv.warpPerspective(img, mat, (w, h), flags=cv.INTER_CUBIC)


def brush(strokes):
    """Lists of (u, v, radius), as percentages of a rectified square."""
    image = np.zeros((400, 400), 'u1')
    for stroke in strokes:
        c = np.asarray(stroke, dtype='d') * 4
        if c.ndim != 2 or c.shape[1] != 3 or c.min() < 0 or c.max() > 400:
            raise ValueError('Invalid stroke')
        lens = np.r_[0, np.linalg.norm(np.diff(c[:, :2], axis=0), axis=1).cumsum()]
        spline = CubicSpline(lens, c, bc_type='natural')
        for x, y, r in spline(np.linspace(0, lens[-1], max(2, round(2 * lens[-1])))):
            cv.circle(image, (round(x), round(y)), max(1, round(0.873 * r)), 255, -1, cv.LINE_AA)
    return cv.GaussianBlur(image, (7, 7), 1.22) > 112


def review(source, sizes, glyphs, scale, path):
    masks = []
    for size, glyph in zip(sizes, glyphs):
        box = np.zeros(size, 'u1')
        for part in glyph['faces']:
            vertices = (np.asarray(part['triangles']) * scale + glyph['centre']) * [1, -1]
            for piece in np.rint(vertices * 4).astype('i'):
                cv.fillConvexPoly(box, piece, 1, shift=2)
        masks.append(box)
    raw = np.hstack([cv.resize(a, (400, 400)) for a in source])
    take = np.hstack([cv.resize(m.astype('u1'), (400, 400)) for m in masks]) > 0
    overlay = raw.copy()
    overlay[take] = [61, 158, 245]
    sample = np.where(take[:, :, None], np.array([43, 35, 28]), [241, 246, 246]).astype('u1')
    out = np.vstack([raw, cv.addWeighted(raw, 0.44, overlay, 0.56, 0), sample])
    if not cv.imwrite(str(path), cv.resize(out, None, fx=0.5, fy=0.5, interpolation=cv.INTER_AREA)):
        raise OSError(path)


def prepare(folder, dst, strokes=None):
    cv.setNumThreads(1)
    pics = [
        cv.imdecode(np.frombuffer(check((folder / path).read_bytes(), sha, path), 'u1'), cv.IMREAD_COLOR)
        for path, sha in PINS.items()
    ]
    dst.mkdir(exist_ok=False, parents=True)
    vertical = warp(pics[0], [(179, 79), (282, 47), (276, 394), (175, 433)], 410, 1664)
    long = warp(np.hstack(pics[1:3]), [(159, 115), (819, 340), (819, 448), (159, 244)], 2560, 406)
    grille = warp(np.hstack(pics[3:]), [(385, 333), (1188, 429), (1188, 511), (385, 404)], 3360, 324)
    cells = [grille[:, i - 162 : i + 162] for i in [236, 731, 1232, 1710, 2181, 2646, 3113]]
    if not cv.imwrite(str(dst / 'cells.png'), np.hstack(cells)):
        raise OSError(dst)
    result = {}

    def trace(name, src, masks):
        shapes = [mask_geometry(m, 292 if name == 'environment_roof' else 140, 1.35) for m in masks]
        result[name] = encode(shapes)
        _, lo, _, hi = sh.total_bounds(shapes)
        review(src, [m.shape for m in masks], result[name], hi - lo, dst / (name + '.png'))

    upper = np.vsplit(vertical, 4)
    sharp = cv.addWeighted(vertical, 1.67, cv.GaussianBlur(vertical, (61, 61), 13), -0.67, 0.0)
    trace('environment_end', upper, np.vsplit(sharp[:, :, 1] < 123, 4))
    edge = cv.addWeighted(long, 2.0, cv.GaussianBlur(long, (0, 0), 13), -1.0, 0.0)
    keep = (edge[:, :, 1] < 131) & (edge[:, :, 2] < 176) & (long[:, :, 0] < 208)
    keep[369:] = False
    gaps = [23, 593, 1248, 1890, 2514]
    parts = [np.s_[:, i:j] for i, j in zip(gaps, gaps[1:])]
    trace('environment_roof', [long[k] for k in parts], [keep[k] for k in parts])
    if strokes:
        pen = json.loads(strokes.read_text())
        if len(pen) != 7:
            raise ValueError('Provide seven groups, 南京大学化学楼')
        trace('chemistry_west', cells, [brush(s) for s in pen])
    with (dst / 'faculty.json').open('x') as f:
        json.dump(result, f, ensure_ascii=False, allow_nan=False, separators=(',', ':'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('panos', type=Path)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--strokes', type=Path)
    opt = parser.parse_args()
    prepare(opt.panos, opt.directory, opt.strokes)
