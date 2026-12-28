"""Check the small second Jingwen polygon against the tower's exterior steps.

The source database labels it like the main building. Test the proposed 12-step
component and the vertical effect of tying the plaza to the street grade. Never
change the source polygon, fitting controls or the linked film scene.
"""

import argparse
import json
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares
import shapely as sh
from shapely.geometry import shape

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check import MARKS, rms, solve, write
from jingwen_survey import CORNERS, FAN, LAND, PLAZA

CAMERAS = np.array([4, 9])
KEY = 'w1584012239'


def footprint():
    return sh.Polygon([CORNERS[3], FAN, LAND, CORNERS[5]])


def test(block, z):
    # FAN and LAND refer to the lower and upper ends of the fold line between
    # the parallel broad treads and the triangular part tapering to the east.
    pts = np.array([np.r_[FAN, z + 0.076], np.r_[LAND, z + PLAZA]])
    uv = np.asarray([MARKS['stairs'], MARKS['flight']], dtype='f8')

    def difference(offset):
        pos = pts[:, None, :] + [0, 0, float(offset)]
        return block.project(CAMERAS, pos) / 0.3 - uv

    def fit(which):
        sol = least_squares(lambda dz: difference(dz[0])[:, which, :].ravel(), [0.0], bounds=(-6.0, 6.0))
        if not sol.success:
            raise ValueError(sol.message)
        return float(sol.x[0])

    def metric(d):
        return float(rms(d.reshape(-1, 2)))

    delta = fit([0, 1])
    held = {}
    for i, j in [(0, 1), (1, 0)]:
        dz = fit([i])
        held[f'{CAMERAS[j] + 1:02d}'] = dict(
            dz_from_other_m=dz,
            as_built_rms_px=metric(difference(0)[:, j]),
            trial_rms_px=metric(difference(dz)[:, j]),
        )
    return dict(
        ends_m=pts,
        observation_uv=uv,
        delta_uv=difference(0),
        as_built_rms_px=metric(difference(0)),
        trial_dz_m=delta,
        trial_rms_px=metric(difference(delta)),
        opposite_photo=held,
    )


def measure(file, z):
    site = json.loads(file.read_text())
    if site['crs'] != 'EPSG:32650' or site['origin_id'] != 'n1985941955':
        raise ValueError('Expected Du Xia frame')
    row = next(r for r in site['items'] if r['id'] == KEY)
    outline = shape(row['geometry'])
    fan = footprint()
    shared = outline.intersection(fan).area
    return dict(
        credit='05 and 10 © 西安兵马俑 (CC BY-SA 4.0), 2021-12-19. © OpenStreetMap contributors, ODbL 1.0. See README.md.',
        note='Fixed XY, common height trial only. The step corner plan also uses the obliques. Not an independent survey.',
        polygon=KEY,
        levels_tag=row['tags'].get('building:levels'),
        source_area_m2=outline.area,
        stair_area_m2=fan.area,
        intersection_m2=shared,
        over_source=shared / outline.area,
        over_stairs=shared / fan.area,
        grid_m=z,
        raw_pixels='4000 x 3000, rows stairs / flight, columns 05 / 10',
        grades={str(k): test(solve(offset=k), z) for k in (0, -1, 1)},
    )


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('vectors', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--grade', type=float, default=-1.48)
    a = p.parse_args()
    audit = measure(a.vectors, a.grade)
    write(a.output, audit)
    print(KEY, audit['over_source'])
    for k, row in audit['grades'].items():
        print(
            k,
            'RMS px',
            row['as_built_rms_px'],
            'trial m',
            row['trial_dz_m'],
            'trial RMS px',
            row['trial_rms_px'],
        )
