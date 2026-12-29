"""Rebuild a 32 m exterior grid from the archived open DEM and compare SRTM."""
import argparse
import gzip
from pathlib import Path
import sys

import numpy as np
from pyproj import Transformer
import rasterio
from scipy.ndimage import map_coordinates, percentile_filter, gaussian_filter

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import HERE, ORIGIN, dump, grid, load
from freeze import GLO, DEM, SRTM, SRTM_URL, verify


def sample(a):
    h=verify(a.dem,DEM,False)
    # The campus boundary of the fine grid coincides with a subset of these knots.
    step=32
    yy,xx=np.mgrid[-3712:3713:step,-4096:3489:step]
    tx=Transformer.from_crs(32650,4326,always_xy=True)
    dx,dy=grid(xx,yy)
    lon,lat=tx.transform(dx+ORIGIN[0],dy+ORIGIN[1])
    def surface(z,row,col):
        q=np.array([row,col])
        values=map_coordinates(z.astype(np.float32),q,order=1,mode="nearest")
        if values.min()<-55 or values.max()>550:raise ValueError("Check no-data or units")
        # Avoid reproducing isolated roofs at the skyline. Do not classify
        # every high sample as bare ground or synthesize individual heights.
        return gaussian_filter(percentile_filter(values,percentile=28,size=3),sigma=.87)
    with rasterio.open(a.dem) as f:
        assert f.crs.to_epsg()==4326
        col,row=(~f.transform)*(lon,lat)
        values=surface(f.read(1),row-.5,col-.5)
    primary=load(HERE/"elevation.json")
    z=values-primary["reference"]
    raw=gzip.decompress(a.srtm.read_bytes())
    s=np.frombuffer(raw,dtype=">i2").reshape(3601,3601)
    q=surface(s,(33-lat)*3600,(lon-118)*3600)-primary["srtm_z0"]
    outside=(xx<-1024)|(xx>416)|(yy<-640)|(yy>640)
    stats=np.percentile(np.abs(z[ outside]-q[ outside]),[50,90])
    record=dict(description="Smoothed GLO-30 context only, working axes. See NOTICE.txt",
                source=GLO,sha256=h,checkSource=SRTM_URL,checkSha256=verify(a.srtm,SRTM,False),
                outsideCount=int(outside.sum()),p50_p90=stats.round(3).tolist(),
                x=int(xx.min()),y=int(yy.min()),step=step,reference=primary["reference"],
                z=np.round(z.astype(float),2).tolist())
    dump(a.out,record)
    print(xx.shape,z.min(),z.max(),record["outsideCount"],stats)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    for key in ("dem","srtm","out"):p.add_argument(key,type=Path)
    sample(p.parse_args())
