"""Cross-check the real JavaScript decoder on wraparound and padding."""
import json
from pathlib import Path
import subprocess
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from mesh_bytes import encode,restore


def probe():
    # Include untouched metadata fields and padding between successive
    # batches. One index stream spans all three detail levels.
    body=bytearray(b"PK47")
    scene={"mesh":[]}
    for size in (2,4):
        start=len(body)
        body.extend(np.array([[0,65535,32768,256],[65535,17,0,490],[1,0,65535,0]],"<u2").tobytes())
        index=len(body)
        top=(1<<(size*8))-1
        body.extend(np.array([top,1,0,4,top//2,top-1,3,top,1],"<u"+str(size)).tobytes())
        body.extend(b"\xaf"*(-len(body)%4))
        body.extend(b"untouched-12")
        scene["mesh"].append(dict(v=start,nv=3,i=index,ni=3,nlo=3,nwide=3,word=size))
    original=bytes(body)
    if restore(body,scene)!=original:raise ValueError("Legacy payload")
    encode(body,scene)
    if bytes(body)==original or restore(body,scene)!=original:raise ValueError("Python round trip")
    # Feed the actual Node module data only. Do not execute HTML.
    js="""const {unpackMesh}=require('./view.js');
const [scene,data]=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
const target=Buffer.concat([Buffer.from('HEAD'),Buffer.from(data,'hex')]);
unpackMesh(scene,target.buffer,target.byteOffset+4);
process.stdout.write(target);"""
    out=subprocess.check_output(["node","-e",js],cwd=HERE,
                                 input=json.dumps([scene,body.hex()]).encode())
    if out!=b"HEAD"+original:raise ValueError("JavaScript round trip")
    body[-2]^=1
    try:restore(body,scene)
    except ValueError:pass
    else:raise ValueError("Corruption not detected")
    print("16/32-bit inverse, padding, palette, detail ranges and integrity OK")


if __name__=="__main__":probe()
