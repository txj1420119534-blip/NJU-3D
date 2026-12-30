"""Retest the four coplanar joins found while shooting the museum inserts.

Use every camera in the two shots, including those where a join is off
screen or behind a return. Target points and all lengths are expressed in
the local frame of the former library. No rendered depth image required.
"""
from pathlib import Path
import argparse,sys,json
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry6 import Stage
from develop6 import digest,museum


def hits(triangles,eye,points):
    # Vectorised Moller-Trumbore in metres. The parameter along each ray is
    # exactly 1.0 at the OLD shared surface.
    p=triangles[:,0]
    u=triangles[:,1]-p
    v=triangles[:,2]-p
    result=[]
    for pt in points:
        d=pt-eye
        h=np.cross(d[:,None],v)
        det=np.einsum('ij,kij->ki',u,h)
        div=np.where(abs(det)>1.e-13,det,1.)
        t=eye[:,None]-p
        a=np.einsum('kij,kij->ki',t,h)/div
        q=np.cross(t,u)
        b=np.einsum('kj,kij->ki',d,q)/div
        z=np.einsum('ij,kij->ki',v,q)/div
        ok=(abs(det)>1.e-13)&(a>=-1.e-9)&(b>=-1.e-9)&(a+b<1.+1.e-9)&(z>0.)
        result.append((1.-np.where(ok,z,np.inf).min(axis=1))*np.linalg.norm(d,axis=1))
    return np.array(result)


def run(o):
    a=Stage(o.stage)
    b=Stage(o.layer)
    meta=json.loads((o.layer/'brass.json').read_text())
    tag=museum(o.layer,digest(o.stage/'survey.geo'),digest(o.take/'camera.txt'))
    ref=np.array(meta['ref'])
    r=np.loadtxt(o.take/'camera.txt')[1164:1326]
    if r.shape!=(162,16) or set(r[:,-1])!={11,12}:raise ValueError('Cut range')
    pos=(r[:,:3]-ref[:,3])@ref[:,:3]
    proof=dict(layer=tag,poses=len(pos),probes=0,tests=[])
    def sample(part,target,baseline,label):
        key,=[k for k,(name,_,_) in enumerate(b.objects) if name=='Museum | '+part]
        p,t,m=b.geo[b.ids[key]]
        q=p[t].astype(float)
        if not np.allclose(ref,b.instances[key]):raise ValueError('Reference')
        if 'stop' in part:
            q=q[q[:,:,1].min(1)>11.77]
        if not len(q):raise ValueError('Empty surface')
        points=np.asarray(target)
        # Ensure that, in the original, at least two sets of triangles
        # at this joint contain the selected point on the same plane.
        for i,slot in baseline:
            if not np.allclose(ref,a.instances[i]):raise ValueError(i)
            v,f,s=a.geo[a.ids[i]]
            q0=v[f[s==slot]].astype(float)
            flat=2 if label=='step' else 1
            near=np.max(abs(q0[:,:,flat]-points[0,flat]),axis=1)<.000012
            z=hits(q0[near],pos[:1],points)
            if not np.isfinite(z).all() or abs(z).max()>.00009:raise ValueError((label,i,slot,z.tolist()))
        # If multiple trims cover the point, test the one nearest the lens.
        clearance=hits(q,pos,points)
        if not np.isfinite(clearance).all() or clearance.min()<.0019:
            raise ValueError((part,label,float(clearance.min()),np.argmin(clearance)))
        proof['probes']+=clearance.size
        proof['tests'].append(dict(component=part,seam=label,baseline=baseline,positions=target,
               min_mm=float(clearance.min()*1000),max_mm=float(clearance.max()*1000)))
    for k,side in [(1,'Left'),(-1,'Right')]:
        sample(side+' end stop',[[x*k,11.771,z] for z in (1.635,1.911,2.627,3.023)
                                  for x in (1.001,1.018,1.031)],[(2426,498),(2426,521)],'pane')
    sample('Threshold and drip edge',[[x,10.54,.54] for x in (-.91,-.774,-.624,-.426,-.14,.12,.488,.652,.81,.904)],
           [(2419,504),(2426,503)],'step')
    for k in (1,-1):
        sample('Threshold and drip edge',[[k*x,11.3945,1.53659] for x in (1.8,2.,2.2,2.4,2.54,2.651)],
               [(2460,571),(2465,587)],'course')
    with o.file.open('x') as f:json.dump(proof,f,allow_nan=False,indent=2)
    print('Seam probes',proof['probes'],'least separation in mm',min(x['min_mm'] for x in proof['tests']))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for k in ('stage','layer','take','file'):cli.add_argument(k,type=Path)
    run(cli.parse_args())
