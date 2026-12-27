"""Cross-check four Du Xia parapet corners without changing the building or cameras.

Pixel measurements below are at 1200 x 900, scaled from Wikimedia Commons
"南大仙林校区航拍20211219" 01, 02, 05, 08 and 09 by 西安兵马俑
(CC BY-SA 4.0, see ../registration/README.md for individual links).
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'registration')]
from plan import BASE, xyz
from bundle import solve

# SW, NW, NE, SE. None marks a corner outside the frame or not identified.
READINGS = {
    1: ((507.9, 360.), (520.5, 332.1), (672.3, 326.4), (688.8, 360.9)),
    2: ((521.7, 605.7), (529.5, 587.7), (653.7, 586.2), (666.6, 606.9)),
    5: ((1100.7, 475.2), (888., 344.1), (1124.7, 287.4), None),
    8: ((110.1, 372.), None, (39.3, 257.7), (227.1, 257.4)),
    9: ((333., 505.5), (397.5, 389.7), (744.9, 389.1), (807., 503.7)),
}
NAMES = ('SW', 'NW', 'NE', 'SE')


def measure():
    block = solve()
    x0, y0, x1, y1 = BASE
    model = np.array([xyz(x, y, 23.95) for x, y in
                      ((x0, y0), (x0, y1), (x1, y1), (x1, y0))])
    corners, rays, points = {}, [], []
    for j, name in enumerate(NAMES):
        obs = {i-1: row[j] for i, row in READINGS.items() if row[j] is not None}
        frames, pixels = np.array(list(obs)), np.array(list(obs.values()))
        rays.append((frames, pixels))
        q, closure = block.free_point(obs)
        points.append(q)
        omitted = []
        for i, uv in obs.items():
            prediction, _ = block.free_point({k: v for k, v in obs.items() if k != i})
            omitted.append(np.linalg.norm(block.project(i, prediction) - uv))
        corners[name] = dict(
            model_m=model[j].tolist(), triangulation_m=q.tolist(),
            delta_m=(q-model[j]).tolist(), frames=(frames+1).tolist(),
            observed_px=pixels.tolist(), closure_px=np.linalg.norm(closure, axis=1).tolist(),
            leave_one_out_px=omitted,
        )

    def project_error(v):
        rotation = Rotation.from_rotvec([0., 0., v[3]])
        pose = rotation.apply(model) + v[:3]
        return np.concatenate([block.project(i, p) - uv for p, (i, uv) in zip(pose, rays)])

    # Sensitivity only. Fixed lengths, no tilt about the ground plane.
    zero = np.zeros(4)
    fit = least_squares(lambda v: project_error(v).ravel(), zero, loss='soft_l1')
    if not fit.success:
        raise RuntimeError(fit.message)

    def lengths(q):
        return {edge: np.linalg.norm(q[u]-q[v]) for edge, u, v in
                (('south', 0, 3), ('west', 0, 1), ('north', 1, 2), ('east', 2, 3))}

    def summary(v):
        residuals = np.linalg.norm(project_error(v), axis=1)
        return dict(observations=len(residuals), median_px=np.median(residuals),
                    rms_px=np.sqrt(np.mean(residuals**2)), maximum_px=max(residuals))

    return dict(corners=corners, model_edges_m=lengths(model), measured_edges_m=lengths(points),
                as_modelled=summary(zero), rigid_trial=summary(fit.x),
                trial_translation_m=fit.x[:3].tolist(), trial_yaw_deg=np.degrees(fit.x[3]))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    output = parser.parse_args().output
    data = measure()
    with output.open('x') as f:
        json.dump(data, f, indent=2, allow_nan=False)
