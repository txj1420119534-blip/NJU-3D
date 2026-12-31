"""Extract the outer Suzhou skyline from a local COP-DEM GLO-30 tile.

The file distributed here contains only a sparse, smoothed, decimetre
*relative* model of selected hills. Neither the DSM tile nor a sky photo
is embedded. For attribution and usage conditions see NOTICE.txt.
"""
import argparse
from hashlib import file_digest
import json
from pathlib import Path

import numpy as np
from pyproj import Transformer
import rasterio
import scipy.ndimage as ndi

ROOT=Path(__file__).resolve().parent
FIT=json.loads((ROOT/'fit.json').read_text())
TILE='9a8f5720819f197227db92b4f2abadb5dcc7ab14652f07c0ce02d59611feab5c'
STEP=45


def extract(source):
    with source.open('rb') as fp:
        if file_digest(fp,'sha256').hexdigest()!=TILE:
            raise ValueError('wrong GLO-30 revision')
    tr=Transformer.from_crs(32651,4326,always_xy=True)
    # Include a skirt. Use a common node lattice to avoid T junctions.
    I,J=np.meshgrid(np.arange(-250,493),np.arange(-501,205))
    x,y=STEP*I,STEP*J
    r=np.hypot(x,y)
    lon,lat=tr.transform(x+FIT['E0'],y+FIT['N0'])
    with rasterio.open(source) as ds:
        if ds.crs.to_epsg()!=4326 or ds.shape!=(3600,3600):
            raise ValueError('unexpected tile')
        col,row=(~ds.transform)*(lon,lat)
        if min(col.min(),row.min())<=4 or max(col.max(),row.max())>=3596:
            raise ValueError('edge')
        heights=ndi.gaussian_filter(ds.read(1),.79)
    # Same vertical reference as context.py. DSM includes crowns.
    z=ndi.map_coordinates(heights,[row-.5,col-.5],order=1)-6.
    valid=(r>3380)&(r<21600)&((x>=2850)|(y<-4550))
    kernel=np.ones((3,3),bool)
    labels,n=ndi.label(valid&(z>=29.),structure=kernel)
    ids=np.arange(1,n+1)
    peak=ndi.maximum(z,labels,ids)
    area=np.bincount(labels.ravel())[1:]*STEP**2
    active=ids[(peak>=53.)&(area>=97000)]
    core=np.isin(labels,active)
    # Omit isolated buildings on the plain. Feather the skirt only,
    # with 4 cells between the retained relief and the sunken margin.
    d=ndi.distance_transform_edt(~core)
    scale=np.clip(1.-(d-1.)/4.,0.,1.)
    z10=np.rint(10*(np.maximum(z,1.)*scale-.109*(1-scale))).astype(int)
    include=(d<5.)&(z10>0)
    if (include[[0,-1]].any() or include[:,[0,-1]].any() or
            r[include].min()<4500.):
        raise ValueError('review overlap')
    # Consecutive nodes on each grid row. Coordinates are indices relative
    # to the same UTM origin as all of the campus measurements.
    runs=[]
    for j,q in enumerate(include):
        for a,b in np.flatnonzero(np.diff(np.r_[False,q,False])).reshape(-1,2):
            runs.append([int(J[j,0]),int(I[j,a]),*z10[j,a:b].tolist()])
    return dict(credit='Modified Copernicus WorldDEM-30. See survey/NOTICE.txt.',
                input_sha256=TILE,step_m=STEP,unit_m=.1,
                cores=len(active),nodes=int(include.sum()),runs=runs)


def main(source,out):
    data=extract(source)
    with out.open('x') as f:
        f.write(json.dumps(data,separators=(',',':')).replace('],','],\n')+'\n')
    print({k:v for k,v in data.items() if k!='runs'})


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('out',type=Path)
    main(**vars(p.parse_args()))
