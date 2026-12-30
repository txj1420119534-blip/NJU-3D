"""Transect observations of the open confluence. 10 m grid, not imagery.

Contains modified Copernicus Sentinel data (2026). Each tuple describes the
half-open spans where NDWI >= 0 and the resulting water class is connected
to the control patch. Derived in two time windows. See notes/jiu-01.md.
"""
from pathlib import Path
import sys
import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'campus'))
from geometry import FIT,mapxy,uv

DAYS='C0731 A0802 B0914 C1009 B1014 A1110 A1130 A1220 C1228'.split()
IDS=[f'S2{d[0]}_51RTQ_2026{d[1:]}_0_L2A' for d in DAYS]
ORIGIN=(250660.,3472360.)
REGION=[(1044,373),(1440,373),(1440,610),(1044,610)]
X,Y=np.meshgrid(ORIGIN[0]-FIT['E0']+10*(np.arange(94)+.5),
                ORIGIN[1]-FIT['N0']-10*(np.arange(122)+.5))
U,V=uv(X,Y)
ZONE=(1044<U)&(U<1440)&(373<V)&(V<610)
EARLY=dict(enumerate([
    (61,63,74,80),(61,64,73,80),(61,66,72,79),(61,79),(61,79),(60,79),
    (59,79),(58,79),(56,79),(36,39,56,79),(36,42,55,69,75,79),(37,42,54,66,77,79),
    (38,43,50,63),(38,44,49,61),(38,60),(39,58),(39,57),(40,56),(40,55),(42,54),
    (46,54),(46,53),(48,53),(49,54),(51,54),(52,54),(53,54)],44))
LATE={**EARLY,46:(61,65,72,79),54:(36,42,55,71,72,74,75,79),56:(37,43,50,64,78,79),
      57:(38,44,49,62),63:(41,54),64:(45,53),66:(47,53),67:(49,53),68:(51,53)}


def decode(rows):
    water=np.zeros_like(ZONE)
    for i,limits in rows.items():
        for a,b in zip(limits[::2],limits[1::2]):
            water[i,a:b]=True
    assert not np.any(water&~ZONE)
    return water


def classify(folder):
    """Optional remeasurement using aligned B03 / B04 / B08 / SCL crops."""
    from scipy.ndimage import label
    import warnings
    def band(key):
        return np.stack([np.load(folder/f'jiu-{key}-{k}.npy').astype(float) for k in IDS])
    valid=np.isin(band('scl'),(4,5,6)).repeat(2,axis=1).repeat(2,axis=2)
    a,b=band('green'),band('nir')
    assert a.shape==b.shape==valid.shape==(9,122,94)
    ndwi=np.divide(a-b,a+b,out=np.full_like(a,np.nan),where=valid&(a+b>0))
    def summary(data,cut):
        with warnings.catch_warnings():
            warnings.filterwarnings('ignore',message='All-NaN slice encountered')
            index=np.nanmedian(data,axis=0)
        assert np.all(np.isfinite(index[ZONE]))
        group,_=label(index>=cut,structure=np.ones((3,3)))
        assert group[59,48]
        return (group==group[59,48])&ZONE
    early=summary(ndwi[:6],0.)
    late=summary(ndwi[6:],0.)
    assert np.array_equal(early,decode(EARLY))
    assert np.array_equal(late,decode(LATE))
    red=band('red')
    ndvi=np.divide(b-red,b+red,out=np.full_like(b,np.nan),where=valid&(red+b>0))
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore',message='All-NaN slice encountered')
        vegetated=np.nanmedian(ndvi,axis=0)
    print('NDVI',cover(vegetated))
    return [summary(ndwi[6:],cut) for cut in (-.09,0.,.12)]


def cover(vegetated):
    from jiu import reaches,series,position
    from terrain import water_shapes
    northwest=np.array(ORIGIN)-[FIT['E0'],FIT['N0']]
    results=[]
    for i,points in enumerate(reaches(water_shapes()['river'])):
        reach=series(points,i)[:3]
        bank={}
        for d in (12,19,40):
            cells=set()
            for s in np.arange(0.,reach[0][-1],1.):
                a,b=np.floor((position(reach,s,d)-northwest)/[10.,-10.]).astype(int)
                if 0<=a<94 and 0<=b<122 and np.isfinite(vegetated[b,a]):cells.add((b,a))
            bank[d]=(len(cells),round(float(np.median([vegetated[t] for t in cells])),3))
        results.append(bank)
    return results


def compare(geom,samples=()):
    ref=sh.Polygon([mapxy(*p) for p in REGION])
    mask=sh.contains_xy(geom,X,Y)&ZONE
    def score(T):
        return dict(observed=int(T.sum()),miss=int((T&~mask).sum()),extra=int((mask&~T).sum()),
                    iou=round(float((T&mask).sum()/(T|mask).sum()),5))
    return dict(area_m2=round(geom.intersection(ref).area,2),grid=int(ZONE.sum()),
                model=int(mask.sum()),early=score(decode(EARLY)),late=score(decode(LATE)),
                sensitivity=[score(t) for t in samples])


if __name__=='__main__':
    import argparse
    from terrain import water_shapes
    ap=argparse.ArgumentParser()
    ap.add_argument('--crops',type=Path)
    opt=ap.parse_args()
    extra=classify(opt.crops) if opt.crops else []
    for legacy in (True,False):print(compare(water_shapes(legacy)['river'],extra))
