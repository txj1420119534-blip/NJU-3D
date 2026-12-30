"""Compare direct Cycles exposures with Blender Scene strips.

Checks decoded PNG pixels rather than full file hashes, since the PNG
container carries changing time and camera metadata. Never opens a .blend.
"""
import argparse,hashlib,json,zipfile
from pathlib import Path
import numpy as np
from PIL import Image


def file_hash(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def audit(o):
    if o.out.exists():raise FileExistsError(o.out)
    data=json.loads((o.pairs/'report.json').read_text(encoding='utf8'))
    with zipfile.ZipFile(o.archive) as z:
        d=json.loads(z.read('Gulou-Live.audit.json'))
        with z.open('Gulou-Live.blend') as f:target=hashlib.file_digest(f,'sha256').hexdigest()
    if (target!=data['source'] or target!=d['sha256'] or data['file']!='Gulou-Live.blend'
        or d['frames']!=5742 or len(d['live'])!=52 or not data['frames']):raise ValueError('Check edition')
    def read(row,frame,prefix):
        n=row['file']
        if n!=f'{prefix}{frame:04d}.png':raise ValueError(n)
        p=o.pairs/n
        if row['sha256']!=file_hash(p):raise ValueError('Changed proof '+n)
        with Image.open(p) as img:
            if (img.format!='PNG' or img.mode!='RGB' or
                    img.size!=(data['width'],data['height'])):raise ValueError('Image format')
            return np.array(img,dtype=np.int16)
    records=[]
    seen=set()
    for item in data['frames']:
        i=item['sequence']['frame']
        shot,=[t for t in d['live'] if t['first']<=i<=t['last']]
        n=shot['shot']
        local=shot['local']+i-shot['first']
        if (i in seen or n!=item['shot'] or shot['scene']!=item['world'] or
            shot['camera']!=item['camera'] or local!=item['local'] or local!=item['single']['frame']
            or item['sequence']['space']!=item['single']['space'] or
            abs(item['sequence']['gain']-item['single']['gain'])>1e-6):
            raise ValueError(('Camera correspondence',i))
        seen.add(i)
        a=read(item['sequence'],i,'Q')
        b=read(item['single'],i,'S')
        err=abs(a-b)
        rec=dict(frame=i,shot=n,camera=item['camera'],local=local,omitted=item.get('omitted',0),
                 mean=float(err.mean()),maximum=int(err.max()),different=int(np.any(err,axis=2).sum()),
                 pixels=hashlib.sha256(a.astype('u1').tobytes()).hexdigest())
        records.append(rec)
        print(i,n,rec['different'],rec['maximum'])
    if o.release and (not {12,13,20,28,29,35,44}<={t['shot'] for t in records} or
                      data['width']<448 or data['samples']<4):
        raise ValueError('Missing release frames or quality')
    doc={k:v for k,v in data.items() if k!='frames'}
    doc.update(archive=file_hash(o.archive),frames=records)
    with o.out.open('x',encoding='utf8') as f:json.dump(doc,f,ensure_ascii=False,indent=1,allow_nan=False)
    if any(r['different'] for r in records):raise ValueError('Inspect differences')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for k in ['archive','pairs','out']:parser.add_argument(k,type=Path)
    parser.add_argument('--release',action='store_true')
    audit(parser.parse_args())
