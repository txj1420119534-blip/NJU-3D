"""Tie observed photo marks to the final camera gates without copying references.

Keep studies using different architectural features separate even if the
photograph or the solved camera is shared. The unit of a residual is a pixel
in the documented source crop. Do not pool residuals across image scales.
"""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/'campus')]
from geometry import wing
from gallery import SETS
from records import require, digest, read


GROUPS = {
    'linkfit': ('四层桥身与窗梃', .27, {'A19': 'LinkA19', 'G08': 'LinkG08'}),
    'roadfit': ('沿山路与遮阳屏', .235, {'A12': 'RoadA12'}),
    'bamboofit': ('竹院与玻璃廊', .119, {'A16R': 'GroveA16'}),
    'poolfit': ('石池与折翼', .152, {'A16L': 'PoolA16', 'A12': 'RoadA12'}),
    'screenfit': ('山墙与竖片', .21, {'A13': 'FieldA13', 'V127': 'FieldV127'}),
    'canopyfit': ('运动场看台', .24, {'A13': 'FieldA13', 'V127': 'FieldV127'}),
    'riverfit': ('北门与临河前庭', .069, {'A14': 'CourtA14', 'G15': 'CourtG15', 'G08': 'CourtG08'}),
}

ARTICLE = 'https://www.artsgroup.cn/zhonghengdongtai/rewenlianjie/2023-12-29/558.html'
SOURCES = {
    'A': ('中衡设计刊载的建成摄影', ARTICLE),
    'G08': ('校方图集 · 教学科研楼宇全景', 'https://njusz.nju.edu.cn/_t2379/ff/20/c68185a851744/page.htm'),
    'G15': ('校方图集 · 南雍楼', 'https://njusz.nju.edu.cn/_t2379/ff/1c/c68185a851740/page.htm'),
    'V127': ('校方宣传片 · 约 127 秒', 'https://njusz.nju.edu.cn/e6/bc/c67331a845500/page.htm')
}


def project(cam, w, h):
    """Reproject published millimetre-rounded coordinates through the SJ01 pose."""
    eye = np.array(cam['eye'])
    f = np.subtract(cam['target'], eye)
    f /= np.linalg.norm(f)
    x = np.cross(f, [0, 0, 1])
    x /= np.linalg.norm(x)
    roll = cam.get('roll', 0.)
    right = math.cos(roll)*x + math.sin(roll)*np.cross(x, f)
    down = np.cross(f, right)
    principal = np.multiply(cam.get('offset', [0., 0.]), w) + [w/2., h/2.]

    def xy(world):
        v = np.subtract(world, eye)
        require(v@f > 0, 'point behind camera')
        return principal+np.array([right@v, down@v])*cam['lens']*w/(36.*(f@v))
    return xy


def verify_summary(rows, report):
    require(report['count'] == len(rows), 'counts')
    clear = [p for p in rows if not p['sight']['blocked']]
    require(report['blocked'] == len(rows)-len(clear), 'foreground')
    for sub, key in ((rows, 'rms_px'), (clear, 'visible_rms_px')):
        if sub:
            rms = math.sqrt(sum(p['error_px']**2 for p in sub)/len(sub))
            require(abs(rms-report[key]) <= .00051, key)
        else:
            require(report[key] is None, key)


def gather(root):
    site = root/'site'
    gates = root/'qa/gates'
    d = read(site/'campus.json')
    frames = read(root/'qa/picking/index.json')
    require(frames['model'] == digest(site/'mesh.bin') and
            frames['scene'] == digest(site/'campus.json'), 'stale model')
    manifest = {k: (g.width, g.height) for g in SETS.values() for k in g.names()}
    parts = {v['key']: v['label'] for v in d['parts']}
    result, sources = {}, {}
    totals = Counter()
    for group, (title, pad, names) in GROUPS.items():
        src = gates/(group+'.json' if group == 'riverfit' else group+'/report.json')
        raw = read(src)
        datasets = next(raw[k] for k in ['views', 'photo', 'view'] if k in raw)
        require(set(datasets) == set(names), group)
        sources[group] = digest(src)
        for code, key in names.items():
            study = datasets[code]
            width, height = manifest[key]
            entry = frames['frames'][key]
            require(key == study['camera'] and
                    (width, height) == (study['width'], study['height']) ==
                    (entry['width'], entry['height']), key)
            cam = d['cameras'][key]
            cast = project(cam, width, height)
            ref, url = SOURCES['A' if code.startswith('A') else code]
            view = result.setdefault(key, dict(code=code, source=ref, url=url, width=width,
                height=height, focal_mm=cam['lens'], roll_rad=cam.get('roll', 0.),
                offset=cam.get('offset', [0., 0.]), studies=[]))
            require(view['code'] == code, 'mixed reference')
            rows = study['rows']
            verify_summary([p for p in rows if p['fit']], study['fit'])
            verify_summary([p for p in rows if not p['fit']], study['other'])
            for p in rows:
                tag = (key, p['feature'])
                require(abs(math.dist(p['px'], p['mark'])-p['error_px']) < .008, tag)
                require(0 <= p['mark'][0] < width and 0 <= p['mark'][1] < height, tag)
                u, v, z = p['mesh_local']
                point = [*wing(u, v), z]
                delta = math.dist(cast(point), p['px'])
                require(delta < .1, (tag, 'metric frame reprojection', delta))
                require(abs(math.dist(point, cam['eye'])-p['sight']['distance_m']) < .002, tag)
                p.update(world_m=point, pose_gap_px=round(delta, 6), label=parts[p['part']])
                blocked = p['sight']['blocked']
                if blocked:
                    p['sight']['label'] = parts[p['sight']['part']]
                totals['observations'] += 1
                totals['fit' if p['fit'] else 'held_out'] += 1
                totals['blocked' if blocked else 'visible'] += 1
                if not p['fit'] and not blocked:
                    totals['visible_held_out'] += 1
            view['studies'].append(dict(id=group, name=title, pad_m=pad, fit=study['fit'],
                other=study['other'], rows=rows))
            totals['groups'] += 1
    require(len(result) == 10 and totals['groups'] == 13 and totals['observations']==311, totals)
    if 'horizon' in d['meta']:
        from entry_marks import recast
        src = root/'qa/survey.json'
        extra = recast(root, src, frames)
        require(not extra.keys() & result.keys(), 'repeated camera')
        result.update(extra)
        sources['porch'] = digest(src)
        for view in extra.values():
            group, = view['studies']
            for p in group['rows']:
                blocked = p['sight']['blocked']
                totals['observations'] += 1
                totals[group['role'] if p['fit'] else 'held_out'] += 1
                totals['blocked' if blocked else 'visible'] += 1
                if not p['fit'] and not blocked:
                    totals['visible_held_out'] += 1
            totals['groups'] += 1
        require((len(result), totals['groups'], totals['observations'], totals['fit'],
                 totals['reread'], totals['held_out'], totals['visible_held_out']) ==
                (16, 19, 498, 309, 14, 175, 137), totals)
    totals['gates'] = len(result)
    print(dict(totals), 'source marks with repeats kept by study')
    return dict(project=frames['project'], model=frames['model'], scene=frames['scene'],
                sources=sources, stats=dict(totals), cameras=result)


def store(root, out):
    data = gather(root)
    with out.open('x', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, allow_nan=False, separators=(',', ':'))
    print(out, digest(out))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    p.add_argument('out', type=Path)
    opt = p.parse_args()
    store(opt.root, opt.out)
