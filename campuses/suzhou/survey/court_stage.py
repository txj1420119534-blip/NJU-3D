"""Rebuild the sunken west court as a cumulative campus packet."""
from argparse import ArgumentParser
from copy import deepcopy
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import court_lower as lower
import revision as rev
import slot_site
from revision import read,digest,require

NAME='suzhou lower court'
PARENT='12bdaeaf8d0ced3544c917454edecac02205ccb9ab6cadaf631dc0f3f447400e'


def verify(site,folder):
    doc=read(folder/'assembly.json')
    data,get=rev.model(site,folder)
    tests=read(folder/'tests.json')
    tree=data['meta']['lower_court']['tree']
    require(doc['exchange']==digest(folder/'campus.json') and doc['summary']==data['summary']
            and doc['summary']['parts']==1138 and doc['summary']['instances']==48707 and
            data['meta']['workset']==NAME and tree['index']==11 and
            get(lower.TREE)[3][-1].tolist()==tree['frame'] and
            tests['shelf']['open_m2']==lower.outline().area,'lower court assembly')
    return data,get


def stage(site,prior,folder,check):
    require(digest(prior/'campus.json')==PARENT,'parent')
    data,get=slot_site.verify(site,prior)
    base=read(prior/'campus.json')
    attrs=deepcopy(base['attributes'])
    tab={}
    tab[lower.HALL],shelf=lower.revise(get(lower.HALL))
    tab[lower.TREE],tree=lower.tree(get(lower.TREE))
    require(np.array_equal(tab[lower.HALL][-1],get(lower.HALL)[-1]) and
            np.array_equal(tab[lower.TREE][-1][:-1],get(lower.TREE)[-1]),'prior placement')
    rows={k:(tag,tab[k] if k in tab else get(k)) for k,tag in rev.parts(base).items()}
    require(len(rows)==43 and set(tab)<=rows.keys() and len(data['materials'])==289,'inventory')
    old,planted=rows[lower.TREE]
    rows[lower.TREE]=(dict(old,instances=old['instances']+1),planted)
    info=dict(open=[lower.FRONT,lower.LEDGE],crossing=lower.WALK,bed=lower.BED,
              ceiling=lower.LOW,roof=lower.LID,tree=tree,estimated=True)
    attrs.update(workset=NAME,lower_court=info)
    tests=dict(shelf=shelf,areas={k:slot_site.triangles(row) for k,row in tab.items()})
    print('lower court',info,tests,flush=True)
    rev.publish(site,prior,folder,rows,attrs,tests,base['append'],[__file__,lower.__file__],check)
    verify(site,folder)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('job',choices=['stage','check'])
    for name in ('site','prior','folder'):cli.add_argument(name,type=Path)
    a=cli.parse_args()
    stage(a.site,a.prior,a.folder,a.job=='check')
