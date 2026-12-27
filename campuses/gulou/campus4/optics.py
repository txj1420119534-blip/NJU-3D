"""Source-checked environment and tile maps; build an ephemeral sampling atlas."""
import sys
from pathlib import Path
import numpy as np
import hashlib, json, urllib.request, cv2

HERE=Path(__file__).resolve().parent
def sha(p):
    with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()

def setup(target):
    target.mkdir(exist_ok=True,parents=True)
    inputs=json.loads((HERE/'maps.json').read_text())
    for name,spec in inputs.items():
        p=target/name
        if not p.exists():
            request=urllib.request.Request(spec['url'],headers={'User-Agent':'NJU-3D / Gulou study'})
            with urllib.request.urlopen(request,timeout=70) as fp:body=fp.read()
            if hashlib.sha256(body).hexdigest()!=spec['sha256']:raise ValueError(name)
            with p.open('xb') as f:f.write(body)
        if sha(p)!=spec['sha256']:raise ValueError(str(p))
    return target

def texture(path):
    img=cv2.imread(str(path),-1)
    if img.ndim==2:return np.repeat(img[...,None],3,axis=2)
    return img[...,::-1]

def atlas(src,path):
    # All texture rasters in local cache only. No privileges needed.
    with path.open('xb') as f:
        sky=texture(src/'kloppenheim_06_puresky_2k.hdr')
        assert sky.shape==(1024,2048,3)
        sky.astype('<f4').tofile(f)
        for name in ('concrete_pavement','concrete_wall_006'):
            c,n,r=(texture(src/(name+'_'+suffix+'_2k.jpg'))for suffix in ('diff','nor_gl','rough'))
            assert c.shape==n.shape==r.shape==(2048,2048,3)
            a=np.concatenate([c,r[:,:,:1],n,r[:,:,:1]],axis=2)
            for i in range(9):
                a.tofile(f)
                a=cv2.resize(a,(a.shape[1]//2,a.shape[0]//2),interpolation=cv2.INTER_AREA)

def path(old,dest):
    from scipy.ndimage import gaussian_filter1d
    source=json.loads((old/'shot.json').read_text())
    from scipy.interpolate import PchipInterpolator
    controls=source['controls']
    for row,z in zip(controls[6:16],(7.024,33.824,39.436,28.030,14.456,6.839,2.268,.394,1.202,1.660)):
        row[3]=z
    curve=PchipInterpolator([r[0]for r in controls],[r[1:]for r in controls])
    a=curve(np.arange(len(source['poses']))/24)
    # C1 motion into a continuous dolly. Hold the gate, threshold and final look.
    b=gaussian_filter1d(a,5.6,axis=0,mode='nearest')
    t=np.arange(len(a))/24
    taper=np.minimum(np.clip(t/.7,0,1),np.clip((t[-1]-t)/.6,0,1))[:,None]
    b=a+(b-a)*taper
    b[:,5]*=1-.036*np.exp(-((t-20)/2.7)**2)
    b[:,4]+=14.5*np.exp(-((t-29.98)/1.24)**2)
    source.update(poses=b.tolist(),timing='Smoothed control path based on the fourth terrain. 24 fps. Focal easing over lawn.')
    with (dest/'shot.json').open('x')as f:json.dump(source,f)
    with (dest/'poses.txt').open('x')as f:
        for row in b.tolist():print(*row,file=f)
    v=np.linalg.norm(np.diff(b[:,:3],axis=0),axis=1)
    print('Travel',v.sum(),v.max()*24,'max turn deg/s',24*abs(np.diff(b[:,3])).max())

if __name__=='__main__':
    args=list(map(Path,sys.argv[2:]))
    if sys.argv[1]=='maps':setup(*args)
    elif sys.argv[1]=='path':path(*args)
    elif sys.argv[1]=='atlas':atlas(*args)
    else:raise ValueError('Expected maps, path or atlas')
