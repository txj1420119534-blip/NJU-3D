"""Optional regeneration of the 16 km georeferenced WorldCover class crop."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, PngImagePlugin
import rasterio
from rasterio.transform import from_origin
from rasterio.warp import reproject, Resampling

HERE = Path(__file__).resolve().parent
SOURCE = ('https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/'
          'ESA_WorldCover_10m_2021_v200_N30E117_Map.tif')
CHECKSUM = '2ecba0b373296bd1f2641503065648e80d2adc33cdea1b8d2e8247e77fa97426'
CREDIT = ('© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) '
          'processed by ESA WorldCover consortium')
# A display palette for the far distance. Class IDs retain WorldCover meaning.
PALETTE = {10: '384726', 20: '515836', 30: '79814d', 40: '8a895b', 50: '86837d',
           60: '877b68', 70: 'adbabc', 80: '385552', 90: '455634', 95: '4d6238', 100: '697442'}


def make(src, dest):
    with src.open('rb') as data:
        if hashlib.file_digest(data, 'sha256').hexdigest() != CHECKSUM:
            raise ValueError('Check source release')
    x, y = json.loads((HERE/'horizon.json').read_text())['origin']
    layer = np.zeros((1600,1600), dtype=np.uint8)
    with rasterio.open(src) as data:
        reproject(source=rasterio.band(data,1), destination=layer, dst_crs='EPSG:32650',
                  dst_transform=from_origin(x-8000,y+8000,10.,10.), resampling=Resampling.nearest)
    kinds, counts = np.unique(layer, return_counts=True)
    if set(map(int,kinds)) - set(PALETTE):
        raise ValueError('Unknown category or missing class')
    print('Class pixels', dict(zip(kinds.tolist(), counts.tolist())))
    im = Image.fromarray(layer)
    im.putpalette(bytes.fromhex(''.join(PALETTE.get(k,'000000') for k in range(256))))
    labels = PngImagePlugin.PngInfo()
    labels.add_text('Title','ESA WorldCover 2021 v200 | 16 km x 16 km, 10 m | EPSG:32650')
    labels.add_text('Credit',CREDIT)
    labels.add_text('Centre',f'{x},{y} m')
    labels.add_text('Source',SOURCE)
    labels.add_text('Licence','CC BY 4.0 | https://creativecommons.org/licenses/by/4.0/')
    with dest.open('xb') as out:
        im.save(out,format='PNG',optimize=True,pnginfo=labels)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path,help=SOURCE)
    p.add_argument('output',type=Path)
    args = p.parse_args()
    make(args.source,args.output)
