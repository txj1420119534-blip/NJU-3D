"""Compare pond interiors at 10 and 20 m on the same 25 overpasses.

Contains modified Copernicus Sentinel data 2024–2026. The map defines
sampling masks, not a claim of inundation. Never resample SWIR to 10 m.
"""
import argparse
import csv
import json
from pathlib import Path
import sys

import numpy as np
from shapely import contains_xy

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from frame import shapes,avenue
from sentinel import SERIES,BANDS,EXTRA,read_band

KEYS={"xing":1525414332,"ming":89782241,"yun":89782243}
HEAD=("utc","pond","area10","valid10","ndvi","ndwi","ndwi_lo","ndwi_hi","nir_dn",
      "area20","valid20","scl6","mndwi","mndwi_lo","mndwi_hi","swir_dn")


def masks():
    """Centres inside the map polygon eroded by half a pixel diagonal."""
    vec=shapes()
    result={}
    for step in (10,20):
        y,x=np.indices((1080//step,1260//step))
        x,y=avenue(SERIES["bbox"][0]+(x+.5)*step,SERIES["bbox"][3]-(y+.5)*step)
        for name,key in KEYS.items():
            area=vec[key][1].buffer(-step/np.sqrt(2.))
            # Index 4 is the unshifted window. Shifts test sensitivity
            # to a local 5 m registration error, not independent scenes.
            result[name,step]=[contains_xy(area,x+u,y+v)
                               for u in (-5,0,5) for v in (-5,0,5)]
    return result


def nd(a,b):
    return (a-b)/np.maximum(1,a+b)


def mid(v,m,n=3):
    if not np.any(m):return ""
    return round(float(np.median(v[m])),n)


def spread(matrix,valid,windows):
    good=[mid(matrix,valid&m) for m in windows if np.any(valid&m)]
    return (min(good),max(good)) if good else ("","")


def measure(item,extra,cache,fetch,regions):
    if item["offset_applied"] is not True:raise ValueError("Review BOA offset")
    record=dict(item,sha256=item["sha256"]|extra[item["id"]])
    red,nir,rgb,scl,green,swir=(read_band(record,k,cache,fetch) for k in BANDS|EXTRA)
    scl,red,nir,green,swir=scl[0],red[0],nir[0],green[0],swir[0]
    # The same offset check as sentinel.py on both visible bands.
    for color,band in [(0,red),(1,green)]:
        use=(rgb[color]>0)&(rgb[color]<230)
        a,b=np.polyfit(rgb[color,use],band[use],1)
        if abs(b)>75 or not 9<a<11:raise ValueError(("Offset review",item["id"],a,b))
    valid=np.isin(scl,[4,5,6])
    ok=np.repeat(np.repeat(valid,2,axis=0),2,axis=1)&(nir>0)&(green>0)&(red>0)
    green4=green.reshape(54,2,63,2)
    valid20=valid&(swir>0)&(green4.min(axis=(1,3))>0)
    ndvi=nd(nir,red)
    ndwi=nd(green,nir)
    mndwi=nd(green4.mean(axis=(1,3)),swir)
    for key in KEYS:
        m=regions[key,10]
        n=regions[key,20]
        a,b=ok&m[4],valid20&n[4]
        yield (item["utc"],key,m[4].sum(),a.sum(),mid(ndvi,a),mid(ndwi,a),
               *spread(ndwi,ok,m),mid(nir,a,1),n[4].sum(),b.sum(),((scl==6)&b).sum(),
               mid(mndwi,b),*spread(mndwi,valid20,n),mid(swir,b,1))


def analyse(cache,out,fetch):
    if fetch:cache.mkdir(exist_ok=True,parents=True)
    extra=json.loads((HERE/"pond-bands.json").read_text())
    if set(extra)!={item["id"] for item in SERIES["items"]}:raise ValueError("Scene IDs")
    regions=masks()
    rows=[row for item in SERIES["items"] for row in measure(item,extra,cache,fetch,regions)]
    with out.open("x",newline="") as stream:
        w=csv.writer(stream,lineterminator="\n")
        w.writerow(HEAD)
        w.writerows(rows)
    for key in KEYS:
        sample=[r for r in rows if r[1]==key]
        print(key,"10 and 20 m centres",int(sample[0][2]),int(sample[0][9]),
              "valid scenes",sum(int(s[3]>0) for s in sample),
              "20 m water-class pixels",sum(s[11] for s in sample))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("folder",type=Path)
    ap.add_argument("out",type=Path)
    ap.add_argument("--retrieve",action="store_true",help="Fetch and verify missing tiles")
    args=ap.parse_args()
    analyse(args.folder,args.out,args.retrieve)
