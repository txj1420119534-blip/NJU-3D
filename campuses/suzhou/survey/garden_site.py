"""Garden workset over the reviewed Nanyong wing. No campus rewrite.

The permanent workset contains four local meshes and eight vegetation
records. Only the transforms of the latter differ from the base. Full
stream expansion is optional and can be temporary for render workers.
"""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import garden_solids as solids
import garden_fit as fit
from stair_replay import write,digest,require,read_model,MODEL,SCENE
import crown_site
from band_render import TRIAL as PARENT


def layout(old,row,offset):
    v,f,m,t=row
    require(v.dtype==t.dtype==np.dtype('<f4') and f.dtype==m.dtype==np.dtype('<u4')
            and len(m)==len(f)>0 and f.max()<len(v) and len(t)==old['instances']
            and all(a.flags.c_contiguous and np.isfinite(a).all() for a in row),'format')
    return dict(old,vertices=len(v),faces=len(f),offset=offset,
                triangles=len(f)+int((f[:,2]!=f[:,3]).sum()),
                bounds=[v.min(0).tolist(),v.max(0).tolist()])


def base(site,source):
    require(crown_site.verify(site,source)['trial']==PARENT,'wing')
    data,first=read_model(site)
    patch,second=read_model(source)
    a={p['key']:p for p in data['parts']}
    b={p['key']:p for p in patch['parts']}
    require(len(a)==1132 and len(b)==8 and set(b)-a.keys()=={'south_cheek'}
            and all(data['materials'][i][0]==k for k,i in solids.geom.COLOR.items()),'inventory')
    def read(k):
        return second(b[k]) if k in b else first(a[k])
    return data,{**a,**b},read


def stage(site,source,out,check):
    data,lookup,get=base(site,source)
    rows,changes=solids.assemble(get)
    tags=[]
    size=0
    h=sha256()
    for k,row in rows.items():
        tags.append(layout(lookup[k],row,size))
        for a in row:
            size+=a.nbytes
            h.update(a)
    doc=dict(model=MODEL,scene=SCENE,base=PARENT,source=digest(source/'campus.json'),
             parts=tags,plants=changes,mesh=h.hexdigest(),
             scripts={f.name:digest(f) for f in map(Path,[__file__,solids.__file__,fit.__file__])})
    if not check:
        out.mkdir()
        with (out/'mesh.bin').open('xb') as f:
            for t,row in zip(tags,rows.values(),strict=True):
                require(f.tell()==t['offset'],'delta offset')
                for a in row:f.write(a.tobytes())
        write(out/'campus.json',doc)
    stored,read=read_model(out)
    require(stored==doc and digest(out/'mesh.bin')==doc['mesh'],'delta proof')
    for p in stored['parts']:
        k=p['key']
        require(all(np.array_equal(u,v) for u,v in zip(read(p),rows[k],strict=True)),'delta '+k)
    manifest,_=stream(site,source,out)
    if not check:write(out/'assembly.json',manifest)
    require(json.loads((out/'assembly.json').read_bytes())==manifest,'assembly mismatch')
    print(size,'bytes',len(changes),'moved',manifest,flush=True)


def stream(site,source,out,target=None):
    data,lookup,get=base(site,source)
    doc,read=read_model(out)
    local={p['key']:p for p in doc['parts']}
    require(doc['mesh']==digest(out/'mesh.bin') and len(local)==12 and
            doc['source']==digest(source/'campus.json') and doc['base']==PARENT,'delta binding')
    entries=[]
    h=sha256()
    cursor=0
    for k,part in lookup.items():
        if k in local:
            p=local[k]
            row=read(p)
            require(layout(part,row,p['offset'])==p,'changed metadata '+k)
        else:
            p=part
            row=get(k)
        entries.append(dict(p,offset=cursor))
        for a in row:
            h.update(a)
            cursor+=a.nbytes
            if target is not None:target.write(a.tobytes())
    summary=dict(parts=len(entries),instances=sum(p['instances'] for p in entries),
                 polygons=sum(p['faces']*p['instances'] for p in entries),
                 unique_triangles=sum(p['triangles'] for p in entries),
                 triangles=sum(p['triangles']*p['instances'] for p in entries))
    require((summary['parts'],summary['instances'])==(1133,48704),'inventory')
    data['parts']=entries
    data['summary']=summary
    data['meta']['field_steps'].update(beds=[p[:2] for p in fit.BEDS],
            bed_table=fit.BEDS,grass_widths={str(k):v for k,v in fit.GRASS.items()},
            centre_mm=160,centre_first_row=16,planting_count=len(doc['plants']))
    data['meta']['workset']='suzhou south return and garden'
    info=dict(mesh=h.hexdigest(),bytes=cursor,summary=summary,workset=digest(out/'campus.json'))
    return info,data


def expand(site,source,out,folder):
    folder.mkdir()
    with (folder/'mesh.bin').open('xb') as f:
        info,data=stream(site,source,out,f)
    require(info==json.loads((out/'assembly.json').read_bytes()) and
            info['mesh']==digest(folder/'mesh.bin'),'stream expansion')
    write(folder/'campus.json',data)
    return data


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=['stage','check','expand'])
    for k in ('site','source','out'):cli.add_argument(k,type=Path)
    cli.add_argument('--folder',type=Path)
    args=cli.parse_args()
    if args.mode=='expand':expand(args.site,args.source,args.out,args.folder)
    else:stage(args.site,args.source,args.out,args.mode=='check')
