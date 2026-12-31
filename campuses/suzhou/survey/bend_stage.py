"""Assemble the fitted northern return, repeat inspections and render the full campus."""
from argparse import ArgumentParser
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import bend_shape as shape
import bend_deck as deck
import bend_inner as inside
import court_heads
import court_replay
import revision as rev
from revision import read,digest,require,checked
from slot_site import triangles

PARENT='c3a912bead7a9c9c8252a96cf337c0be94503f0bddcec7ec93206444f58afcf6'
NAME='suzhou northern bend'
MODIFIED={deck.DECK,deck.LAWN,deck.SHADE,inside.LINING,inside.GRASS}


def verify(site,folder):
    data,get=rev.model(site,folder)
    receipt=read(folder/'assembly.json')
    tests=read(folder/'tests.json')
    controls=data['meta']['west_court']['north_bend']
    require(receipt['exchange']==digest(folder/'campus.json') and receipt['summary']==data['summary']
            and data['summary']['parts']==1138 and data['summary']['instances']==48707 and
            data['meta']['workset']==NAME and controls['stations']==shape.SECTION.tolist()
            and tests['margins']==shape.distances() and set(tests['inventory'])==MODIFIED,
            'curved handrail')
    return data,get


def stage(site,prior,folder,check):
    require(digest(prior/'campus.json')==PARENT,'previous')
    data,get=court_heads.verify(site,prior)
    base=read(prior/'campus.json')
    tab,apron,profile=deck.replace(data,get)
    tab[deck.SHADE],joints=deck.infill(get(deck.SHADE),apron)
    tab[inside.LINING],soffit=inside.lining(get(inside.LINING))
    tab[inside.GRASS],green=inside.garden(get(inside.GRASS))
    inventory={k:triangles(item) for k,item in tab.items()}
    attrs=deepcopy(base['attributes'])
    attrs['workset']=NAME
    # Retain the old straight segment as survey history, but do not
    # describe its final cross rail as part of the finished perimeter.
    w=attrs['west_court']
    prev={k:w.pop(k) for k in ('runs','stations','cuts')}
    w['previous']=prev
    w['north_bend']=dict(stations=shape.SECTION.tolist(),measured=shape.POSTS.tolist(),
                         return_from=float(-shape.POSTS[-1,1]),grid=deck.GRID,joints=joints)
    w['stations']=[*prev['stations'][:10],*shape.POSTS.tolist()]
    w['runs']=profile['runs']
    w['cuts']=[*deck.GRID,*[d for d in prev['cuts'] if d>shape.JOIN]]
    metrics=shape.survey()
    stats=checked(dict(profile=profile,soffit=soffit,green=green,margins=shape.distances(),
                       photography=metrics,inventory=inventory))
    print('bend',stats['margins'],soffit,green,flush=True)
    rows={k:(tag,tab[k] if k in tab else get(k)) for k,tag in rev.parts(base).items()}
    require(len(rows)==44 and set(tab)==MODIFIED and MODIFIED<=rows.keys(),'geometry set')
    for k,item in tab.items():require(np.array_equal(item[-1],get(k)[-1]),k)
    rev.publish(site,prior,folder,rows,attrs,stats,base['append'],
                [__file__,shape.__file__,deck.__file__,inside.__file__],check)
    verify(site,folder)


def main(mode,**args):
    if mode in ('stage','check'):return stage(**args,check=mode=='check')
    if mode=='test':return court_replay.replay(**args,verify=verify)
    if mode=='cut':
        import court_cut
        return court_cut.check(**args,verify=verify)
    import slot_render
    with patch.object(slot_render,'verify',verify):
        return slot_render.views(**args)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest='mode',required=True)
    for k,params in [('stage','site prior folder'),('check','site prior folder'),
                     ('test','site folder dest'),('cut','site prior folder out'),
                     ('views','site folder study out')]:
        a=sub.add_parser(k)
        for key in params.split():a.add_argument(key,type=Path)
        if k=='views':a.add_argument('--spp',type=int,choices=(4,9,16),default=4)
    main(**vars(cli.parse_args()))
