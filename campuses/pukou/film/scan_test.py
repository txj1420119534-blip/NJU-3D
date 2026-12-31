"""Round-trip independent camera tables through the depth scanner."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0,str(Path(__file__).resolve().parent))
from align import write_cases
from instance_test import fixture,write
from scan import run,scan


def test(engine,folder):
    pieces,rows=fixture()
    source=folder/"scene.pk4"
    write(source,pieces,rows)
    before=sha256(source.read_bytes()).hexdigest()
    # Different number, order, location and near depth. Ignore stale
    # embedded poses in compact mode, use them in legacy mode.
    subset=rows[49:]+[rows[2],rows[21],rows[46]]
    ref=folder/"subset.pk4"
    write(ref,pieces,subset)
    external=scan(engine,source,subset,True)
    expected=scan(engine,ref,subset,False)
    if expected!=external or len(external.splitlines())!=len(subset):
        raise ValueError("Mismatched depths")
    short=folder/"tilt.pk4"
    tilt=folder/"tilt.pkv"
    rig=[(i,str(i),p[:3],p[3:6],p[-1]) for i,p in enumerate(subset)]
    roll=[(-1)**j*.173 for j in range(len(subset))]
    write_cases(source,short,rig,roll)
    write_cases(source,tilt,rig,roll,compact=True)
    args=[engine,"--depth",source,"--rig",tilt]
    angles=subprocess.check_output(args,text=True)
    if angles==external or angles!=scan(engine,short,subset,False):
        raise ValueError("Unexpected roll result")
    expected_bytes=12+32*len(subset)
    data=tilt.read_bytes()
    if len(data)!=expected_bytes:raise ValueError("Unexpected rig size")
    for name,payload in (("short",data[:-1]),("extra",data+b"tail"),("header",b"XXXX"+data[4:])):
        f=folder/(name+".pkv")
        f.write_bytes(payload)
        result=subprocess.run([*args[:-1],f],capture_output=True)
        if not result.returncode or result.stdout:raise ValueError(name)
    # A malformed cut list could omit a crossing or join independent shots.
    for frame,count in ((list(subset[0])+[1],1),([float("inf")]*7,1),(subset[0],2)):
        path=folder/"invalid.json"
        path.write_text(json.dumps(dict(frames=[frame],shots=[dict(first=0,count=count)])))
        try:run(engine,source,path,folder/"rejected.json",compact=True)
        except ValueError:pass
        else:raise ValueError("Accepted invalid path")
    if before!=sha256(source.read_bytes()).hexdigest():raise ValueError("Source modified")
    return {"embedded":len(rows),"external":len(subset),"rolled_bytes":expected_bytes,
            "invalid_rigs":3,"invalid_paths":3,"depth_sha256":sha256(external.encode()).hexdigest()}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("engine",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    with TemporaryDirectory() as d:
        result=test(a.engine,Path(d))
    print(result)
    with a.output.open("x") as f:json.dump(result,f,indent=2)
