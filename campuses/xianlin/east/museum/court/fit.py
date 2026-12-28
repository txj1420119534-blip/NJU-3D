"""The museum drop-off is visible under the grille in VR note four.

Use the existing camera (not refitted here), intersect the four near kerb
observations with a locally level plane and compare with the registered road.
Scope and attribution: see ../README.md. Distances are metres.
"""

from pathlib import Path
import sys
import json
from math import degrees, atan2, asin
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import measure

EDGE = np.array([[4, 428.0], [334, 448.5], [500, 462.0], [710, 481.0]])
LAMP = np.array([281, 302])
LEVEL = -0.061
PITCH = -0.107
BREAK = -22.30
ROUTE = 'w99661842'


def ray(q, xy):
    return np.r_[(xy - q[7:9]) / q[3], 1.0] @ measure.rotation(q[:7])


def sample(q, z):
    directions = np.stack([ray(q, uv) for uv in EDGE])
    return q[:3] + directions * ((z - q[2]) / directions[:, 2:])


def cart(pts):
    y = pts[:, 1] - BREAK
    return np.stack([np.ones(len(y)), np.maximum(y, 0), np.minimum(y, 0)], 1)


def recover(q, z):
    pts = sample(q, z)
    b = cart(pts)
    # Keep both runs downhill in plan toward the north. The short return
    # only covers two metres in the image, so regularise it to the road.
    slope = np.array([[0, 0, 0.78]])
    coeff = np.linalg.lstsq(np.vstack([b, slope]), np.r_[pts[:, 0], 0.78 * PITCH], rcond=None)[0]
    x = b @ coeff
    pts[:, 0] = x
    err = measure.project(q, pts) - EDGE
    return dict(
        level=z, fold=coeff.tolist(), rms=float(np.sqrt(np.sum(err**2) / len(err))), points=pts.tolist()
    )


def solar(q):
    v = ray(q, LAMP)
    at = q[:3] + v * ((-71.18 - q[0]) / v[0])
    v /= np.linalg.norm(v)
    # Reflection in a vertical plane facing local west.
    toward = (v * [-1.0, 1.0, 1.0]) @ measure.BASIS
    return dict(
        local_hit=at.tolist(),
        direction=toward.tolist(),
        grid_bearing=degrees(atan2(*toward[:2])) % 360,
        altitude=degrees(asin(toward[2])),
    )


def fit():
    _, photo, _ = measure.photo('WestStep', measure.VIEWS['WestStep'])
    q = photo['local_camera']
    x = recover(q, LEVEL)
    if x['rms'] > 4 or abs(x['fold'][0] + 104) > 1.3:
        raise ValueError('Check road inversion')
    x.update(
        solar=solar(q),
        sensitivity=[recover(q, h) for h in (-0.21, 0.08)],
        eye=q[:3].tolist(),
        size=[716, 512],
        limits='Use a new measurement for absolute grade. The low sun is inferred from a single reflection.',
    )
    return x


if __name__ == '__main__':
    print(json.dumps(fit(), indent=2))
