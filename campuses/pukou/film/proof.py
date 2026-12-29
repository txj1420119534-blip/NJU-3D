"""Prepare evenly spaced actual camera samples for every shot."""
import argparse
from pathlib import Path
import struct
import json
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from align import write_cases

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("input",type=Path)
    parser.add_argument("route",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--samples",type=int,default=3)
    parser.add_argument("--only",nargs="+",help="Shot names in route order")
    parser.add_argument("--compact",action="store_true",help="Use --rig proof.pkv on an existing scene")
    a=parser.parse_args()
    desc=json.loads(a.route.read_text())
    if a.samples<1:parser.error("Use at least one sample")
    if a.only and set(a.only).difference(s["key"] for s in desc["shots"]):
        parser.error("Unknown shot name")
    rig=[];names=[]
    for shot in desc["shots"]:
        if a.only and shot["key"] not in a.only:continue
        for j in range(a.samples):
            k=shot["first"]+round((shot["count"]-1)*(j/(a.samples-1) if a.samples>1 else .5))
            frame=desc["frames"][k]
            rig.append((k,shot["key"],frame[:3],frame[3:6],frame[6]))
            names.append(f'{k:04} {shot["key"]}')
    if not a.compact:
        with a.input.open("rb") as src:
            magic,_,n,_=struct.unpack("<4sIII",src.read(16))
            if magic!=b"PKE2" or n!=len(desc["frames"]):raise ValueError("Scene and route differ")
    a.out.mkdir(parents=True,exist_ok=False)
    (a.out/"index.txt").write_text("\n".join(names)+"\n")
    write_cases(a.input,a.out/("proof.pkv" if a.compact else "proof.pk4"),rig,compact=a.compact)
    print(len(rig))
