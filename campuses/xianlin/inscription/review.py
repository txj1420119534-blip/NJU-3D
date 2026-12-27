"""Compare rectified source masks to the old and reopened upper faces at equal height."""
import argparse
import json
from pathlib import Path

import cv2
import numpy as np


def overlap(a, b):
    return round(float(np.count_nonzero(a & b) / np.count_nonzero(a | b)), 5)


def overlay(path, key, caps, output):
    photo = cv2.imread(str(path / f'{key}.png'))
    mask = cv2.imread(str(path / f'{key}_mask.png'), cv2.IMREAD_GRAYSCALE)
    x, y, w, h = cv2.boundingRect(mask)
    # A contour runs between pixel centres, not between outer pixel edges.
    w, h = w-1, h-1
    centre = np.array([x+.5*w, y+.5*h])
    coords = []
    for version in ('original', 'reopened'):
        p = np.array(caps[version])
        lo, hi = p.min(axis=(0, 1)), p.max(axis=(0, 1))
        coords.append((p-(lo+hi)*.5) * [h, -h] / (hi-lo)[1])
    pad = int(max(np.abs(a[:, :, 0]).max() for a in coords) + h*.24)
    height = round(h*1.28)
    middle = centre + np.round([pad, height*.5]-centre)
    shape = (pad*2, height)
    shift = np.column_stack((np.eye(2), middle-centre))
    canvas = cv2.warpAffine(photo, shift, shape, borderValue=(48,37,29))
    target = cv2.warpAffine(mask, shift, shape, flags=cv2.INTER_NEAREST) != 0
    rasters = []
    for triangles in coords:
        # Four times the working resolution for stable edge-pixel coverage.
        field = np.zeros((height*4, pad*8), np.uint8)
        for tri in np.int32(np.round((triangles+middle)*4+1.5)):
            cv2.fillConvexPoly(field, tri, 255)
        rasters.append(cv2.resize(field, shape, interpolation=cv2.INTER_AREA))
    panels = [canvas]
    for raster, colour in zip(rasters, [[209, 206, 201], [154, 209, 243]]):
        panels.append(np.uint8(np.array([48,37,29]) + raster[:, :, None]/255 *
                               (np.array(colour)-[48,37,29])))
    sheet = np.vstack(panels)
    cv2.imwrite(str(output / f'{key}.png'), sheet)
    return dict(original_iou=overlap(target, rasters[0] >= 128),
                reopened_iou=overlap(target, rasters[1] >= 128))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('traces', type=Path)
    cli.add_argument('copies', type=Path)
    cli.add_argument('out', type=Path)
    args = cli.parse_args()
    args.out.mkdir(exist_ok=False)
    cv2.setNumThreads(1)
    scans = json.loads((args.copies / 'caps.json').read_text())
    scores = {}
    for key, caps in scans.items():
        scores[key] = overlay(args.traces, key, caps, args.out)
        print(key, scores[key])
    (args.out / 'scores.json').write_text(json.dumps(scores, indent=2))
    for key, s in scores.items():
        if s['reopened_iou'] < .91 or s['reopened_iou'] <= s['original_iou']:
            raise ValueError(('Check source, crop and orientation', key, s))


if __name__ == '__main__':
    main()
