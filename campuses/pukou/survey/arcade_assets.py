"""Confirm shop and roof ownership after exporting both sides of Yuying Road.

Run with the Blender interpreter, after exchange.py verify --all. Read
the stand-alone .blend object lists without opening any external scripts.
"""
from pathlib import Path
import argparse
import sys
import json
import bpy

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from exchange import inspect_glb,fingerprint
from frame import dump


def check(folder):
    manifest=json.loads((folder/"manifest.json").read_text())["assets"]
    metrics=json.loads((folder/"verification.json").read_text())
    if metrics["exceptions"]:raise ValueError("Package did not pass the import check")
    parts=("lane_shops","upper_shops","barrel_roof","air_handling")
    report={}
    for key in ("twin","westmarket"):
        asset=manifest[key]
        src=folder/asset["source"]
        glb=folder/asset["asset"]
        if fingerprint(src)!=asset["sourceSha256"] or fingerprint(glb)!=asset["glbSha256"]:
            raise ValueError(("Changed asset",key))
        doc,count=inspect_glb(glb)
        if count!=metrics["independentRereads"][key]["triangles"]:
            raise ValueError(("Inconsistent geometry",key))
        with bpy.data.libraries.load(str(src.resolve()),link=False) as (a,_):
            objects=list(a.objects)
        nodes=[x.get("name","") for x in doc["nodes"] if "mesh" in x]
        for label in parts:
            suffix="_"+label
            copies=[sum(name.endswith(suffix) for name in names) for names in (objects,nodes)]
            expected=[1,1] if key=="twin" else [0,0]
            if copies!=expected:raise ValueError((key,label,copies))
            report[key+"/"+label]=dict(blend=copies[0],glb=copies[1])
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for name in ("folder","out"):parser.add_argument(name,type=Path)
    args=parser.parse_args()
    report=check(args.folder)
    dump(args.out,report)
    print(report)
