"""West-court revision on the frozen N8 campus. Keep all old asset IDs."""
from argparse import ArgumentParser
from pathlib import Path
from copy import deepcopy
from unittest.mock import patch
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import revision as rev
import pool_site
import slot_form as roof
import slot_rails as rail
import slot_soffit as lining
import slot_plants as green
import slot_wing as wing
import slot_solve as marks
from revision import require,digest,read
from check import tri

PARENT='ca4f6ee46d82007711980591d279746c6e93ae5743dd66123d5ae089a1e05124'
NAME='suzhou west court'
CHANGES={roof.DECK,roof.LAWN,lining.KEY,rail.SHADE,rail.HALL,green.KEY,wing.HALL,wing.WINDOW}


def triangles(row):
    v,f,m,t=row
    a,b,c=v[tri(f)].astype(float).transpose(1,0,2)
    area=np.linalg.norm(np.cross(b-a,c-a),axis=1)*.5
    require(min(area)>1.e-7 and np.isfinite(area).all() and
            np.unique(f).size==len(v),'edited geometry')
    return dict(triangles=len(a),minimum=float(min(area)),area=float(sum(area)))


def stage(site,prior,folder,check):
    require(digest(prior/'campus.json')==PARENT,'parent')
    data,get=pool_site.verify(site,prior)
    base=read(prior/'campus.json')
    attrs=deepcopy(base['attributes'])
    tab,pave,plates=roof.redo(data,get)
    tab[lining.KEY],soffit=lining.rebuild(get(lining.KEY))
    metal,runs=rail.rail()
    tab[roof.DECK]=roof.join(tab[roof.DECK],metal)
    tab[rail.HALL],shelf=rail.level(get(rail.HALL))
    tab[rail.SHADE],walls=rail.install(get(rail.SHADE),pave)
    tab[green.KEY],herbs=green.edit(get(green.KEY))
    tab[wing.HALL],piers=wing.recede(get(wing.HALL))
    tab[wing.WINDOW],panes=wing.assemble(get(wing.WINDOW),len(data['materials']))
    require(len(data['materials'])==287 and set(tab)==CHANGES,'changes')
    layout=roof.check_shape()
    audit={k:triangles(row) for k,row in tab.items()}
    print('triangles',audit,flush=True)
    info=dict(controls=marks.PARAM,stations=layout['posts'],curtain=panes,posts=piers,
              runs=runs,cuts=roof.CUTS,estimated=True)
    attrs.update(workset=NAME,west_court=info)
    tests=dict(shell=plates,arm=soffit,upper=layout,lower=shelf,infill=walls,
               hedge=herbs,areas=audit)
    rows={}
    for k,tag in rev.parts(base).items():
        rows[k]=(tag,tab[k] if k in tab else get(k))
    for k,tag in rev.parts(data).items():
        if k in tab and k not in rows:rows[k]=(tag,tab[k])
    require(len(rows)==43 and set(tab)<=rows.keys(),'inventory')
    for k,row in tab.items():
        require(np.array_equal(row[-1],get(k)[-1]),'unmoved asset '+k)
    code=[__file__,roof.__file__,rail.__file__,lining.__file__,green.__file__,wing.__file__,marks.__file__]
    rev.publish(site,prior,folder,rows,attrs,tests,base['append']+wing.PALETTE,code,check)
    verify(site,folder)


def verify(site,folder):
    doc=read(folder/'assembly.json')
    data,get=rev.model(site,folder)
    require(doc['exchange']==digest(folder/'campus.json') and doc['summary']==data['summary']
            and doc['summary']['parts']==1138 and doc['summary']['instances']==48706 and
            data['meta']['workset']==NAME and data['meta']['west_court']['controls']==marks.PARAM
            and data['materials'][-2:]==wing.PALETTE,'west court assembly')
    tests=read(folder/'tests.json')
    require(set(tests['areas'])==CHANGES and tests['upper']==roof.check_shape()
            and tests['infill']==13,'receipt')
    return data,get


def run(job,**args):
    if job in ('stage','check'):return stage(check=job=='check',**args)
    import pool_tree
    import pool_walk
    with patch.object(pool_tree,'verify',verify),patch.object(pool_walk,'verify',verify):
        if job=='test':return pool_tree.probes(**args)
        if job=='strip':return pool_walk.run(**args)
        return pool_tree.render(**args)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest='job',required=True)
    for k in ('stage','check','views','test','strip'):
        p=sub.add_parser(k)
        if k=='views':
            p.add_argument('--spp',type=int,choices=[4,9,16],default=4)
            keys='site folder tool out'
        elif k=='test':
            p.add_argument('mode',choices=['photo','garden','middle','walk','lift'])
            keys='site folder out'
        elif k=='strip':keys='site folder out'
        else:keys='site prior folder'
        for name in keys.split():p.add_argument(name,type=Path)
    run(**vars(cli.parse_args()))
