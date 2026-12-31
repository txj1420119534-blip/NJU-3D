"""Run the level-access guide against the packed mesh from guide/network.py."""
from pathlib import Path
import argparse
import json
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.append(str(HERE))
from circuits import circuits


def partition(meta,layout,target):
    """Retain the offsets in mesh.bin. Remove every moving part exactly once."""
    rows=layout.read_text().splitlines()
    tag,nm,np=rows[0].split()
    materials=rows[1:1+int(nm)]
    body=rows[1+int(nm):]
    if tag!='SJ01' or len(body)!=int(np):
        raise ValueError('Unexpected film layout')
    keys=[]
    for car in meta['lifts']:
        keys.extend([car['car'],*car['leaves']])
        for pair in car['doors']:keys.extend(pair)
    fixed,moving=[],[]
    for row in body:
        key,_,_,_,instances,_=row.split()
        if key in keys:
            if instances!='1':raise ValueError(key)
            moving.append(row)
        else:fixed.append(row)
    if len(keys)!=len(set(keys)) or sorted(keys)!=sorted(row.split()[0] for row in moving):
        raise ValueError('Incorrect moving inventory')
    with (target/'static.txt').open('x') as f:
        print(f'SJ01 {nm} {len(fixed)}',*materials,*fixed,sep='\n',file=f)
    with (target/'moving.txt').open('x') as f:
        print(len(moving),*moving,sep='\n',file=f)


def run(source,target,trace,layout=None,entry=None):
    with source.open('rb') as inp:
        length=int.from_bytes(inp.read(4),'little')
        meta=json.loads(inp.read(length))['meta']
        if entry:
            from entry_walk import itineraries
            import hashlib
            with (entry/'mesh.bin').open('rb') as f:
                if hashlib.file_digest(f,'sha256').hexdigest()!=meta['model']:
                    raise ValueError('entry and contacts differ')
            items=itineraries(json.loads((entry/'campus.json').read_text()))
            if len(items)!=7:
                raise ValueError('requires the complete entrance')
        else:
            items=circuits(meta)
        target.mkdir()
        program=target/'routes.json'
        with program.open('x') as f:
            json.dump(items,f,ensure_ascii=False,separators=(',',':'))
        script='\n'.join((HERE/(k+'.js')).read_text() for k in
                   ('reflection','sectors','draw','walk','lifts','levelwalk','test_stream','level.test'))
        command=['node','-e',script,program,target/'check.json']
        if trace or layout:command.append(target/'samples.txt')
        if layout:
            partition(meta,layout,target)
            command.append(target/'poses.txt')
        inp.seek(0)
        code=subprocess.run(command,stdin=inp,check=False).returncode
        if code:raise SystemExit(code)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('contacts',type=Path)
    p.add_argument('target',type=Path)
    p.add_argument('--trace',action='store_true')
    p.add_argument('--layout',type=Path,help='Film layout.txt. Write partition and lift poses for inside.cpp')
    p.add_argument('--entry',type=Path,help='Exercise entrance journeys separately from the eight lift programmes')
    args=p.parse_args()
    run(args.contacts,args.target,args.trace,args.layout,args.entry)
