"""Regenerate the SRTM working grid and diagnostics from three georeferenced files.

Only USGS SRTM drives geometry. Copernicus GLO-30 and AW3D30 (JAXA) are
diagnostics. Do not copy the three input rasters into the public repository.
"""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'campus2'))
from sample import samples, survey, weighted_surface


def surface(xy, z, nodes, radius):
    order = np.argsort(z, kind='stable')
    sq_dist = ((nodes[:, None] - xy[order])**2).sum(axis=2)
    weight = np.exp(-sq_dist/(2 * radius**2))
    cdf = np.cumsum(weight, axis=1) - .5 * weight
    return np.array([np.interp(q, row, z[order])
                     for row, q in zip(cdf, .32 * weight.sum(axis=1), strict=True)])


def statistics(a, b):
    diff = a - b
    p50, p90, maxdiff = np.percentile(np.abs(diff), [50, 90, 100])
    return dict(interior_knots=len(diff), median_abs_m=round(float(p50), 3),
                p90_abs_m=round(float(p90), 3), max_abs_m=round(float(maxdiff), 3),
                median_signed_m=round(float(np.median(diff)), 3))


def calibrate(paths):
    origin, osm = survey.local_map(survey.SNAPSHOT)
    border = osm[survey.BOUNDARY][1]
    mask = sh.union_all([p for t, p in osm.values() if 'building' in t]).buffer(8)
    land = border.buffer(18).difference(mask)
    base = json.loads((HERE.parent/'campus2/levels.json').read_text())
    oy, ox = np.array(base['heights_m']).shape
    xs = base['x0'] + base['step']*np.arange(ox)
    ys = base['y0'] + base['step']*np.arange(oy)
    nodes = np.array(np.meshgrid(xs, ys)).reshape(2, -1).T
    inside = sh.contains_xy(border, *nodes.T)
    north = np.where(np.all(nodes == 0, axis=1))[0].item()
    data, checks = {}, {}
    for name, path in zip(['SRTM', 'GLO30', 'AW3D30'], paths, strict=True):
        xy, z, raw = samples(path, origin, land)
        if np.any((z < -50) | (z > 500)):
            raise ValueError(f'Check no-data mask for {name}')
        with path.open('rb') as f:
            digest = hashlib.file_digest(f, 'sha256').hexdigest()
        h = weighted_surface(xy, z, nodes)
        data[name] = dict(sha256=digest, open_samples=len(xy), raw_north_m=round(raw, 3),
                          filtered_north_m=round(float(h[north]), 3))
        checks[name] = (h-h[north])[inside]
        if name == 'SRTM':
            if np.max(np.abs(h - h[north] - np.ravel(base['heights_m']))) > .00051:
                raise ValueError('Input no longer reproduces 02')
            radii = [85, 110, 125]
            stack = np.array([surface(xy, z, nodes, r) for r in radii])
            stack -= stack[:, north:north+1]
            trend = np.median(stack, axis=0).round(3)
            spread = np.ptp(stack[:, inside], axis=0)
    comparison = {}
    for name, field in [('02', checks['SRTM']), ('03', trend[inside])]:
        comparison[name] = {source: statistics(field, checks[source])
                            for source in ('GLO30', 'AW3D30')}
    return dict(credit=base['credit'], x0=int(xs[0]), y0=int(ys[0]), step=base['step'],
                origin_utm50n=origin, source=data, method='median of relative SRTM surfaces',
                kernel_radii_m=radii, p90_kernel_spread_m=round(float(np.percentile(spread, 90)), 3),
                comparisons=comparison, heights_m=trend.reshape(oy, ox).tolist())


if __name__ == '__main__':
    if len(sys.argv) != 5:
        raise SystemExit('survey_sources.py N32E118.hgt cop.tif ALPSMLC30_N032E118_DSM.tif new.json')
    result = calibrate(list(map(Path, sys.argv[1:4])))
    with Path(sys.argv[4]).open('x') as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
        f.write('\n')
