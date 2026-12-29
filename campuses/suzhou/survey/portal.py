"""Off-axis gate checks. G14 at 1160×652 and A17 at 1080×598.

Manual observations at main outline vertices, independent of rasterization.
Only G14 has a recorded focal length. Rectification, sensor gate, camera
locations and shifts are inferences. No images are used by this program.
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/'campus')]
from geometry import wing, read_model, AXIS
from visibility import hits
from shifted import shifted

# Sizes, principal point, focal length in pixels, local x, z and facing sign.
REF = {'G14': (1160, 652, 583, 355, 16*1160/36, 26.4, .66, 1),
       'A17': (1080, 598, 536, 429, 542, -80., 1.46, -1)}
KEYS = {'G14': 'WaterShift', 'A17': 'WestShift'}
# Named pairs: observed left/right pixels, expected part, and a neighbourhood
# on the old and revised assemblies (x, distance to the axis, height). Closest
# actual vertices are selected, not the ideal coordinates passed below.
READINGS = {
    'G14': [
        ('crest', [269, 108, 899, 107], 'tianshu_pleats', (-9.7, 25.07, 19.58), (-20.3, 28.62, 23.107)),
        ('lower_fold', [269, 229, 899, 228], 'tianshu_pleats', (-9.7, 25.07, 9.98), (-20.3, 28.62, 12.12)),
        ('inner_pier', [437, 250, 731, 250], 'east_arcade', (-11.665, 14.22, 9.64), (-16.91, 12.42, 9.61)),
        ('pier_2', [385, 250, 781, 250], 'east_arcade', (-11.665, 18.72, 9.64), (-16.91, 16.86, 9.61)),
        ('pier_4', [279, 250, 886, 250], 'east_arcade', (-11.665, 27.72, 9.64), (-16.91, 25.74, 9.61)),
        ('pier_6', [173, 250, 993, 250], 'east_arcade', (-11.665, 36.72, 9.64), (-16.91, 34.62, 9.61)),
        ('centre_beam', [448, 260, 719, 260], 'east_arcade', (-22., 12., 8.39), (-20.5, 12.36, 9.11)),
    ],
    'A17': [
        ('crest', [73, 76, 997, 76], 'tianshu_pleats', (-39.9, 25.07, 19.58), (-46.4, 28.62, 23.11)),
        ('lower_fold', [73, 247, 997, 247], 'tianshu_pleats', (-39.9, 25.07, 9.98), (-46.4, 28.62, 12.12)),
        ('canopy', [72, 349, 999, 349], 'gate_garden', (-50.78, 17.79, 5.78), (-54.08, 22.3, 5.37)),
        ('pier_outer', [154, 370, 914, 370], 'gate_garden', (-50.23, 13.71, 5.11), (-53.34, 18.69, 4.38)),
        ('pier_inner', [273, 370, 795, 370], 'gate_garden', (-50.23, 9.29, 5.11), (-53.34, 12.83, 4.38)),
        ('pier_foot', [154, 458, 914, 458], 'gate_garden', (-50.23, 13.71, -.08), (-53.34, 18.7, .51)),
    ]}


def evaluate(model, ref, tool, out, spp, previous):
    meta, streams = read_model(model)
    w, h, cx, cy, f, x, z, side = REF[ref]
    eye = np.array([*wing(x, 57.), z])
    target = np.array([*wing(-20.3 if side > 0 else -46.4, 57.), z])
    if not previous:
        cam = meta['cameras'][KEYS[ref]]
        assert np.allclose(eye, cam['eye']) and np.allclose(target, cam['target'])
        assert np.allclose(np.array(cam['offset'])*w, [cx-w/2, cy-h/2])
        assert abs(cam['lens']*w/36-f) < .001
    parts = {p['key']: p for p in meta['parts']}
    rows, points = [], []
    for label, marked, mesh, before, current in READINGS[ref]:
        v, _, _, tr = streams(parts[mesh])
        assert len(tr) == 1 and np.allclose(tr[0], (0., 0., 0., AXIS, 1.))
        a, b, t = before if previous else current
        for k in (-1, 1):
            d = np.linalg.norm(v-[a, (48 if previous else 57)+k*side*b, t], axis=1)
            X, Y, Z = map(float, v[np.argmin(d)])
            projection = np.array([cx, cy])+f*np.array([side*(Y-57), z-Z])/(side*(x-X))
            observed = marked[:2] if k == -1 else marked[2:]
            points.append((*wing(X, Y), Z))
            rows.append(dict(feature=label, side=k, part=mesh, observed=observed,
                             xyz_local=np.round([X, Y, Z], 3).tolist(),
                             pixel=projection.round(2).tolist(),
                             error_px=round(float(np.linalg.norm(projection-observed)), 3)))
    for row, sight in zip(rows, hits(meta, streams, eye, points, pad=.29)):
        row['sight'] = sight
    err = np.array([row['error_px'] for row in rows])
    if tool:
        shifted(tool, model, meta, out/ref, KEYS[ref]+'.png', eye, target,
                (w, h), (cx, cy), f, spp)
    return dict(width=w, height=h, principal=[cx, cy], focal_px=f,
                eye=eye.tolist(), target=target.tolist(), previous=previous, samples=spp,
                rms_px=round(float(np.sqrt(np.mean(err**2))), 3),
                largest_px=float(err.max()), blocked=sum(row['sight']['blocked'] for row in rows),
                rows=rows)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('model', type=Path)
    ap.add_argument('out', type=Path)
    ap.add_argument('--previous', action='store_true')
    ap.add_argument('--tool', type=Path)
    ap.add_argument('--samples', type=int, default=4)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    report = {}
    for ref in REF:
        rec = evaluate(args.model, ref, args.tool, args.out, args.samples, args.previous)
        report[ref] = rec
        print(ref, rec['rms_px'], rec['blocked'],
              [(r['feature'], r['side'], r['sight']['part']) for r in rec['rows'] if r['sight']['blocked']])
    (args.out/'sightlines.json').write_text(json.dumps(report, indent=2)+'\n')
