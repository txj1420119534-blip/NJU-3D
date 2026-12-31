"""Bind an offline surface viewer from Cycles maps, the exact relief and a
photograph of the rendered reconstruction. No browser libraries or CDNs.
Use with dieprint6.cjs to extract the editable GLB without a GPU.
"""
import argparse
from base64 import b64encode
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import zlib

import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parent
KEYS=('albedo','orm','normals')


def b64(buf):
    return b64encode(buf).decode('ascii')


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def visibility(depth):
    # Approximate the fraction of open sky in the oriented half-space.
    # Use the local horizon of the actual stone at multiple radii. This
    # affects ambient response only. The direct shadows in the page use
    # a separate pass through the triangle mesh at the chosen angle.
    z=-depth.astype('f')*1.e-6
    h,w=z.shape
    dx=1.206/(w-1)
    dy=.358/(h-1)
    py,px=np.gradient(z,dy,dx)
    py=np.clip(py,-1.2,1.2)
    px=np.clip(px,-1.2,1.2)
    ext=np.pad(z,33,mode='edge')
    occlusion=np.zeros_like(z)
    for x,y in ((-1,0),(-1,-1),(0,-1),(1,-1),(1,0),(1,1),(0,1),(-1,1)):
        horizon=np.full_like(z,-10)
        dist=np.hypot(dx*x,dy*y)
        facing=(px*x*dx+py*y*dy)/dist
        for r in (1,2,3,5,7,11,17,23,32):
            a=33+y*r
            b=33+x*r
            grad=(ext[a:a+h,b:b+w]-z-.00009)/(r*dist)
            np.maximum(grad,horizon,out=horizon)
        rise=np.clip(np.arctan(horizon)-np.arctan(facing),0.,np.pi*.5)
        occlusion+=np.sin(rise)**2
    out=1.-np.clip(occlusion/8.,0.,.91)
    return Image.fromarray(np.rint(out[::-1]*255.).astype('u1'))


def rgb_bytes(array):
    data=BytesIO()
    Image.fromarray(array).save(data,format='PNG',compress_level=7)
    return data.getvalue()


def proof(path,width):
    pic=Image.open(path)
    pic.load()
    if pic.width*2!=pic.height*3 or pic.mode!='RGB':
        raise ValueError('Use the 3:2 RGB frame of the stone set')
    pic.thumbnail((width,width),Image.Resampling.LANCZOS)
    data=BytesIO()
    pic.save(data,format='JPEG',quality=92,subsampling=0,optimize=True)
    return data.getvalue(),list(pic.size)


def smaller(albedo,rough,normals):
    """Half-size proof. Average in linear light and renormalize the tangent vector."""
    def half(arr):
        h,w=arr.shape[:2]
        if min(h,w)<2 or h%2 or w%2:
            raise ValueError('Even texture dimensions required')
        return arr.reshape(h//2,2,w//2,2,*arr.shape[2:]).mean(axis=(1,3))

    def channel(v):
        return np.rint(v.clip(0,1)*255).astype('uint8')

    rgb=albedo.astype('float32')/255
    lin=half(np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4))
    norm=half(normals.astype('float32')/127.5-1)
    length=np.linalg.norm(norm,axis=2,keepdims=True)
    if float(length.min())<1.e-6:raise ValueError('Degenerate normal')
    return (channel(np.where(lin<=.0031308,12.92*lin,1.055*lin**(1/2.4)-.055)),
            channel(half(rough.astype('float32')/255)),channel(norm/length*.5+.5))


def build(o):
    source=o.input
    info=json.loads(source.with_suffix('.json').read_bytes())
    if info['sha256']!=digest(source) or info['grid']!=[1031,293]:
        raise ValueError('Grid mismatch')
    if info['blend']=='calibration' and not o.trial:
        raise ValueError('Calibration data only')
    record=json.loads((o.frame.parent/'record.json').read_bytes())
    if (record['plates']['frame']['sha256']!=digest(o.frame) or
        not o.trial and record['shot']['sha256']!=info['blend']):
        raise ValueError('Relief and plate from different sources')
    image,size=proof(o.frame,o.proof_width)
    with np.load(source,allow_pickle=False) as q:
        depth=q['depth']
        diagonal=q['diagonal']
        albedo=q['albedo']
        normals=q['normals']
        rough=q['rough']
    nw,nh=info['texture']
    if (depth.dtype.str!='<u2' or depth.shape!=(293,1031) or
        len(diagonal)!=37595 or int(np.unpackbits(diagonal).sum())!=info['diagonals'] or
        albedo.shape!=(nh,nw,3) or normals.shape!=albedo.shape or rough.shape!=(nh,nw)):
        raise ValueError('Incomplete bake')
    if info.get('normal_map')!='OpenGL +Y':
        if o.trial and 'normal_map' not in info:
            normals[:,:,1]=255-normals[:,:,1]
            info['normal_map']='OpenGL +Y'
        else:raise ValueError('Expected the original tangent space')
    if o.pocket:
        albedo,rough,normals=smaller(albedo,rough,normals)
        info['original_texture']=[nw,nh]
        nw,nh=nw//2,nh//2
        info['texture']=[nw,nh]
    occ=np.array(visibility(depth).resize((nw,nh),Image.Resampling.LANCZOS))
    orm=np.stack([occ,rough,np.zeros_like(rough)],axis=-1)
    maps=[rgb_bytes(x) for x in [albedo,orm,normals]]
    delta=depth.copy()
    delta[:,1:]-=depth[:,:-1]
    packed=zlib.compress(delta.tobytes()+diagonal.tobytes(),9)
    max_cut=record['shot']['max_cut_mm']
    info.update(reference=record['shot']['source'],engraved_max_mm=max_cut)
    body=dict(info=info,relief=b64(packed),maps=[b64(f) for f in maps],photo=b64(image),
              plate=size,triangles=609452,study=bool(o.trial))
    script=(ROOT/'die6.js').read_text()
    page=(ROOT/'relic6.html').read_text()
    if o.pocket:
        sentence='均在 Cycles 中烘焙。'
        if page.count(sentence)!=1 or page.count('Gulou-1919.glb')!=1:raise ValueError('Missing label')
        a,b=info['original_texture']
        page=page.replace('Gulou-1919.glb','Gulou-1919-S.glb').replace(sentence,
             sentence+f' 此页与导出文件均保留完整网格，贴图由 {a} × {b} 缩至 {nw} × {nh}。')
    if page.count('/*DIE*/')!=1 or page.count('/*BOOK*/')!=1:raise ValueError('Template')
    page=page.replace('/*DIE*/',script).replace('/*BOOK*/',json.dumps(body,ensure_ascii=False,
               allow_nan=False,separators=(',',':')).replace('<',r'\u003c'))
    out=o.output
    if out.suffix!='.html' or any(k.exists() for k in [out,out.with_suffix('.json')]):
        raise FileExistsError(out)
    with out.open('xb') as f:f.write(page.encode())
    meta=dict(file=out.name,bytes=out.stat().st_size,sha256=digest(out),source=info,
              triangles=body['triangles'],front=601520,delta_bytes=len(packed),study=body['study'],
              plate=dict(size=size,from_sha256=digest(o.frame),sha256=sha256(image).hexdigest(),
                         samples=record['samples'],source_width=record['width']),
              channels={key:dict(bytes=len(buf),sha256=sha256(buf).hexdigest())
                        for key,buf in zip(KEYS,maps)},occlusion=[int(occ.min()),int(occ.max())])
    for name in ['albedo','normals']:
        if meta['channels'][name]['bytes']<5000:raise ValueError('Empty map')
    cmd=['node',str(ROOT/'dieprint6.cjs'),str(out)]
    if o.glb:cmd.append(str(o.glb))
    report=json.loads(subprocess.run(cmd,check=True,stdout=subprocess.PIPE).stdout)
    if report['triangles']!=body['triangles']:raise ValueError('Mesh count')
    meta['glb']=report
    with out.with_suffix('.json').open('x') as f:
        json.dump(meta,f,ensure_ascii=False,indent=2,allow_nan=False)
        f.write('\n')
    print(out.name,meta['bytes'],meta['sha256'],'GLB',report['bytes'],report['sha256'],flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for arg in ('input','frame','output'):ap.add_argument(arg,type=Path)
    ap.add_argument('--glb',type=Path)
    ap.add_argument('--proof-width',default=1392,type=int)
    ap.add_argument('--trial',action='store_true')
    ap.add_argument('--pocket',action='store_true',help='Keep every triangle and halve map dimensions')
    build(ap.parse_args())
