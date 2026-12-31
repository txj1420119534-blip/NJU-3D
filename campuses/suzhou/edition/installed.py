"""Read an entire N8 + survey edition independently, with NumPy only.

Recompute serialized offsets and both assembled digests while streaming the
two memory maps. This entry point also works in the isolated bpy environment.
"""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[:0]=[str(ROOT/p) for p in ('porch','campus','exchange')]
import exchange8
from fixtures import digest,check
from geometry import read_model

MASTER='21abbf0f33be906699c2361fd79950b6733a307fb2f3c88fc44bf36b3f6b0e53'
SCENE='b9fd9f7a58e9f74a1d08035daf5f1b8f41930e329c080605f7cbb7a0c75e03c9'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def save(path,obj):
    with path.open('x',encoding='utf-8') as f:
        json.dump(obj,f,ensure_ascii=False,indent=2,allow_nan=False)
        f.write('\n')
    check(read(path)==obj,'readback '+str(path))


def edition(site,delta):
    data,orig=read_model(site)
    patch,new=read_model(delta)
    expected=read(delta/'assembly.json')
    check(patch['scene']==SCENE==digest(site/'campus.json') and
          patch['model']==MASTER==digest(site/'mesh.bin') and
          patch['mesh']==digest(delta/'mesh.bin') and
          digest(delta/'campus.json')==expected['exchange'],'N8 or revision changed')
    a={p['key']:p for p in data['parts']}
    b={p['key']:p for p in patch['parts']}
    check(len(a)==len(data['parts'])==1132 and len(b)==len(patch['parts']) and
          sorted(set(b)-set(a))==patch['new'],'source table')
    for k in set(a).intersection(b):
        check(all(a[k][q]==b[k][q] for q in ('group','tags','lod','asset_id')),
              'changed identity '+k)
    data['meta'].update(patch['attributes'])
    data['materials']+=patch['append']
    rows=[]
    digest_mesh=sha256()
    offset=0
    def streams(item):
        key=item['key']
        return new(b[key]) if key in b else orig(a[key])
    for item in {**a,**b}.values():
        rows.append(dict(item,offset=offset))
        v,f,m,t=streams(item)
        check(m.max()<len(data['materials']) and f.max()<len(v) and
              item['triangles']==len(f)+int((f[:,2]!=f[:,3]).sum()),item['key'])
        for field in (v,f,m,t):
            digest_mesh.update(memoryview(field))
            offset+=field.nbytes
    data['parts']=rows
    check(len(set(p['asset_id'] for p in rows))==len(rows) and
          len(set(m[0] for m in data['materials']))==len(data['materials']),'unique IDs')
    stats=dict(parts=len(rows),instances=sum(p['instances'] for p in rows),
               polygons=sum(p['faces']*p['instances'] for p in rows),
               unique_triangles=sum(p['triangles'] for p in rows),
               triangles=sum(p['triangles']*p['instances'] for p in rows))
    data['summary']=stats
    serialized=json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
    found=dict(mesh=digest_mesh.hexdigest(),scene=sha256(serialized.encode()).hexdigest(),
               bytes=offset,summary=stats,exchange=digest(delta/'campus.json'))
    check(expected==found and len(data['route'])==6330 and len(data['cameras'])==1436,
          'aggregate digest or film changed')
    return data,streams,b,found


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for key in ('site','delta'):cli.add_argument(key,type=Path)
    obj,_,changes,receipt=edition(**vars(cli.parse_args()))
    print('edition',len(changes),receipt,flush=True)
