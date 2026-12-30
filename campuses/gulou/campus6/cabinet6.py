"""Build the geometry for a museum insert, in metres at the chosen glass case.

Read the same world-coordinate transforms as the campus camera. Keep one
wing of the second-floor set, the lobby side and nearby floor slabs, and
replace only its small diagram in one case. The new object is a fictional
architectural maquette with the original roof tiling. A reduced vine
variant carries the actual positions of selected ivy fans.
"""
import argparse,json,hashlib,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry6 import Stage

# Coordinate system of the drawing in campus2/museum.py and exhibits6.py.
PIVOT=np.array([17.392+.324,-3.08-.060,4.405+1.059])
FLIP=np.diag([-1.,-1.,1.])
CENTRE=np.array([0.,.024,.023])
RATIO=200.
SITES=[412,413,414,415,416,417,420,445,446,466,467,468]
PARTS={
    'tower':[*range(545,576)],
    'roof':[*range(578,624)],
    'porch':[*range(659,682),683,687,690,691,692],
    'wings':[*range(693,821)]
}

def shape(v,t,k):
    used,ids=np.unique(t.reshape(-1),return_inverse=True)
    return v[used],ids.reshape(-1,3),k


def foliage(s,rot):
    # The original source emits independent 20- or 28-triangle fans around a
    # protruding centre. Keep a continuous rim for every selected leaf.
    for j in (531,533,535,532,534,536):
        v,t,k=s.geo[j]
        i,=s.users[j]
        m=s.instances[i]
        pos=(v@(m[:,:3].T@rot)+m[:,3]@rot)/RATIO+CENTRE
        if j%2:
            yield pos,t,k
            continue
        rng=np.random.default_rng(193600+j)
        r=20 if j==534 else 28
        ids=t.reshape(-1,r,3)
        n=len(ids)
        if (len(v)!=(r+1)*n or not np.array_equal(ids[:,0,0],np.arange(n)*(r+1))
             or np.any(ids[:,:,0]!=ids[:,0,0,None]) or np.ptp(k.reshape(n,r),1).max()!=0):
            raise ValueError('Missing fan')
        chosen=np.flatnonzero(rng.random(n)<(.716 if j==536 else .351))
        spokes=np.r_[0,1+np.arange(8)*r//8]
        a=pos.reshape(n,r+1,3)[chosen][:,spokes]
        a[:,1:]=a[:,:1]+(a[:,1:]-a[:,:1])*(1.294 if j==536 else 1.42)
        t=np.array([[0,(i+1)%8+1,i+1] for i in range(8)])
        yield a.reshape(-1,3),(t+np.arange(len(chosen))[:,None,None]*9).reshape(-1,3),np.repeat(k[r*chosen],8)


def stage(o):
    # Read the file once in storage order before mapping its disjoint parts.
    with (o.stage/'survey.geo').open('rb') as f:
        source=hashlib.file_digest(f,'sha256').hexdigest()
    s=Stage(o.stage)
    if (s.parts[589]['name']!='TowerRoof_S_red' or s.parts[466]['name']!='gulou_bld_museum_collection_06'
        or s.objects[2448][2]!=446 or s.objects[3273][2]!=589):
        raise ValueError('Use the approved stage and casting')
    e=s.instances[2448]
    frame=np.column_stack([e[:,:3]@FLIP,(e[:,:3]@FLIP)@PIVOT+e[:,3]])
    rot=s.instances[3273,:,:3]
    if abs(np.linalg.det(rot)-1.)>1.e-5 or abs(np.linalg.det(frame[:,:3])-1.)>1.e-5:
        raise ValueError('Nonrigid stage')
    records={}
    arr={}
    palette=set()
    def emit(tag,v,t,k):
        arr[tag+'v']=np.asarray(v,'<f4')
        arr[tag+'t']=np.asarray(t,'<i4')
        arr[tag+'m']=np.asarray(k,'<i4')
        palette.update(np.unique(k).astype(int).tolist())
        lo=v.min(0).tolist()
        hi=v.max(0).tolist()
        records[tag]=dict(vertices=len(v),triangles=len(t),low=lo,high=hi)
        print(tag,len(v),len(t),np.round(lo,5),np.round(hi,5),flush=True)
    def join(rows):
        v,t,k=zip(*rows)
        off=np.cumsum([0]+[len(x) for x in v[:-1]])
        return np.concatenate(v),np.concatenate([q+i for q,i in zip(t,off)]),np.concatenate(k)

    walls=[]
    old={}
    for j in SITES:
        i,=s.users[j]
        if not np.allclose(e,s.instances[i],atol=.000005,rtol=0):raise ValueError('Museum placement')
        v,t,k=s.geo[j]
        p=v@FLIP-PIVOT
        p0=p[t].mean(1)
        # Drop the opposite gallery and only objects reliably outside the chosen set.
        keep=(p0[:,0]+PIVOT[0]>-6.)&(p0[:,2]+PIVOT[2]>3.5)
        if j==466:
            good=(np.abs(p0)<[.163,.068,.231]).all(axis=1)&(p0[:,2]>-.00002)
            old={str(i):int((good&(k==i)).sum()) for i in np.unique(k[good])}
            if old!={'580':12,'581':60,'607':120,'614':60}:raise ValueError(('Original case model',old))
            keep &= ~good
        if j==446:
            glass=p[t[(k==548)&(np.abs(p0)<[2.6,1.,.34]).all(1)]].reshape(-1,3)
            lid=glass[glass[:,2]>.25]
            front=glass[glass[:,1]<-.429]
            sides=sorted(set(np.round(front[:,1],5)))
            print('glass',len(glass),lid.min(0),sides)
            if abs(lid[:,2].min()-.2605)>.00001:raise ValueError('Glass ceiling')
            marks=p[t[(k==550)&(np.abs(p0)<[.166,.168,.019]).all(1)]].reshape(-1,3)
            foot=float(marks[:,2].max())
            if abs(foot+.0015)>1.e-5:raise ValueError('Pedestal')
        if keep.any():
            root='case' if j==446 else 'gallery' if j==466 else ''
            if root:emit(root,*shape(p,t[keep],k[keep]))
            else:walls.append(shape(p,t[keep],k[keep]))
    emit('shell',*join(walls))

    for tag,ids in PARTS.items():
        rows=[]
        for j in ids:
            v,t,k=s.geo[j]
            for i in s.users[j]:
                if s.objects[i][0]!='gulou_bld_north_02':raise ValueError('Mix of buildings')
                # North Hall's origin is the origin of the campus grid.
                a=s.instances[i]
                pt=(v@(a[:,:3].T@rot)+a[:,3]@rot)/RATIO+CENTRE
                rows.append((pt,t,k))
        emit(tag,*join(rows))
    if o.ivy:emit('ivy',*join(list(foliage(s,rot))))
    bound=np.array([[r['low'],r['high']] for tag,r in records.items() if tag in PARTS])
    lo=bound[:,0].min(0)
    hi=bound[:,1].max(0)
    top=float(hi[2]-CENTRE[2])
    if (abs(top-32.225/RATIO)>.000002 or abs(hi[0]-.175)>.000002 or abs(lo[0]+.175)>.000002 or
        lo[1]<-.105 or hi[1]>.115 or lo[2]<.0227 or hi[2]>.19):
        raise ValueError(('Unexpected scale',lo,hi))
    meta=dict(stage=source,version='cabinet-06',ratio=RATIO,museum_to_case=PIVOT.tolist(),
              local_to_enu=frame.tolist(),north_to_case=CENTRE.tolist(),heights={
                 'roof_from_grade':top,'lid':float(lid[:,2].min()),'feet':foot,'roof_to_lid':float(lid[:,2].min()-hi[2])},
              replaced=old,meshes=records,swatches={str(k):s.palette[k] for k in sorted(palette)})
    if o.dest.with_suffix('.json').exists():raise FileExistsError(o.dest)
    with o.dest.open('xb') as f:np.savez(f,**arr)
    with o.dest.open('rb') as f:meta['sha256']=hashlib.file_digest(f,'sha256').hexdigest()
    with o.dest.with_suffix('.json').open('x') as f:json.dump(meta,f,ensure_ascii=False,indent=2,allow_nan=False)
    print('Cabinet',o.dest.stat().st_size,meta['sha256'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ['stage','dest']:p.add_argument(key,type=Path)
    p.add_argument('--ivy',action='store_true')
    stage(p.parse_args())
