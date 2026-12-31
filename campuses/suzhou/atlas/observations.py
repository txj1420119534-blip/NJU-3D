"""End-to-end checks of survey, pixel depth, and reopened Blender witnesses.

All comparisons are in original frame pixels or scene metres. Alternative
poses reuse the same rounded model point and the published ray flags. They
do not constitute a second observation or a new occlusion test.
"""
from pathlib import Path
import argparse
import json
import math
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from records import read, digest, require
from calibration import project, verify_summary


def check_photos(index, survey, native, site, source):
    cameras, views = survey['cameras'], native['calibration']['cameras']
    north = 'horizon' in site['meta']
    require(cameras.keys() == views.keys() and native['calibration']['count'] ==
            survey['stats']['observations'] == (498 if north else 311), 'native observations')
    if north:
        require(survey['sources']['porch']==digest(source.parents[2]/'survey.json'),
                'wrong entrance survey')
        require(survey['stats']['reread']==14 and cameras['PondG14']['studies'][0]['role']=='reread',
                'G14 association')
    require(native['calibration']['maximum_px'] ==
            max(v['reprojection_px'] for v in views.values()) < .15, 'camera alignment')
    results = {}
    for name, c in cameras.items():
        count = 0
        for g in c['studies']:
            key = name+'/'+g['id']
            require(key not in results, key)
            rows = g['rows']
            count += len(rows)
            for k, used in [('fit', True), ('other', False)]:
                verify_summary([p for p in rows if p['fit'] == used], g[k])
            results[key] = {k:g[k] for k in ['fit','other']}
            if g.get('role')=='reread':results[key]['role']='reread'
            if g['id']=='porch':
                extras={}
                for p in rows:
                    if not p.get('alternatives'):continue
                    alternatives=p['alternatives']
                    for a in alternatives:
                        xy=project(site['cameras'][name],c['width'],c['height'])(a['world_m'])
                        require(math.dist(xy,a['px'])<.00001 and
                                abs(math.dist(p['mark'],a['px'])-a['error_px'])<.00001,
                                ('alternative changed',key,p['feature']))
                    extras[p['feature']]=alternatives
                require(sum(map(len,extras.values()))==views[name].get('comparisons',0)==
                        {'PondG14':2,'HallA17':4}.get(name,0),key)
                if extras:results[key]['comparisons']=extras
        require(count == views[name]['marks'] and
                all(c[k] == index['frames'][name][k] for k in ['width', 'height']), name)
    require(len(results) == survey['stats']['groups'] == (19 if north else 13), 'number of studies')
    model = read(source)
    require(digest(source) == survey['sources']['screenfit'], 'wrong facade profiles')
    group = next(s for s in cameras['FieldV127']['studies'] if s['id'] == 'screenfit')
    tests = [p for p in group['rows'] if not p['fit']]
    require(len(tests) == 2 and [p['feature'] for p in tests] == model['reused_by_slopefit']['V127']
            == ['upper','lower'], 'second use of facade observations')
    cases = {}
    for name in ['FieldV127','LaneV127']:
        c = project(site['cameras'][name], 1920, 1080)
        cases[name] = {}
        for p in tests:
            delta = c(p['world_m']) - p['mark']
            cases[name][p['feature']] = dict(dx_px=float(delta[0]), dy_px=float(delta[1]),
                                            distance_px=math.hypot(*delta))
            if name == 'FieldV127':
                require(abs(math.hypot(*delta)-p['error_px']) < .1, 'rounding')
    risks = {}
    for name in cameras if north else ['FieldV127','PoolA16','FieldA13']:
        for s in cameras[name]['studies']:
            for p in s['rows']:
                if not p['sight']['blocked'] and p['error_px'] > 12:
                    risks[name+'/'+s['id']+'/'+p['feature']] = p['error_px']
    return dict(stats=survey['stats'], by_study=results, published_visible_over_12_px=risks,
                screen_profiles=model['profiles'], reused_by_slopefit=model['reused_by_slopefit'],
                same_rounded_points_px=cases)


def check_native(index, report, north=False):
    audit = report['audit']
    frames = audit['frames']
    from gallery import SETS
    if north:
        from daylight import groups
        catalogue=groups()
    else:
        catalogue=SETS
    names={k for group in catalogue.values() for k in group.names()}
    require(index['frames'].keys() == frames.keys() == names and
            len(frames) == audit['cameras'] == (75 if north else 56),
            'incomplete native audit')
    for key, f in frames.items():
        require(f['count'] == index['frames'][key]['matches'] >= 50, key)
    for k, field in [('count','samples'),('secondary','secondary'),('diagonals','diagonals')]:
        require(sum(f[k] for f in frames.values()) == audit[field], field)
    for k in ['screen_px','surface_m','compressed_m','near_m','diagonal_m',
              'native_m','native_quantised_m']:
        peak = audit[k]
        require(max(f[k] for f in frames.values()) == peak['value'] ==
                frames[peak['worst']][k] and math.isfinite(peak['value']), k)
    require(audit['surface_m']['value'] < .002 and audit['screen_px']['value'] < .35,
            'surface mismatch')
    exceptions = audit['diagnostics']['native_over_limit']
    require(audit['native_over_limit'] == len(exceptions) <= audit['diagonals'],
            'unreported diagonal discrepancy')
    for p in exceptions:
        require(p['saved_ac_m'] < p['limit_m'] and p['quantised_ac_m'] < p['quantised_limit_m']
                and p['displacement_m'] <= .02 and frames[p['camera']]['diagonals'],
                'recheck native triangulation')
    probes = {k:report[k] for k in ['before_save_m','readback_m','edited_in_memory_m']}
    require(max(probes.values()) < .002, 'marker round trip')
    selections = report['selections']
    require(sum(len(d['points']) for d in selections) >= 6 and
            any('segment' in d for d in selections) and
            len({d['camera'] for d in selections}) >= 2, 'insufficient saved markers')
    return dict(audit={k:v for k,v in audit.items() if k != 'frames'}, errors=probes,
                input_sha256=[v['input'] for v in selections], saved=report['annotated'])


def observations(root, folder):
    q = root/'qa'
    site = read(root/'site/campus.json')
    native, photos, lookup = q/'relocation.json', q/'calibration.json', folder/'index.json'
    doc, survey, index = map(read, [native, photos, lookup])
    require(doc['index'] == digest(lookup) and doc['calibration']['source'] == digest(photos),
            'stale native audit')
    require(doc['version'] == index['blender'] == '4.5.16 LTS' and
            doc['model'] == digest(root/'site/mesh.bin') and
            doc['scene'] == digest(root/'site/campus.json'), 'published source')
    identity = {k:index[k] for k in ('project','scene','model')}
    require(all(survey[k] == doc[k] == v for k,v in identity.items()), 'source mix')
    return dict(**identity, survey=digest(photos), index=digest(lookup), native=digest(native),
                calibration=check_photos(index, survey, doc, site, q/'gates/screenfit/report.json'),
                blender=check_native(index, doc, 'horizon' in site['meta']))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--picks', type=Path)
    args = p.parse_args()
    result = observations(args.root, args.picks or args.root/'qa/picking')
    with args.output.open('x', encoding='utf-8') as dest:
        json.dump(result, dest, indent=1, ensure_ascii=False, allow_nan=False)
        dest.write('\n')
    print(result['calibration']['stats'])
    print(result['calibration']['same_rounded_points_px'])
    print(args.output, digest(args.output))
