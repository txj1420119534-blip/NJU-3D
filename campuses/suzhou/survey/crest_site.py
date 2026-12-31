"""One complete revision over the immutable N8 campus.

The resulting small workset depends only on N8. Keep earlier worksets
independent. Reconstruct in canonical order and check the expanded stream
without reserving space for another full model on disk.
"""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import last_board as board
import return_coat as coat
import garden_proof as bed
from garden_site import layout
from leaf_site import MODEL,SCENE,digest,write,require,read_model,leaf
from stair_frame import AFTER

WORKSET='suzhou crest'
LEAF='3901ebca1087082464395206a8559ecbafaee4a5df0420c57426af29ee5a8ee5'


def read(p):
    return json.loads(p.read_bytes())


def working(site,wing,beds,sprigs):
    data,get=bed.assembly(site,wing,beds)
    garden=read(beds/'campus.json')
    south=read(wing/'campus.json')
    trees,load=read_model(sprigs)
    tree,=trees['parts']
    require(digest(sprigs/'mesh.bin')==LEAF==trees['mesh'] and
            trees['model']==MODEL and tree['key']==leaf.KEY,'tree')
    local={p['key'] for f in (south,garden,trees) for p in f['parts']}|{coat.KEY}
    require(len(local)==21 and board.KEY in local,'local inventory')
    revised,metrics=board.measure(get(board.KEY))
    glass,panes=coat.panes(get(coat.KEY),data['materials'])
    changed={board.KEY:revised,coat.KEY:glass,leaf.KEY:load(tree)}
    data['materials'].append(coat.MATERIAL)
    boards=AFTER.tolist()
    boards[3]=list(board.TARGET)
    meta=data['meta']
    meta['field_steps'].update(boards=boards,plate_observation='F 2023-07-22',
            provisional=True,return_panes=panes)
    meta['workset']=WORKSET
    meta['shoots']=trees['delta']
    indices=json.loads(json.dumps({k:meta[k] for k in ('workset','shoots','field_steps')},
                                  allow_nan=False))
    arrays={}
    for p in data['parts']:
        key=p['key']
        if key in local:
            arrays[key]=p,changed[key] if key in changed else get(key)
    require(set(arrays)==local,'missing definition')
    return arrays,indices,metrics


def stage(site,wing,beds,sprigs,folder,check):
    parts,extra,survey=working(site,wing,beds,sprigs)
    h=sha256()
    offset=0
    tags=[]
    for old,row in parts.values():
        tags.append(layout(old,row,offset))
        for a in row:
            h.update(a)
            offset+=a.nbytes
    doc=dict(model=MODEL,scene=SCENE,parts=tags,attributes=extra,append=[coat.MATERIAL],
             origins={k:digest(f/'campus.json') for k,f in
                     (('return',wing),('terrace',beds),('leaves',sprigs))},
             mesh=h.hexdigest(),code={p.name:digest(p) for p in
                    map(Path,[__file__,board.__file__,coat.__file__])})
    if not check:
        folder.mkdir()
        with (folder/'mesh.bin').open('xb') as dst:
            for tag,(_,row) in zip(tags,parts.values(),strict=True):
                require(dst.tell()==tag['offset'],'workset offset')
                for a in row:dst.write(a.tobytes())
        write(folder/'campus.json',doc)
        write(folder/'views.json',survey)
    saved,load=read_model(folder)
    require(saved==doc and digest(folder/'mesh.bin')==saved['mesh'] and
            read(folder/'views.json')==survey,'stage readback')
    for tag,(key,(_,row)) in zip(tags,parts.items(),strict=True):
        require(tag['key']==key and
                all(np.array_equal(a,b) for a,b in zip(row,load(tag),strict=True)),key)
    print('workset',len(tags),offset,doc['mesh'],flush=True)
    _,manifest=stream(site,folder)
    if not check:write(folder/'assembly.json',manifest)
    require(manifest==read(folder/'assembly.json'),'manifest')
    print('recomposed',manifest,flush=True)


def source(site,folder):
    data,base=read_model(site)
    delta,local=read_model(folder)
    require(delta['model']==digest(site/'mesh.bin')==MODEL
            and delta['scene']==digest(site/'campus.json')==SCENE
            and delta['append']==[coat.MATERIAL] and delta['attributes']['workset']==WORKSET
            and digest(folder/'mesh.bin')==delta['mesh'],'workset parent')
    a={p['key']:p for p in data['parts']}
    b={p['key']:p for p in delta['parts']}
    require(len(a)==1132 and len(b)==21 and set(b)-set(a)=={'south_cheek'}
            and len(data['materials'])==280,'inventory')
    merged={**a,**b}
    data['parts']=list(merged.values())
    data['materials']+=delta['append']
    data['meta'].update(delta['attributes'])
    def get(k):return local(b[k]) if k in b else base(a[k])
    stats=data['parts']
    data['summary']=dict(parts=len(stats),instances=sum(p['instances'] for p in stats),
           polygons=sum(p['faces']*p['instances'] for p in stats),
           unique_triangles=sum(p['triangles'] for p in stats),
           triangles=sum(p['triangles']*p['instances'] for p in stats))
    require(list(data['summary'].values())==[1133,48704,57056183,9135608,103721017],
            'campus summary')
    return data,get


def stream(site,folder,output=None):
    data,get=source(site,folder)
    offset=0
    h=sha256()
    for i,p in enumerate(data['parts']):
        row=get(p['key'])
        require(p['offset']>=0 and len(row[0])==p['vertices'] and len(row[1])==p['faces']
                and len(row[3])==p['instances'] and row[2].max()<len(data['materials']),
                'packet '+p['key'])
        data['parts'][i]=dict(p,offset=offset)
        for a in row:
            h.update(a)
            offset+=a.nbytes
            if output is not None:output.write(a.tobytes())
    info=dict(mesh=h.hexdigest(),bytes=offset,summary=data['summary'],
              exchange=digest(folder/'campus.json'))
    return data,info


def expand(site,folder,target):
    target.mkdir()
    path=target/'mesh.bin'
    with path.open('xb') as f:data,info=stream(site,folder,f)
    require(digest(path)==info['mesh'] and path.stat().st_size==info['bytes'] and
            info==read(folder/'assembly.json'),'expanded model')
    write(target/'campus.json',data)
    print('expanded model, scene',info['mesh'],digest(target/'campus.json'),flush=True)
    return data


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest='mode',required=True)
    for task in ('stage','check','expand'):
        g=sub.add_parser(task)
        keys=['site','folder','target'] if task=='expand' else ['site','wing','beds','sprigs','folder']
        for k in keys:g.add_argument(k,type=Path)
    args=vars(cli.parse_args())
    mode=args.pop('mode')
    if mode=='expand':expand(**args)
    else:stage(check=mode=='check',**args)
