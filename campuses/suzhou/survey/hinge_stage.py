"""Stage the hinged garden facade and repeat full-campus checks."""
from argparse import ArgumentParser
from copy import deepcopy
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import prism_stage as parent
import lozenge_mesh
import hinge_mesh as skin
import hinge_clear
import orchard_check
import hinge_cells
import hinge_section
import hinge_focus
import revision as rev
from revision import read,digest,require,checked

PARENT='69ed7790d831b594e1f860444be38df48a131317e7a187bbd2e591189e0f1083'
TITLE='suzhou diamond screen'
DEPTH=64
BANDS=hinge_cells.BANDS.copy()
BANDS[5:11]=np.array([
    [14.4527,1.3459,1.2322,-1.3945,.1532,.1111],
    [15.4723,1.59,.8611,-.1845,-.3327,.4418],
    [16.2813,2.1602,.3803,-2.2341,.2605,.0917],
    [16.0976,.8818,-.2047,-1.1201,.0114,-.1341],
    [14.8674,1.2731,-1.9428,.1873,.2128,.444],
    [12.8446,1.3259,-1.9792,.9563,-1.1792,.2595]])


def phase(path):
    import hinge_phase
    info=read(path)
    require(info['script']==digest(Path(hinge_phase.__file__)) and
            info['focus']==digest(Path(hinge_focus.__file__)) and
            info['surface']==digest(Path(hinge_section.__file__)),'phase inputs')
    a=np.array([row['model'] for row in info['results']])
    require(abs(a-BANDS[5:11]).max()<.000051,'reprojected bands')
    print('checked phase',digest(path),flush=True)


def evidence(data,get):
    with patch.object(orchard_check,'divider',hinge_clear.divider):
        return dict(screen=skin.inspect(data,get),beds=parent.parent.roots(data,get))


def verify(site,folder):
    data,get=rev.model(site,folder)
    doc=read(folder/'campus.json')
    assembly=read(folder/'assembly.json')
    require(data['meta']['workset']==TITLE and doc['prior']==PARENT and
            len(doc['parts'])==44 and assembly['exchange']==digest(folder/'campus.json') and
            data['summary']==assembly['summary'] and data['summary']['parts']==1138 and
            data['summary']['instances']==48707,'installed curtain')
    detail=data['meta']['eave']
    if 'relief' in detail:
        require(detail['relief']==hinge_focus.relief() and
                detail['strips']['coefficients']==BANDS.tolist() and
                detail['strips']['depth']==DEPTH,'inner surface')
    require(checked(evidence(data,get))==read(folder/'tests.json')['checks'],'installed checks')
    return data,get


def stage(site,prior,folder,check):
    require(digest(prior/'campus.json')==PARENT,'inclined screen packet')
    data,get=parent.verify(site,prior)
    base=read(prior/'campus.json')
    attrs=deepcopy(base['attributes'])
    with (patch.object(hinge_section,'surface',hinge_focus.surface),
          patch.object(hinge_cells,'BANDS',BANDS),
          patch.object(hinge_cells,'COUNT',DEPTH),
          patch.object(hinge_cells,'V',np.linspace(0.,1.,DEPTH+1))):
        tab,stats=skin.build(data,get,attrs)
    attrs['eave']['relief']=hinge_focus.relief()
    require(len(tab)==3 and set(tab)<=rev.parts(base).keys(),'updated parts')
    attrs['workset']=TITLE
    def item(key):return tab[key] if key in tab else get(key)
    sim=dict(data,meta=checked(dict(data['meta'],**attrs)))
    stats['checks']=evidence(sim,item)
    rows={}
    for key,tag in rev.parts(base).items():
        row=item(key)
        require(len(row[-1])==tag['instances'],'instances')
        rows[key]=(tag,row)
    print('curtain',stats['checks']['screen'],flush=True)
    rev.publish(site,prior,folder,rows,attrs,stats,base['append'],
                [__file__,skin.__file__,hinge_cells.__file__,hinge_section.__file__,
                 lozenge_mesh.__file__,hinge_clear.__file__,hinge_focus.__file__],check)
    verify(site,folder)


def probe(site,folder,study,include,dest,validator):
    import slot_optics
    with patch.object(slot_optics,'verify',validator):
        slot_optics.optics(site,folder,study,include,dest)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest='mode',required=True)
    sub.add_parser('phase').add_argument('path',type=Path)
    for name,keys in [('stage','prior folder'),('check','prior folder'),('test','folder dest'),
                      ('old','folder study include dest'),('new','folder study include dest')]:
        p=sub.add_parser(name)
        for k in ('site '+keys).split():p.add_argument(k,type=Path)
    args=vars(cli.parse_args())
    cmd=args.pop('mode')
    if cmd=='phase':phase(**args)
    elif cmd=='test':parent.parent.replay(**args,verify=verify)
    elif cmd in ('old','new'):probe(**args,validator=parent.verify if cmd=='old' else verify)
    else:stage(**args,check=cmd=='check')
