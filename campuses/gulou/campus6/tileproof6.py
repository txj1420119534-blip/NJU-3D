"""Inspect and finish a COMPLETE tiled Cycles 4.5 scratch EXR in isolation.

Recovery path for a memory-constrained final denoise. Never apply to an
untrusted file or to one still being written. Only the explicit pass layout,
single-level ZIP, float32 channels and scan order used here are supported.
The source render and all tiles are read-only.
"""
import argparse
import ctypes as c
import io
import json
from pathlib import Path
import hashlib
import resource
import struct
import sys
import time
import zlib
import numpy as np


def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def word(f):
    data=bytearray()
    for _ in range(257):
        x=f.read(1)
        if x==b'\0':return data.decode('ascii')
        if not x:raise ValueError('Truncated attribute')
        data.extend(x)
    raise ValueError('Long EXR attribute')


def head(f):
    data={}
    if f.read(8)!=bytes.fromhex('762f310102060000'):raise ValueError('Expected tiled Cycles EXR')
    while k:=word(f):
        _=word(f)
        size,=struct.unpack('<I',f.read(4))
        if size>65536 or k in data:raise ValueError(k)
        data[k]=f.read(size)
    def num(k):return struct.unpack('<i',data[k])[0]
    q=io.BytesIO(data['channels'])
    ch=[]
    while name:=word(q):
        typ,dx,dy=struct.unpack('<i4xii',q.read(16))
        if (typ,dx,dy)!=(2,1,1):raise ValueError(name)
        ch.append(name)
    if len(ch)!=19 or len(set(ch))!=19:raise ValueError('Channels')
    for i,label in enumerate(['combined','combined','adaptive_aux_buffer','denoising_normal',
                               'denoising_albedo','sample_count']):
        if data[f'cycles.passes.{i}.type'].decode()!=label:raise ValueError('Unknown pass')
    a,b,x,y=struct.unpack('<4i',data['dataWindow'])
    w=x+1;h=y+1
    tw,th,flags=struct.unpack('<IIB',data['tiles'])
    if (a or b or flags or data['compression']!=b'\3' or data['lineOrder']!=b'\0' or
        (tw,th)!=(128,128) or not 0<w<=4096 or not 0<h<=4096 or
        data['displayWindow']!=data['dataWindow'] or w!=num('cycles.buffer.width') or
        h!=num('cycles.buffer.height')):raise ValueError('Unfamiliar window')
    nx=(w+tw-1)//tw;ny=(h+th-1)//th
    offsets=struct.unpack('<%dQ'%(nx*ny),f.read(nx*ny*8))
    if min(offsets)<f.tell() or len(set(offsets))!=len(offsets):
        raise ValueError('Incomplete image')
    return dict(width=w,height=h,tile=[tw,th],columns=nx,rows=ny,channels=ch,samples=num('cycles.buffer.samples'),
                denoiser=data['cycles.denoise.type'].decode(),
                prefilter=data['cycles.denoise.prefilter'].decode()),offsets


def read(f,meta,index,offset):
    tw,th=meta['tile']
    f.seek(offset)
    x,y,u,v,size=struct.unpack('<5i',f.read(20))
    if y*meta['columns']+x!=index or not 0<=x<meta['columns'] or u or v:
        raise ValueError('Shifted tile')
    y*=th;x*=tw
    w=min(tw,meta['width']-x)
    h=min(th,meta['height']-y)
    n=w*h*19*4
    if size<=0 or size>n:raise ValueError('Bad dimensions')
    payload=f.read(size)
    if len(payload)!=size:raise ValueError('Partial tile')
    if size<n:
        stream=zlib.decompressobj()
        s=stream.decompress(payload,n+1)
        if len(s)!=n or not stream.eof or stream.unused_data:raise ValueError('ZIP length')
        a=np.frombuffer(s,dtype='u1').copy()
        a[1:]-=np.uint8(128)
        np.add.accumulate(a,dtype=np.uint8,out=a)
        payload=a.reshape(2,-1).T.copy()
    return x,y,np.frombuffer(payload,dtype='<f4').reshape((h,19,w)).transpose(0,2,1)


def probe(path):
    with path.open('rb') as f:
        meta,offsets=head(f)
        print(meta)
        for idx in [0,len(offsets)//2+6,len(offsets)-1]:
            x,y,a=read(f,meta,idx,offsets[idx])
            print((x,y),a[42,55])
            for l in (0,4,8,12,15,18):
                t=a[:,:,l]
                print(l,t.min(),t.max(),round(float(t.mean()),5),
                      'words',int(t.view('u4').min()),int(t.view('u4').max()))


def fields(p):
    with p.open('rb') as f:
        meta,offsets=head(f)
        h,w=meta['height'],meta['width']
        foreground=np.empty((h,w,3),dtype='f')
        normal=np.empty_like(foreground)
        albedo=np.empty_like(foreground)
        hist=np.zeros(meta['samples']+1,dtype=np.int64)
        indices=[]
        for pass_number in ('00000001','00000003','00000004'):
            group=[]
            for k in 'RGB':
                i,=[j for j,l in enumerate(meta['channels']) if l.startswith(pass_number) and l.endswith('.'+k)]
                group.append(i)
            indices.append(group)
        sample=meta['channels'].index('00000005.R')
        seen=np.zeros((h,w),dtype='u1')
        for idx,off in enumerate(offsets):
            x,y,a=read(f,meta,idx,off)
            r=np.s_[y:y+a.shape[0],x:x+a.shape[1]]
            counts=a[:,:,sample].view('<u4')
            if counts.max()>meta['samples'] or counts.min()<1:raise ValueError(('Samples',x,y))
            hist+=np.bincount(counts.ravel(),minlength=len(hist))
            seen[r]+=1
            for k,target in enumerate((foreground,normal,albedo)):
                np.divide(a[:,:,indices[k]],counts[:,:,None].astype('f'),out=target[r])
        if not np.all(seen==1) or hist.sum()!=w*h:raise ValueError('Some areas not covered once')
        for array in [foreground,normal,albedo]:
            if not np.isfinite(array).all():raise ValueError('Invalid auxiliary field')
        if not (normal.max()<1.002 and normal.min()>-1.002 and
                albedo.min()>=-.001 and foreground.max()>1):raise ValueError('Check normalization')
        meta['counts']={str(i):int(n) for i,n in enumerate(hist) if n}
        meta['maximum_rgb']=float(foreground.max())
        meta['pixels']=int(hist.sum())
        meta['rays']=int(hist@np.arange(len(hist)))
        meta['passes']=[hashlib.sha256(a).hexdigest() for a in (foreground,normal,albedo)]
        print('Complete',w,h,len(offsets),meta['counts'],meta['maximum_rgb'],flush=True)
    return meta,foreground,normal,albedo


class Denoise:
    def __init__(self,threads,memory):
        # Use only the exported C interface of the OIDN shipped with bpy.
        import bpy
        base=Path(bpy.utils.resource_path('LOCAL')).resolve().parent
        if not (base/'lib/libOpenImageDenoise.so.2').is_file():
            base=Path(bpy.__file__).resolve().parents[4]
        oidn=c.CDLL(str(base/'lib/libOpenImageDenoise.so.2'))
        def method(ret,key,*types):
            q=getattr(oidn,'oidn'+key)
            q.argtypes=list(types)
            q.restype=ret
            return q
        ptr,s,i,z=c.c_void_p,c.c_char_p,c.c_int,c.c_size_t
        self.err=method(i,'GetDeviceError',ptr,c.POINTER(s))
        self.new=method(ptr,'NewFilter',ptr,s)
        self.img=method(None,'SetSharedFilterImage',ptr,s,ptr,i,z,z,z,z,z)
        self.flag=method(None,'SetFilterBool',ptr,s,c.c_bool)
        self.limit=method(None,'SetFilterInt',ptr,s,i)
        self.commit=method(None,'CommitFilter',ptr)
        self.apply=method(None,'ExecuteFilter',ptr)
        self.done=method(None,'ReleaseFilter',ptr)
        self.close=method(None,'ReleaseDevice',ptr)
        self.dev=method(ptr,'NewDevice',i)(1)
        self.verify()
        if not self.dev:raise ValueError('No CPU denoiser')
        method(None,'SetDeviceInt',ptr,s,i)(self.dev,b'numThreads',threads)
        method(None,'CommitDevice',ptr)(self.dev)
        self.verify()
        self.memory=memory

    def verify(self):
        detail=c.c_char_p()
        if self.err(self.dev,c.byref(detail)):
            raise RuntimeError(str(detail.value))

    def run(self,name,x,aux=None):
        tag=self.new(self.dev,b'RT')
        self.verify()
        out=np.empty_like(x)
        entries=[(name,x),('output',out)]
        try:
            if aux:
                entries.extend(aux)
                self.flag(tag,b'hdr',True)
                self.flag(tag,b'cleanAux',True)
            for label,v in entries:
                if v.dtype!='f' or not v.flags.c_contiguous:raise ValueError('Expected RGB floats')
                h,w,k=v.shape
                if k!=3:raise ValueError('Expected 3 channels')
                self.img(tag,label.encode(),int(v.ctypes.data),3,w,h,0,0,0)
            self.limit(tag,b'maxMemoryMB',self.memory)
            self.verify()
            self.commit(tag)
            self.verify()
            self.apply(tag)
            self.verify()
            if not np.isfinite(out).all():raise ValueError('Invalid denoised result')
            print('OIDN',name,out.min(),out.max(),rss(),flush=True)
        finally:self.done(tag)
        return out


def rss():
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,2)


def photograph(rgb,path,ev):
    import bpy
    h,w=rgb.shape[:2]
    s=bpy.context.scene
    settings=s.render.image_settings
    settings.file_format='JPEG'
    settings.quality=98
    settings.color_mode='RGB'
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    s.view_settings.exposure=ev
    im=bpy.data.images.new('North | Tile proof',width=w,height=h,float_buffer=True,alpha=False)
    im.colorspace_settings.name='Linear Rec.709'
    rgba=np.ones((h,w,4),dtype='f')
    rgba[:,:,:3]=rgb
    im.pixels.foreach_set(rgba.ravel())
    im.update()
    im.save_render(str(path),scene=s)
    print('Photo',w,h,path.name,path.stat().st_size,sha(path),rss(),flush=True)


def finish(o):
    import bpy
    start=time.perf_counter()
    scene=json.loads(o.blend.with_suffix('.stone.json').read_bytes())
    if scene['sha256']!=sha(o.blend) or scene['version']!=bpy.app.version_string:
        raise ValueError('Changed source or Blender version')
    if o.out.exists():raise FileExistsError(o.out)
    meta,beauty,normal,albedo=fields(o.src)
    if (meta['samples']!=o.samples or meta['denoiser']!='openimageio' or
            meta['prefilter']!='accurate' or meta['height']*3!=meta['width']*2):
        raise ValueError('Unexpected capture')
    o.out.mkdir()
    if o.flip:
        beauty=beauty[::-1].copy()
        normal=normal[::-1].copy()
        albedo=albedo[::-1].copy()
    if o.index:
        photograph(beauty[::4,::4,:],o.out/'proof.jpg',scene['ev'])
        return
    clean=Denoise(o.threads,o.budget)
    try:
        normal=clean.run('normal',normal)
        albedo=clean.run('albedo',albedo)
        final=clean.run('color',beauty,[('normal',normal),('albedo',albedo)])
    finally:clean.close(clean.dev)
    del normal,albedo,beauty
    meta.update(flip=o.flip,raw_sha256=sha(o.src),raw_bytes=o.src.stat().st_size,
                linear_sha256=hashlib.sha256(final).hexdigest(),
                method='Per-pixel sample normalization, OIDN RT CPU prefiltered guides, AgX')
    p=o.out/'frame.jpg'
    photograph(final,p,scene['ev'])
    report=dict(shot=scene,width=meta['width'],samples=o.samples,adaptive=True,buffer=meta,
                plates=dict(frame=dict(sha256=sha(p),size=p.stat().st_size)))
    with (o.out/'record.json').open('x') as f:json.dump(report,f,ensure_ascii=False,indent=2,allow_nan=False)
    print('Developed in',round(time.perf_counter()-start,3),'s',flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['src','blend','out']:p.add_argument(name,type=lambda s:Path(s).resolve())
    p.add_argument('--samples',type=int,default=28)
    p.add_argument('--threads',type=int,default=2)
    p.add_argument('--budget',type=int,default=420)
    p.add_argument('--flip',action='store_true')
    p.add_argument('--index',action='store_true')
    finish(p.parse_args())
