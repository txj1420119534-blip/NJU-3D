"""Eight raised characters at the east end of Jingwen's concert hall.

Public builds use Noto Sans CJK SC. The optional private input consists of
verified university study tiles or the eight digitised outlines derived from
them. No download, image or outline is bundled.
See README.md for the source, name of each tile and private-use limits.
"""
from pathlib import Path
import hashlib
import json
import sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import shapely as sh

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'campus'))
from epigraphy import mask_geometry
from mesh import Mesh

TITLE = "敬文学生活动中心"
TILES = {
    'l4_r_09_06.jpg': 'f7ad707e3bd35a3f1ea1571d75580acfd8712b2f8013899d95721d33c37d8035',
    'l4_r_09_07.jpg': '22373247206ad6b8d3f70e4196487b71edb9700432646500299b2e615191aa4b',
    'l4_r_10_06.jpg': 'cfe8c26f2b7341018d249d3efeb78765224b6ed7ef97be73aeca84ab0a2dc280',
    'l4_r_10_07.jpg': '06d970acf68542bfb44f6433da08beffab3e775de6d5a3c5b4eeb0f6d7ea40f6',
    'l4_r_11_06.jpg': 'c8eb7a2882bcc29b878d9468e42a1f4eaa980479ced1141c59d543cd1d9b8ae9',
    'l4_r_11_07.jpg': '6e7838f443e71fcfbfb40b33e5f81244524307f1827be2fc3d30aa69c2d2c000',
}


# Digest of the eight polygons, including holes and orientation in the tile plane.
# Use the same studied contours when the photographs cannot travel with the model.
OUTLINE_DIGEST = '15b0d6167c8de053efb9278cbf1c0e87e8f8c09531b99bc42a3a476a8dccc3ef'


def cached(folder):
    path = Path(folder)/'relief.json'
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 100_000:
        raise ValueError('Expected a local relief.json')
    if any((folder/name).exists() for name in TILES):
        raise ValueError('Use either the six original tiles or relief.json in a separate directory')
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != OUTLINE_DIGEST:
        raise ValueError('Unexpected Jingwen contour version. Check source tiles and segmentation.')
    return [sh.geometry.shape(g) for g in json.loads(data)]


def record(source, output):
    cv2.setNumThreads(1)
    if (source/'relief.json').exists():
        raise ValueError('Supply original tiles in a separate directory')
    originals = list(shapes(source))
    payload = json.dumps([sh.geometry.mapping(p) for p in originals], sort_keys=True,
                         separators=(',', ':'), allow_nan=False).encode()
    if hashlib.sha256(payload).hexdigest() != OUTLINE_DIGEST:
        raise ValueError('Recheck segmentation and dependency versions before reusing this title')
    output.mkdir(mode=0o700)
    with (output/'relief.json').open('xb') as stream:
        stream.write(payload)
    if [obj.wkb for obj in originals] != [obj.wkb for obj in cached(output)]:
        raise ValueError('Polygon readback changed rings or order')


def study_masks(folder):
    tile = []
    for name, digest in TILES.items():
        data = (Path(folder)/name).read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError('Source changed. Recheck rights, crop and control marks on '+name)
        tile.append(cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_GRAYSCALE))
    image = np.block([tile[0:2], tile[2:4], tile[4:6]])[412:1138,470:562].astype(float)
    # A bright raised face and a darker shadow on the lower left. Keep the
    # brighter component. Uneven sky reflection affects the darker strokes.
    def blur(x, width):
        return cv2.GaussianBlur(x,(0,0),width)

    response = blur(image,.7)-.47*blur(image,7.6)-.53*blur(image.clip(162,185),11)
    cuts = [20,97,178,273,350,441,515,609,660]
    local = blur(image,.72)-blur(image,7.6)
    columns = [(17,87),(17,81),(16,81),(19,77),(15,80),(16,81),(20,76),(13,78)]
    for j,(lo,hi) in enumerate(zip(cuts, cuts[1:])):
        tone = local if j in (4,7) else response
        mask = np.uint8(tone[lo:hi] > (10.,10.,9.,11.,9.,6.,9.,7.5)[j])
        start,end = columns[j]
        mask[:,:start] = mask[:,end:] = 0
        n, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
        keep = [i for i in range(1,n) if stats[i,4] >= (70,57,70,61,73,85,94,115)[j]]
        if not keep:
            raise ValueError('Empty plaque mask')
        yield np.uint8(np.isin(labels, keep))*255


def shapes(folder):
    if folder is None:
        font = ImageFont.truetype('NotoSansCJK-Regular.ttc', 192, index=2)
        for letter in TITLE:
            img = Image.new('L', (256,256))
            ImageDraw.Draw(img).text((128,128), letter, font=font, anchor='mm', fill=255)
            yield mask_geometry(np.asarray(img)>127, 16.)
    elif (Path(folder)/'relief.json').exists():
        yield from cached(Path(folder))
    else:
        for mask in study_masks(folder):
            large = cv2.resize(mask, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)
            yield mask_geometry(cv2.GaussianBlur(large,(0,0),1.9)>110, 30., 1.4)


def relief(m, width, folder):
    cv2.setNumThreads(1)
    p = Mesh()
    for j, obj in enumerate(shapes(folder)):
        x, y, w, h = obj.bounds
        # Fractions preserve the photo's varied glyph proportions. Perspective
        # makes the right view ~18 percent narrower than a frontal reading.
        scale = 1.66/280 if folder else 1.54/180
        xy = np.array([scale*(1.14 if folder else 1.),scale])
        offset = np.array([width-2.80,23.56-j*1.84])
        origin = np.array([(x+w)/2, (y+h)/2])
        char = sh.transform(obj, lambda uv:(uv-origin)*xy + offset)
        if not 0.06 < char.area < 2.5:
            raise ValueError('Recheck engraving scale')
        p.horizontal('inlay', char, .143, .013)
    # XZ face, towards the south. Positive rotation sends +Z to -Y.
    v,f,_,smooth = p.arrays()
    v = v[:,[0,2,1]]
    v[:,1] *= -1
    sides = np.any(v[f,1] > -.139, axis=1)
    m.batch(np.where(sides,m.id('steel'),m.id('inlay')),v,f,smooth)


if __name__ == '__main__':
    import argparse
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('tiles', type=Path, help='Directory with six local study tiles')
    cli.add_argument('output', type=Path, help='New private directory for the plaque polygons')
    args = cli.parse_args()
    record(args.tiles, args.output)
    print('Verified', len(TITLE), 'outlines', OUTLINE_DIGEST)
