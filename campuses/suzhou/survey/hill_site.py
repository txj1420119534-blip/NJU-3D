"""Produce a new complete workset directly applicable to N8.

The 21-part crest is a build input only. Its unchanged parts are included
in the new bundle. The two source models and earlier bundles stay read-only.
"""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import crest_site as crest
from crest_site import MODEL,SCENE,digest,layout,read,read_model,require,write,coat
import hill_beds as beds
import hill_plan as plan
import hill_shell as shell
from hill_views import SHA,return_coat,capture

ADDED={'ridge_curbs':'南雍楼 | 采光井翻边、窗框和斜压条',
       'ridge_skylights':'南雍楼 | 草坡西、东采光天窗',
       'ridge_planters':'南雍楼 | 曲面白池和乔木支撑'}
CREST='3c9df1c583d74959b1b4d2bce089ec2dd3cca257f4afe71ef61814db1a14badd'
TITLE='suzhou hill'
NEW=set(ADDED)|{'south_cheek'}


def checked(data):
    return json.loads(json.dumps(data,ensure_ascii=False,allow_nan=False))


def parts(site,prior):
    data,get=crest.source(site,prior)
    parent=read(prior/'campus.json')
    require(parent['mesh']==CREST,'inherited crest')
    tables,stats=shell.shell(get)
    sprigs,plants=beds.plants(get,data['meta'])
    tables.update(sprigs)
    tables['ridge_planters']=beds.basins()
    tables['ridge_grass']=beds.green(get('ridge_grass'))
    tables['ridge_furniture'],lamps=beds.bollards(get('ridge_furniture'))
    stats['tests']=shell.open_wells(tables.__getitem__,get)
    stats['lamps']=lamps
    count=data['meta']['assets_count'].copy()
    for p in plants['removed']:
        name=p['key']
        count[name]-=1
        require(count[name]==len(tables[name][-1]),'placement count')
    sample=plan.path_stones()
    summary=dict(apertures=plan.SKY,planted=plan.BEDS,slopes=plan.SLOPES,
                 crown=plan.CROWN,centres=plan.CENTRES,anchors=plan.LINE,
                 path=[[float(k),plan.trail(k),plan.step(k),w,l] for k,w,l,p in sample],
                 lights=lamps,trees=plants['placements'],omitted=plants['removed'],
                 provisional=True,poses=SHA)
    extra=checked(dict(parent['attributes'],workset=TITLE,roof_trees=plants['roots'],
                       assets_count=count,hill=summary))
    old={p['key']:p for p in data['parts']}
    for k,label in ADDED.items():
        old[k]=dict(group='01_nanyong',key=k,asset_id=f'suzhou_bld_{k}_01',
                    label=label,tags=[8],lod=0)
    needed=set(tables)|{p['key'] for p in parent['parts']}
    rows={}
    for key,tag in old.items():
        if key not in needed:continue
        row=tables[key] if key in tables else get(key)
        rows[key]=(dict(tag,instances=len(row[-1])),row)
    require(set(rows)==needed and len(rows)==36,'working inventory')
    return rows,extra,checked(stats)


def source(site,folder):
    data,base=read_model(site)
    delta,load=read_model(folder)
    require(digest(site/'mesh.bin')==delta['model']==MODEL and
            digest(site/'campus.json')==delta['scene']==SCENE and
            delta['append']==[coat.MATERIAL] and delta['attributes']['workset']==TITLE and
            digest(folder/'mesh.bin')==delta['mesh'],'hill sources')
    a={p['key']:p for p in data['parts']}
    b={p['key']:p for p in delta['parts']}
    require(len(a)==1132 and len(b)==36 and set(b)-set(a)==NEW and
            len(data['materials'])==280,'part keys')
    data['parts']=list({**a,**b}.values())
    data['materials']+=delta['append']
    data['meta'].update(delta['attributes'])
    def get(k):return load(b[k]) if k in b else base(a[k])
    parts=data['parts']
    summary=dict(parts=len(parts),instances=sum(p['instances'] for p in parts),
           polygons=sum(p['faces']*p['instances'] for p in parts),
           unique_triangles=sum(p['triangles'] for p in parts),
           triangles=sum(p['triangles']*p['instances'] for p in parts))
    require(summary['instances']==48705 and len({p['asset_id'] for p in parts})==1136,
            'expanded part counts')
    data['summary']=summary
    return data,get


def stream(site,folder,output=None):
    data,get=source(site,folder)
    h=sha256()
    offset=0
    for i,p in enumerate(data['parts']):
        row=get(p['key'])
        require(p['vertices']==len(row[0]) and p['faces']==len(row[1]) and
                p['instances']==len(row[3]) and row[1].max()<len(row[0]) and
                row[2].max()<len(data['materials']),'packet '+p['key'])
        data['parts'][i]=dict(p,offset=offset)
        for a in row:
            h.update(a)
            offset+=a.nbytes
            if output is not None:output.write(a.tobytes())
    scene=json.dumps(data,ensure_ascii=False,allow_nan=False,indent=2)+'\n'
    info=dict(mesh=h.hexdigest(),scene=sha256(scene.encode()).hexdigest(),bytes=offset,
              summary=data['summary'],exchange=digest(folder/'campus.json'))
    return data,info


def stage(site,prior,folder,check):
    rows,extra,stats=parts(site,prior)
    h=sha256()
    offset=0
    tags=[]
    for old,row in rows.values():
        tags.append(layout(old,row,offset))
        for a in row:
            h.update(a)
            offset+=a.nbytes
    code={p.name:digest(p) for p in map(Path,(__file__,beds.__file__,plan.__file__,
             shell.__file__,crest.__file__))}
    doc=dict(model=MODEL,scene=SCENE,parts=tags,attributes=extra,append=[coat.MATERIAL],
             prior=digest(prior/'campus.json'),mesh=h.hexdigest(),code=code)
    if not check:
        folder.mkdir()
        with (folder/'mesh.bin').open('xb') as dst:
            for tag,(_,row) in zip(tags,rows.values(),strict=True):
                require(dst.tell()==tag['offset'],'hill stream')
                for a in row:dst.write(a.tobytes())
        write(folder/'campus.json',doc)
        write(folder/'tests.json',stats)
    delta,load=read_model(folder)
    require(doc==delta and digest(folder/'mesh.bin')==doc['mesh'] and
            read(folder/'tests.json')==stats,'workset readback')
    for tag,(key,(_,row)) in zip(tags,rows.items(),strict=True):
        require(tag['key']==key and
                all(np.array_equal(a,b) for a,b in zip(row,load(tag),strict=True)),key)
    print('staged hill',len(tags),offset,doc['mesh'],stats['tests'],flush=True)
    _,manifest=stream(site,folder)
    if not check:write(folder/'assembly.json',manifest)
    require(manifest==read(folder/'assembly.json'),'assembly')
    print('assembled',manifest,flush=True)


def expand(site,folder,target):
    target.mkdir()
    packet=target/'mesh.bin'
    with packet.open('xb') as dst:data,receipt=stream(site,folder,dst)
    write(target/'campus.json',data)
    require(receipt==read(folder/'assembly.json') and digest(packet)==receipt['mesh']
            and packet.stat().st_size==receipt['bytes'] and
            digest(target/'campus.json')==receipt['scene'],'expanded readback')
    print('expanded hill',receipt,flush=True)
    return data


def render(site,folder,tool,out,spp):
    receipt=return_coat.tool(tool)
    with TemporaryDirectory(dir=out.parent,prefix='garden-') as temporary:
        model=Path(temporary)/'model'
        expand(site,folder,model)
        capture(model,None,receipt,out,spp,tool)


if __name__=='__main__':
    cmd=ArgumentParser(description=__doc__)
    sub=cmd.add_subparsers(dest='mode',required=True)
    for task,keys in (('stage','site prior folder'),('check','site prior folder'),
                      ('expand','site folder target'),('render','site folder tool out')):
        opt=sub.add_parser(task)
        for k in keys.split():opt.add_argument(k,type=Path)
        if task=='render':opt.add_argument('--spp',type=int,choices=[4,9,16],default=9)
    args=vars(cmd.parse_args())
    task=args.pop('mode')
    if task=='expand':expand(**args)
    elif task=='render':render(**args)
    else:stage(check=task=='check',**args)
