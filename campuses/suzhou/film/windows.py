"""Inspect fixed moving-camera shots on the actual full model before encoding."""
import argparse
import json
from hashlib import file_digest
from pathlib import Path
import sys

import numpy as np
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parent))
import frame


def digest(path):
    with path.open('rb') as fp:return file_digest(fp,'sha256').hexdigest()


def keys(scene):
    frames=[]
    chapters=scene['meta']['chapters']
    for i,chapter in enumerate(chapters,1):
        length=chapter['last']+1-chapter['first']
        marks=[0.,.21,.8] if i==1 else [.21,.8]
        for f in marks:
            n=chapter['first']+round(f*length)
            frames.append((i,n,chapter['key']))
    if len(frames)!=119 or len({n for _,n,_ in frames})!=119:
        raise ValueError('check chapter inventory')
    return frames


def review(tool,site,out,reference=None,threads=1):
    scene=json.loads((site/'campus.json').read_text())
    if scene['meta'].get('workset') or len(scene['route'])!=6330:
        raise ValueError('requires the complete site')
    frames=keys(scene)
    args=argparse.Namespace(tool=tool,model=site,out=out,width=448,height=252,
        samples=4,threads=threads,sun=1.,ambient=1.,exposure=1.,motion=True,
        movie=False,preview_jpeg=True,cameras=[str(n) for _,n,_ in frames])
    frame.run(args)
    cfg=json.loads((out/'run.json').read_text())
    if cfg['frames']!=args.cameras or cfg['source_sha256']!=digest(site/'campus.json'):
        raise ValueError('render/source mismatch')
    log=[]
    for chapter,n,key in frames:
        a=out/(str(n)+'.jpg')
        img=np.asarray(Image.open(a).convert('RGB'),dtype=float)
        if img.shape!=(252,448,3) or img.std()<5.:
            raise ValueError(('inspect frame',n))
        record=dict(number=n,chapter=chapter,key=key,sha256=digest(a))
        if reference:
            b=reference/f'{n:04d}.jpg'
            if not b.is_file():b=reference/a.name
            old=np.asarray(Image.open(b).convert('RGB'),dtype=float)
            if img.shape!=old.shape:raise ValueError('reference size')
            delta=np.abs(img-old)
            record.update(reference=digest(b),mean=float(delta.mean()),
                          pixels_16=int(np.sum(delta.max(-1)>16)))
        log.append(record)
    doc=dict(mesh=digest(site/'mesh.bin'),scene=cfg['source_sha256'],
             renderer=digest(tool),sequence=digest(out/'camera.txt'),frames=log)
    with (out/'inspection.json').open('x') as dst:
        json.dump(doc,dst,indent=1,allow_nan=False)
        dst.write('\n')
    print('windows',len(log))
    if reference:
        print('top changes',[(q['number'],q['pixels_16']) for q in
                            sorted(log,key=lambda r:-r['mean'])[:12]])


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('tool',type=Path)
    ap.add_argument('site',type=Path)
    ap.add_argument('out',type=Path)
    ap.add_argument('--reference',type=Path)
    ap.add_argument('-j','--threads',type=int,default=1)
    review(**vars(ap.parse_args()))
