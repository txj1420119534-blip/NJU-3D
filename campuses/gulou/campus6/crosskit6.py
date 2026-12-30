"""Make a new campus GLB or extract the complete gate with lowered paint.

Standard library only. The source must be the verified Gulou 06 GLB.
Nothing in the source is edited. The small version retains world axes
and the site placement of all parts, with a pivot beneath the gate.
"""
import argparse,copy,hashlib,json,struct
from pathlib import Path

SOURCE='0b4ce979bbccacaee20416b8c804039fbc2adc9efeb0f4056e644becaba9ac00'
TARGET='gulou_way_surface_crossing'
GATE='gulou_gate_hankou_03'
DZ=-.030


def sha(path):
    with path.open('rb') as f:return hash_stream(f)


def hash_stream(f):
    h=hashlib.sha256()
    while raw:=f.read(1048576):h.update(raw)
    return h.hexdigest()


def read(f):
    tag,v,n,m,k=struct.unpack('<4s4I',f.read(20))
    if (tag,v,k)!=(b'glTF',2,0x4e4f534a):raise ValueError('GLB')
    d=json.loads(f.read(m))
    size,kind=struct.unpack('<2I',f.read(8))
    if kind!=0x004e4942 or size+28+m!=n or size%4:raise ValueError('Payload')
    return d,f.tell(),size


def write(f,doc,n):
    head=json.dumps(doc,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode('utf8')
    head+=b' '*(-len(head)%4)
    f.write(struct.pack('<4s4I',b'glTF',2,len(head)+n+28,len(head),0x4e4f534a))
    f.write(head)
    f.write(struct.pack('<2I',n,0x004e4942))


def selection(doc):
    def which(name):
        i,=[i for i,a in enumerate(doc['nodes']) if a.get('extras',{}).get('object')==name]
        return i,doc['nodes'][i]
    i,gate=which(GATE)
    j,marks=which(TARGET)
    if (gate['extras']['draw']!=3526 or marks['extras']['draw']!=9721
        or set(marks)!={'name','mesh','extras'} or 'matrix' not in gate):
        raise ValueError('Gate transforms')
    extras=[which('gulou_hankou_letter_'+c) for c in '严肃活泼团结紧张南京大学']
    extras.append(which('Gulou 04 | gate hardware'))
    if [a['extras']['draw'] for _,a in extras]!=[*range(3514,3526),3528]:
        raise ValueError('Inscription or luminaires')
    for k in (i,j,*(q for q,_ in extras)):
        for expected in ('gulou_street_06','gulou_campus_06'):
            k,=[p for p,n in enumerate(doc['nodes']) if k in n.get('children',[])]
            parent=doc['nodes'][k]
            if parent['name']!=expected or set(parent)&{'translation','rotation','matrix','scale'}:
                raise ValueError('Nontrivial ancestors')
    part,=doc['meshes'][marks['mesh']]['primitives']
    material=doc['materials'][part['material']]['extras']
    accessor=doc['accessors'][part['attributes']['POSITION']]
    if (material['slot']!=1106 or accessor['count']!=252 or part['attributes'].keys()!={'POSITION'}
         or doc['accessors'][part['indices']]['count']!=252):
        raise ValueError('Different road marking')
    # Blender Z-up to glTF Y-up.
    marks['translation']=[0.,DZ,0.]
    return [gate,marks,*[q for _,q in extras]]


def yellow(doc,payload,file,gate):
    parts=doc['meshes'][gate['mesh']]['primitives']
    part,=[p for p in parts if doc['materials'][p['material']]['extras']['slot']==939]
    positions=doc['accessors'][part['attributes']['POSITION']]
    buf=doc['bufferViews'][positions['bufferView']]
    if (buf['byteLength']!=544*12 or positions['count']!=544 or positions.get('byteOffset',0)
        or 'byteStride' in buf or positions['componentType']!=5126):
        raise ValueError('Yellow line material')
    start=buf['byteOffset']
    file.seek(payload+start)
    xyz=list(struct.iter_unpack('<3f',file.read(buf['byteLength'])))
    moved=0
    packed=bytearray()
    for x,y,z in xyz:
        if abs(abs(x)-4.)<.061:
            if not 0<=z<=18. or y>.03:raise ValueError('Bollard band')
            y-=.013
            moved+=1
        packed.extend(struct.pack('<3f',x,y,z))
    if moved!=144:raise ValueError('Road stripe cardinality')
    coords=list(zip(*struct.iter_unpack('<3f',packed)))
    positions.update(min=list(map(min,coords)),max=list(map(max,coords)))
    return start,packed


def revised_stream(f,g,payload,size,edit):
    a,b=edit
    f.seek(payload)
    proof=hashlib.sha256()
    for index,length in enumerate((a,size-a-len(b))):
        if index:
            f.seek(payload+a+len(b))
            g.write(b)
            proof.update(b)
        while length:
            packet=f.read(min(1048576,length))
            if not packet:raise EOFError('Short binary block')
            proof.update(packet)
            g.write(packet)
            length-=len(packet)
    return proof.hexdigest()


def extract(doc,payload,file,pair,edit):
    root=dict(name='gulou_gate_hankou_06',children=list(range(1,len(pair)+1)),
              extras=dict(coordinates='Gulou 06, glTF metres, +X East, +Y up, -Z North'))
    out=dict(asset=doc['asset'],scene=0,scenes=[dict(nodes=[0])],nodes=[root],
             materials=[],accessors=[],meshes=[],bufferViews=[])
    data=bytearray()
    used={}
    origin=pair[0]['matrix'][12:15]
    root['translation']=origin.copy()
    def buffer(k):
        if k not in used:
            v=doc['bufferViews'][k].copy()
            file.seek(payload+v.get('byteOffset',0))
            raw=edit[1] if v.get('byteOffset',0)==edit[0] else file.read(v['byteLength'])
            if v['buffer']!=0 or len(raw)!=v['byteLength']:raise ValueError('GLB range')
            data.extend(bytes(-len(data)%4))
            v['byteOffset']=len(data)
            data.extend(raw)
            used[k]=len(out['bufferViews'])
            out['bufferViews'].append(v)
        return used[k]
    def remap(name,j):
        key=name,j
        if key not in used:
            v=copy.deepcopy(doc[name][j])
            if name=='accessors':v['bufferView']=buffer(v['bufferView'])
            used[key]=len(out[name])
            out[name].append(v)
        return used[key]
    for node in pair:
        item=copy.deepcopy(node)
        m=copy.deepcopy(doc['meshes'][node['mesh']])
        for part in m['primitives']:
            part['attributes']={k:remap('accessors',v) for k,v in part['attributes'].items()}
            part['indices']=remap('accessors',part['indices'])
            part['material']=remap('materials',part['material'])
        item['mesh']=len(out['meshes'])
        if 'matrix' in item:item['matrix'][12:15]=[x-y for x,y in zip(item['matrix'][12:15],origin)]
        else:item['translation']=[x-y for x,y in zip(item['translation'],origin)]
        out['meshes'].append(m)
        out['nodes'].append(item)
    out['buffers']=[dict(byteLength=len(data))]
    data.extend(bytes(-len(data)%4))
    return out,data


def export(path,out,whole):
    if path.suffix.lower()!='.glb' or out.suffix.lower()!='.glb' or out.exists():
        raise ValueError('Choose a new .glb name')
    if sha(path)!=SOURCE:raise ValueError('Use the original Gulou-06.glb from this release')
    with path.open('rb') as f:
        doc,payload,n=read(f)
        pair=selection(doc)
        edit=yellow(doc,payload,f,pair[0])
        if whole:
            with out.open('xb') as g:
                write(g,doc,n)
                proof=revised_stream(f,g,payload,n,edit)
        else:
            doc,data=extract(doc,payload,f,pair,edit)
            with out.open('xb') as g:
                write(g,doc,len(data))
                g.write(data)
            proof=hashlib.sha256(data).hexdigest()
    with out.open('rb') as f:
        second,offset,n=read(f)
        if (doc!=second or out.stat().st_size!=n+offset or hash_stream(f)!=proof):
            raise ValueError('Verification failed')
    print(out.name,'nodes',len(doc['nodes']),'meshes',len(doc['meshes']),'bytes',out.stat().st_size)
    print('BIN',proof,'GLB',sha(out))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--whole',action='store_true')
    a=p.parse_args()
    export(a.source,a.out,a.whole)
