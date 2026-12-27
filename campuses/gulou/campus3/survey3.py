"""Recompute grades and ground in the 02 topology. See notes/survey-03.md."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import spsolve

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'campus2'))
import terrain
from terrain import survey


def controls(raw, levels):
    """Use the original pads, deliberate basement drops and sports-field grouping."""
    ground = terrain.Ground(levels)
    for b in raw['buildings']:
        key, pose = b['asset'], b['pose']
        if key:
            pad = terrain.move(terrain.plan(key).union(terrain.yard(key)), pose)
            pad = pad.buffer(.075, join_style='mitre')
        else:
            pad = sh.Polygon(b['ring'])
        i = ground.add(pad, pose[:2])
        if key == 'north':
            north = i
        if key == 'west':
            ground.slopes[i] = (pose, -8.95365, 7.16292, -1.423631)
        if key in ('wu', 'xin'):
            ground.slopes[i] = (pose, -6.12, 6.12, -3.45)
    fields = {}
    groups = {}
    for code, kind, frame, _ in raw['sports']:
        if kind != 'athletics':
            key = 0 if -350 < frame[0] < -100 and frame[1] > -150 else code
            groups.setdefault(key, {})[str(code)] = survey.rect(frame, *frame[3:])
    for group in groups.values():
        shape = sh.union_all(list(group.values()))
        i = ground.add(shape, shape.centroid.coords[0])
        fields.update({k: i for k in group})
    pond = raw['pond'][:2]
    water = ground.add(sh.Point(*pond).buffer(11), pond)
    gates = [ground.add(sh.Point(x, y).buffer(10), (x, y))
             for label, x, y in raw['report']['gates'] if label]
    ground.smooth(north)
    if ground.z[north] != 0 or fields.keys() != raw['field_z'].keys():
        raise ValueError('Unexpected plan or datum')
    return ground, fields, water, gates


def smooth(z, fixed, xy, face):
    """Screened membrane energy on real triangles, including the narrow slivers."""
    a, b, c = xy[face].transpose(1, 0, 2)
    det = (b[:, 0]-a[:, 0])*(c[:, 1]-a[:, 1]) - (b[:, 1]-a[:, 1])*(c[:, 0]-a[:, 0])
    if np.min(det) <= 0:
        raise ValueError('Expected upward-facing ground')
    def derivative(axis):
        data = (np.stack((b[:, axis]-c[:, axis], c[:, axis]-a[:, axis],
                          a[:, axis]-b[:, axis]), axis=1) / det[:, None])
        return coo_matrix((data.ravel(), (np.repeat(np.arange(len(face)), 3), face.ravel())),
                          shape=(len(face), len(z))).tocsr()
    dx, dy = derivative(1), -derivative(0)
    area = det/2
    mass = np.bincount(face.ravel(), weights=np.repeat(area/3, 3))/7**2
    out = z.copy()
    weight = np.ones(len(face))
    for _ in range(5):
        penalty = diags(area*weight)
        h = dx.T@penalty@dx + dy.T@penalty@dy + diags(mass)
        out[~fixed] = spsolve(h[~fixed][:, ~fixed], (mass*z - h[:, fixed]@z[fixed])[~fixed])
        grade = np.hypot(dx@out, dy@out)
        weight = .5*weight + .5*(1 + np.clip(grade/.12-1, 0, 4)**2 * 4)
    return out


def recalculate(raw, levels):
    if not np.allclose(raw['report']['origin'], levels['origin_utm50n'], atol=.001, rtol=0):
        raise ValueError('UTM reference changed')
    field, fields, water, gates = controls(raw, levels)
    surface = raw['surface']
    vert, face = np.array(surface['vertices']), np.array(surface['faces'])
    xy = vert[:, :2].copy()
    ii, _ = field.index.query(sh.points(xy), predicate='dwithin', distance=.004)
    fixed = np.zeros(len(vert), dtype=bool)
    fixed[ii] = True
    edges = np.unique(np.sort(np.vstack((face[:, [0, 1]], face[:, [1, 2]], face[:, [2, 0]])), axis=1), axis=0)
    length = np.linalg.norm(xy[edges[:, 0]]-xy[edges[:, 1]], axis=1)
    if np.min(length) <= 0:
        raise ValueError('Degenerate edge')
    paved = np.isin(surface['index'], [surface['materials'].index(k) for k in ('walk', 'asphalt')])
    routes = np.zeros(len(vert), dtype=bool)
    routes[face[paved]] = True

    def stats(z):
        slope = abs(z[edges[:, 0]] - z[edges[:, 1]])/length
        def metric(v):
            return [round(float(x), 5) for x in np.percentile(v, (50, 95, 99, 100))]
        return dict(land=metric(slope[length > 1]),
                    paved_nodes=metric(slope[(length > 1) & np.all(routes[edges], axis=1)]))

    initial = field.elevation(xy)
    z = smooth(initial, fixed, xy, face).round(5)
    report = dict(surface_only=True, filter=levels['method'], radius_m=levels['kernel_radii_m'],
                  sources=levels['source'], comparisons=levels['comparisons'], grade_metrics={},
                  slope_percentiles=[50, 95, 99, 100], slope_fraction=dict(
                      previous=stats(vert[:, 2]), before_smoothing=stats(initial), final=stats(z)),
                  fixed_nodes=int(fixed.sum()), free_nodes=int((~fixed).sum()))
    if np.max(abs(z[fixed]-initial[fixed])) > .000006 or not np.isfinite(z).all():
        raise ValueError('A fixed pad moved or elevation is invalid')
    vert[:, 2] = z
    surface['vertices'] = vert.tolist()
    core = raw['report']['terrain']
    core.update(z_min_m=round(float(z.min()), 3), z_max_m=round(float(z.max()), 3),
                source=levels['credit'], crosscheck=levels['comparisons']['03']['GLO30'],
                aw3d30_check=levels['comparisons']['03']['AW3D30'], levels=[],
                p95_edge_grade=stats(z)['land'][1], max_edge_grade=stats(z)['land'][-1])
    for b, h in zip(raw['buildings'], field.z):
        key = b['asset']
        if key:
            report['grade_metrics'][key] = [b['grade'], h]
            core['levels'].append((key, h))
        b['grade'] = h
    report['field_old_new'] = [raw['field_z'], {k: field.z[i] for k, i in fields.items()}]
    report['gates_old_new'] = [raw['gate_z'], field.z[gates].tolist()]
    raw['field_z'] = report['field_old_new'][1]
    raw['gate_z'] = report['gates_old_new'][1]
    raw['fountain_z'] = field.z[water]
    return report


def main(previous, dest):
    dest.mkdir(exist_ok=True, parents=True)
    raw = json.loads((previous/'metric.json').read_text())
    levels = json.loads((HERE/'survey_levels.json').read_text())
    previous_z = np.array(raw['surface']['vertices'])[:, 2]
    report = recalculate(raw, levels)
    for name, data in [('metric', raw), ('survey', report)]:
        with (dest/(name+'.json')).open('x') as f:
            json.dump(data, f, ensure_ascii=False, allow_nan=False,
                      indent=2 if name == 'survey' else None, separators=(',', ':'))
            f.write('\n')
    if (previous/'atlas.html').exists():
        html = (previous/'atlas.html').read_text()
        a, b = html.split('const grades=')
        grades = {str(o['id']): o['grade'] for o in raw['buildings']}
        html = a + 'const grades=' + json.dumps(grades) + '; const facts=' + b.split('; const facts=', 1)[1]
    else:
        geo = survey.generate(survey.SNAPSHOT)
        html = terrain.atlas_page(dict(raw, ground=geo['ground']))
    with (dest/'atlas.html').open('x') as f:
        f.write(html.replace('GULOU CAMPUS　 /　 02', 'GULOU CAMPUS　 /　 03'))
    sys.path.insert(0, str(HERE))
    from survey_plate import plate
    with (dest/'terrain.png').open('xb') as f:
        plate(raw, previous_z, report).save(f, format='PNG')
    print(report['grade_metrics'], report['slope_fraction'], flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('previous', type=Path)
    parser.add_argument('dest', type=Path)
    args = parser.parse_args()
    main(args.previous, args.dest)
