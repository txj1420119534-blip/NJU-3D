"""A directly installable N8 workset including the custom bridge specimen."""
from argparse import ArgumentParser
from copy import deepcopy
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import revision as rev
import pool_tree as base
import pool_sprays as tree
from hill_canopy import TO,Survey,rooted
from pool_sprays import KEY
from revision import digest,require,read

PARENT='06a20a41f7af42d9c617fd56eb1c0d8c3d97140c3d1f061f8a3f294bb4f97906'
LABEL='suzhou branches'


def stage(site,prior,folder,check):
    require(digest(prior/'campus.json')==PARENT,'parent')
    data,get=base.verify(site,prior)
    packet=read(prior/'campus.json')
    attrs=deepcopy(packet['attributes'])
    row,stats=tree.grow(get)
    stats['projection']=Survey().stats(rooted(row[0],row[3][0]))
    require(stats['projection']['other']['mae']<2.8,'crown')
    roots=attrs['hill']['trees']
    p,=[p for p in roots if p['key']==TO and p['index']==11]
    require(p['bed']==3 and KEY not in rev.parts(data),'bed')
    p.update(key=KEY,index=0)
    attrs['hill']['specimen'].update(to_instance=[KEY,0],sprays=stats)
    attrs['workset']=LABEL
    rows={}
    for k,tag in rev.parts(packet).items():
        src=get(k)
        if k==TO:src=(*src[:3],src[3][:-1].copy())
        rows[k]=(dict(tag,instances=len(src[3])),src)
    tag=dict(rows[TO][0],key=KEY,asset_id='suzhou_veg_leaf_bridge_lspec_01',
             label='南雍楼 | 南桥北侧树池乔木',instances=1)
    rows[KEY]=(tag,row)
    require(len(rows)==39 and tag['group']=='07_landscape_assets','asset')
    rev.publish(site,prior,folder,rows,attrs,stats,packet['append'],[__file__,tree.__file__],check)
    print('tree',stats,flush=True)
    verify(site,folder)


def verify(site,folder):
    data,get=rev.model(site,folder)
    doc=read(folder/'assembly.json')
    require(doc['exchange']==digest(folder/'campus.json') and
            data['summary']==doc['summary'] and data['summary']['instances']==48706 and
            data['summary']['parts']==1138 and data['meta']['workset']==LABEL,'tree assembly')
    v,f,m,t=get(KEY)
    a,b,c,s=get(TO)
    rec=data['meta']['hill']['specimen']
    require(rec['to_instance']==[KEY,0] and len(t)==1 and len(s)==11 and
            np.array_equal(v[:len(a)],a) and np.array_equal(f[:len(b)],b) and
            np.array_equal(m[:len(c)],c) and np.array_equal(t[0],rec['world']) and
            rec['sprays']['projection']==Survey().stats(rooted(v,t[0])),'changed base crown')
    return data,get


def run(job,**args):
    if job in ('stage','check'):return stage(check=job=='check',**args)
    import pool_walk
    with patch.object(base,'verify',verify),patch.object(pool_walk,'verify',verify):
        if job=='views':return base.render(**args)
        if job=='strip':return pool_walk.run(**args)
        return base.probes(**args)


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
