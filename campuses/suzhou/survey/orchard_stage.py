"""Reassemble the full campus after moving the two uphill planters."""
from argparse import ArgumentParser
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import orchard
import orchard_cover as cover
import revision as rev
import bend_stage
from revision import read,write,digest,require,checked
from slot_site import triangles

PARENT='235c4c2f139ba79a498222ab7ebe86806a1fc30dc764d98d8467bda8c331a901'
NAME='suzhou uphill trees'


def verify(site,folder):
    data,get=rev.model(site,folder)
    packet=read(folder/'campus.json')
    receipt=read(folder/'assembly.json')
    h=data['meta']['hill']
    require(data['meta']['workset']==NAME and packet['prior']==PARENT and
            receipt['exchange']==digest(folder/'campus.json') and
            data['summary']==receipt['summary'] and data['summary']['parts']==1138 and
            data['summary']['instances']==48707 and len(packet['parts'])==44 and
            h['planted']==checked(orchard.CURRENT) and len(h['trees'])==29,'tree revision')
    for p in h['trees']:
        v=get(p['key'])[3][p['index']]
        require(np.linalg.norm(v[:3]@orchard.AXES-p['position'])<.00001,'unaligned plant')
    with orchard.updated():
        require(all(np.array_equal(a,b) for a,b in zip(
                get(orchard.KEY),orchard.pots.basins(),strict=True)),'basins')
    return data,get


def stage(site,prior,folder,check):
    require(digest(prior/'campus.json')==PARENT,'curve parent')
    _,get=bend_stage.verify(site,prior)
    base=read(prior/'campus.json')
    attrs=deepcopy(base['attributes'])
    attrs['workset']=NAME
    planters,limits=orchard.beds(get,attrs)
    items,fits=orchard.place(get,attrs)
    items[orchard.KEY]=planters
    items[cover.KEY],planting=cover.plant(get(cover.KEY))
    stats=dict(limits=limits,fit=fits,plants=planting,
               faces={k:triangles(items[k]) for k in (orchard.KEY,cover.KEY)})
    require(len(items)==8 and set(items)<=rev.parts(base).keys(),'updated items')
    print('beds',limits,flush=True)
    print('crowns',[v['mean_px'] for v in fits.values()],planting,flush=True)
    rows={}
    for k,tag in rev.parts(base).items():
        row=items[k] if k in items else get(k)
        rows[k]=(dict(tag,instances=len(row[-1])),row)
    rev.publish(site,prior,folder,rows,attrs,stats,base['append'],
                [__file__,orchard.__file__,cover.__file__],check)
    verify(site,folder)


def replay(site,folder,dest,verify=verify):
    import hill_pass
    import court_replay
    # Use the revised loops for both deliberate collisions and passage checks.
    with orchard.updated(),patch.object(hill_pass,'BEDS',orchard.CURRENT):
        court_replay.replay(site,folder,dest,verify=verify)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest='mode',required=True)
    for name in ('stage','check','test'):
        p=sub.add_parser(name)
        params='site folder dest' if name=='test' else 'site prior folder'
        for k in params.split():p.add_argument(k,type=Path)
    args=vars(cli.parse_args())
    cmd=args.pop('mode')
    if cmd=='test':replay(**args)
    else:stage(**args,check=cmd=='check')
