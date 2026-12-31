"""An editable packet of entire campus parts with a verified N8 parent.

Resolve directly on top of N8. Earlier revisions can be build inputs but
are not needed at use time. Keep a new output directory per generation.
"""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from hill_site import MODEL,SCENE,checked,read,write,read_model,digest,require,layout

# The published corner refit already renamed two existing assets.
RENAMED={'ridge_high':'南雍楼 | 南端折面、通廊和东翼转角',
         'ridge_pair':'南雍楼 | 端部格栅与灯槽'}


def parts(doc):
    rows={p['key']:p for p in doc['parts']}
    require(len(rows)==len(doc['parts']),'duplicate part')
    return rows


def model(site,folder):
    doc,base=read_model(site)
    packet,revision=read_model(folder)
    require(packet['model']==MODEL==digest(site/'mesh.bin') and
            packet['scene']==SCENE==digest(site/'campus.json') and
            packet['mesh']==digest(folder/'mesh.bin'),'parent or packet changed')
    a,b=parts(doc),parts(packet)
    require(len(a)==1132 and len(doc['materials'])==280 and
            sorted(set(b)-set(a))==packet['new'],'inventory')
    for k in a.keys()&b.keys():
        require(all(a[k][field]==b[k][field] for field in ('asset_id','group','tags','lod'))
                and b[k]['label']==RENAMED.get(k,a[k]['label']),
                'changed identity '+k)
    doc['parts']=list({**a,**b}.values())
    doc['meta'].update(packet['attributes'])
    doc['materials']+=packet['append']
    items=doc['parts']
    keys=[p['asset_id'] for p in items]
    mats=[m[0] for m in doc['materials']]
    require(len(set(keys))==len(keys) and len(set(mats))==len(mats),'duplicate asset or finish')
    doc['summary']=dict(parts=len(items),instances=sum(p['instances'] for p in items),
                 polygons=sum(p['instances']*p['faces'] for p in items),
                 unique_triangles=sum(p['triangles'] for p in items),
                 triangles=sum(p['instances']*p['triangles'] for p in items))
    def get(k):return revision(b[k]) if k in b else base(a[k])
    return doc,get


def assemble(site,folder,output=None):
    doc,get=model(site,folder)
    size=0
    h=sha256()
    for p in doc['parts']:
        row=get(p['key'])
        item=layout(p,row,size)
        require(dict(p,offset=size)==item and row[2].max()<len(doc['materials']),
                'mesh descriptor '+p['key'])
        p['offset']=size
        for x in row:
            if output is not None:output.write(memoryview(x))
            size+=x.nbytes
            h.update(x)
    text=json.dumps(doc,ensure_ascii=False,allow_nan=False,indent=2)+'\n'
    receipt=dict(mesh=h.hexdigest(),scene=sha256(text.encode()).hexdigest(),
                 bytes=size,summary=doc['summary'],exchange=digest(folder/'campus.json'))
    return doc,receipt


def expand(site,folder,target):
    target.mkdir()
    with (target/'mesh.bin').open('xb') as dst:
        doc,receipt=assemble(site,folder,dst)
    write(target/'campus.json',doc)
    require(receipt==read(folder/'assembly.json') and
            (target/'mesh.bin').stat().st_size==receipt['bytes'] and
            digest(target/'mesh.bin')==receipt['mesh'] and
            digest(target/'campus.json')==receipt['scene'],'unpacked readback')
    print('expanded',receipt,flush=True)
    return doc


def publish(site,prior,folder,rows,extra,stats,palette,code,check):
    """Write or rederive each changed asset and the full assembly digest."""
    base=parts(read(site/'campus.json'))
    tags=[]
    h=sha256()
    cursor=0
    for old,row in rows.values():
        tags.append(layout(old,row,cursor))
        for a in row:
            require(a.flags.c_contiguous and np.isfinite(a).all(),'invalid mesh '+old['key'])
            h.update(a)
            cursor+=a.nbytes
    provenance={p.name:digest(p) for p in map(Path,[__file__,*code])}
    doc=checked(dict(model=MODEL,scene=SCENE,parts=tags,new=sorted(rows.keys()-base.keys()),
                     attributes=extra,append=palette,prior=digest(prior/'campus.json'),
                     mesh=h.hexdigest(),code=provenance))
    tests=checked(stats)
    if not check:
        folder.mkdir()
        with (folder/'mesh.bin').open('xb') as dst:
            for tag,(_,row) in zip(tags,rows.values(),strict=True):
                require(dst.tell()==tag['offset'],'packet order')
                for a in row:dst.write(memoryview(a))
        write(folder/'campus.json',doc)
        write(folder/'tests.json',tests)
    packet,get=read_model(folder)
    require(doc==packet and digest(folder/'mesh.bin')==doc['mesh'] and
            (folder/'mesh.bin').stat().st_size==cursor and tests==read(folder/'tests.json'),
            'packet readback')
    for tag,(key,(_,row)) in zip(tags,rows.items(),strict=True):
        require(tag['key']==key and
                all(np.array_equal(a,b) for a,b in zip(row,get(tag),strict=True)),key)
    print('revision',len(rows),cursor,doc['mesh'],doc['new'],flush=True)
    _,receipt=assemble(site,folder)
    if not check:write(folder/'assembly.json',receipt)
    require(receipt==read(folder/'assembly.json'),'assembled scene')
    print('assembled',receipt,flush=True)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    for k in ('site','folder','target'):parser.add_argument(k,type=Path)
    expand(**vars(parser.parse_args()))
