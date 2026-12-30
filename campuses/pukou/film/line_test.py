"""Compare subpixel coverage of real line and net geometry at NetsServe.

Use the compact camera rig in the order of NetsBlock, NetsServe, NetsLine,
NetsRear. Compare raw sensor bytes first, then keep only a sheet and JSON.
"""
import argparse
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import time
from PIL import Image
import numpy as np


def measure(cpu,source,rig,out,old):
    poses=json.loads(rig.with_suffix(".json").read_text())
    if poses[1][0]!="NetsServe":raise ValueError("Expected NetsServe at index 1")
    sensor=(752,423)
    paper=[]
    report=[]
    def read(samples,balanced,box,renderer=cpu,threads=3):
        x,y,w,h=box
        args=[renderer,source,w,h,samples,threads,1,2,24,"--rig",rig,"--window",*sensor,x,y]
        if balanced:args.append("--strata")
        t=time.perf_counter()
        data=subprocess.run(list(map(str,args)),capture_output=True,check=True).stdout
        dt=time.perf_counter()-t
        return np.frombuffer(data,np.uint8).reshape(h,w,3),dt
    box=(98,178,556,160)
    ref,t=read(16,True,box)
    x,y,w,h=box
    for n,balanced in ((3,False),(3,True),(4,False),(4,True),(8,True),(16,True)):
        img,elapsed=read(n,balanced,box) if n!=16 else (ref,t)
        result=dict(spp=n,balanced=balanced,raw=sha256(img).hexdigest(),seconds=elapsed)
        if old and not balanced:
            np.testing.assert_array_equal(read(n,False,box,old)[0],img)
            result["prior_identical"]=True
        if balanced:
            if n in (3,4):
                full,_=read(n,True,(0,0,*sensor),threads=2)
                np.testing.assert_array_equal(full[y:y+h,x:x+w],img)
            else:
                cut,_=read(n,True,(x+74,y+11,286,82),threads=2)
                np.testing.assert_array_equal(img[11:93,74:360],cut)
            result["window_identical"]=True
        for label,l,r in [("ground",121,156),("string",14,92)]:
            d=img[l:r].astype(float)-ref[l:r]
            result[label+"_rms"]=float(np.sqrt(np.mean(d*d)))
        # Reject all non-stripe columns in the reference (e.g. sidelines
        # and crossing) before counting bright interruption or dropout.
        def prominence(im):
            light=im[126:155].astype(float).mean(2)
            return np.maximum(0.,light-np.median(light,axis=0)-8.).sum(0)
        a,b=prominence(img),prominence(ref)
        mask=(b>22.)&(b<156.)
        result["active_columns"]=int(mask.sum())
        result["dropouts"]=int(np.sum(mask&(a<b*.20)))
        result["energy_mad"]=float(np.mean(abs(a-b)[mask]))
        report.append(result)
        print(n,balanced,*[round(result[k],3) for k in ("ground_rms","string_rms","energy_mad","dropouts","active_columns","seconds")],flush=True)
        paper.append(np.vstack([img[24:77],img[125:157],np.full((4,w,3),245,np.uint8)]))
    if min(r["active_columns"] for r in report)<150:raise ValueError("Uninformative exposure")
    with (out/"line-comparison.png").open("xb") as sheet:
        Image.fromarray(np.vstack(paper)).save(sheet,format="PNG")
    return dict(source=sha256(source.read_bytes()).hexdigest(),sensor=sensor,zone=box,
                rig=sha256(rig.read_bytes()).hexdigest(),results=report)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    for key in ("cpu","source","rig","out"):p.add_argument(key,type=Path)
    p.add_argument("--old",type=Path)
    a=p.parse_args()
    report=measure(**vars(a))
    with (a.out/"line-test.json").open("x") as f:json.dump(report,f,indent=2,allow_nan=False)
