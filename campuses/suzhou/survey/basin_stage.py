"""Read back the long planter on the full campus and rerun traversal in that geometry."""
from argparse import ArgumentParser
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import basin_fit as fit
import basin_form as form
import basin_soil as soil
import orchard
import orchard_check
import orchard_stage
import revision as rev
from revision import read,digest,require,checked
from slot_site import triangles

PARENT='f77c49161a4a74095467f2b3a01d3fcb27926991ec20c3e51658ddec33a57d4c'
TITLE='suzhou long planter'


def roots(data,get):
    h=data['meta']['hill']
    require(h['planted']==checked(form.LAYOUT) and h['slopes']==list(form.TILT)
            and len(h['trees'])==29,'installed slope')
    for item in h['trees']:
        pose=get(item['key'])[3][item['index']]
        require(np.linalg.norm(pose[:3]@orchard.AXES-item['position'])<.00001,'plant')
    require(get('leaf_bridge_lspec')[3][0].tolist()==h['specimen']['world'] and
            get('leaf_2_lspec')[3][11].tolist()==data['meta']['lower_court']['tree']['frame'],
            'tree retention')
    basin=get(orchard.KEY)
    return dict(limits=form.gaps(basin),fixture=form.contacts(basin),north=orchard_check.test(data,get))


def verify(site,folder):
    data,get=rev.model(site,folder)
    packet=read(folder/'campus.json')
    assembly=read(folder/'assembly.json')
    require(data['meta']['workset']==TITLE and packet['prior']==PARENT and
            assembly['exchange']==digest(folder/'campus.json') and len(packet['parts'])==44 and
            data['summary']==assembly['summary'] and data['summary']['parts']==1138 and
            data['summary']['instances']==48707,'long planter')
    require(checked(roots(data,get))==read(folder/'tests.json')['checks'],'crest survey')
    return data,get


def stage(site,prior,folder,check):
    require(digest(prior/'campus.json')==PARENT,'two trees')
    data,get=orchard_stage.verify(site,prior)
    base=read(prior/'campus.json')
    attrs=deepcopy(base['attributes'])
    obs=fit.solve()
    tab,plants=soil.shrubs(get,attrs)
    tab[soil.KEY],shoots=soil.fill(get(soil.KEY))
    tab[orchard.KEY],spot=form.basins()
    require(len(tab)==6 and set(tab)<=rev.parts(base).keys(),'packet inventory')
    attrs['workset']=TITLE
    attrs['hill'].update(planted=form.LAYOUT,slopes=form.TILT,
                         long_bed=dict(spot=spot,wall_m=form.WALL,estimated=True))
    # Keep the rooted specimen and its earlier transform. Record the
    # actual soil plane separately from that inherited trunk reference.
    with form.current():
        attrs['hill']['long_bed']['earth_m']=soil.ground(fit.U,-fit.D)
    sim=dict(data,meta=checked(dict(data['meta'],**attrs)))
    proof=roots(sim,lambda key:tab[key] if key in tab else get(key))
    current=proof['limits']['rim']
    for k in ('train','other'):
        old,new=obs['before'][k],current[k]
        print(k,old,new,flush=True)
        require(new['median']<old['median']*.34 and new['p90']<old['p90']*.32 and
                abs(obs['after'][k]['max']-new['max'])<.002,'white crest')
    tests=dict(checks=proof,fit=obs,plants=plants,grass=shoots,
               surfaces={k:triangles(tab[k]) for k in (orchard.KEY,soil.KEY)})
    rows={}
    for k,p in rev.parts(base).items():
        row=tab[k] if k in tab else get(k)
        require(len(row[-1])==p['instances'],'placement count')
        rows[k]=(p,row)
    print('readings',proof['fixture'],plants,shoots,flush=True)
    rev.publish(site,prior,folder,rows,attrs,tests,base['append'],
                [__file__,fit.__file__,fit.TABLE,form.__file__,soil.__file__,orchard_check.__file__],check)
    verify(site,folder)


def replay(site,folder,dest,verify=verify):
    import hill_pass
    import court_replay
    with form.current(),patch.object(hill_pass,'BEDS',form.LAYOUT):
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
