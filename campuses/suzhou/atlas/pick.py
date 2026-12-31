"""Derive a compact placement and depth map for a released camera gate.

The lookup is geometric. A transparent sheet can appear ahead of what was
photographed through it. The second mask can ignore clear, coated and screen
materials. No photographs, guessed labels or segmentation in image space.
"""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import zlib

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'film'),str(HERE.parent/'campus')]
from gallery import SETS,verify_source
from frame import prepare
from records import digest,read,require
from geometry import read_model

SAMPLE=np.dtype([('id','<u4'),('z','<f4'),('see','<u4'),('back','<f4')])


def registry(data,assets):
    """Intervals are half-open. Do not assign neighbouring plants to a building."""
    spans=defaultdict(list)
    for k,row in assets.items():
        for p in row['pieces']:
            spans[p['key'],p['source_index']].append(k)
    cursor=1
    rows=[]
    for p in data['parts']:
        owners=[]
        for n in range(p['instances']):
            keys=spans.pop((p['key'],n),[])
            keys.sort(key=lambda k:not assets[k].get('alternate_of'))
            if owners and owners[-1][1]==keys:owners[-1][0]+=1
            else:owners.append([n+1,keys])
        rows.append(dict(key=p['key'],label=p['label'],first=cursor,
                         count=p['instances'],owners=owners if any(k for _,k in owners) else []))
        cursor+=p['instances']
    require(cursor==data['summary']['instances']+1 and not spans and cursor<65536,'placement index')
    return rows


def gate(c,w,h):
    """Basis for array cells, origin at the image's upper left pixel centre."""
    eye=np.array(c['eye'],float)
    f=c['target']-eye
    f/=np.linalg.norm(f)
    require(not c.get('ortho') and abs(f[2])<.99999,'only nonvertical perspective')
    r=np.cross(f,[0.,0.,1.])
    r/=np.linalg.norm(r)
    angle=c.get('roll',0.)
    r=np.cos(angle)*r+np.sin(angle)*np.cross(r,f)
    up=np.cross(r,f)
    ox,oy=c.get('offset',(0.,0.))
    scale=36/(c['lens']*w)
    i,j=scale*r,-scale*up
    corner=f+(.5-w*(.5+ox))*i+(.5-h/2-w*oy)*j
    require(abs(np.dot(f,corner)-1.)<1e-9,'gate orientation')
    return np.array([eye,corner,i,j])


def xyz(basis,x,y,depth):
    eye,start,i,j=basis
    return eye+(start+np.outer(x,i)+np.outer(y,j))*depth[:,None]


def packed(a):
    ids,z,far,b=[a[k] for k in SAMPLE.names]
    near=min(float(z[ids!=0].min()),float(b[far!=0].min()) if far.any() else float('inf'))
    high=max(float(z.max()),float(b.max()))
    require(.055<near<=high<28610 and np.isfinite(high),(near,high))
    # Logarithmic forward depth gives bounded relative quantisation error.
    scale=max(float(np.log(high/near))/65534.,1e-12)
    def quant(d):
        val=np.log(np.maximum(d.astype('f8'),near)/near)/scale
        return np.where(d>0,1+np.rint(val),0).astype('<u2')
    first,back=quant(z),quant(b)
    raw=np.stack([ids,first,ids^far,first^back]).astype('<u2')
    # Horizontal differencing followed by low and high byte planes.
    delta=raw.copy()
    delta[:,:,1:]-=raw[:,:,:-1]
    buf=delta.view('u1').reshape(4,-1,2).transpose(0,2,1).tobytes()
    stream=zlib.compress(buf,6)
    require(zlib.decompress(stream)==buf,'corrupt lookup')
    peak=0.
    for depth,code in ((z,first),(b,back)):
        require(np.array_equal(depth==0,code==0),'quantised sky')
        mask=code>0
        if mask.any():
            recon=near*np.exp((code[mask].astype('f8')-1)*scale)
            diff=abs(recon-depth[mask])
            require(np.max(diff/depth[mask])<=scale*.501+1.e-9,'depth quantisation')
            peak=max(peak,float(np.max(diff)))
    # Two interfaces of one placement can be closer than the depth grid.
    # Report both counts, keeping the browser assertion byte-exact.
    different=(ids!=far)|(first!=back)
    original=(ids!=far)|(z!=b)
    require(not (different&~original).any(),'depth encoding creates spurious layers')
    return stream,dict(base_m=near,step=scale,far_m=high,quantisation_m=peak,
                       secondary=int(different.sum()),raw_secondary=int(original.sum()))


def to_local(p,t):
    x,y,z,angle,k=t
    c,s=np.cos(float(angle)),np.sin(float(angle))
    return (p-[x,y,z])@np.array([[c,-s,0.],[s,c,0.],[0.,0.,1.]])/k


def face_distance(pt,v,faces):
    """Point to actual source triangles, also testing finite edges.

    In this independent test the Embree IDs cannot be used for narrowing the
    face search. Use only the declared placement and its original arrays.
    """
    verts=v[faces]
    ok=(verts.min(1)<=pt+.02).all(1)&(verts.max(1)>=pt-.02).all(1)
    if not ok.any():return float('inf')
    tri=verts[ok].astype('f8')
    a,b,c,d=tri.transpose(1,0,2)
    a,b,c=np.vstack([a,a]),np.vstack([b,c]),np.vstack([c,d])
    def dot(u,w):return np.sum(u*w,axis=1)
    def edge(one,two):
        t=two-one
        f=dot(pt-one,t)/np.maximum(1.e-22,dot(t,t))
        return np.linalg.norm(pt-one-np.clip(f,0.,1.)[:,None]*t,axis=1)
    closest=np.minimum.reduce([edge(a,b),edge(b,c),edge(c,a)])
    n=np.cross(b-a,c-a)
    nn=dot(n,n)
    inside=(nn>1.e-23)&(dot(n,np.cross(b-a,pt-a))>=0)&(
            dot(n,np.cross(c-b,pt-b))>=0)&(dot(n,np.cross(a-c,pt-c))>=0)
    closest[inside]=abs(dot(n,pt-a)[inside])/np.sqrt(nn[inside])
    return float(closest.min())


def check(a,basis,rows,site,get):
    # Probe the raw rendered ID against the original triangles in another
    # implementation, including world poses, glass and repeated meshes.
    eye,origin,i,j=basis
    H,W=a.shape
    require(np.isfinite(a['z']).all() and np.isfinite(a['back']).all(),'invalid depth')
    require(((a['z']==0)==(a['id']==0)).all() and ((a['back']==0)==(a['see']==0)).all()
            and ((a['back']+.003>=a['z'])|(a['back']==0)).all(),'out of order')
    bounds=np.array([v['first'] for v in rows]+[1+site['summary']['instances']])
    rng=np.random.default_rng(147)
    proof=[]
    for n,(label,z) in enumerate((('id','z'),('see','back'))):
        require(int(a[label].max())<bounds[-1],'placement overflow')
        valid=(a[label]>0)
        if n:valid&=(a['id']!=a['see'])|(a['z']!=a['back'])
        pool=np.flatnonzero(valid)
        if not len(pool):continue
        points=rng.choice(pool,min(53,len(pool)),replace=False)
        y,x=np.divmod(points,W)
        chosen=a[label][y,x]
        idx=np.searchsorted(bounds,chosen,side='right')-1
        place=chosen-bounds[idx]
        d=a[z][y,x].astype('f8')
        world=xyz(basis,x,y,d)
        for part in np.unique(idx):
            pp=site['parts'][part]
            v,faces,_,poses=get(pp)
            for m in np.nonzero(part==idx)[0]:
                t=poses[place[m]]
                gap=face_distance(to_local(world[m],t),v,faces)*float(t[4])
                require(gap<.002+.000004*d[m],('check geometry',pp['key'],place[m],
                         int(x[m]),int(y[m]),gap))
                proof.append(dict(x=int(x[m]),y=int(y[m]),pass_id=n,
                                  placement=int(chosen[m]),key=pp['key'],source_index=int(place[m]),
                                  position=world[m].round(6).tolist(),face_gap_m=round(float(gap),8)))
    return proof


def tag_positions(a,rows,assets):
    """Find interior pixels of visible building silhouettes for illustrated keys."""
    from scipy.ndimage import distance_transform_edt,find_objects
    pieces=[k for k,v in assets.items() if not v.get('alternate_of')]
    number={k:n+1 for n,k in enumerate(pieces)}
    lookup=[0]
    for r in rows:
        start=0
        for end,owners in r['owners'] or [(r['count'],[])]:
            hits=[number[k] for k in owners if k in number]
            require(len(hits)<=1,('duplicate assembly',r))
            lookup.extend((hits or [0])*(end-start))
            start=end
    layer=np.array(lookup,'i4')[a['id']]
    result=[]
    for key,box in zip(pieces,find_objects(layer,max_label=len(pieces)),strict=True):
        if not box:continue
        mask=layer[box]==number[key]
        if mask.sum()<24:continue
        interior=distance_transform_edt(np.pad(mask,1))[1:-1,1:-1]
        y,x=np.unravel_index(interior.argmax(),interior.shape)
        result.append(dict(key=key,pixels=int(mask.sum()),radius=round(float(interior[y,x]),3),
                           x=int(x+box[1].start),y=int(y+box[0].start)))
    return sorted(result,key=lambda x:-x['pixels'])


def one(out,key,size,cam,a,rows,assets,site,get):
    w,h=size
    basis=gate(cam,w,h)
    stream,metrics=packed(a)
    with (out/(key+'.z')).open('xb') as f:f.write(stream)
    proof=check(a,basis,rows,site,get)
    require(len(proof)>=50,key)
    with (out/(key+'.json')).open('x') as f:
        json.dump(proof,f,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    entries=tag_positions(a,rows,assets)
    record=dict(**metrics,sha256=hashlib.sha256(stream).hexdigest(),bytes=len(stream),
                basis=basis.tolist(),width=w,height=h,visible=entries,
                covered=int((a['id']!=0).sum()),
                matches=len(proof),witnesses=digest(out/(key+'.json')),
                surface_gap_m=max(p['face_gap_m'] for p in proof))
    print(key,len(stream),len(entries),record['matches'],record['surface_gap_m'],flush=True)
    return record


def project(root,tool,out,only,threads):
    data,meta=verify_source(root)
    site,get=read_model(root/'site')
    assets=read(root/'blend/catalog.json')['bundles']
    rows=registry(site,assets)
    catalogue=SETS
    if 'horizon' in data['meta']:
        from daylight import groups,batches
        batches(data)
        catalogue=groups()
    choice={k:(b.width,b.height) for b in catalogue.values() for k in b.names()
            if not only or k in only}
    require(choice and (not only or len(only)==len(choice)),only)
    out.mkdir()
    prepare(root/'site',out/'layout.txt',site)
    result=dict(**meta,parts=rows,frames={})
    expected=[]
    for key,(w,h) in choice.items():
        c=site['cameras'][key]
        args=[w,h,*c['eye'],*c['target'],c['lens'],*c.get('offset',[0.,0.]),c.get('roll',0.)]
        expected.append(' '.join(map(str,args)))
    with (out/'angles.txt').open('x') as f:f.write('\n'.join(expected)+'\n')
    with (out/'angles.txt').open('rb') as f, (out/'rays.log').open('xb') as log:
        with subprocess.Popen([tool,root/'site/mesh.bin',out/'layout.txt',str(threads)],
                              stdin=f,stdout=subprocess.PIPE,stderr=log) as proc:
            for key,(w,h) in choice.items():
                buf=proc.stdout.read(w*h*SAMPLE.itemsize)
                require(len(buf)==w*h*SAMPLE.itemsize,('incomplete',key))
                a=np.frombuffer(buf,dtype=SAMPLE).reshape(h,w)
                result['frames'][key]=one(out,key,(w,h),data['cameras'][key],a,rows,assets,site,get)
            require(not proc.stdout.read(1) and not proc.wait(),'ray process')
    with (out/'index.json').open('x') as f:
        json.dump(result,f,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    print('total',sum(r['bytes'] for r in result['frames'].values()),'bytes')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('root','tool','out'):p.add_argument(k,type=Path)
    p.add_argument('--only',nargs='+')
    p.add_argument('-j',type=int,default=1,choices=range(1,5))
    args=p.parse_args()
    project(args.root,args.tool,args.out,args.only,args.j)
