"""Compare raw bytes before colour conversion, with an optional earlier renderer."""
from hashlib import sha256
from pathlib import Path
import argparse
import json
import subprocess

import numpy as np


def check(cpu,scene,rig,old=None):
    def read(exe,w,h,n,samples,lens,clip=(),reject=False):
        args=[exe,scene,w,h,samples,2,n,n+1,24,"--rig",rig,*lens,*clip]
        p=subprocess.run(list(map(str,args)),capture_output=True)
        if reject:
            if not (p.returncode and b"window outside sensor" in p.stderr and not p.stdout):
                raise ValueError(("Expected failure",args,p.returncode,p.stderr[-256:]))
            return
        if p.returncode:raise ValueError((args,p.returncode,p.stderr[-256:]))
        return np.frombuffer(p.stdout,np.uint8).reshape(h,w,3)

    tests=[]
    for n,w,h,x,y,a,b,samples,lens in (
            (0,514,398,0,0,257,133,1,()),
            (1,469,351,113,217,356,134,2,()),
            (2,456,430,76,35,189,194,4,()),
            (3,381,239,219,33,130,116,3,("--cylinder",.456,1.075))):
        full=read(cpu,w,h,n,samples,lens)
        if old:np.testing.assert_array_equal(full,read(old,w,h,n,samples,lens))
        window=read(cpu,a,b,n,samples,lens,("--window",w,h,x,y))
        np.testing.assert_array_equal(full[y:y+b,x:x+a],window)
        if np.std(window)<1.:raise ValueError("Uninformative region")
        tests.append(dict(frame=n,raw_sha256=sha256(full).hexdigest(),full=w*h,
                          window=a*b,identical=True,previous=bool(old)))
    bad=[(150,150,-1,0),(150,150,0,-1),(149,150,50,0),(150,149,0,50),
         (32769,256,0,0),(512,99,0,0)]
    for dims in bad:read(cpu,100,100,0,1,(),("--window",*dims),True)
    return dict(tests=tests,rejected=len(bad))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("cpu",type=Path)
    p.add_argument("scene",type=Path)
    p.add_argument("rig",type=Path,help="At least four poses, e.g. section.py palms --compact")
    p.add_argument("output",type=Path)
    p.add_argument("--old",type=Path)
    o=p.parse_args()
    report=check(o.cpu,o.scene,o.rig,o.old)
    with o.output.open("x") as out:json.dump(report,out,indent=2)
    print(len(report["tests"]),"equal windows",report["rejected"],"rejected")
