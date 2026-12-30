"""Independently probe tread, terrain and low branches along the south trail."""
from math import cos,sin
from pathlib import Path
import sys
import numpy as np
from scipy.spatial import cKDTree

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from geometry import read_model,wing
from check import shaft,tri,wing_mesh
from photogates import command
from trail_frame import paths


def clearance(meta,get,S,prefix='leaf_'):
    """Upward samples from the actual walk. Search each tree in its own frame."""
    P=np.array([wing(*p) for p in S[:,:2]])
    K=cKDTree(P)
    low=np.full(len(P),np.inf)
    near=0
    instances=[]
    for part in meta['parts']:
        key=part['key']
        if not key.startswith(prefix):continue
        v,f,_,poses=get(part)
        radius=np.linalg.norm(v[:,:2],axis=1).max()
        rays=K.query_ball_point(poses[:,:2],radius*poses[:,4])
        top=v[tri(f)]
        tests=shaft(top,(-radius,-radius,radius,radius))
        for i,(ids,(x,y,z,a,k)) in enumerate(zip(rays,poses)):
            if not len(ids):continue
            near+=1
            Q=(P[ids]-[x,y])@np.array([[cos(a),-sin(a)],[sin(a),cos(a)]])/k
            count=0
            for j,xy in zip(ids,Q):
                d=tests(*xy)*k+z-S[j,2]
                h=d[d>.015].min(initial=np.inf)
                if h<2.1:count+=1
                low[j]=min(low[j],h)
            if count:instances.append([key,i,count])
    return dict(near=near,count=len(P),min_m=float(low.min()) if np.isfinite(low).any() else None,
                hits=int((low<2.1).sum()),
                instances=instances)


def run(model,out=None,tool=None,spp=6):
    meta,get=read_model(model)
    parts={p['key']:p for p in meta['parts']}
    def subset(names):
        sets=[]
        for k in names:
            v,f,_=wing_mesh(get(parts[k]))
            sets.append(v[tri(f)])
        return shaft(np.vstack(sets),(-494.,-370.,-94.,-197.))
    ground=subset(['ground','zhuangli'])
    trail=subset(['link_n_lake','wood_treads','wood_guard'])
    site=meta['meta']['south_hill']
    S=np.array(site['spine'])[:,:2]
    V=np.gradient(S,axis=0)
    N=V[:,::-1]*[-1,1]/np.linalg.norm(V,axis=1)[:,None]
    def station(t,d):
        j=int(t)
        return (S[j]+d*N[j])*(1-t+j)+(S[j+1]+d*N[j+1])*(t-j)
    err=[]
    above=[]
    rises=[]
    goings=[]
    landings=[]
    for info in site['steps']:
        a,n,b=info['start'],info['count'],info['end']
        r=info['rise']
        rises.extend([r]*n)
        for i in range(n+1):
            first=a+info['going']*i
            last=a+info['going']*(i+1) if i<n else b
            h=info['z']+r*min(n,i+1)
            group=goings if i<n else landings
            group.append(min(np.linalg.norm(station(last,k)-station(first,k)) for k in (-1.06,1.06)))
            for d in np.linspace(-.971,.971,7):
                for x in (.24,.91):
                    p=station(first*(1-x)+last*x,d)
                    z=trail(*p)
                    assert len(z),(i,d,x)
                    err.append(abs(z[-1]-h))
                    above.append(z[-1]-ground(*p)[-1])
    assert min(goings)>.3 and max(rises)<=.17
    assert max(err)<.002 and min(above)>.01
    probes=[]
    for t in np.arange(0.,len(S)-1,.25):
        for d in (-.84,-.42,0,.42,.84):
            p=station(t+.121,d)
            h=trail(*p)
            assert len(h),(t,d,p)
            probes.append([*p,h[-1]])
    foliage=clearance(meta,get,np.array(probes))
    bushes=clearance(meta,get,np.array(probes),'shrub_')
    if 'crown' in site:assert foliage['hits']==0,foliage
    if 'understorey' in site:assert bushes['hits']==0,bushes
    a,b=paths()
    delta=np.linalg.norm(a-b,axis=1)
    result=dict(controls=len(a),rms_xy=float(np.sqrt((delta**2).mean())),
                rms_interior=float(np.sqrt((delta[1:-1]**2).mean())),
                peak_delta=float(delta.max()),steps=len(rises),platforms=len(landings),
                height_m=sum(rises),rise_m=[min(rises),max(rises)],
                shortest_going_m=min(goings),shortest_landing_m=min(landings),
                probes=len(err),min_above_m=min(above),height_error_m=max(err),clearance=foliage,
                understorey=bushes)
    print('trail',result['steps'],result['height_m'],result['height_error_m'],'trees',foliage['hits'])
    return result


if __name__=='__main__':command(run)
