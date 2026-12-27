"""Campus 04 site profile, read from the general plan. See notes/survey-04.md."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
from scipy.spatial import cKDTree
import shapely as sh

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'campus3'))
import survey3

# Pixel coordinates in the unscaled terrain map cropped at (1550,720).
# Hand-selected footprint centres. Hall and Xin are excluded from registration.
CENTRES = dict(north=(514,109), gate=(402,1097), jia=(326,116), bing=(248,54),
               wu=(191,155), east=(691,227), west=(389,267), museum=(619,866))
CHECK = dict(hall=(408,417), xin=(207,300))
WALLS = dict(north=((425,95),(598,73)), west=((406,193),(426,338)),
             wu=((201,84),(217,222)), xin=((222,252),(235,344)),
             east=((640,164),(656,302)), jia=((337,69),(349,160)),
             bing=((202,43),(292,32)))
# Representative bands in m, rounded to half metres. Do not read the decimals
# on the reduced drawing as survey-quality elevations.
DATUM = 25.5
POINTS = [
    ('north',517,151,25.5), ('north_w',418,162,25.5), ('north_e',573,145,25.5),
    ('quad_n',520,183,23.5), ('quad',530,229,23.5), ('quad_s',543,307,23),
    ('west',443,242,23.5), ('east',620,220,23), ('hall',452,360,21.5),
    ('crossing',546,344,21.5), ('south_lawn',555,425,20.5),
    ('southern_road',566,529,18), ('junction',348,557,19),
    ('avenue',350,692,18.5), ('museum',438,846,18), ('approach',400,1013,17),
    ('gate',402,1097,16), ('street',410,1160,16), ('garden',270,304,24),
    ('west_lawn',268,140,24.5),
]
# Secondary readings and intermediary positions, excluded from the trend fit.
CHECK_Z = [('quad_w',454,260,23), ('quad_e',596,261,23), ('quad_mid',538,270,23),
           ('hall_n',423,370,21.5), ('south',560,465,20),
           ('avenue_w',341,615,19), ('avenue_s',364,809,18), ('boulevard',375,922,18)]


def register(raw):
    pose = dict(raw['report']['alignments'])
    pose['gate'] = next(g[1:] for g in raw['report']['gates'] if g[0] == '汉口路门')
    z = [complex(*pose[k][:2]).conjugate() for k in CENTRES]
    scale, shift = np.polyfit(z, [complex(*p) for p in CENTRES.values()], 1)

    def xy(u, v):
        w = ((complex(u,v) - shift)/scale).conjugate()
        return np.array([w.real, w.imag])

    def residual(points):
        return {k: np.round(xy(*pt) - pose[k][:2], 2).tolist() for k,pt in points.items()}
    spans = {k: round(float(np.linalg.norm(xy(*p)-xy(*q))), 2) for k,(p,q) in WALLS.items()}
    report = dict(px_per_m=float(abs(scale)), orientation_rad=float(np.angle(scale)),
                  offset_px=[shift.real,shift.imag], anchors_error_m=residual(CENTRES),
                  other_error_m=residual(CHECK), outer_span_m=spans)
    return xy, report


def ground(raw, points):
    """Use actual triangles. Interpolating a Delaunay rebuild would lose breaklines."""
    s = raw['surface']
    tri = np.array(s['vertices'])[s['faces']]
    tree = sh.STRtree(sh.polygons(tri[:,:,:2]))
    i,j = tree.query(sh.points(points), predicate='intersects')
    if len(np.unique(i)) < len(points):
        raise ValueError(('Outside surface',points[np.setdiff1d(np.arange(len(points)),i)]))
    a,b,c = tri[j].transpose(1,0,2)
    n = np.cross(b-a,c-a)
    z = np.empty(len(points))
    z[i] = a[:,2] - ((points[i]-a[:,:2])*n[:,:2]).sum(axis=1)/n[:,2]
    return z


def refine(base, pts, heights):
    """Fit offsets to 03 broad terrain. Do not propagate a correction campus-wide."""
    levels = survey3.terrain.Ground(base)
    xs = np.arange(-675,376,5)
    ys = np.arange(-900,301,5)
    grid = np.array(np.meshgrid(xs,ys)).reshape(2,-1).T
    target = heights-levels.trend(pts)
    # Condition nearby points with a Gaussian kernel, relax outside the survey.
    dist, idx = cKDTree(pts).query(grid,k=6)
    w = np.exp(-(dist**2-dist[:,0:1]**2)/(2*24**2))
    change = (target[idx]*w).sum(axis=1)/w.sum(axis=1)
    t = np.clip((dist[:,0]-35)/145,0.,1.)
    change *= 1-t*t*(3-2*t)
    surface = (levels.trend(grid)+change).reshape(len(ys),len(xs))
    return dict(base, step=5, heights_m=surface.tolist(),
                method='03 SRTM + 2017 Gulou terrain map spot bands',
                credit=base['credit']+' Route adjusted from NJU campus planning p.9.')


def main(previous, dest):
    dest.mkdir(exist_ok=True, parents=True)
    raw = json.loads((previous/'metric.json').read_text())
    base = json.loads((HERE.parent/'campus3/survey_levels.json').read_text())
    xy, calibration = register(raw)
    pts = np.array([xy(u,v) for _,u,v,_ in POINTS+CHECK_Z])
    heights = np.array([z-DATUM for *_,z in POINTS+CHECK_Z])
    old = ground(raw,pts)
    n = len(POINTS)
    field = refine(base,pts[:n],heights[:n])
    report = survey3.recalculate(raw,field)
    new = ground(raw,pts)
    # Inherited comparisons concern the old DSM trend, not this solution.
    report['comparisons_02_03'] = report.pop('comparisons')
    report['registration'] = calibration
    report['sources']['NJU'] = dict(
        source='https://jjc.nju.edu.cn/4457/list.htm', document='规划大纲',
        pdf_page=8, print_page=9, map_px=[3015,3179], crop_origin=[1550,720],
        sha256='6836d3f5072f6cd432967abeff6a327459f05ad5c79cd531d0e870528b94578e',
        datum_estimate_m=DATUM, note='Hand-read bands, approximate historical map')
    report['route_errors_m'] = {}
    for label,mask in [('fit',slice(n)),('check',slice(n,None))]:
        def error(z):
            delta = np.abs((z-heights)[mask])
            return dict(mean=round(float(delta.mean()),3),p90=round(float(np.percentile(delta,90)),3),
                        maximum=round(float(delta.max()),3))
        report['route_errors_m'][label] = dict(previous=error(old),final=error(new))
    core = raw['report']['terrain']
    core['inherited_03_dsm'] = {name:core.pop(name) for name in ('crosscheck','aw3d30_check')}
    core['route_errors_m'] = report['route_errors_m']
    if (report['route_errors_m']['check']['final']['mean'] >= .75 or
        core['p95_edge_grade'] > .08 or core['max_edge_grade'] > .30):
        raise ValueError('Inspect grade, topology and control residuals before assembly')
    report['control'] = {k: dict(xy=pt.round(3).tolist(), target_m=h,
                                  previous_m=round(a,3), final_m=round(b,3),
                                  used=idx<n)
                         for idx,((k,*_),pt,h,a,b) in enumerate(zip(POINTS+CHECK_Z,pts,heights,old,new))}
    print(calibration,report['grade_metrics'],report['gates_old_new'],report['slope_fraction'],sep='\n')
    for k,d in report['control'].items():
        print(k,d['target_m'],d['previous_m'],d['final_m'])
    for name,data in [('metric',raw),('survey',report)]:
        with (dest/f'{name}.json').open('x') as f:
            json.dump(data,f,ensure_ascii=False,allow_nan=False,indent=2 if name=='survey' else None)
            f.write('\n')
    atlas = previous/'atlas.html'
    if atlas.exists():
        left, right = atlas.read_text().split('const grades=')
        grades = {str(b['id']):b['grade'] for b in raw['buildings']}
        html = (left.replace('GULOU CAMPUS　 /　 03','GULOU CAMPUS　 /　 04')
                + 'const grades=' + json.dumps(grades) + '; const facts='
                + right.split('; const facts=',1)[1])
        with (dest/'atlas.html').open('x') as f:
            f.write(html)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('previous',type=Path)
    parser.add_argument('dest',type=Path)
    args = parser.parse_args()
    main(args.previous,args.dest)
