"""Check the position of the two roof rows north of Yun Lake at 10 m.

Contains modified Copernicus Sentinel data 2024–2026. Fit the red excess
(B04 minus B03) on native cell centres. A rectangular roof convolved with
a Gaussian is merely a model of the footprint in the image. Width, gap,
colour, background and blur are nuisance parameters. Never interpret any
of these as a measurement of one building, height, eave or dormer.
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares
from scipy.special import ndtr

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from frame import avenue,dump
from sentinel import SERIES,read_band

# Eastern limit of southeast roof, southern crest, azimuth, roof length,
# east-west interval, row spacing, apparent depth, blur radius, two
# strengths and a quadratic background in the cross-row direction.
SEED=(-659.,156.,0.,51.,59.,38.,12.,6.,313.,340.,-15.,1.,-32.)
BOUNDS=[(-667,-651),(147,164),(-4,4),(45,56),(52,66),(33,43),(8,16),
        (3,10),(16,680),(16,680),(-161,133),(-122,122),(-146,87)]
PRIOR=(18.,18.,2.,4.,4.,4.,2.,2.4)
RECT=(-774.,-642.,141.,219.)


def model(xy,v):
    xe,s,az,length,interval,span,w,r,a,b,base,bb,cc=v
    h=np.deg2rad(az)
    t=xy-np.array([[xe],[s]])
    x,y=np.array([[np.cos(h),np.sin(h)],[-np.sin(h),np.cos(h)]])@t
    u=ndtr((x+length)/r)-ndtr(x/r)+ndtr((x+interval+length)/r)-ndtr((x+interval)/r)
    front=ndtr((y+w/2)/r)-ndtr((y-w/2)/r)
    rear=ndtr((y-span+w/2)/r)-ndtr((y-span-w/2)/r)
    return u*(front*a+rear*b)+base+bb*(y-16)/20+cc*((y-16)/20)**2


def estimate(xy,values):
    def residuals(q):
        return np.r_[(model(xy,q)-values)/27.,(q[:8]-np.array(SEED[:8]))/PRIOR]
    fit=least_squares(residuals,SEED,bounds=np.array(BOUNDS).T,loss="soft_l1",
                      f_scale=1.37,x_scale="jac")
    if not fit.success:raise ValueError(fit.message)
    return np.r_[fit.x,np.median(abs(model(xy,fit.x)-values))]


def sample(folder,retrieve=False):
    extra=json.loads((HERE/"pond-bands.json").read_text())
    row,col=np.indices((108,126))
    x,y=avenue(SERIES["bbox"][0]+5+col*10,SERIES["bbox"][3]-5-row*10)
    a,b,s,n=RECT
    keep=(x>a)&(x<b)&(y>s)&(y<n)
    xy=np.stack((x[keep],y[keep]))
    rows=[]
    for i in SERIES["items"]:
        key=i["id"]
        if not i["offset_applied"]:raise ValueError(key)
        record=dict(i,sha256=i["sha256"]|extra[key])
        red,green=(read_band(record,k,folder,retrieve)[0][keep] for k in ("red","green"))
        rows.append(red-green)
    # Retain every date, including poorer single-date fits, in the range
    # check. A change in cloud or tree cover can move a single estimate.
    all_rows=np.vstack([estimate(xy,v) for v in rows])
    med=estimate(xy,np.median(rows,axis=0))
    ranges=np.percentile(all_rows,[10,25,50,75,90],axis=0)
    return dict(credit=SERIES["credit"],window=list(RECT),cells=int(keep.sum()),
                stack=med.round(6).tolist(),percentiles=ranges.round(6).tolist(),
                columns="east_m y_m az_deg length_m interval_m spacing_m depth_m blur_m south_dn north_dn base_dn linear_dn quadratic_dn residual_median_dn".split(),
                scenes={i["id"]:v.tolist() for i,v in zip(SERIES["items"],all_rows.round(6))})


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source",type=Path)
    ap.add_argument("output",type=Path)
    ap.add_argument("--retrieve",action="store_true")
    opt=ap.parse_args()
    result=sample(opt.source,opt.retrieve)
    print(result["cells"],len(result["scenes"]),result["stack"])
    print("Per-date P10,P50,P90",np.round(result["percentiles"],2)[::2,:6])
    dump(opt.output,result)
