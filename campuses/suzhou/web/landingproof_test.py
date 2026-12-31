"""Invalidate one field at a time in a copy of a completed walk audit."""
from pathlib import Path
from copy import deepcopy
from io import StringIO
import argparse
import csv
import inspect
import json
import sys

sys.path.append(str(Path(__file__).resolve().parent))
from landingproof import audit,check_rays,require


def changed(value,path,replacement):
    other=deepcopy(value)
    branch=other
    for k in path[:-1]:branch=branch[k]
    require(branch[path[-1]]!=replacement,'unchanged test')
    branch[path[-1]]=replacement
    return other


def reject(fn,name):
    try:fn()
    except (ValueError,AssertionError):
        return
    raise RuntimeError(('accepted mutation',name))


class Table:
    def __init__(self,rows):
        self.rows=rows

    def open(self):
        data=StringIO()
        csv.writer(data).writerows(self.rows)
        data.seek(0)
        return data


def test(model,desktop,check):
    scene=json.loads((model/'campus.json').read_text())
    proof=json.loads((desktop/'proof.json').read_text())
    stations,rays=audit(scene,proof)
    src=json.loads((check/'report.json').read_text())
    require(stations==src['stations'],'different version')
    base=('landings',0,'rows',0)
    cases=[
        (base+('eye',2),50), (base+('target',0),999), (base+('xyz',0),999),
        (base+('floor',),'99 层'), (base+('height',),20), (base+('adjust',),.5),
        (base+('option',),'777'), (base+('seat',),''),
        (base+('choices',1,'pass'),False), (base+('choices',2,'back',0),-303),
        (base+('exits',),0), (('screens',0,'eye',2),-303),
        (('landings',1,'available',1,'z'),320), (('landings',6,'free'),False),
        (('landings',4,'capture'),'missing')]
    for path,x in cases:
        other=changed(proof,path,x)
        reject(lambda:audit(scene,other),path)
    with (check/'surfaces.csv').open()as f:rows=list(csv.reader(f))
    require(check_rays(stations,rays,Table(rows))==src['floor_probes'],'ray audit')
    fields=dict(a=77,b=4,step=9,x=-950,y=-950,z=-950,clearance=.1,above=.07,floor=1.69,under=-1)
    for field,value in fields.items():
        other=changed(rows,(1,rows[0].index(field)),value)
        reject(lambda:check_rays(stations,rays,Table(other)),field)
    reject(lambda:check_rays(stations,rays,Table(rows[:-1])),'missing ray')
    print('rejected',len(cases),'menu changes and',len(fields)+1,'ray changes')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ('model','desktop','check'):ap.add_argument(k,type=Path)
    test(**vars(ap.parse_args()))
