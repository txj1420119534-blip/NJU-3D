"""Reproduce the winter canopy proxy for a 4.1 km square. Optional, offline after checkout.

Only the campus window of the CHM is read. Preserve the decoded cell digest,
not the compression or TIFF metadata. The 1 m proxy is max-pooled at 2 m.
See NOTICE.txt for licence and the mask limitation.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, PngImagePlugin
import rasterio as rio
from rasterio.warp import reproject, transform_bounds

ROOT = Path(__file__).resolve().parent
BASE = 'https://dataforgood-fb-data.s3.amazonaws.com/forests/v1/alsgedi_global_v6_float/'
TILE = '132103223'
URL = BASE+'chm/'+TILE+'.tif'
DATE = BASE+'metadata/'+TILE+'.geojson'
DIGEST = '58252f135a952c8baf6f80801ed2455b2845824d61e793bc5250b56e73eca33a'
CREDIT = ('High Resolution Canopy Height Maps · WRI & Meta · CC BY 4.0 · '
          'Adapted to campus UTM, cropped, binned to 2 m peak · image date 2018-12-18')
WEST, SOUTH, EAST, NORTH = -2200, -1720, 1900, 2380


def make(src, dest):
    x,y = json.loads((ROOT/'horizon.json').read_text())['origin']
    with rio.open(src) as ds:
        if (ds.width,ds.height)!=(65536,65536) or ds.crs.to_epsg()!=3857 or ds.tags()['UNITS']!='METERS':
            raise ValueError('Unexpected CHM release')
        bounds = transform_bounds('EPSG:32650',ds.crs,x+WEST,y+SOUTH,x+EAST,y+NORTH)
        win = rio.windows.from_bounds(*bounds,transform=ds.transform).round_offsets().round_lengths()
        win = rio.windows.Window(win.col_off-6,win.row_off-6,win.width+12,win.height+12)
        values = ds.read(1,window=win)
        origin = ds.window_transform(win)
        data = np.zeros((NORTH-SOUTH,EAST-WEST),dtype='uint8')
        reproject(values,data,src_transform=origin,src_crs=ds.crs,src_nodata=255,
                  dst_transform=rio.transform.from_origin(x+WEST,y+NORTH,1,1),dst_crs='EPSG:32650',
                  dst_nodata=255,resampling=rio.enums.Resampling.nearest)
    if hashlib.sha256(data.tobytes()).hexdigest()!=DIGEST:
        raise ValueError('Check source window / PROJ version')
    data[data==255] = 0
    data = data.reshape(2050,2,2050,2).max((1,3))
    print(hashlib.sha256(data.tobytes()).hexdigest())
    meta = PngImagePlugin.PngInfo()
    for k,v in [('Credit',CREDIT),('Source',URL),('Licence','https://creativecommons.org/licenses/by/4.0/'),
                ('GeoTransform',f'{x+WEST} 2 0 {y+NORTH} 0 -2 EPSG:32650'),
                ('Purpose','Visual density cue. No stand inventory. See survey/NOTICE.txt.')]:
        meta.add_itxt(k,v)
    with dest.open('xb') as out:
        Image.fromarray(data).save(out,format='PNG',pnginfo=meta,compress_level=9)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path,help=URL)
    p.add_argument('output',type=Path)
    opt=p.parse_args()
    make(opt.source,opt.output)
