"""Accumulate the west screen correction over the verified 22-step campus."""
from argparse import ArgumentParser
from copy import deepcopy
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import revision as rev
import yong_stage as previous
import veil_fix as fix
import veil_track as track
from revision import digest,read,read_model,require,checked

PARENT='4a21c2d2f707cb98639eb34a52f03b91aa849fbb330c10421db09f3a03b721ee'
TITLE='suzhou east and west with recessed pins'


def verify(site,folder):
    data,get=rev.model(site,folder)
    original,base=read_model(site)
    packet=read(folder/'campus.json')
    receipt=read(folder/'assembly.json')
    require(packet['prior']==PARENT and data['meta']['workset']==TITLE and
            receipt['exchange']==digest(folder/'campus.json') and
            len(packet['parts'])==67 and data['summary']==receipt['summary'] and
            data['summary']['instances']==48688 and
            data['summary']['triangles']==104050405 and
            data['cameras']==original['cameras'] and data['route']==original['route'],
            'campus identity')
    before,points,cells,pins,ids=fix.pieces(original,base)
    new,faces,addresses,after,rows=fix.pieces(data,lambda p:get(p['key']))
    stats=fix.validate(before,points,pins,ids,new)
    require(np.array_equal(faces,points) and np.array_equal(addresses,cells) and
            np.array_equal(ids,rows) and np.array_equal(after,fix.shift(points,pins)),
            're-read the panels and pins')
    saved=read(folder/'tests.json')
    require(saved['west']==stats and saved['checks']==previous.evidence(data,get),
            'geometry or previous evidence changed')
    return data,get


def stage(site,prior,folder,check):
    require(digest(prior/'campus.json')==PARENT,'expected the Yong survey edition')
    data,get=previous.verify(site,prior)
    packet=read(prior/'campus.json')
    table=rev.parts(packet)
    part=rev.parts(data)[fix.KEY]
    require(fix.KEY not in table and part['group']=='06_sport' and
            part['tags']==[30] and part['instances']==1,'scope')
    attrs=deepcopy(packet['attributes'])
    attrs['workset']=TITLE
    attrs['west_screen']=dict(data['meta']['west_screen'],pins='tangent shear',
                              intention='retain the outer face and clear both diagonals')
    row,stats=fix.build(data,lambda p:get(p['key']))
    manifest={k:(desc,get(k)) for k,desc in table.items()}
    manifest[fix.KEY]=(part,row)
    result=checked(dict(west=stats,checks=read(prior/'tests.json')['checks']))
    rev.publish(site,prior,folder,manifest,attrs,result,packet['append'],
                [__file__,fix.__file__,track.__file__],check)
    revised,_=verify(site,folder)
    require(data['summary']==revised['summary'],'inventory')
    print('west screen',stats,flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=['stage','check'])
    for k in ('site','prior','folder'):cli.add_argument(k,type=Path)
    args=vars(cli.parse_args())
    stage(check=args.pop('mode')=='check',**args)
