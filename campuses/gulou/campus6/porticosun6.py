"""Survey a set of candidate solar keys at the North portico.

Use the H-stage index and the same seven actual crown placements as
portico6.py, retaining the original camera. Visibility only. A broad
source, indirect lighting and roughness are assessed in Cycles, not here.
"""
import argparse
import csv
from pathlib import Path
import json
import subprocess
import hashlib

GROVE=[1,2,3,10,11,12,13]
BANDS='ivy_w pier_w portal pier_e ivy_e steps'.split()


def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def survey(o):
    src=o.stage/'survey.parts.json'
    physical=o.stage/'survey.geo'
    poses=o.gallery/'camera.txt'
    names=['gulou_bld_north_02']+['gulou_court_tree_%02d_06'%i for i in GROVE]
    instances=json.loads(src.read_bytes())['instances']
    pick=[i for i,a in enumerate(instances) if a[0] in names]
    if len(pick)!=315 or set(instances[i][0] for i in pick)!=set(names):raise ValueError('Wrong scene')
    data=poses.read_text().splitlines()
    if len(data)!=14:raise ValueError('Use the material gallery')
    if max(abs(a-b) for a,b in zip(map(float,data[11].split()),
       (2.54465,-16.58820,1.60602,7.89074,8.56569,20.11522,6.81753,2.712)))>.00001:
        raise ValueError('Not the portico camera')
    dest=o.destination
    dest.mkdir()
    items=dest/'instances.txt'
    frame=dest/'camera.txt'
    rows=dest/'coverage.csv'
    items.write_text(''.join(str(i)+'\n' for i in pick))
    frame.write_text(data[11]+'\n')
    with rows.open('xb') as fd:
        subprocess.run([o.program.resolve(),physical,items,frame],stdout=fd,check=True)
    with rows.open() as f:
        table=list(csv.DictReader(f))
    if len(table)!=220:raise ValueError('Incomplete angular sweep')
    values={}
    for row in table:
        key=(int(row['azimuth']),int(row['elevation']))
        v=[float(row[i]) for i in BANDS]
        if key in values or min(v)<0 or max(v)>1:raise ValueError(row)
        values[key]=v
    with (dest/'sun.json').open('x') as f:
        json.dump(dict(files={p.name:digest(p) for p in [src,physical,items,frame,rows]},
            samples=len(values),root=names,screen=[256,108],
            units='degrees from south towards east, degrees above horizon'),f,indent=2)
    print('Surfaces',len(pick),'angles',len(values),digest(rows))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('stage','gallery','program','destination'):p.add_argument(key,type=Path)
    survey(p.parse_args())
