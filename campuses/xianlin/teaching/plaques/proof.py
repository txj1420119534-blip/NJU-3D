"""Compare read-back metal fronts with each register. These are in-sample matches."""

from pathlib import Path
import sys
import json
import argparse
import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sign_planes import CENTRES, NAMES, PIXELS, PPM, FINGERPRINTS


def raster(tri):
    mask = np.zeros((PIXELS, PIXELS), np.uint8)
    for pts in tri:
        cv2.fillConvexPoly(mask, np.rint(pts * 64).astype('i'), 255, shift=6)
    return mask > 0


def bounds(vertices):
    low = vertices.min(axis=(0, 1))
    high = vertices.max(axis=(0, 1))
    return 0.5 * (low + high), high - low


def compare(folder, audit, out):
    cv2.setNumThreads(1)
    planes = json.loads((folder / 'alignment.json').read_bytes())
    if planes['input_sha256'] != FINGERPRINTS:
        raise ValueError('Plane register changed')
    audit_data = json.loads((audit / 'audit.json').read_bytes())['landmarks.blend']
    caps = json.loads((audit / 'faces.json').read_bytes())
    records = []
    out.mkdir(parents=True, exist_ok=False)
    board = np.full((2 * PIXELS + 4, 6 * PIXELS + 20, 3), (228, 233, 235), 'uint8')
    for i, letter in enumerate(NAMES):
        key = 'north' if i < 3 else 'east' + str(i - 2)
        placed = np.asarray(caps[key]['reopened'])
        all_old = np.asarray(caps[key]['original'])
        meta = audit_data['signs'][key]
        if (
            np.max(np.abs(bounds(placed)[0])) > 1e-4
            or np.max(np.abs(bounds(placed)[1] - meta['size'][:2])) > 1.0e-4
        ):
            raise ValueError('Metal front dimensions or centre differ')
        final = (placed + meta['centre'] - CENTRES[i]) * [PPM, -PPM] + PIXELS / 2
        if i < 3:
            # Each character lies well inside one third of the horizontal fascia.
            xmid = all_old[:, :, 0].mean(1)
            old = all_old[(xmid > -6 + 4 * i) & (xmid <= -2 + 4 * i)]
            score = final[abs(final[:, :, 0].mean(1) - PIXELS / 2) < PIXELS / 2]
        else:
            old = all_old
            score = final
        if np.min(score) < 0 or np.max(score) >= PIXELS:
            raise ValueError('Front outside the register')
        # Give the old type the new fitted centre and two dimensions. This
        # explicitly removes its placement error from the shape comparison.
        mid, dims = bounds(score)
        start, size = bounds(old)
        base = (old - start) * (dims / size) * [1, -1] + mid
        early, now = map(raster, (base, score))
        ref = cv2.imread(str(folder / f'{i}.png'), cv2.IMREAD_COLOR)
        gray = cv2.cvtColor(ref, cv2.COLOR_BGR2GRAY)
        excess = gray.astype(float) - np.median(gray)
        marks = []
        for k in (12, 18, 24):
            mask = excess >= k
            values = [float(np.sum(q & mask) / np.sum(q | mask)) for q in (early, now)]
            marks.append(
                dict(
                    threshold=k,
                    reference_area_px=int(mask.sum()),
                    normalized_type=values[0],
                    metal=values[1],
                )
            )
        records.append(
            dict(
                letter=letter,
                mesh=meta['name'],
                normalized_type_area=int(early.sum()),
                metal_area=int(now.sum()),
                tests=marks,
            )
        )
        print(letter, 'mask IoU', np.round([(r['normalized_type'], r['metal']) for r in marks], 3).tolist())

        # Identical display grid for the registered photograph and both
        # silhouettes. The first has been re-centred and resized above.
        def plane(mask):
            return np.where(
                mask[:, :, None], np.array([195, 205, 210], np.uint8), np.array([47, 58, 58], np.uint8)
            )

        strip = np.vstack((ref, plane(early), plane(now)))
        if not cv2.imwrite(str(out / f'{i}.png'), strip):
            raise IOError('Write comparison panel')
        for index, img in enumerate([ref, ref.copy()]):
            x = (i % 3 * 2 + index) * (PIXELS + 4)
            y = (i // 3) * (PIXELS + 4)
            if index:
                img[:] = plane(now)
            board[y : y + PIXELS, x : x + PIXELS] = img
    data = dict(measures=records, planes=planes, geometry=audit_data)
    (out / 'score.json').write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + '\n')
    if not cv2.imwrite(str(out / 'Proof.jpg'), board, [cv2.IMWRITE_JPEG_QUALITY, 96]):
        raise IOError('Proof sheet')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ('folder', 'audit', 'out'):
        cli.add_argument(key, type=Path)
    compare(**vars(cli.parse_args()))
