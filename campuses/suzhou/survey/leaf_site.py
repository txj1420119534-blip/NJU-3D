"""Pack the near-eye tree as a local workset. Expand over N8 or the garden.

The leaf-only version is the photographic control. The combined version
uses the already surveyed return, the stair garden and these shoots.
"""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import near_leaf as leaf
import garden_site as beds
from garden_review import REVISED
from stair_replay import MODEL,SCENE,require,read_model,write,digest


def local(site,out,check=False):
    require(digest(site/'mesh.bin')==MODEL and digest(site/'campus.json')==SCENE,'N8')
    src,read=read_model(site)
    p=next(p for p in src['parts'] if p['key']==leaf.KEY)
    row,props=leaf.sprigs(read(p))
    meta=beds.layout(p,row,0)
    raw=b''.join(a.tobytes() for a in row)
    doc=dict(model=MODEL,scene=SCENE,parts=[meta],delta=props,mesh=sha256(raw).hexdigest(),
             code={path.name:digest(path) for path in map(Path,[leaf.__file__,__file__])})
    if not check:
        out.mkdir()
        with (out/'mesh.bin').open('xb') as stream:stream.write(raw)
        write(out/'campus.json',doc)
    saved,got=read_model(out)
    require(saved==doc and saved['mesh']==digest(out/'mesh.bin')
            and all(np.array_equal(a,b) for a,b in zip(row,got(meta),strict=True)),'leaf readback')
    print('leaf',len(raw),props,doc['mesh'],flush=True)


def inputs(site,source=None,work=None):
    if source is None:
        require(work is None and digest(site/'mesh.bin')==MODEL and
                digest(site/'campus.json')==SCENE,'single adjustment')
        data,reader=read_model(site)
        index={p['key']:p for p in data['parts']}
        return data,lambda key:reader(index[key]),MODEL
    info,data=beds.stream(site,source,work)
    require(info['mesh']==REVISED and info==json.loads((work/'assembly.json').read_bytes()),
            'garden assembly')
    _,_,base=beds.base(site,source)
    patch,read=read_model(work)
    tables={p['key']:p for p in patch['parts']}
    require(leaf.KEY not in tables,'overlapping worksets')
    return data,lambda key:read(tables[key]) if key in tables else base(key),REVISED


def assemble(site,out,source=None,work=None,stream=None):
    data,get,base=inputs(site,source,work)
    doc,read=read_model(out)
    item,=doc['parts']
    require(item['key']==leaf.KEY and doc['model']==MODEL and doc['scene']==SCENE
            and doc['mesh']==digest(out/'mesh.bin'),'leaf source')
    h=sha256()
    size=0
    changed=0
    for i,p in enumerate(data['parts']):
        if p['key']==leaf.KEY:
            row=read(item)
            require(beds.layout(p,row,0)==item and np.array_equal(get(leaf.KEY)[-1],row[-1]),
                    'leaf footprint')
            changed+=1
            p=item
        else:
            row=get(p['key'])
        data['parts'][i]=dict(p,offset=size)
        for a in row:
            h.update(a)
            size+=a.nbytes
            if stream is not None:stream.write(a.tobytes())
    tags=data['parts']
    require(changed==1,'leaf count')
    stats=dict(parts=len(tags),instances=sum(p['instances'] for p in tags),
               polygons=sum(p['faces']*p['instances'] for p in tags),
               unique_triangles=sum(p['triangles'] for p in tags),
               triangles=sum(p['triangles']*p['instances'] for p in tags))
    data['summary']=stats
    data['meta']['shoots']=doc['delta']
    info=dict(model=h.hexdigest(),bytes=size,summary=stats,parent=base,leaf=doc['mesh'])
    return data,info


def expand(site,out,folder,source=None,work=None):
    folder.mkdir()
    with (folder/'mesh.bin').open('xb') as dst:
        data,info=assemble(site,out,source,work,dst)
        require(dst.tell()==info['bytes'],'assembled bytes')
    write(folder/'campus.json',data)
    info.update(scene=digest(folder/'campus.json'))
    require(info['model']==digest(folder/'mesh.bin'),'expanded geometry')
    print('expanded',info,flush=True)
    return data,info


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=['stage','check','expand'])
    for k in ('site','out'):cli.add_argument(k,type=Path)
    for k in ('folder','source','work'):cli.add_argument('--'+k,type=Path)
    a=cli.parse_args()
    if a.mode=='expand':
        expand(a.site,a.out,a.folder,a.source,a.work)
    else:
        local(a.site,a.out,a.mode=='check')
        for pair in ((None,None),(a.source,a.work)):
            print(assemble(a.site,a.out,*pair)[1],flush=True)
            if a.source is None:break
