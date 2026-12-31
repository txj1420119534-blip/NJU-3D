"""Install the inclined curtain and replay the garden in the complete assembly."""
from argparse import ArgumentParser
from copy import deepcopy
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import basin_stage as parent
import prism_mesh as skin
import prism_cells
import prism_section
import revision as rev
from revision import read,digest,require,checked

PARENT='30e0d5d5168639262791e4004f019dcfdc026ab6825460a582f8ffbe81875c1c'
TITLE='suzhou raked screen'


def evidence(data,get):
    return dict(screen=skin.inspect(data,get),beds=parent.roots(data,get))


def verify(site,folder):
    data,get=rev.model(site,folder)
    doc=read(folder/'campus.json')
    assembly=read(folder/'assembly.json')
    require(data['meta']['workset']==TITLE and doc['prior']==PARENT and
            len(doc['parts'])==44 and assembly['exchange']==digest(folder/'campus.json') and
            data['summary']==assembly['summary'] and data['summary']['parts']==1138 and
            data['summary']['instances']==48707,'installed curtain')
    require(checked(evidence(data,get))==read(folder/'tests.json')['checks'],'installed checks')
    return data,get


def stage(site,prior,folder,check):
    require(digest(prior/'campus.json')==PARENT,'long bed packet')
    data,get=parent.verify(site,prior)
    base=read(prior/'campus.json')
    attrs=deepcopy(base['attributes'])
    tab,stats=skin.build(data,get,attrs)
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
                [__file__,skin.__file__,prism_cells.__file__,prism_section.__file__],check)
    verify(site,folder)


def probe(site,folder,study,include,dest,validator):
    import slot_optics
    with patch.object(slot_optics,'verify',validator):
        slot_optics.optics(site,folder,study,include,dest)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest='mode',required=True)
    for name,keys in [('stage','prior folder'),('check','prior folder'),('test','folder dest'),
                      ('old','folder study include dest'),('new','folder study include dest')]:
        p=sub.add_parser(name)
        for k in ('site '+keys).split():p.add_argument(k,type=Path)
    args=vars(cli.parse_args())
    cmd=args.pop('mode')
    if cmd=='test':parent.replay(**args,verify=verify)
    elif cmd in ('old','new'):probe(**args,validator=parent.verify if cmd=='old' else verify)
    else:stage(**args,check=cmd=='check')
