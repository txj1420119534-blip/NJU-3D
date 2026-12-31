"""Validate the light volumes against door geometry, then move the block.

The checks use points on either side of the glazing, under the ceiling
and outside the four solid returns. No reference textures are needed.
"""
import argparse
from copy import deepcopy
import json
from math import cos,sin,hypot
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/"survey")]
from instance_test import write,fixture
import dining as d
import residence as r
import room_light as lights


def probes():
    tests=[]
    def meal(u,v,h,inside):
        tests.append((d.meal_world(u,v,d.TOP+h),0 if inside else -1,u,v))
    for u,v in ((d.DOOR+.21,0.),(0.,3.98),(2.17,5.22),(12.,22.24),(25.827,-15.)):
        meal(u,v,1.,True)
    for u,v in ((d.DOOR-.21,0.),(0.,4.58),(-1.,14.),(12.,22.93),(26.342,-15.)):
        meal(u,v,1.,False)
    for h in (-.13,0.,3.512,3.703):meal(12.,-9.,h,0.<=h<=3.512)
    for index,i in enumerate(r.PAIRS,1):
        top=r.layout(i)[-1]
        ceiling=r.portal(i)[-1]-r.LIP
        def sample(u,v,h,inside):
            pt=d.world(*r.centre(i,u,v,top+h))
            tests.append((pt,index if inside else -1,u,v))
        for u,in_room in ((r.BACK-.15,False),(r.BACK+.11,True),
                          (r.GLASS-.15,True),(r.GLASS+.15,False)):
            sample(u,.06,1.25,in_room)
        for sign in (-1,1):
            end=r.ends(i)[sign]
            sample(-3.,sign*(end+.26),1.4,True)
            sample(-3.,sign*(end+.57),1.4,False)
            sample(-.13,sign*7.2,1.4,True)
            sample(.13,sign*7.2,1.4,False)
            for delta in (-.09,.09):
                radius=hypot(r.GLASS,r.DOOR)+delta
                sample(.6*radius,.8*sign*radius,1.4,delta<0.)
        for h in (-.071,0.,ceiling,ceiling+.086):
            sample(-2.01,-3.64,h,0.<=h<=ceiling)
    return tests


def test(engine,work,model):
    old=work/"legacy.pk4"
    write(old,*fixture())
    saved=old.read_bytes()
    scene=dict(assets=["dining15"]+[f"home{i}" for i in r.PAIRS],
               metadata=dict(dining=d.META,residence=r.META))
    tests=probes()
    def run(path,points):
        data="".join(f"{x:.9f} {y:.9f} {z:.9f}\n" for (x,y,z),*_ in points)
        output=subprocess.check_output([engine,"--rooms",path],text=True,input=data)
        found=np.fromstring(output,dtype=float,sep=" ").reshape(-1,3)
        mask=np.array([k for _,k,u,v in points])
        np.testing.assert_array_equal(found[:,0],mask)
        local=np.array([(u,v) for _,k,u,v in points])
        return float(np.max(np.abs(found[mask>=0,1:]-local[mask>=0]),initial=0.))
    def emit(name,meta):
        path=work/(name+".pk4")
        path.write_bytes(saved+lights.trailer(meta))
        return path
    errors=[run(emit("real",scene),tests)]
    empty=deepcopy(scene)
    empty["assets"]=[]
    dark=[(p,-1,0.,0.) for p,*_ in tests]
    run(emit("empty",empty),dark)
    partial=deepcopy(scene)
    partial["assets"]=["home20","home23"]
    run(emit("partial",partial),[(p,k if k in (4,6) else -1,u,v) for p,k,u,v in tests])
    def move(x,y,z):
        return x*cos(1.21)-y*sin(1.21)+120.,y*cos(1.21)+x*sin(1.21)-34.,z+.43
    moved=deepcopy(scene)
    for grid in moved["metadata"].values():
        grid[:3]=move(*grid[:3])
        grid[3]+=1.21
    errors.append(run(emit("shifted",moved),[(move(*p),k,u,v) for p,k,u,v in tests]+dark))
    tail=lights.trailer(scene)
    bad=dict(header=b"PKL2"+tail[4:],count=tail[:4]+struct.pack("<I",8)+tail[8:],
             extra=tail+b"!",short=tail[:-1],nan=tail[:8]+struct.pack("<f",float("nan"))+tail[12:],
             skew=tail[:24]+struct.pack("<f",.7)+tail[28:])
    for name,value in bad.items():
        path=work/(name+".pk4")
        path.write_bytes(saved+value)
        result=subprocess.run([engine,"--rooms",path],input=b"",capture_output=True)
        if result.returncode!=1:raise ValueError("Failed to reject "+name)
    if model:
        current=model/"scene.pk4"
        with current.open("rb") as stream:
            stream.seek(-len(tail),2)
            if stream.read()!=tail:raise ValueError("Different PKL1 trailer")
        errors.append(run(current,tests))
    if max(errors)>.00022:raise ValueError(("registration error",errors))
    return dict(stations=len(tests),runs=5 if model else 4,indoor=sum(k>=0 for p,k,u,v in tests),
                max_error_m=max(errors),invalid=list(bad),full_model=bool(model))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("engine",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--model",type=Path,help="Check a full campus PKE2 file as well")
    args=parser.parse_args()
    with TemporaryDirectory(dir=args.output.parent) as tmp:
        data=test(args.engine,Path(tmp),args.model)
    with args.output.open("x") as f:json.dump(data,f,indent=2)
    print(data)
