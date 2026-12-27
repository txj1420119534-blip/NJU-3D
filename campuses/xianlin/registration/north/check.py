"""NJU 2026-12 north-side registration. Offline, no source video needed."""
from pathlib import Path
import argparse
import json
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from solve import NAMES, XYZ, PAIRS, UV, camera, intersect, project, solve, stereo
from shapes import checks, court, profile, weather

sys.path.insert(0, str(HERE.parent.parent/'survey'))
from terrain import sample

LABEL = 'NJU 2026-12-21'
CREDIT = ('© OpenStreetMap contributors · ODbL 1.0. '
          'Modified Copernicus DEM GLO-30-F. See survey/NOTICE.txt.')


def write(dst, obj):
    def convert(value):
        if isinstance(value, np.ndarray):
            return value.tolist()
        if isinstance(value, np.generic):
            return value.item()
        raise TypeError(type(value).__name__)
    with dst.open('x', encoding='utf8') as f:
        json.dump(obj, f, default=convert, indent=1, ensure_ascii=False, allow_nan=False)


def surface(v, sam):
    """Only relative checks against the trend before civil or botanical work."""
    ground = sample()
    points = stereo(v)
    values = []
    for label, x0, x1, y0, y1 in [('EastHill', 93, 190, 680, 805),
                                   ('NWBelow', -70, -10, 880, 948),
                                   ('NorthSlope', -10, 66, 921, 960),
                                   ('SouthToe', -133, -8, 708, 805)]:
        x, y, z = points.T
        use = (x > x0) & (x < x1) & (y > y0) & (y < y1) & (abs(sam) < .3)
        data = points[use]
        if len(data) < 2:
            continue
        excess = np.array([h-ground(a, b) for a, b, h in data])
        values.append(dict(label=label, bounds=[x0, x1, y0, y1], n=len(data),
                           median_xyz=np.median(data, axis=0),
                           excess_over_dem_p10_50_90=np.percentile(excess, [10, 50, 90])))
    return values


def summary(poses, points, diff, sam):
    obs = profile(poses, points)
    obs['validation'] = checks(poses, obs['pad'])
    stats = dict(focal_px=poses[0, -1], poses=poses,
                 reprojection_rms_px=np.sqrt(np.mean((diff**2).sum(axis=2))),
                 reprojection_p50_90_100_px=np.percentile(np.linalg.norm(diff, axis=2), [50, 90, 100]),
                 pairs=len(PAIRS), sampson_p50_90_100_px=np.percentile(abs(sam), [50, 90, 100]))
    controls = {}
    for j, name in enumerate(NAMES):
        controls[name] = dict(solved_xyz=points[j], anchor=XYZ[j], observed=UV[j], errors_px=diff[j],
                              delta_xy=points[j, :2]-XYZ[j, :2])
        if j >= 4:
            controls[name]['xy_at_prior_z'] = np.array(
                [intersect(v, read, XYZ[j, 2])[:2] for v, read in zip(poses, UV[j])])
    return dict(credit=CREDIT, source='https://www.nju.edu.cn/info/3401/490641.htm',
                north=stats, observatory=obs, controls=controls, canopy=surface(poses, sam))


def trials():
    rows = {}
    cases = {
        'omit_North': dict(exclude=NAMES[:4]),
        'omit_Press': dict(exclude=NAMES[4:8]),
        'omit_History': dict(exclude=NAMES[8:12]),
        'omit_28_30': dict(exclude=NAMES[12:18]),
        'omit_Library': dict(exclude=NAMES[18:]),
        'omit_midfield': dict(exclude=NAMES[4:12]),
        'near_pad_60': dict(center_z=73.7),
        'near_pad_70': dict(center_z=83.7),
        'near_pad_74': dict(center_z=87.7),
        'lower_midfield': dict(offset=-3.),
        'shift_down': dict(principal=np.array([800., 465.])),
        'shift_up': dict(principal=np.array([800., 435.])),
        'weak_level_flight': dict(flat=5.),
        'weak_ties': dict(pair_sigma=25.)}
    for key, options in cases.items():
        poses, pts, diff, sam = solve(**options)
        obs = profile(poses, pts)
        metrics = checks(poses, obs['pad'])
        # The shift trials move the image origin. Report only parameters that do
        # not depend on a second projection with a different principal point.
        item = dict(first_pose=poses[0], centers=pts[:4], median_sampson_px=np.median(abs(sam)))
        if 'principal' not in options:
            item.update(pad=obs['pad'], plate_radius=obs['plate_radius'], plate_local_z=obs['plate_local_z'],
                        north_axis_m=obs['north_axis_m'], ridge_error_px=metrics['ridge_px'],
                        slab_error_px=obs['slab_mean_error_px'])
        if 'exclude' in options:
            item['check_xyz'] = {n: pts[NAMES.index(n)] for n in options['exclude']}
            item['check_px_at_prior'] = {
                n: np.array([project(v, XYZ[NAMES.index(n)]) for v in poses])-UV[NAMES.index(n)]
                for n in options['exclude'] if NAMES.index(n) >= 4}
        rows[key] = item
    return rows


def run(dst, pad=None, sensitivity=False):
    dst.mkdir(exist_ok=False, parents=True)
    result = solve(center_z=None if pad is None else pad+13.7)
    poses, points, diff, sam = result
    if np.median(abs(sam)) > .25 or np.median(np.linalg.norm(diff, axis=2)) > 3.:
        raise ArithmeticError('Unexpected registration residual')
    report = summary(*result)
    report['target_pad'] = pad
    court_info, campus = court(poses[0, -1])
    met, station = weather(poses[0, -1])
    report.update(court=court_info, weather=met)
    if sensitivity:
        report['trials'] = trials()
    cams, projection = {}, {}
    for j, (v, xyz) in enumerate([*station, campus, *((v, points) for v in poses)], 21):
        key = 'North_%02d'%j
        cams[key] = camera(v, LABEL+' · '+key)
        projection[key] = list(zip(xyz, project(v, xyz)))
    write(dst/'cameras.json', cams)
    write(dst/'projection.json', projection)
    write(dst/'report.json', report)
    print('North frames 24–26, fit RMS %.3f px, plate pad %.3f m' %
          (report['north']['reprojection_rms_px'], report['observatory']['pad']))
    print('Society 23 fit %.3f px, held-out %.3f px' %
          (court_info['fit_rms_px'], court_info['check_rms_px']))
    print('Weather 21 vs 22 median %.3f px' % np.median(met['adj_21_px']))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dst', type=Path, help='new output directory')
    parser.add_argument('--target-pad', type=float, help='add a soft prior on the two north dome centres')
    parser.add_argument('--sensitivity', action='store_true')
    args = parser.parse_args()
    run(args.dst, args.target_pad, args.sensitivity)
