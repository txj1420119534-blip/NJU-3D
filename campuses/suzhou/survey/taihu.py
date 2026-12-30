"""Optional derivation of the far shore. Offline builds use taihu.json.

Inputs are the 10 m BOA B03/B04/B08 bands, EPSG:32651, and the same
Copernicus tile used by context.py. Read the window starting at col 3202
and row 1104. Do not reapply the additive offset for the Earth Search
asset with earthsearch:boa_offset_applied set. No images in the output.
"""
import argparse
import json
from pathlib import Path
import numpy as np
from pyproj import Transformer
import rasterio
from rasterio.features import shapes
from rasterio.windows import Window
from scipy import ndimage as nd
import shapely as sh
from shapely.geometry import shape

HERE=Path(__file__).resolve().parent
FIT=json.loads((HERE/'fit.json').read_text())
ITEM='S2A_51RTQ_20261130_0_L2A'
SOURCE=(232000.,3489000.)
GATE=(3202,1104,2600,2300)
X0,Y0=SOURCE[0]-FIT['E0'],SOURCE[1]-FIT['N0']


def read_bands(root):
    for band in ('B03','B08','B04'):
        with rasterio.open(root/(band+'.tif')) as src:
            assert src.crs.to_epsg()==32651 and src.res==(10.,10.)
            assert src.transform*GATE[:2]==SOURCE
            yield src.read(1,window=Window(*GATE)).astype(np.float32)


def height_function(file):
    t=Transformer.from_crs(32651,4326,always_xy=True)
    with rasterio.open(file) as src:
        transform=~src.transform
        dsm=src.read(1)

    def height(x,y):
        a,b=t.transform(x+FIT['E0'],y+FIT['N0'])
        col,row=transform*(a,b)
        return nd.map_coordinates(dsm,[row-.5,col-.5],order=1)
    return height


def surface(g,nir,h,level=.107):
    # Open by two pixels to avoid connecting to canals and farm plots.
    mask=nd.binary_opening((g-nir)>level*(g+nir),iterations=2)
    labels,_=nd.label(nd.binary_closing(mask,iterations=3,border_value=1))
    wet=labels==labels[1080,1301]
    assert labels[1080,1301]>0
    tr=rasterio.Affine.translation(X0,Y0)*rasterio.Affine.scale(10.,-10.)
    boundary=shape(next(shapes(wet.astype('uint8'),mask=wet,transform=tr))[0]).buffer(0)
    islands=[]
    for ring in boundary.interiors:
        a=sh.Polygon(ring)
        if a.area<15000.:continue
        x,y,u,v=a.bounds
        X,Y=np.meshgrid(np.arange(x,u,30.),np.arange(y,v,30.))
        z=h(X,Y)[sh.contains_xy(a,X,Y)]
        # Large dark patches near the centre have the same DSM value
        # as the water. These do not support a raised island.
        if len(z) and np.percentile(z,90)>2.8:
            islands.append(ring)
    shape0=sh.Polygon(boundary.exterior,islands)
    return shape0.simplify(15.,preserve_topology=True)


def grid(h,bounds,step):
    x,y,u,v=bounds
    X,Y=np.meshgrid(np.arange(x,u,step),np.arange(y,v,step))
    z=nd.gaussian_filter(h(X,Y),.62)
    return dict(origin=[x,y],step=step,z=np.round(z.astype(float),1).tolist())


def blocks(g,n,r,h,p):
    # Low-resolution urban districts. Infer the presence of buildings at
    # 200 m scale. Individual footprints and storeys are not observable.
    Y,X=np.mgrid[0:2300:20,0:2600:20]
    X=X0+(X+10)*10.
    Y=Y0-(Y+10)*10.
    x,y=X.ravel(),Y.ravel()
    z=h(x,y)
    zmax=z.copy()
    for u in range(-80,81,40):
        for v in range(-80,81,40):
            zmax=np.maximum(zmax,h(x+u,y+v))
    rock=(n-r)<.262*(n+r)
    mask=rock&(n>g)&(n>820)
    coverage=mask.reshape(115,20,130,20).mean((1,3)).ravel()
    keep=(coverage>.29)&(y>3700.)&(y<15000.)&(x>-13950.)&(x<4800.)&(z<39.)
    sh.prepare(p)
    keep&=~sh.contains_xy(p,x,y)
    return np.rint(np.c_[x,y,coverage*100.,zmax][keep]).astype(int).tolist()

def belts(n,r,p):
    # Fraction of strong vegetation returns in 40 m cells just inland.
    # Emit indices of blocks, not a photo or measured individual positions.
    y,x=np.mgrid[0:2300:4,0:2600:4]
    x=X0+(x+2)*10.
    y=Y0-(y+2)*10.
    fraction=((n-r)>.406*(n+r)).reshape(575,4,650,4).mean((1,3))
    a=(x>-4170.)&(x<1670.)&(y>700.)&(y<3500.)&(fraction>=.125)
    close=p.buffer(234.).difference(p.buffer(4.))
    a&=sh.contains_xy(close,x,y)
    return np.rint(np.c_[x[a],y[a],fraction[a]*16]).astype(int).tolist()


def derive(g,n,r,h):
    p=surface(g,n,h)
    def xy(coords):
        return np.round(np.array(coords)[:-1],1).tolist()
    return dict(item=ITEM,epsg=32651,window=GATE,outer=xy(p.exterior.coords),
                islands=[xy(q.coords) for q in p.interiors],
                west=grid(h,(-6400,1650,-4600,3100),45),
                east=grid(h,(-4700,2600,-3500,3800),40),
                peninsula=grid(h,(-16800,5000,-10700,16500),145),
                shore=belts(n,r,p),town=blocks(g,n,r,h,p))


def save(data,out):
    with out.open('x') as f:
        json.dump(data,f,separators=(',',':'))
        f.write('\n')


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('source',type=Path)
    ap.add_argument('out',type=Path)
    args=ap.parse_args()
    save(derive(*read_bands(args.source),height_function(args.source/'glo.tif')),args.out)
