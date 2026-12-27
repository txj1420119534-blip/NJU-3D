"""Offline calculation of 10 cameras, image residuals, plan and level comparisons."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from shapely.geometry import shape

HERE = Path(__file__).resolve().parent
SURVEY = HERE.parent/'survey'
sys.path[:0] = [str(HERE), str(SURVEY)]
from bundle import read_marks, solve
import vectors

# Before-adjustment section widths, plan IDs, and adopted local Z, measured at
# grade on grid6. Repeated picks are separate sections in the same photograph.
WIDTH = {
    'w448870001': (4.75, -3.9, 6, [(300,336.5,315), (302,338,552)]),
    'w188116865': (4.75, -3.4, 4, [(28,67.2,216), (34,72.5,490)]),
    'w164252647': (3.59, -1.7, 5, [(434,460,750), (425,449,775)]),
    'w164252642': (4.59, -1.7, 5, [(539,564,756), (530,554,780)]),
    'w164252644': (4.71, -1.1, 5, [(889,936,765), (895,942,785)]),
    'w187478938': (6.1, -.10, 9, [(428,453,674)]),
    'w187478937': (6.1, -.10, 9, [(691,715,674)]),
    'w448870015': (7.65, -1., 9, [(432,475,840)]),
    'w99661844': (7.65, -1.1, 9, [(667,710,840)]),
}
# Visible retaining-wall cap, not the water surface. Sample at two vertical
# hypotheses and flag the construction-era east basin as unmeasurable.
BANK = {
    5: (-1.75, [(420,714), (477,736), (537,748), (575,754), (669,762),
                (749,762), (857,753)]),
    9: (-.1, [(400,665), (485,665), (560,663), (620,663), (689,662), (745,661)]),
}
# Plan corner indices and relative pad Z in grid6. These reference heights
# never enter bundle adjustment.
PLAN = {
    'gym': ('w99814425', -3.60, {'NW':0, 'SW':3, 'SE':6, 'NE':9}),
    'tower': ('w99814435', -1.48, {'W':6, 'E':7}),
    'teach1': ('r2531860', -1.41, {'SW':3}),
    'teach2': ('r2531861', -1.41, {'SW':4}),
    'pan': ('r2531870', -3.10, {'SW':9}),
    'lib': ('r14737621', 0., {'SE':18}),
}
# A failed tree-occluded ground corner is retained in marks.csv. The test
# below compares visible horizontal bands higher up on the same facade.
BANDS = [
    {7:(117.7,385.9), 4:(1095.6,491.8), 8:(335.8,524.6)},
    {7:(120.6,395.7), 4:(1091.4,503.3), 8:(337.,538.8)},
    {7:(123.1,405.2), 4:(1087.9,514.4), 8:(338.5,553.)},
]


def save(path, obj):
    with path.open('x', encoding='utf8') as f:
        json.dump(obj, f, ensure_ascii=False, allow_nan=False, indent=1)
        f.write('\n')


def stat(v):
    q = np.array(v)
    return {'n': int(len(q)), 'median': float(np.median(q)), 'p90': float(np.quantile(q, .9)),
            'rms': float(np.sqrt(np.mean(q**2))), 'max': float(q.max())}


def intersections(block, geo):
    marks, kinds = read_marks()
    check, test_errors, hold = {}, [], []
    for name, obs in marks.items():
        if kinds[name] != 'check':
            continue
        p, err = block.free_point(obs)
        size = np.linalg.norm(err, axis=1)
        test_errors.extend(size)
        rays = block.rays(np.array(list(obs)), list(obs.values()))
        angle = np.rad2deg(np.arccos(np.clip((rays@rays.T).min(), -1., 1.)))
        # Predict a *third* image, not a refit to all available observations.
        loo = {}
        if len(obs) > 2:
            for i, uv in obs.items():
                x, _ = block.free_point({j:v for j,v in obs.items() if j != i})
                d = block.project(i, x)-uv
                loo[i+1] = d.round(3).tolist()
                hold.append(float(np.linalg.norm(d)))
        check[name] = dict(xyz=p.round(3).tolist(), max_angle_deg=round(float(angle),2),
                           frames=[i+1 for i in obs], closure_px=stat(size),
                           withheld_frame_delta_px=loo,
                           caution=bool(size.max()>3. or angle<12.))
    for prefix, (key, z, labels) in PLAN.items():
        ring = np.array(geo[key].exterior.coords)
        for suffix, idx in labels.items():
            row = check[prefix+suffix]
            p = np.array(row['xyz'])
            row.update(osm=key, corner=idx, xy_delta_m=(p[:2]-ring[idx]).round(3).tolist(),
                       pad_z=z, roof_above_adopted_pad_m=round(float(p[2]-z),3))
    return check, stat(test_errors), stat(hold)


def cross_sections(block, geo):
    rows = {}
    for code, (prior, z, view, picks) in WIDTH.items():
        line = geo[code]
        samples = []
        for left, right, y in picks:
            uv = [(left,y), (right,y)]
            p = block.intersect(view-1, uv, z)
            q = sh.Point(p.mean(axis=0))
            u = line.project(q)
            start = line.interpolate(max(0., u-3.)).coords[0]
            d = np.array(line.interpolate(u+3.).coords[0])-start
            n = np.array([-d[1],d[0]])/np.linalg.norm(d)

            def normal_width(points):
                return abs(float((points[1]-points[0])@n))

            w = normal_width(p)
            dz = max(abs(normal_width(block.intersect(view-1,uv,z+t))-w) for t in (-2,2))
            samples.append(dict(xy_m=p.mean(axis=0).round(2).tolist(),
                                axis_offset_m=round(line.distance(q),3), width_m=round(w,3),
                                z2_sensitivity_m=round(dz,3)))
        rows[code] = dict(frame=view, z=z, baseline_width_m=prior, samples=samples)
    return rows


def banks(block, geo):
    boundary = geo['w99814416.2'].exterior
    rows = {}
    for view,(z,uv) in BANK.items():
        samples = []
        for v in uv:
            q = sh.Point(block.intersect(view-1,v,z)[0])
            foot = boundary.interpolate(boundary.project(q))
            delta = np.array(q.coords[0])-foot.coords[0]
            h = block.intersect(view-1,v,z+2)[0]-q.coords[0]
            samples.append(dict(xy_m=np.round(q.coords[0],2).tolist(),
                                delta_xy_m=delta.round(2).tolist(),
                                z2_sensitivity_m=round(float(np.linalg.norm(h)),2)))
        rows[view] = dict(z=z, samples=samples)
    return rows


def sensitivity(points):
    cases = {}
    for label, controls in [('strong_pose',dict(gps=.66,scale=1.4)),
                            ('weak_pose',dict(gps=2.,scale=.72)),
                            ('no_roofs',dict(use_roofs=False)),
                            ('higher_ground',dict(offset=1.5))]:
        trial = solve(**controls)
        marks, _ = read_marks()
        shift = {k:(trial.free_point(marks[k])[0]-v['xyz']).round(3).tolist() for k,v in points.items()}
        cases[label] = dict(delta_xyz_m=shift, intrinsics_px=trial.K.round(3).tolist())
    return cases


def compare_live(site_files, report):
    """Repeat the grade and drawn-width comparisons against an assembled stage."""
    sys.path.insert(0, str(HERE.parent/'campus'))
    from ground import Site
    from cartography import width
    site = Site(*site_files)
    rows = {}
    for key in ('goal_centre', 'basketball_22', 'basketball_23',
                'gateGrassNE', 'gateGrassNW', 'axisFigure'):
        x,y,z = report['checks'][key]['xyz']
        elevation = site.point(x,y)
        rows[key] = dict(terrain_m=elevation, delta_m=round(z-elevation,3),
                         caution=report['checks'][key]['caution'])
    before, after, widths = [], [], {}
    crossings = site_files[-1]/'crossings.json'
    decks = {}
    if crossings.exists():
        data = json.loads(crossings.read_text(encoding='utf8'))
        decks = {r['id']:r['width_m'] for r in data['crossings'] if r['type']=='bridge'}
    for key, detail in report['widths'].items():
        nominal = width(site, key)
        drawn = decks.get(key, nominal)
        widths[key] = dict(nominal_m=nominal, generated_bridge_m=decks.get(key))
        for sample in detail['samples']:
            before.append(abs(sample['width_m']-detail['baseline_width_m']))
            after.append(abs(sample['width_m']-drawn))
    return dict(ground=rows, widths=widths, before_m=stat(before), current_m=stat(after))


def run(dst, alternatives, site_files=None):
    if dst.exists():
        raise FileExistsError(dst)
    block = solve()
    raw = vectors.project(json.loads((SURVEY/'xianlin.geojson').read_text(encoding='utf8')))
    geo = {q['id']:shape(q['geometry']) for q in raw['items']}
    points, closure, held = intersections(block, geo)
    manual = block.point < block.nmanual
    err = np.linalg.norm(block.residual, axis=1)
    bands = np.array([block.free_point(obs)[0] for obs in BANDS])
    report = {
        'attribution': '© OpenStreetMap contributors · ODbL 1.0. '
                       'Sparse image measurements after 西安兵马俑 · CC BY-SA 4.0. See README.md.',
        'sensor_px': [1200,900], 'iterations': block.iterations,
        'frame_counts': dict(Counter((block.frame+1).tolist())),
        'shared_f_cx_cy_px': block.K.tolist(), 'manual_fit_px': stat(err[manual]),
        'feature_fit_px': stat(err[~manual]), 'point_closure_px': closure, 'held_frame_px': held,
        'checks': points, 'widths': cross_sections(block,geo),
        'canal_wall': banks(block,geo), 'east_basin': 'earthworks visible; no waterline fit',
        'library_bands_m': bands.round(3).tolist(),
        'library_band_steps_m': (-np.diff(bands[:,2])).round(3).tolist(),
        'sensitivity': sensitivity(points) if alternatives else {},
    }
    if site_files:
        report['comparison'] = compare_live(site_files, report)
    cams, rays = block.cameras(), {}
    for i,key in enumerate(cams):
        xyz = block.X[block.point[block.frame == i]]
        rays[key] = list(zip(xyz.tolist(),block.project(i,xyz).tolist()))
    dst.mkdir(parents=True)
    save(dst/'cameras.json',cams)
    save(dst/'projection.json',rays)
    save(dst/'report.json',report)
    print('Cameras',len(cams),'iterations',block.iterations,'observations',len(err))
    for key in ('manual_fit_px', 'feature_fit_px', 'point_closure_px', 'held_frame_px'):
        print(key, report[key])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--sensitivity', action='store_true')
    parser.add_argument('--site', type=Path, nargs=4,
                        metavar=('VECTORS', 'LIBRARY', 'GROUPS', 'GRID'))
    opt = parser.parse_args()
    run(opt.output,opt.sensitivity,opt.site)
