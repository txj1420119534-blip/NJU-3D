"""Measure the reveal against the upper glass and protect the new lateral passage."""
from argparse import ArgumentParser
from pathlib import Path
from copy import deepcopy
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import court_stage
import court_detail as trim
import court_section
import revision as rev
from revision import digest,require,read
from slot_site import triangles
from court_replay import replay

NAME='suzhou west reveal'
PARENT='f87dffd8afe80039fb664b73701ad482fd21d15e04d51d487b38c87dc2b35c13'


def verify(site,folder):
    doc=read(folder/'assembly.json')
    data,get=rev.model(site,folder)
    tests=read(folder/'tests.json')
    require(doc['exchange']==digest(folder/'campus.json') and data['summary']==doc['summary']
            and data['summary']['instances']==48707 and data['summary']['parts']==1138
            and data['meta']['workset']==NAME and tests['back']==court_section.solve()
            and tests['garden']['cut']==trim.opening().area,'west reveal')
    return data,get


def stage(site,prior,folder,check):
    require(digest(prior/'campus.json')==PARENT,'lower court')
    data,get=court_stage.verify(site,prior)
    base=read(prior/'campus.json')
    attrs=deepcopy(base['attributes'])
    tab={}
    tab[trim.HALL],garden=trim.revise(get(trim.HALL))
    tab[trim.SLAB],floor=trim.recess(get(trim.SLAB))
    print('garden',garden,'gallery',floor,flush=True)
    rows={k:(tag,tab[k] if k in tab else get(k)) for k,tag in rev.parts(base).items()}
    rows[trim.SLAB]=(rev.parts(data)[trim.SLAB],tab[trim.SLAB])
    require(len(rows)==44 and all(np.array_equal(row[-1],get(k)[-1]) for k,row in tab.items()),
            'inventory')
    attrs.update(workset=NAME)
    attrs['lower_court'].update(passage=garden['door'],reveal=trim.NORTH,ceiling=trim.BASE,
                                roof=trim.CAP,terminus=trim.BLEND,beam=trim.HEADER)
    tests=dict(back=court_section.solve(),garden=garden,slab=floor,
               triangles={k:triangles(row) for k,row in tab.items()})
    rev.publish(site,prior,folder,rows,attrs,tests,base['append'],
                [__file__,trim.__file__,court_section.__file__],check)
    verify(site,folder)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('job',choices=['stage','check','test'])
    for k in ('site','prior','folder'):cli.add_argument(k,type=Path)
    a=cli.parse_args()
    if a.job=='test':
        replay(a.site,a.prior,a.folder,verify)
    else:
        stage(a.site,a.prior,a.folder,a.job=='check')
