"""Conservative pass on measured nib centres, with bounded shift and width."""

from pathlib import Path
import argparse
import cv2
import json
import numpy as np
from scipy import ndimage
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sign_planes import FINGERPRINTS, NAMES, PIXELS


def adjust(draft, register, out):
    cv2.setNumThreads(1)
    if json.loads((register / 'alignment.json').read_bytes())['input_sha256'] != FINGERPRINTS:
        raise ValueError('Unexpected register')
    doc = json.loads(draft.read_bytes())
    if ''.join(v[0] for v in doc['glyphs']) != NAMES:
        raise ValueError('Six hand drawn characters expected')
    for i, (char, lines) in enumerate(doc['glyphs']):
        gray = cv2.imread(str(register / f'{i}.png'), 0).astype(float)
        if gray.shape != (PIXELS, PIXELS):
            raise ValueError('Check register scale')
        north = i < 3
        d = gray - np.median(gray)
        # Require positive contrast on the illuminated metal. Don't trace the cast shadows.
        signal = np.clip((d - (7 if north else 6)) / (52 if north else 24), 0, 1)
        signal = cv2.GaussianBlur(signal, (0, 0), 2)
        new = []
        shifts = []

        def probe(v):
            return ndimage.map_coordinates(
                signal, v.reshape(-1, 2).T[::-1], order=1, mode='nearest'
            ).reshape(v.shape[:-1])

        for line in lines:
            original = np.array(line, float).reshape(-1, 3)
            if not (
                2 <= len(original) <= 50
                and np.isfinite(original).all()
                and 0 < original.min()
                and original.max() < PIXELS
                and original[:, 2].max() <= 32
            ):
                raise ValueError('Invalid stroke')
            controls = original.copy()
            for it in range(3):
                vec = np.gradient(controls[:, :2], axis=0)
                length = np.linalg.norm(vec, axis=1, keepdims=True)
                if length.min() < 1e-6:
                    raise ValueError('Ambiguous stroke tangent')
                t = vec / length
                n = np.stack([-t[:, 1], t[:, 0]], axis=-1)
                uv = controls[:, None, :2]
                idx = np.arange(-23, 24)
                w = (
                    np.maximum(10.5, original[:, 2] * 1.03 + 3)
                    if north
                    else np.maximum(13.0, original[:, 2] * 1.1 + 3)
                )
                locations = uv + n[:, None, :] * idx[None, :, None]
                strength = (
                    0.5 * probe(locations)
                    + 0.25 * probe(locations + t[:, None, :] * 3.5)
                    + 0.25 * probe(locations - t[:, None, :] * 3.5)
                )
                support = strength * np.exp(-0.5 * (idx[None] / w[:, None]) ** 2)
                energy = support.sum(1)
                avg = (support * idx).sum(1) / np.maximum(4.0, energy)
                force = avg[:, None] * n
                force = force * 0.77 + 0.23 * ndimage.gaussian_filter1d(force, 0.84, axis=0)
                k = 0.8 if north else 0.99
                newpos = controls[:, :2] + force * k
                total = newpos - original[:, :2]
                distance = np.linalg.norm(total, axis=1, keepdims=True)
                limit = 6 if north else 10
                controls[:, :2] = original[:, :2] + total * np.minimum(1, limit / np.maximum(distance, 0.1))
                # 11 percent max nib adjustment. End taper remains unchanged.
                scale = 1 + np.clip(
                    (strength.sum(1) * 0.495 - (original[:, 2] + (2 if north else 4))) * 0.04, -0.10, 0.11
                )
                scale[original[:, 2] < 4] = 1.0
                controls[:, 2] = original[:, 2] * scale
            new.append([float(q) for q in np.round(controls, 1).ravel()])
            shifts.extend(np.linalg.norm(controls[:, :2] - original[:, :2], axis=1))
        doc['glyphs'][i][1] = new
        print(char, len(shifts), float(np.mean(shifts)), max(shifts))
    doc['description'] += (
        ' 依据字面亮度在笔画法线方向局部微调。北面每点移动最多6个工作像素，东面最多10个，半径修正不超过11%。'
    )
    with out.open('x') as stream:
        stream.write(json.dumps(doc, ensure_ascii=False, separators=(',', ':'), allow_nan=False) + '\n')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for n in ('draft', 'register', 'out'):
        cli.add_argument(n, type=Path)
    adjust(**vars(cli.parse_args()))
