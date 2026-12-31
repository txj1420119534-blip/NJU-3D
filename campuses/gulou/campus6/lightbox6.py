"""Make an offline 3D material bench from a checked Hankou Gate GLB.

The optional web GLB differs only in texture resolution. Node transforms,
vertex bytes and surface definitions must survive the downsample step.
"""
import argparse
import base64
import hashlib
import io
import json
from pathlib import Path
import sys
import zlib
from PIL import Image

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from crosskit6 import read,write,sha

STATIONS=[
    ('Gate','整座校门','汉口路入口','抹灰和石材的交界，在斜光下最清楚。'),
    ('Letters','校名','檐下的金字','将太阳移向两侧，看金属表面怎样接住光线。'),
    ('Red','红字','右门柱的「紧」','观察凹凸纹理和立体字边缘投在墙面上的阴影。'),
    ('Gold','金属边缘','「京」字近景','调低太阳高度，比较金属正面与侧边的反光。'),
    ('Step','铺地','标线与铺地','降低视点，在横道线和黄线上比较粗糙度。')
]


def material(d):
    with d.open('rb') as f:
        j,_,n=read(f);b=f.read()
    if (len(b)!=n or len(j['meshes'])!=15 or len(j['materials'])!=24 or
        j['nodes'][0]['name']!='gulou_gate_hankou_06'):raise ValueError('Use the gate')
    return j,b


def checked(path):
    report=json.loads(path.with_suffix('.validator.json').read_bytes())
    data=json.loads(path.with_suffix('.json').read_bytes())
    if (report['uri']!=path.name or sha(path)!=data.get('sha256',data.get('source')) or
        any(report['issues'][k] for k in ['numErrors','numWarnings'])):
        raise ValueError('Use the verified GLB with its receipts')
    return data


def reduced(model,out):
    doc,src=material(model)
    verified=checked(model)
    if out.exists() or out.with_suffix('.json').exists():raise FileExistsError(out)
    if len(doc['images'])!=12:raise ValueError('Map set')
    dest=bytearray()
    lut={im['bufferView']:im['name'] for im in doc['images']}
    jpg={}
    for i,view in enumerate(doc['bufferViews']):
        pos=view.get('byteOffset',0)
        d=src[pos:pos+view['byteLength']]
        if i in lut:
            name=lut[i]
            if hashlib.sha256(d).hexdigest()!=verified['images'][name]:raise ValueError(name)
            with Image.open(io.BytesIO(d)) as im:
                thumb=im.resize((512,512),Image.Resampling.LANCZOS)
                b=io.BytesIO()
                thumb.save(b,'JPEG',quality=88 if name.endswith('Albedo') else 85,subsampling=0,optimize=True)
                d=b.getvalue()
            jpg[name]=hashlib.sha256(d).hexdigest()
        view.update(byteOffset=len(dest),byteLength=len(d))
        dest.extend(d);dest.extend(b'\0'*(-len(d)%4))
    doc['buffers'][0]['byteLength']=len(dest)
    doc['asset']['extras'].update(reducedFrom=verified['sha256'],texturePixels=512)
    with out.open('xb') as f:write(f,doc,len(dest));f.write(dest)
    before,x=material(model)
    after,y=material(out)
    if any(before[k]!=after[k] for k in ['nodes','meshes','materials','accessors','scenes']):
        raise ValueError('Changed model')
    for a in before['accessors']:
        i=a['bufferView'];p=before['bufferViews'][i];q=after['bufferViews'][i]
        if (x[p['byteOffset']:p['byteOffset']+p['byteLength']]!=
            y[q['byteOffset']:q['byteOffset']+q['byteLength']]):raise ValueError('Accessor changed')
    item=dict(verified,scaled_from=verified['sha256'],bytes=len(dest),sha256=sha(out),
              images=jpg,texture_pixels=512)
    item['bytes']=out.stat().st_size
    with out.with_suffix('.json').open('x') as f:json.dump(item,f,indent=2)
    print(out.name,item['bytes'],item['sha256'])


def encode(b):
    return base64.b64encode(b).decode('ascii')


def jpeg(file,w):
    with Image.open(file) as im:
        if im.width<w:raise ValueError('Too small a proof')
        if im.width!=w:im=im.resize((w,round(im.height*w/im.width)),Image.Resampling.LANCZOS)
        o=io.BytesIO()
        im.save(o,'JPEG',quality=88 if w>320 else 81,subsampling=0,optimize=True)
    return 'data:image/jpeg;base64,'+encode(o.getvalue())


def build(model,out,folders,base):
    if out.suffix!='.html' or out.exists() or out.with_suffix('.json').exists():raise FileExistsError(out)
    orig=checked(base)
    source=checked(model)
    if orig['source']!=source['source']:raise ValueError('Use the matching corrected gate as control')
    x,_=material(base);y,_=material(model)
    if x['nodes']!=y['nodes'] or len(y['images'])!=12:raise ValueError('Scene identity')
    control=[]
    for a,b in zip(x['materials'],y['materials'],strict=True):
        if a['name']!=b['name']:raise ValueError('Material order')
        p=a['pbrMetallicRoughness']
        control.append([*p['baseColorFactor'][:3],p['roughnessFactor'],p['metallicFactor']])
    abridged=source.get('texture_pixels')==512
    angles=[json.loads((f/'angles.json').read_bytes()) for f in folders]
    if (angles[0]['source']==angles[1]['source'] or
        any(angles[0][k]!=angles[1][k] for k in ['samples','width','lighting'])):
        raise ValueError('Lighting setups')
    items=[]
    for key,short,title,note in STATIONS:
        records=[next(i for i in x['views'] if i['key']==key) for x in angles]
        files=[f/(key+'.png') for f in folders]
        if (records[0]['camera']!=records[1]['camera'] or records[0]['lens']!=records[1]['lens']
            or any(sha(f)!=r['sha256'] for f,r in zip(files,records))):
            raise ValueError('Different viewpoints or photos')
        old,new=(jpeg(file,640 if abridged else 1024) for file in files)
        items.append(dict(id=key,short=short,title=title,note=note,lens=records[1]['lens'],
                          matrix=records[1]['camera'],thumb=jpeg(files[1],216),old=old,new=new))
    data=model.read_bytes()
    frame=dict(stations=items,control=control,bytes=len(data),sha256=source['sha256'],
               size=512 if abridged else 1024,file=model.name,samples=angles[0]['samples'],
               asset=encode(zlib.compress(data,6)) if abridged else encode(data),compressed=abridged)
    template=(HERE/'lightbox6.html').read_text(encoding='utf8')
    if template.count('/*BENCH*/')!=1:raise ValueError('Missing bench')
    output=template.replace('/*BENCH*/',json.dumps(frame,ensure_ascii=False,
                          allow_nan=False,separators=(',',':')).replace('</','<\\/'))
    with out.open('x',encoding='utf8') as f:f.write(output)
    receipt=dict(file=out.name,sha256=sha(out),bytes=out.stat().st_size,
                 glb=model.name,model=source['sha256'],control=source['source'],
                 texture_size=frame['size'],samples=frame['samples'],
                 angles=[sha(f/'angles.json') for f in folders])
    with out.with_suffix('.json').open('x',encoding='utf8') as f:json.dump(receipt,f,indent=2)
    print(out.name,receipt['bytes'],receipt['sha256'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('model',type=Path);p.add_argument('out',type=Path)
    p.add_argument('--reduce',action='store_true')
    p.add_argument('--control',type=Path)
    p.add_argument('--proofs',type=Path,nargs=2)
    o=p.parse_args()
    if o.reduce:reduced(o.model,o.out)
    else:build(o.model,o.out,o.proofs,o.control)
