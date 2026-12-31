"""Stream a self-contained delta over the unmodified N8 site.

The direct, compact foreground project and the whole-campus reference
consume the same eight prototypes and preserve the unedited sight lines.
"""
from argparse import ArgumentParser
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
import json
import sys
from unittest.mock import patch

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import stair_native as local
from stair_frame import MODEL,SCENE,require
from geometry import read_model

# The field-light and letter trials remain separate from this revision.
PARENT=local.TRIAL
REPLACED=local.BASE|{'ridge_high'}
MESHES=REPLACED|{'south_cheek'}
GUIDE=local.GUIDE.replace('局部可编辑试装','南端折檐与宽梯对照').replace(
    '收暗的四组装饰灯和东侧墙。','日间收暗的灯带、折檐与东翼转角。')+"""
端墙与折檐保留对角接缝。转角向东的石板、首列竖框、玻璃后衬可进入
网格编辑模式，用 L 单选连通件。此处用估计尺寸研究三张斜视图，
A15 玻璃反光和东翼外挑尺度仍有误差。视频中错开的前后棱均记入复核。
此工程的备选层只适配所附说明指定的整校版本。
"""


def encoded(row):
    h=sha256()
    for a in row:
        require(a.flags.c_contiguous and np.isfinite(a).all(),'stream order')
        h.update(a)
    return h.hexdigest()


def blocks(site,folder):
    data,source=local.original(site)
    delta,load=read_model(folder)
    require(delta['base']==MODEL and delta['scene']==SCENE and
            delta['previous']==PARENT and delta['delta']==local.sha(folder/'mesh.bin'),'sources')
    unique={p['key']:(p,load(p)) for p in delta['parts']}
    require(set(unique)==MESHES and len(unique)==len(delta['parts']),'prototype keys')
    for p in data['parts']:
        k=p['key']
        if k in REPLACED:
            new,values=unique[k]
            require(all(p[u]==new[u] for u in ('key','asset_id','group','tags','lod','instances'))
                    and np.array_equal(source(p)[-1],values[-1]),'placement '+k)
            yield new,values
        else:
            yield p,source(p)
    yield unique['south_cheek']


def stream(site,folder,target=None):
    h=sha256()
    parts=[]
    cursor=0
    for p,row in blocks(site,folder):
        v,f,ma,pose=row
        parts.append(dict(p,offset=cursor))
        require(len(v)==p['vertices'] and len(f)==len(ma)==p['faces'] and len(pose)==p['instances'],
                'declared sizes')
        for a in row:
            h.update(a)
            cursor+=a.nbytes
            if target is not None:
                target.write(a.tobytes())
    require(len(parts)==1133 and sum(p['instances'] for p in parts)==48704,'inventory')
    totals=dict(mesh=h.hexdigest(),bytes=cursor,
                vertices=sum(p['vertices'] for p in parts),
                faces=sum(p['faces'] for p in parts),
                triangles=sum(p['triangles'] for p in parts),
                placed_triangles=sum(p['triangles']*p['instances'] for p in parts))
    return totals,parts


def stage(site,parent,proof,folder):
    from corner_skin import refit
    from crown_check import inspect
    record=json.loads(proof.read_bytes())
    require(record==json.loads(json.dumps(inspect(site,parent),allow_nan=False)),'solid check')
    _,ref,groups=local.read(site,parent)
    pcs,design=refit(groups[local.COMMON]|groups[local.ADD])
    changed=groups[local.ADD]|pcs
    require(set(changed)==MESHES and
            all(encoded(pcs[k][1])==v['sha256'] for k,v in record['changes'].items()),'new bay')
    # Keep all N8 catalog keys and the original map references.
    base=groups[local.COMMON]|groups[local.ADD]
    folder.mkdir()
    delta=dict(base=MODEL,scene=SCENE,previous=PARENT,review=local.sha(proof),wall=design,
               parts=[],cameras=ref['cameras'],track=ref['track'],script=local.sha(Path(__file__)))
    with (folder/'mesh.bin').open('xb') as out:
        for key,(p,row) in changed.items():
            orig=base[key][0]
            require(p['asset_id']==orig['asset_id'] and p['group']==orig['group'],'prototype metadata')
            item=dict(p,offset=out.tell(),tags=orig['tags'])
            delta['parts'].append(item)
            for a in row:
                out.write(a.tobytes())
    delta['delta']=local.sha(folder/'mesh.bin')
    # Compute the aggregate without retaining a second large campus file.
    layout,source=local.original(site)
    table={p['key']:p for p in delta['parts']}
    ordered=layout['parts']+[table['south_cheek']]
    h=sha256()
    pieces=[]
    cursor=0
    for p in ordered:
        key=p['key']
        blocks=changed[key][1] if key in changed else source(p)
        pieces.append(dict(table.get(key,p),offset=cursor))
        for a in blocks:
            h.update(a)
            cursor+=a.nbytes
    delta['trial']=h.hexdigest()
    local.save(folder/'campus.json',delta)
    result,parts=stream(site,folder)
    require(result['mesh']==delta['trial'] and parts==pieces and cursor==result['bytes'],'assembly')
    local.save(folder/'assembly.json',dict(result,sha256=local.sha(folder/'campus.json')))
    print('staged',result)


def verify(site,folder):
    doc=json.loads((folder/'campus.json').read_bytes())
    proof=json.loads((folder/'assembly.json').read_bytes())
    require(doc['script']==local.sha(Path(__file__)) and doc['trial']==proof['mesh']
            and proof['sha256']==local.sha(folder/'campus.json'),'binding')
    stats,_=stream(site,folder)
    require(dict(stats,sha256=proof['sha256'])==proof,'whole campus stream')
    return doc


def expand(site,folder,out):
    """Create a temporary renderer input in an exclusively allocated folder."""
    doc=verify(site,folder)
    out.mkdir()
    with (out/'mesh.bin').open('xb') as f:
        result,parts=stream(site,folder,f)
    require(doc['trial']==result['mesh']==local.sha(out/'mesh.bin'),'fresh scene')
    data=json.loads((site/'campus.json').read_bytes())
    data['parts']=parts
    data['meta']['workset']='suzhou south return, study only'
    data['summary']=dict(result,parts=len(parts),instances=48704)
    local.save(out/'campus.json',data)
    return data


@contextmanager
def settings(doc):
    with patch.multiple(local,TRIAL=doc['trial'],BASE=REPLACED,ADS=MESHES,
                        CONTEXT=local.CONTEXT-{'ridge_high'},NAME='Suzhou-Return.blend',GUIDE=GUIDE):
        yield


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=('stage','build','check','expand','verify'))
    for k in ('site','folder'):
        cli.add_argument(k,type=Path)
    for k in ('parent','proof','out'):
        cli.add_argument('--'+k,type=Path)
    a=cli.parse_args()
    if a.mode=='stage':
        stage(a.site,a.parent,a.proof,a.folder)
    elif a.mode=='expand':
        expand(a.site,a.folder,a.out)
    else:
        record=verify(a.site,a.folder)
        if a.mode=='verify':
            print('verified',record['trial'])
        else:
            with settings(record):
                if a.mode=='build':
                    local.make(a.site,a.folder)
                else:
                    local.save(a.out,local.inspect(a.site,a.folder))
