"""A reversible finish correction over the south return workset.

Only face material IDs change. Compare both the local render stream and
the complete replacement table with the geometry-checked version.
"""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import crown_site as aggregate
import window_band
from window_band import FOLD,KEY,band
from crown_site import require,read_model,stream,local

COAT='veilglass'


def read(f):
    return json.loads(f.read_bytes())


def inputs(site,parent):
    doc=aggregate.verify(site,parent)
    require(doc['trial']==FOLD,'geometric precondition')
    old,fetch=read_model(parent)
    require(old==doc,'delta metadata')
    records={}
    for p in old['parts']:
        row=fetch(p)
        if p['key']==KEY:
            row,proof=band(row,COAT)
        records[p['key']]=row
    require(set(records)==aggregate.MESHES,'inventory')
    stamp=dict(parent=FOLD,source=local.sha(parent/'campus.json'),slots=proof,
               scripts={p.name:local.sha(p) for p in (Path(__file__),Path(window_band.__file__))})
    return doc,records,stamp


def run(site,parent,out,check):
    doc,records,stamp=inputs(site,parent)
    table=doc['parts']
    h=sha256()
    d=sha256()
    base,get=local.original(site)
    for p in table:
        for a in records[p['key']]:d.update(a)
    for p in base['parts']+[next(p for p in table if p['key']=='south_cheek')]:
        k=p['key']
        for a in records[k] if k in records else get(p):h.update(a)
    metadata=dict(doc,finish=stamp,delta=d.hexdigest(),trial=h.hexdigest())
    if not check:
        out.mkdir()
        with (out/'mesh.bin').open('xb') as binary:
            for p in table:
                require(p['offset']==binary.tell(),'index drift')
                for a in records[p['key']]:binary.write(a.tobytes())
        local.save(out/'campus.json',metadata)
    require(read(out/'campus.json')==metadata and local.sha(out/'mesh.bin')==d.hexdigest(),
            'material edition')
    updated,fetch=read_model(out)
    for p in updated['parts']:
        k=p['key']
        require(all(np.array_equal(a,b) for a,b in zip(records[k],fetch(p),strict=True)),k)
    stats,pieces=stream(site,out)
    prior,oldparts=stream(site,parent)
    require(oldparts==pieces and stats['mesh']!=prior['mesh'] and
            dict(prior,mesh=h.hexdigest())==stats,'assembly positions or sizes')
    info=dict(stats,sha256=local.sha(out/'campus.json'))
    if not check:local.save(out/'assembly.json',info)
    require(read(out/'assembly.json')==info and aggregate.verify(site,out)==metadata,'readback')
    print('same topology',len(pieces),'changed slots',stamp['slots']['faces'],info,flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for name in ('site','parent','out'):cli.add_argument(name,type=Path)
    cli.add_argument('--check',action='store_true')
    run(**vars(cli.parse_args()))
