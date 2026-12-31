"""Sample three lines per science hall service flight in both directions.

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
import crown as g


def lines(scene):
    frames=[]
    shots=[]
    exits=scene["metadata"]["service_exits"]
    if exits!=json.loads(json.dumps(g.EXITS)):
        raise ValueError("Expect two rear approaches")
    if scene["metadata"].get("hall_walk")!=json.loads(json.dumps(g.metadata())):
        raise ValueError("Rebuild the side walks")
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
    def add(key,strip):
        shots.append(dict(key=key,first=len(frames),count=len(strip)))
        frames.extend(strip)

    for d,wall,door in g.BAYS:
        for y,k in ((g.FIRST_UP,1),(g.SECOND_UP,-1)):
            for shift in (-.142,0.,.142):
                a=wall+d*g.ABSCISSA+shift
                row=[]
                for j in np.linspace(-.637,g.RUN*g.N+.644,154):
                    z=g.RISE*min(g.N,max(0.,.5+j/g.RUN))
                    row.append([a,y+k*j,1.66+z])
                add(f"Long{d}/{k}/{shift}",row)
        for y in g.DOORS:
            for shift in (-.82,0.,.82):
                row=[]
                for v in np.linspace(g.INNER+.636,g.ABSCISSA,151):
                    z=g.LOWER*min(1.,max(0.,(v-g.GALLERY-.5*g.SIDE_RUN)/(g.NARROW*g.SIDE_RUN)))
                    row.append([wall+d*v,y+shift,1.66+z])
                add(f"Side{d}/{y}/{shift}",row)
    for sh in shots[:]:
        a=sh["first"]
        add(sh["key"]+"/reverse",frames[a:a+sh["count"]][::-1])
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
