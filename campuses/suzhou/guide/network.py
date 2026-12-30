"""Build or replay routes with the browser's exact collision code."""
from pathlib import Path
import argparse
import hashlib
import json
import subprocess
import sys

HERE=Path(__file__).resolve().parent
WEB=HERE.parent/'web'
# Let the stdlib resolve inspect before web/inspect.py.
sys.path.append(str(WEB))
from pack import pack_assets,terse


def stream(model,output):
    meta,raw=pack_assets(model,contacts_only=True)
    with (model/'mesh.bin').open('rb') as mesh:meta['model']=hashlib.file_digest(mesh,'sha256').hexdigest()
    scene=json.loads((model/'campus.json').read_text())
    spec=terse(dict(meta=meta,tests=dict(roads=scene['meta']['routes_xy']))).encode('utf8')
    with output.open('xb') as f:
        f.write(len(spec).to_bytes(4,'little'))
        f.write(spec)
        f.write(raw)
    print(meta['model'],output.stat().st_size)


def call(source,program,args):
    code='\n'.join((WEB/(k+'.js')).read_text() for k in ('reflection','draw','walk','path','test_stream'))
    if program in ('solve','repair'):
        code+='\n'+(HERE/'objects.js').read_text()
        code+='\n'+(HERE/'solve.js').read_text()
    code+='\n'+('mainSolve();' if program=='solve' else (HERE/(program+'.js')).read_text())
    with source.open('rb') as rd:
        status=subprocess.run(['node','--max-old-space-size=2950','-e',code,*args],stdin=rd)
        if status.returncode:raise SystemExit(status.returncode)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('operation',choices=['prepare','solve','verify','repair','journeys'])
    ap.add_argument('source',type=Path)
    ap.add_argument('args',nargs=argparse.REMAINDER)
    a=ap.parse_args()
    if a.operation=='prepare':
        stream(a.source,Path(a.args[0]))
        if len(a.args)==2:
            sys.path.insert(0,str(HERE.parent/'film'))
            from frame import prepare
            prepare(a.source,Path(a.args[1]),json.loads((a.source/'campus.json').read_text()))
    else:call(a.source,a.operation,a.args)
