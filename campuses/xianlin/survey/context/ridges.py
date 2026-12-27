"""Long-range GLO-30-F backdrop. No absolute height datum or building pads."""
from pathlib import Path
import argparse
import hashlib
import sys

import numpy as np
import rasterio
from scipy.ndimage import gaussian_filter, map_coordinates, percentile_filter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import terrain
import vectors

STEP, LIMIT = 80, 8000


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def generate(west, east):
    close = terrain.load()
    if digest(west) != close['sha256']:
        raise ValueError('Use the same western tile as elevation.json')
    pts = np.arange(-LIMIT, LIMIT+1, STEP)
    x,y = np.meshgrid(pts, pts)
    lon,lat = vectors.INVERSE.transform(x+close['origin'][0], y+close['origin'][1])
    # Treat both tiles as a single image. Check that edge samples line up,
    # and read the full filter halo before interpolating across 119E.
    with rasterio.open(west) as a, rasterio.open(east) as b:
        if not (a.crs.to_epsg() == b.crs.to_epsg() == 4326 and
                a.res == b.res and a.height == b.height and
                abs(a.bounds.right-b.bounds.left) < 1e-9 and
                abs(a.bounds.top-b.bounds.top) < 1e-9):
            raise ValueError('GLO-30 tiles have different sample grids')
        cols, rows = (~a.transform)*(lon, lat)
        cols -= .5
        rows -= .5
        c0, c1 = int(cols.min())-14, int(cols.max())+15
        r0, r1 = int(rows.min())-14, int(rows.max())+15
        data = np.ma.hstack((a.read(1, window=((r0,r1),(c0,a.width)),masked=True),
                             b.read(1, window=((r0,r1),(0,c1-a.width)),masked=True)))
        if data.mask.any() or data.shape != (r1-r0,c1-c0) or not np.isfinite(data).all():
            raise ValueError('Missing terrain data')
    # Suppress isolated roof returns. Keep ridges where both kernels agree.
    z = np.asarray(data, dtype=np.float64)
    dense = gaussian_filter(z, 1.2)
    low = gaussian_filter(percentile_filter(z, 28, size=5), 1.1)
    base = low + .6*np.clip(dense-low, -6., 15.)
    outer = map_coordinates(base, [rows-r0, cols-c0], order=1)
    outer -= close['sample_stats']['filtered_origin_m']
    # Match inner grid exactly at coincident knots except for a 160 m taper.
    distance = np.minimum.reduce((x-close['x0'], y-close['y0'],
        close['x0']+(len(close['z'][0])-1)*close['step']-x,
        close['y0']+(len(close['z'])-1)*close['step']-y))
    index = distance > 0
    inner = np.array([terrain.height(close,i,j) for i,j in zip(x[index],y[index])])
    t = np.clip(distance[index]/160., 0., 1.)
    outer[index] += t*t*(3-2*t)*(inner-outer[index])
    return dict(origin=close['origin'], origin_id=close['origin_id'], crs=close['crs'],
                x0=-LIMIT, y0=-LIMIT, step=STEP, z=outer.round(2).tolist(),
                source=[close['source'],close['source'].replace('E118','E119')],
                sha256=[digest(west),digest(east)], notice=close['notice'])


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('west', type=Path)
    cli.add_argument('east', type=Path)
    cli.add_argument('output', type=Path)
    args = cli.parse_args()
    vectors.write(args.output, generate(args.west,args.east))
