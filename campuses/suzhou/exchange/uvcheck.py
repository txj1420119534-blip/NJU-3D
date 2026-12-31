"""Trace GLB resources from the active scene and interpret Khronos info rows.

Specific to the Suzhou static exporter. Read one header at a time. Hash the
rest in chunks, including the whole-campus BIN, without extracting the ZIP.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct
from zipfile import ZipFile


def require(yes,why):
    if not yes:raise ValueError(why)


def header(pack,entry):
    name=entry['name']
    digest=hashlib.sha256()
    with pack.open(name) as f:
        def take(n):
            block=f.read(n)
            require(len(block)==n,('short',name,n))
            digest.update(block)
            return block
        magic,version,size,n,tag=struct.unpack('<4sIIII',take(20))
        require((magic,version,tag)==(b'glTF',2,0x4e4f534a) and
                size==pack.getinfo(name).file_size==entry['bytes'] and 0<n<min(size,64000000),
                ('GLB header',name))
        doc=json.loads(take(n))
        length,tag=struct.unpack('<II',take(8))
        require(tag==0x004e4942 and 28+n+length==size and
                doc['buffers']==[dict(byteLength=length)],('embedded BIN',name))
        while block:=f.read(1<<20):digest.update(block)
    require(digest.hexdigest()==entry['sha256'],('member SHA',name))
    return doc


def inspect(doc,entry,report):
    """Walk the graph and account for every UV and info pointer exactly once."""
    name=entry['name']
    require(report['uri']==name and report['mimeType']=='model/gltf-binary' and
            report['validatorVersion']=='2.0.0-dev.3.10',('report',name))
    issues=report['issues']
    require(not any(issues[t] for t in ('numErrors','numWarnings','numHints','truncated'))
            and issues['numInfos']==len(issues['messages']),('severity',name))
    reported=set()
    for row in issues['messages']:
        path=row['pointer']
        require((row['code'],row['severity'])==('UNUSED_OBJECT',2) and
                path not in reported,('unexpected message',name,row))
        reported.add(path)

    def coverage(keys,table):
        require(set(keys)==set(range(len(doc.get(table,[])))),('unreachable',name,table))

    scene,=doc['scenes']
    require(doc['scene']==0 and len(scene['nodes'])==1,('root',name))
    nodes=set()
    meshes=Counter()
    pending=list(scene['nodes'])
    while pending:
        index=pending.pop()
        require(index>=0 and index not in nodes,('cycle or shared child',name,index))
        node=doc['nodes'][index]
        nodes.add(index)
        pending.extend(node.get('children',[]))
        if 'mesh' in node:meshes[node['mesh']]+=1
    coverage(nodes,'nodes')
    coverage(meshes,'meshes')
    attrs=set()
    views=set()
    materials=set()
    expected=set()
    prim=verts=tris=expanded=masked=0
    for i,mesh in enumerate(doc['meshes']):
        require(mesh['primitives'],('empty',name,i))
        for j,part in enumerate(mesh['primitives']):
            prim+=1
            root=f'/meshes/{i}/primitives/{j}/attributes'
            materials.add(part['material'])
            mat=doc['materials'][part['material']]
            pbr=mat['pbrMetallicRoughness']
            tiled='baseColorTexture' in pbr
            require(tiled==('normalTexture' in mat),('missing map',name,root))
            transparent=pbr['baseColorFactor'][3]<1.
            require(transparent==(mat.get('alphaMode','OPAQUE')=='BLEND'),('opacity',name,root))
            masked+=int(transparent)
            a=part['attributes']
            want=dict(POSITION='VEC3',NORMAL='VEC3',TEXCOORD_0='VEC2')
            if tiled:want['TANGENT']='VEC4'
            else:expected.add(root+'/TEXCOORD_0')
            require(set(a)==set(want) and part['mode']==4,('attributes',name,root))
            count=doc['accessors'][a['POSITION']]['count']
            require(count>0,('empty geometry',name,root))
            for kind,index in a.items():
                attrs.add(index)
                channel=doc['accessors'][index]
                views.add(channel['bufferView'])
                require((channel['type'],channel['componentType'],channel['count'])==
                        (want[kind],5126,count),('channel',name,root,kind))
            attrs.add(part['indices'])
            indices=doc['accessors'][part['indices']]
            views.add(indices['bufferView'])
            require(indices['count']>0 and indices['count']%3==0 and indices['type']=='SCALAR'
                    and indices['componentType'] in (5123,5125),('indices',name,root))
            verts+=count
            tris+=indices['count']//3
            expanded+=meshes[i]*(indices['count']//3)
    require(reported==expected,('unused UV pointers',name,sorted(reported^expected)[:3]))
    coverage(attrs,'accessors')
    coverage(materials,'materials')
    textures=set()
    for i in materials:
        mat=doc['materials'][i]
        if 'normalTexture' not in mat:continue
        for t in (mat['normalTexture'],mat['pbrMetallicRoughness']['baseColorTexture']):
            require(t.get('texCoord',0)==0,('UV set',name,i))
            textures.add(t['index'])
    coverage(textures,'textures')
    images=set()
    samplers=set()
    for i in textures:
        texture=doc['textures'][i]
        samplers.add(texture['sampler'])
        image=doc['images'][texture['source']]
        images.add(texture['source'])
        require(image['mimeType']=='image/png' and 'uri' not in image,('external texture',name))
        views.add(image['bufferView'])
    coverage(images,'images')
    coverage(samplers,'samplers')
    coverage(views,'bufferViews')
    actual=dict(primitives=prim,materials=len(materials),meshes=len(meshes),
                instances=sum(meshes.values()),maps=len(images),vertices=verts,
                unique_triangles=tris,triangles=expanded)
    require(all(entry[k]==v for k,v in actual.items()),('manifest',name,actual))
    return dict(name=name,sha256=entry['sha256'],**actual,nodes=len(nodes),
                uv_untextured=len(expected),uv_textured=prim-len(expected),
                blend_primitives=masked,views=len(views),accessors=len(attrs))


def audit(archive,reports,out):
    summary=json.loads((reports/'summary.json').read_text())
    mode=summary['mode']
    require(mode in ('campus','individual','all') and
            summary['validator']=='2.0.0-dev.3.10' and
            not any(summary[k] for k in ('errors','warnings','truncated','hints')),reports)
    records={r['name']:r for r in summary['assets']}
    data=[]
    with ZipFile(archive) as pack:
        require(len(pack.namelist())==len(set(pack.namelist())),archive)
        entries=json.loads(pack.read('manifest.json'))['entries']
        require(len({r['name'] for r in entries})==len(entries)==77,'need full 77 GLB package')
        for entry in entries:
            name=entry['name']
            if mode!='all' and (mode=='campus')!=(name=='Suzhou.glb'):continue
            row=records[name]
            require(row['sha256']==entry['sha256'] and
                    not any(row[k] for k in ('errors','warnings','truncated','hints')),name)
            file=reports/(name+'.json')
            report=json.loads(file.read_text())
            r=inspect(header(pack,entry),entry,report)
            require(row['infos']==r['uv_untextured'],('count',name))
            r['report_sha256']=hashlib.sha256(file.read_bytes()).hexdigest()
            data.append(r)
    require(len(data)==len(records)==len(summary['assets'])==
            {'campus':1,'individual':76,'all':77}[mode],('coverage',mode))
    totals={k:sum(row[k] for row in data) for k in data[0] if isinstance(data[0][k],int)}
    require(totals['uv_untextured']==summary['infos'],'Khronos summary')
    payload=dict(mode=mode,validator=summary['validator'],totals=totals,assets=data)
    with out.open('x') as f:json.dump(payload,f,indent=1,allow_nan=False)
    print(mode,len(data),totals)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for arg in ('archive','reports','out'):ap.add_argument(arg,type=Path)
    audit(**vars(ap.parse_args()))
