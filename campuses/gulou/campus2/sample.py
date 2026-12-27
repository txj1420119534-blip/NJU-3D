"""Optional regeneration of levels.json with two offline rasters.

Read only the neighbourhood of the old campus. SRTM data courtesy of
the U.S. Geological Survey. The second DSM is for sensitivity tests only.
"""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from pyproj import Transformer
import rasterio
import shapely as sh

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'campus'))
import survey


def samples(path, origin, land):
    back = Transformer.from_crs(32650,4326,always_xy=True)
    forward = Transformer.from_crs(4326,32650,always_xy=True)
    with rasterio.open(path) as src:
        if src.crs.to_epsg()!=4326 or abs(src.res[0]*3600-1)>.001:
            raise ValueError('Expected geographic one-arcsecond raster')
        r,c = src.index(*back.transform(*origin))
        win = rasterio.windows.Window(c-32,r-21,57,60)
        grid = src.read(1,window=win,masked=True)
        row,col = np.indices(grid.shape)
        xy = rasterio.transform.xy(src.window_transform(win),row.ravel(),col.ravel())
        points = np.column_stack(forward.transform(*xy))-origin
        keep = sh.contains_xy(land,*points.T) & ~np.ma.getmaskarray(grid).ravel()
        return points[keep],grid.data.ravel()[keep].astype(float),float(src.read(1,window=((r,r+1),(c,c+1)))[0,0])


def weighted_surface(coords,z,query):
    # Lower quantile suppresses canopy and mixed rooftop pixels in an urban DSM.
    order = np.argsort(z)
    dist2 = ((query[:,None]-coords[order])**2).sum(axis=2)
    weights = np.exp(-dist2/(2*67**2))
    cdf = np.cumsum(weights,axis=1)-.5*weights
    q = .32*weights.sum(axis=1)
    return np.array([np.interp(v,row,z[order]) for row,v in zip(cdf,q,strict=True)])


def calculate(a,b):
    origin,osm = survey.local_map(survey.SNAPSHOT)
    border = osm[survey.BOUNDARY][1]
    mask = sh.union_all([p for t,p in osm.values() if 'building' in t]).buffer(8)
    land = border.buffer(18).difference(mask)
    dx = 75
    xs,ys = np.arange(-675,376,dx),np.arange(-900,301,dx)
    mesh = np.array(np.meshgrid(xs,ys)).reshape(2,-1).T
    inside = sh.contains_xy(border,*mesh.T)
    centre = np.flatnonzero((mesh==0).all(axis=1)).item()
    results,info = [],{}
    for source,path in zip(['Skadi SRTM','Copernicus GLO-30'],[a,b]):
        pt,z,roof = samples(path,origin,land)
        h = weighted_surface(pt,z,mesh)
        results.append(h-h[centre])
        info[source]=dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                          open_samples=len(pt),north_raw_pixel=round(roof,2),north_filter=round(h[centre],2))
    diff = np.abs((results[0]-results[1])[inside])
    return dict(credit='SRTM data courtesy of the U.S. Geological Survey. Mask © OpenStreetMap contributors, ODbL 1.0.',
                x0=int(xs[0]),y0=int(ys[0]),step=dx,origin_utm50n=origin,
                source=info,comparison=dict(interior_knots=len(diff),median_abs_m=round(np.median(diff),2),
                                          p90_abs_m=round(np.percentile(diff,90),2),max_abs_m=round(max(diff),2)),
                heights_m=np.round(results[0].reshape(len(ys),len(xs)),3).tolist())


if __name__=='__main__':
    raw=calculate(*map(Path,sys.argv[1:3]))
    with Path(sys.argv[3]).open('x') as f:
        json.dump(raw,f,indent=1,ensure_ascii=False)
        f.write('\n')
    print(raw['source'],raw['comparison'])
    print(np.rint(raw['heights_m']).astype(int)[::-1])
