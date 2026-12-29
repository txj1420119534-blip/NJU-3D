"""Make portable RGB panoramas from six overlapping, ray-traced views.

Directions in world coordinates are chosen independently of the initial
yaw and pitch. All remapping occurs within the measured overlap. Blend in
linear light and retain a guard band for the browser's texture filter.
"""
import sys,json,hashlib,argparse
from pathlib import Path
import numpy as np
from PIL import Image,ImageCms
sys.path.insert(0,str(Path(__file__).parent.resolve()))
from rotunda6 import FACES,catalogue
from stills6 import read,digest

# Each row contains optical axis, right and down. World Z is vertical.
BASIS=np.array([
    [[0,1,0],[1,0,0],[0,0,-1]],
    [[1,0,0],[0,-1,0],[0,0,-1]],
    [[0,-1,0],[-1,0,0],[0,0,-1]],
    [[-1,0,0],[0,1,0],[0,0,-1]],
    [[0,0,1],[1,0,0],[0,1,0]],
    [[0,0,-1],[1,0,0],[0,-1,0]]],dtype='float32')
assert np.allclose(BASIS@BASIS.transpose(0,2,1),np.eye(3))
assert np.all(np.linalg.det(BASIS)==1)


def interpolate(raw,i,d,n,linear=False):
    p=d@BASIS[i].T
    u,v=(p[:,1:]/p[:,:1]*(n*.5)+(raw.shape[1]-1)*.5).T
    x=np.floor(u).astype('int32')
    y=np.floor(v).astype('int32')
    if x.min()<0 or y.min()<0 or max(x.max(),y.max())>=raw.shape[1]-1:raise ValueError('Undersized border')
    u=(u-x.astype('float32'))[:,None]
    v=(v-y.astype('float32'))[:,None]
    def at(i,j):
        a=raw[i,j].astype('float32')
        return a*a if linear else a
    return (1.-v)*((1.-u)*at(y,x)+u*at(y,x+1))+v*((1.-u)*at(y+1,x)+u*at(y+1,x+1))


def edges(data,n):
    # Sample both faces with the same rays on their exact common boundary.
    t=(np.arange(n,dtype='float32')+.5)*(2./n)-1.
    stats=[]
    for a in range(6):
        for b in range(a+1,6):
            aa,bb=BASIS[a,0],BASIS[b,0]
            if aa@bb!=0:continue
            rays=(aa+bb)[None,:]+t[:,None]*np.cross(aa,bb)[None,:]
            delta=np.abs(interpolate(data[a],a,rays,n)-interpolate(data[b],b,rays,n))
            stats.append([FACES[a]+FACES[b],round(float(delta.mean()),4),
                          round(float(np.percentile(delta,98)),4)])
    if len(stats)!=12:raise ValueError('Missing edge')
    return stats


def weld(faces,n):
    """Match samples at cube boundaries after quantisation.

    At each of the n texel-centred tangential coordinates, the boundary
    itself is midway between two texels. Equalise the *sums* on both
    sides for bilinear sampling. Retain each face's local first difference
    as far as rounding and channel bounds permit. This also works when
    one face runs along a column and the other along a row in reverse.
    At cube corners one inner texel is shared by two constraints. A second
    pass and the outer texels absorb that residual.
    """
    t=(np.arange(n,dtype='float32')+.5)*(2./n)-1.
    offset=(len(faces[0])-1)*.5
    def pair(i,rays):
        proj=rays@BASIS[i].T
        v=proj[:,1:]/proj[:,:1]
        step=np.where(np.abs(v)>.999999,np.sign(v),0.)
        if not (np.abs(step).sum(1)==1).all():raise ValueError('Not on an edge')
        xy=offset+v*(n*.5)
        inner,outer=(np.rint(z).astype(int).T[::-1] for z in [xy-step*.5,xy+step*.5])
        return faces[i],tuple(inner),tuple(outer)
    for a in range(6):
        for b in range(a+1,6):
            aa,bb=BASIS[a,0],BASIS[b,0]
            if aa@bb!=0:continue
            rays=(aa+bb)[None,:]+t[:,None]*np.cross(aa,bb)[None,:]
            points=[pair(i,rays) for i in (a,b)]
            total=sum(f[x].astype('int32')+f[y] for f,x,y in points)
            common=(total+1)//2
            for f,x,y in points:
                z=(common+f[x]-f[y]+1)//2
                z=np.clip(z,np.maximum(common-255,0),np.minimum(common,255))
                f[x]=z
                f[y]=common-z
    # The two endpoints of each edge may now share the corrected inside
    # pixel of a different seam. Adjust the two unique outside pixels.
    for a in range(6):
        for b in range(a+1,6):
            aa,bb=BASIS[a,0],BASIS[b,0]
            if aa@bb!=0:continue
            rays=(aa+bb)[None,:]+t[[0,-1],None]*np.cross(aa,bb)[None,:]
            points=[pair(i,rays) for i in (a,b)]
            total=sum(f[x].astype('int32')+f[y] for f,x,y in points)
            l,r=[f[x].astype('int32') for f,x,y in points]
            common=np.clip((total+1)//2,np.maximum(l,r),np.minimum(l,r)+255)
            for f,x,y in points:f[y]=common-f[x]


def composite(data,n,b):
    w=n+b*2
    result=np.empty((2*w,3*w,3),np.uint8)
    fade=(b-2.)*2./(n+2.*b)
    for i,original in enumerate(data):
        x,y=i%3*w,i//3*w
        face=result[y:y+w,x:x+w]
        face[:]=original
        # Never interpolate the image interior. Work on four thin strips.
        r=2*b
        for u,v,du,dv in [(0,0,w,r),(0,w-r,w,r),(0,r,r,w-2*r),(w-r,r,r,w-2*r)]:
            if dv<=0 or du<=0:raise ValueError('Wide guard')
            row,col=np.indices((dv,du),dtype='float32')
            s=(col.ravel()+u+.5-w*.5)*(2./n)
            t=(row.ravel()+v+.5-w*.5)*(2./n)
            d=BASIS[i,0][None,:]+s[:,None]*BASIS[i,1]+t[:,None]*BASIS[i,2]
            major=np.abs(d).max(1)
            total=np.zeros((len(d),1),'float32')
            rgb=np.zeros((len(d),3),'float32')
            for j,src in enumerate(data):
                lam=1.-(1.-d@BASIS[j,0]/major)/fade
                valid=lam>0
                if not valid.any():continue
                weight=lam[valid,None]**2
                total[valid]+=weight
                value=interpolate(src,j,d[valid],n,linear=True)
                rgb[valid]+=value*weight
            if total.min()<.99:raise ValueError('Uncovered part of sphere')
            face[v:v+dv,u:u+du]=np.rint(np.sqrt(rgb/total)).clip(0,255).astype('uint8').reshape(dv,du,3)
    weld(parts(result,w),n)
    return result


def parts(atlas,w):
    return [atlas[y:y+w,x:x+w] for y in (0,w) for x in (0,w,w*2)]


def sample(data,n,dirs):
    v=dirs.reshape(-1,3)
    index=(v@BASIS[:,0,:].T).argmax(1)
    result=np.empty(v.shape,'float32')
    for i,t in enumerate(data):
        ok=index==i
        if ok.any():result[ok]=interpolate(t,i,v[ok],n)
    return np.rint(result).clip(0,255).astype('uint8').reshape(dirs.shape)


def perspective(data,n,yaw,pitch,fovy,width,height):
    phi,el=np.deg2rad([yaw,pitch])
    f=np.array([-np.sin(phi)*np.cos(el),np.cos(phi)*np.cos(el),np.sin(el)],np.float32)
    r=np.array([np.cos(phi),np.sin(phi),0.],np.float32)
    u=np.cross(r,f)
    y,x=np.indices((height,width),np.float32)
    t=2.*np.tan(np.deg2rad(fovy)/2.)/height
    d=f+(x[:,:,None]+.5-width*.5)*t*r+(height*.5-.5-y[:,:,None])*t*u
    return Image.fromarray(sample(data,n,d.astype('float32')))


def spread(data,n,width):
    h=width//2
    out=np.empty((h,width,3),np.uint8)
    a=np.pi*2.*((np.arange(width,dtype='float32')+.5)/width-.5)
    for i in range(0,h,72):
        b=np.pi*(.5-(np.arange(i,min(i+72,h),dtype='float32')+.5)/h)
        dirs=np.empty((len(b),width,3),np.float32)
        dirs[:,:,0]=np.cos(b)[:,None]*np.sin(a)
        dirs[:,:,1]=np.cos(b)[:,None]*np.cos(a)
        dirs[:,:,2]=np.sin(b)[:,None]
        out[i:i+len(b)]=sample(data,n,dirs)
    return Image.fromarray(out)


def jpeg(im,path,quality,icc):
    with path.open('xb') as f:im.save(f,format='JPEG',quality=quality,subsampling=0,optimize=True,icc_profile=icc)


def develop(o):
    nodes=catalogue(o.take)
    root=o.out
    root.mkdir(parents=True,exist_ok=False)
    icc=ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
    reference=None
    index=[]
    for node in nodes:
        if o.only and node['key'] not in o.only:continue
        key=f"{node['key']:02}-{node['name']}"
        path,=[a/(key+'.json') for a in o.exposures if (a/(key+'.json')).exists()]
        meta=read(path)
        config={k:meta[k] for k in ('source','side','border','samples','proof','exposure')}
        if reference is None:reference=config
        if (node!=meta['node'] or o.proof!=meta['proof'] or reference!=config
                or meta['source']['cameras']!=digest(o.take/'camera.txt')
                or meta['source']['sweep']!=digest(o.take/'sweep.json')
                or set(meta['faces'])!=set(FACES)):raise ValueError('Cube provenance or dimensions')
        n,b=meta['side'],meta['border']
        if not o.proof and (n<1024 or b<16 or meta['samples']<4):raise ValueError('Proof quality')
        w=n+b*2
        data=[]
        for d in FACES:
            f=meta['faces'][d]
            p=path.with_name(f['file'])
            if p.stem!=key+'-'+d or digest(p)!=f['sha256']:raise ValueError('Negative')
            with Image.open(p) as im:
                if (im.size!=(w,w) or im.mode!='RGB'
                        or hashlib.sha256(im.tobytes()).hexdigest()!=f['rgb']):raise ValueError('RGB')
                data.append(np.asarray(im))
        original=edges(data,n)
        atlas=composite(data,n,b)
        field=parts(atlas,w)
        fused=edges(field,n)
        del data
        name=key+'.jpg'
        jpeg(Image.fromarray(atlas),root/name,o.quality,icc)
        with Image.open(root/name) as im:
            result=parts(np.asarray(im),w)
            compressed=edges(result,n)
        average=lambda stats:round(float(np.mean([p[1] for p in stats])),4)
        if average(fused)>max(.125,average(original)*.33):
            raise ValueError(('Poor seam',key,average(original),average(fused)))
        crop=perspective(result,n,*map(float,node['pose'].split()[3:5]),64,448,252)
        jpeg(crop,root/(key+'-start.jpg'),90,icc)
        jpeg(spread(result,n,1024),root/(key+'-spread.jpg'),92,icc)
        f=root/name
        index.append(dict(node=node,source=digest(path),atlas=name,sha256=digest(f),bytes=f.stat().st_size,
                          thumbnail=digest(root/(key+'-start.jpg')),
                          seam=dict(raw=original,fused=fused,jpeg=compressed)))
        print(key,f.stat().st_size,average(original),average(fused),average(compressed),flush=True)
    if not index or (o.only and len(o.only)!=len(index)):raise ValueError('Node list')
    with (root/'index.json').open('x',encoding='utf8') as f:
        json.dump(dict(nodes=index,settings=reference,quality=o.quality,basis=BASIS.tolist(),faces=FACES),
                  f,indent=2,ensure_ascii=False,allow_nan=False)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('take','out'):p.add_argument(key,type=Path)
    p.add_argument('exposures',type=Path,nargs='+')
    p.add_argument('--quality',type=int,default=93,choices=range(80,99))
    p.add_argument('--only',type=int,nargs='+')
    p.add_argument('--proof',action='store_true')
    develop(p.parse_args())
