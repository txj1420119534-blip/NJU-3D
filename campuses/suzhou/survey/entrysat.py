"""Optional local audit of the narrow dark line near the west gate.

Run with the folder of 460 x 1240 m raw windows, NW 249720,3472280
EPSG:32651. S2 L2A, 51RTQ. The modelling path requires no satellite files.
Contains modified Copernicus Sentinel data (2026). See NOTICE.txt.
"""
import argparse
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'campus'))
from geometry import uv,SCALE,FIT
from side_frame import bank,reach,uv_local

DAYS=('20260802','20261110','20261130','20261220','20261228')


def statistics(root):
    def read(band):
        files=[next(root.glob(f'wgate-{band}-S2?_51RTQ_{d}_0_L2A.npy')) for d in DAYS]
        return np.stack([np.load(f,allow_pickle=False) for f in files]).astype(float)
    green,nir,labels=map(read,['green','nir','scl'])
    assert green.shape==nir.shape==(5,124,46) and labels.shape==(5,62,23)
    mask=np.isin(labels,(4,5,6)).repeat(2,axis=1).repeat(2,axis=2)
    ndwi=(green-nir)/(green+nir)
    x=249720+10*(np.arange(46)+.5)-FIT['E0']
    y=3472280-10*(np.arange(124)+.5)-FIT['N0']
    U,V=uv(*np.meshgrid(x,y))
    z=np.nanmedian(np.where(mask,nir,np.nan),axis=0)
    rows=np.flatnonzero((V[:,23]>=317)&(V[:,23]<1028))
    idx=np.argmin(np.where((U>105)&(U<136)&np.isfinite(z),z,np.inf),axis=1)[rows]
    u,v=U[rows,idx],V[rows,idx]
    assert np.all(np.isfinite(z[rows,idx]))
    off=np.abs((u-reach(v))*SCALE)
    sample=mask[:,rows,idx]
    wet=(ndwi[:,rows,idx]>0.)&sample
    return dict(rows=len(rows),valid=sample.sum(axis=1).tolist(),positive=wet.sum(axis=1).tolist(),
                repeated=int((wet.sum(axis=0)>=3).sum()),median_m=round(float(np.median(off)),3),
                in_model=int((off<bank(v)).sum()),b08_median=float(np.median(z[rows,idx])))


def south(root):
    def raw(band):
        return np.stack([np.load(next(root.glob(f'sgate-{band}-S2?_51RTQ_{d}_0_L2A.npy')),
                          allow_pickle=False) for d in DAYS]).astype(float)
    a,b,c=map(raw,['nir','red','scl'])
    x=251000+10*(np.arange(60)+.5)-FIT['E0']
    y=3471540-10*(np.arange(60)+.5)-FIT['N0']
    u,v=uv_local(45,np.stack(np.meshgrid(x,y),axis=-1)).transpose(2,0,1)
    valid=np.isin(c,[4,5,6]).repeat(2,axis=1).repeat(2,axis=2)
    report=[]
    for low,high in [(-42.,-9.),(-9.,9.),(9.,42.)]:
        sel=(u>=-46.)&(u<-4.)&(v>=low)&(v<high)
        ndvi=np.where(valid,(a-b)/(a+b),np.nan)[:,sel]
        report.append(dict(lateral=[low,high],count=int(sel.sum()),
                     dates=np.nanmedian(ndvi,axis=1).round(3).tolist(),
                     median=round(float(np.nanmedian(np.nanmedian(ndvi,axis=0))),3)))
    return report


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('windows',type=Path)
    root=ap.parse_args().windows
    print(statistics(root))
    print(south(root))
