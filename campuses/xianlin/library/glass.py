"""Optional glass-film proof for the 2F entrance. Run only with permitted inputs.

Separate the nine SC characters on the inner glass from both the hand lettered
outer wall and the mounted calligraphy. The crest is too small in the frame to
infer internal strokes. Use a single-colour interpretation of the supplied
NJU shield. No pixels, logo curves or fonts are kept in the repository.
"""

import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
import sys

import cv2 as cv
import numpy as np
import shapely as sh
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'campus'))
from epigraphy import check, mask_geometry, polygons

SOURCE = 'https://www.nju.edu.cn/images/footer_logo.svg'
DIGEST = '9ab63be7c3bf697498a2ba422a5b52ba3d11123f2fa7a1e1c7b3f24e170fd684'
TITLE = '南京大学杜厦图书馆'


def shape(mask, minimum, epsilon):
    geometry = mask_geometry(mask, minimum, epsilon)
    geometry = sh.set_precision(geometry, 0.2)
    x0, y0, x1, y1 = geometry.bounds
    scale = np.asarray([x1 - x0, y1 - y0])
    parts = []
    for part in polygons(geometry):
        if part.area < minimum:
            continue
        part = sh.orient_polygons(part)
        index = {}

        def ring(r):
            return [index.setdefault(p, len(index)) for p in list(r.coords)[:-1]]

        loops = [ring(r) for r in (part.exterior, *part.interiors)]
        tris = sh.constrained_delaunay_triangles(part)
        faces = [ring(sh.orient_polygons(t).exterior) for t in tris.geoms]
        if abs(sum(t.area for t in tris.geoms) - part.area) > 1.0e-5:
            raise ValueError('Inconsistent counter')
        points = ((np.asarray(list(index)) - [x0, y0]) / scale - 0.5).tolist()
        parts.append(dict(loops=loops, faces=faces, points=points))
    if not parts:
        raise ValueError('Missing printed detail')
    return dict(parts=parts, aspect=float(scale[0] / scale[1]))


def shield(source):
    payload = check(source.read_bytes(), DIGEST, source.name)
    raw = subprocess.check_output(
        ['inkscape', '--pipe', '--export-width=1390', '--export-type=png', '--export-filename=-'],
        input=payload,
        stderr=subprocess.PIPE,
        timeout=30,
    )
    page = np.asarray(Image.open(io.BytesIO(raw)).convert('RGBA'))[:, :, 3]
    if page.shape != (1709, 1390) or page[1225:1255].max() > 120:
        raise ValueError('Unexpected field')
    alpha = np.pad(page[:1234], 16)
    edges, _ = cv.findContours(np.uint8(alpha > 127), cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)
    cover = cv.drawContours(np.zeros_like(alpha), edges, -1, 255, cv.FILLED)
    # The source is an inverse mark on a dark field. Preserve its keyline.
    halo = cv.dilate(cover, cv.getStructuringElement(cv.MORPH_ELLIPSE, (21, 21))) - cover
    return shape(cv.max(cv.subtract(cover, alpha), halo) > 128, 12, 0.86)


def title(font):
    # Use the Simplified Chinese face inside the collection. Fit the ink,
    # keeping the native counters at 60× the sampling of the film.
    family = ImageFont.truetype(str(font), size=904, index=2)
    if family.getname() != ('Noto Sans CJK SC', 'Bold'):
        raise ValueError('Expected Noto Sans CJK SC Bold')
    for char in TITLE:
        canvas = Image.new('L', (1136, 1136))
        ImageDraw.Draw(canvas).text((568, 582), char, font=family, fill=255, anchor='mm')
        yield shape(np.asarray(canvas) > 127, 35, 1.1)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('svg', type=Path)
    cli.add_argument('out', type=Path)
    cli.add_argument(
        '--font', type=Path, default=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc')
    )
    args = cli.parse_args()
    plate = dict(
        source=SOURCE,
        sha256=DIGEST,
        title=TITLE,
        crest=shield(args.svg),
        letters=list(title(args.font)),
        typeface='Noto Sans CJK SC Bold',
        font_sha256=sha256(args.font.read_bytes()).hexdigest(),
    )
    with args.out.open('x', encoding='utf-8') as stream:
        json.dump(plate, stream, ensure_ascii=False, separators=(',', ':'))
    print('Number of solids', *[len(p['parts']) for p in (plate['crest'], *plate['letters'])])


if __name__ == '__main__':
    main()
