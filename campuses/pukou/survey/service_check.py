"""Physical clearance on 3 walking lines at every inferred service door.

Uses the original triangle mesh from the prepared scene. This is independent
from the simplified collider and height calculations embedded in the sandbox.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import argparse
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"film"))
from stride import measure


def lines(scene):
    frames=[]
    shots=[]
    exits=scene["metadata"]["service_exits"]
    if len(exits)!=10:
        raise ValueError("Expect eight side and two rear approaches")
    for k,(i,j,x,y,w,l,n,d,b,h) in enumerate(exits):
        for offset in (-.31,0,.31):
            key=f"Exit{k}/{offset}"
            first=len(frames)
            t=l+n*d
            # Start over the level path and stop short of the closed door.
            for s in np.linspace(t+1,.92,260):
                z=b+(h-b)*np.clip((t+.5*d-s)/(n*d),0,1)+1.66
                frames.append([x+i*s-j*w*offset,y+j*s+i*w*offset,z])
            shots.append(dict(key=key,first=first,count=len(frames)-first))
    return dict(frames=frames,shots=shots)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    for name in ("engine","model","out"):
        p.add_argument(name,type=Path)
    o=p.parse_args()
    route=lines(json.loads((o.model/"scene.json").read_text()))
    with TemporaryDirectory(dir=o.out.parent) as tmp:
        file=Path(tmp)/"steps.json"
        file.write_text(json.dumps(route))
        measure(o.engine,o.model,file,o.out)
