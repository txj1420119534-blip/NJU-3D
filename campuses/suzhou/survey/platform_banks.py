"""Matched orthographic cameras within the actual southern and northern lanes.

Cast parallel rays against positioned N8 triangles to identify the first
surface, including glazing. No neighbouring mesh is switched off.
"""
from argparse import ArgumentParser
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from platform_cameras import station,world,SCREENS,envelope,identity,digest,write,render,read_model
from stair_frame import require,SCENE,MODEL
from geometry import GRID

W=88.
SOUTH={17:-42.4,19:-44.9}


def rotation(a):
    return np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]])


def lane(n):
    a,b,c,d,_,_=envelope(n)
    z=14.5
    centre=(a+b)*.5
    south=n%2
    y=SOUTH[n] if south else d+5.25
    label='公共科研平台'+('东' if n<19 else '西')+('A · 南面' if south else 'B · 北面')
    eye=[centre,y,z]
    goal=[centre,(c+d)*.5,z]
    camera=dict(eye=world(eye),target=world(goal),label=label,lens=50.,ortho=W)
    return camera,eye,1 if south else -1


def intersections(points,tri):
    # Project to the vertical plane. The orthogonal component is the
    # third column and is already signed distance from the camera plane.
    A=tri[:,0]
    B=tri[:,1]-A
    C=tri[:,2]-A
    det=B[:,0]*C[:,1]-B[:,1]*C[:,0]
    lo=tri[:,:,:2].min(1)-1.e-8
    hi=tri[:,:,:2].max(1)+1.e-8
    inv=np.divide(1.,det,where=abs(det)>1.e-11,out=np.full_like(det,np.nan))
    for i,q in enumerate(points):
        ids=np.flatnonzero(((lo<=q)&(q<=hi)).all(1))
        if not len(ids):
            continue
        dx,dy=(q-A[ids,:2]).T
        u=inv[ids]*(dx*C[ids,1]-dy*C[ids,0])
        v=inv[ids]*(dy*B[ids,0]-dx*B[ids,1])
        t=A[ids,2]+u*B[ids,2]+v*C[ids,2]
        valid=(u>=-1e-9)&(v>=-1e-9)&(u+v<=1+1e-9)&(t>.006)
        if not np.any(valid):
            continue
        j=np.argmin(np.where(valid,t,np.inf))
        yield i,int(ids[j]),float(t[j])


def verify(n,data,streams):
    camera,eye,sign=lane(n)
    expected=station(n)[1]['targets']
    origin=world([0.,0.,0.])
    inverse=rotation(GRID)
    q=np.array(expected)-origin
    q[:,:2]=q[:,:2]@inverse
    points=q[:,[0,2]]
    xy0=q[:,:2].min(0)
    xy1=q[:,:2].max(0)
    xy0[1]=min(xy0[1],eye[1])
    xy1[1]=max(xy1[1],eye[1])
    lo=points.min(0)
    hi=points.max(0)
    near=np.full(len(q),np.inf)
    hits=[None for _ in q]
    count=0
    for p in data['parts']:
        v,f,m,ins=streams(p)
        base=(ins[:,:2].astype(float)-origin[:2])@inverse
        z=ins[:,2].astype(float)
        scale=ins[:,4].astype(float)
        a,b=np.asarray(p['bounds'])
        radius=np.linalg.norm(np.maximum(abs(a[:2]),abs(b[:2])))*scale
        mask=((base+radius[:,None]>=xy0)&(base-radius[:,None]<=xy1)).all(1)
        mask&=(z+scale*b[2]>=lo[1])&(z+scale*a[2]<=hi[1])
        for k in np.flatnonzero(mask):
            A=ins[k,3]
            c=(a+b)/2.
            h=(b-a)/2.
            local=rotation(float(A)-GRID)
            centre=local@c[:2]*scale[k]+base[k]
            half=abs(local)@h[:2]*scale[k]
            if (centre+half<xy0).any() or (centre-half>xy1).any():
                continue
            V=np.asarray(v,float)*scale[k]
            V[:,:2]=V[:,:2]@local.T+base[k]
            V[:,2]+=z[k]
            V[:,1]=(V[:,1]-eye[1])*sign
            V=V[:,[0,2,1]]
            P=V[f]
            row=np.where((P.max(1)[:,2]>.006)&(P.min(1)[:,2]<40.)&
                         (P.min(1)[:,:2]<=hi).all(1)&(P.max(1)[:,:2]>=lo).all(1))[0]
            if not len(row):
                continue
            other=row[f[row,2]!=f[row,3]]
            ixs=np.r_[row,other]
            faces=np.vstack([f[row,:3],f[other][:,[0,2,3]]])
            count+=len(ixs)
            for i,tri,depth in intersections(points,V[faces]):
                if depth>=near[i]:
                    continue
                j=ixs[tri]
                near[i]=depth
                hits[i]=dict(key=p['key'],placement=int(k),face=int(j),
                             material=data['materials'][m[j]][0],depth_m=round(depth,5))
    uv=(points-[eye[0],eye[2]])*[sign/W,-1/W]+[.5,.28125]
    require(((uv>[0.,0.])&(uv<[1.,.5625])).all(),'sample outside plate')
    key=f'public_{n}'
    counts={}
    for h in hits:
        k=h['key'] if h else 'none'
        counts[k]=counts.get(k,0)+1
    print(n,count,counts,flush=True)
    return camera,dict(local_eye=eye,xz=points.round(4).tolist(),first=hits,parts=counts,
                        sign=sign,triangles=count,marked=counts.get(key,0))


def main(site,out,tool,width,spp):
    identity(site)
    data,blocks=read_model(site)
    out.mkdir()
    views={}
    results={}
    for n in range(17,21):
        key=f'Lane{n}'
        require(key not in data['cameras'],key)
        views[key],results[key]=verify(n,data,blocks)
    write(out/'audit.json',dict(mesh=MODEL,scene=SCENE,code=digest(Path(__file__)),
        imports=digest(HERE/'platform_cameras.py'),views=views,results=results))
    if tool:
        require(480<=width<=1920 and width%16==0 and 1<=spp<=32,'image settings')
        model=out/'model'
        model.mkdir()
        (model/'mesh.bin').symlink_to((site/'mesh.bin').resolve())
        data['cameras'].update(views)
        write(model/'campus.json',data)
        dest=out/'views'
        render(model,tool,dest,views,width,width*9//16,spp,(.82,1.26,1.073))
        write(out/'receipt.json',dict(audit=digest(out/'audit.json'),tool=digest(tool),
              output={p.name:digest(p) for p in sorted(dest.iterdir()) if p.suffix in ('.jpg','.json','.txt')}))
    identity(site)


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('site',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--tool',type=Path)
    p.add_argument('--width',type=int,default=640)
    p.add_argument('--spp',type=int,default=3)
    main(**vars(p.parse_args()))
