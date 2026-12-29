"""Estimate the short paving module from two corners of VR 2-15_d.

At nadir the horizontal image plane is parallel to the paving. In the
absence of measured eye height, 640 pixels and a 90° cube face give the
scale in proportion to the assumed eye height. Only use the outer patches
of this face. Its tripod area has been retouched. No images are stored.
"""
from math import hypot
from pathlib import Path
import argparse
import sys

import numpy as np
from scipy.ndimage import gaussian_filter
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump


def period(crop):
    h,w=crop.shape
    intensity=crop-gaussian_filter(crop,5)
    intensity*=np.hanning(h)[:,None]*np.hanning(w)[None,:]
    length=1024
    spectrum=np.abs(np.fft.fft2(intensity,s=(length,length)))
    # The two sets of joints are nearly horizontal and vertical. Search
    # for the prevailing period between 6 and 20 px at each orientation.
    rows=[]
    for direction in (0,1):
        sample=spectrum.T if direction else spectrum
        window=np.roll(sample,36,axis=0)[:73,52:171]
        j,i=np.unravel_index(np.argmax(window),window.shape)
        v=(int(i+52),int(j-36))
        rows.append(dict(peak=v if not direction else v[::-1],
                         spacing_px=length/hypot(*v)))
    return rows


def estimate(source,height):
    with Image.open(source) as img:
        if img.size!=(640,640):raise ValueError("Use the original 640 px cube face")
        im=np.asarray(img.convert("L"),dtype=np.float64)
    a,b=period(im[:145,:180]),period(im[503:,500:])
    periods=[p["spacing_px"] for p in a+b]
    interval=np.percentile(periods,[0,50,100])
    return dict(source="VR 2-15_d",topLeft=a,bottomRight=b,height_assumed_m=height,
                period_px=interval.tolist(),shortModule_mm=(interval*height*1000./320).tolist(),
                limits="Pitch including joints. Trial pattern and long side require a ground measurement.")


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("source",type=Path)
    ap.add_argument("out",type=Path)
    ap.add_argument("--height",type=float,default=1.61)
    args=ap.parse_args()
    result=estimate(args.source,args.height)
    dump(args.out,result)
    print(result)
