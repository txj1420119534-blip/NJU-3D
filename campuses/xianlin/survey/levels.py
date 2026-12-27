"""Regenerate the relative terrain from an offline GLO-30 tile.

Compare optional SRTM and AW3D30 tiles using the same filters; neither
comparison tile contributes elevations to the committed grid.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import rasterio
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree
import shapely as sh

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import terrain
import vectors

STEP = 20
X, Y = np.meshgrid(np.arange(-1100, 741, STEP), np.arange(-760, 1521, STEP))
NODES = np.column_stack((X.ravel(), Y.ravel()))
ZERO = np.where((X == 0) & (Y == 0))
BUFFER = 13
GLO = ('https://copernicus-dem-30m.s3.amazonaws.com/'
       'Copernicus_DSM_COG_10_N32_00_E118_00_DEM/Copernicus_DSM_COG_10_N32_00_E118_00_DEM.tif')


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def read(path, origin):
    with rasterio.open(path) as ds:
        if ds.crs.to_epsg() != 4326 or np.max(np.abs(np.array(ds.res)*3600 - 1)) > .001:
            raise ValueError('Expected a one-arcsecond WGS84 raster')
        row, col = ds.index(*vectors.INVERSE.transform(*origin))
        win = rasterio.windows.Window(col-56, row-58, 98, 90)
        image = ds.read(1, window=win, masked=True)
        r, c = np.indices(image.shape)
        ll = rasterio.transform.xy(ds.window_transform(win), r.ravel(), c.ravel())
        xy = np.column_stack(vectors.PROJECTION.transform(*ll)) - origin
        use = ~np.ma.getmaskarray(image).ravel()
        h = image.data.ravel()[use].astype(float)
        if not np.isfinite(h).all() or h.min() < -50 or h.max() > 500:
            raise ValueError('Unexpected Xianlin elevations')
        return xy[use], h


def filtered(xy, h, mask):
    """Lower envelope on level ground, less suppression on hillsides."""
    keep = ~sh.contains_xy(mask, *xy.T)
    values = h[keep]
    dist, index = cKDTree(xy[keep]).query(NODES, k=88)
    order = np.argsort(values[index], axis=1, kind='stable')
    ordered = np.take_along_axis(values[index], order, axis=1)
    d2 = np.take_along_axis(dist, order, axis=1)**2

    def weighted(q, radius):
        w = np.exp(-d2 / (2*radius*radius))
        centers = np.cumsum(w, axis=1) - .5*w
        targets = q*w.sum(axis=1)
        return np.array([np.interp(t, intervals, row)
                         for t, intervals, row in zip(targets, centers, ordered, strict=True)]).reshape(X.shape)

    base = gaussian_filter(weighted(.30, 46), .70)
    local = gaussian_filter(weighted(.47, 29), .72)
    slope = np.hypot(*np.gradient(base, STEP))
    blend = gaussian_filter(np.clip((slope-.035)/.12, 0, 1), 1.2)
    z = base + np.clip(local-base, -3., 9.) * blend
    return z - z[ZERO].item(), dict(samples=int(keep.sum()), filtered_origin_m=round(z[ZERO].item(), 3),
                                   raw_origin_pixel_m=round(float(h[np.argmin(np.linalg.norm(xy, axis=1))]),3))


def summary(delta, inside):
    a = np.abs(delta[inside])
    return dict(zip(('median', 'p90', 'maximum'), np.percentile(a, [50,90,100]).round(3).tolist()))


def make(glo, comparisons):
    snapshot = HERE/'xianlin.geojson'
    data = vectors.project(json.loads(snapshot.read_text(encoding='utf8')))
    objects = {item['id']: sh.geometry.shape(item['geometry']) for item in data['items']}
    campus = objects['w89910837']
    inside = sh.contains_xy(campus, X, Y)
    buildings = sh.union_all([objects[item['id']] for item in data['items'] if item['kind'] in ('building','reference')])
    mask = buildings.buffer(BUFFER)
    xy, height = read(glo, data['origin'])
    z, info = filtered(xy, height, mask)
    grade = np.hypot(*np.gradient(z, STEP))
    test = {}
    for metres in (9, 16):
        other, _ = filtered(xy, height, buildings.buffer(metres))
        test[str(metres)] = summary(other-z, inside)
    grid = dict(origin=data['origin'], crs=data['crs'], origin_id=data['origin_id'],
                x0=int(X.min()), y0=int(Y.min()), step=STEP,
                z=z.round(3).tolist(), basins={},
                source=GLO, sha256=digest(glo), mask_sha256=digest(snapshot),
                notice=(HERE/'NOTICE.txt').read_text(encoding='utf8'), sample_stats=info,
                mask_buffer_m=BUFFER, mask_test_m=test, inside_nodes=int(inside.sum()),
                grid_grade_p95=round(float(np.percentile(grade[inside],95)),5))
    for key in ('w882820203', 'w882820204'):
        point = objects[key].centroid
        grid['basins'][key] = round(terrain.height(grid,point.x,point.y)-.50,2)

    diagnostics = {}
    for label, path in comparisons:
        support = read(path, data['origin'])
        other, stats = filtered(*support, mask)
        diagnostics[label] = dict(sha256=digest(path), **stats, absolute_difference_m=summary(other-z, inside),
                                  northwest_residences_m=summary(other-z, inside & (X < -550) & (Y > 900)))
    return grid, diagnostics


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('glo', type=Path)
    cli.add_argument('output', type=Path, help='new output directory')
    cli.add_argument('--srtm', type=Path)
    cli.add_argument('--aw3d', type=Path)
    args = cli.parse_args()
    paths = [(name, p) for name, p in [('SRTM',args.srtm), ('AW3D30',args.aw3d)] if p]
    data, report = make(args.glo, paths)
    args.output.mkdir(parents=True, exist_ok=False)
    vectors.write(args.output/'elevation.json', data)
    if report:
        vectors.write(args.output/'comparisons.json', report)
    print(data['sample_stats'], report)
