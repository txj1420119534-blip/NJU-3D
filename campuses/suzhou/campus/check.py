"""Mesh validation plus geometric clearance probes on the real roof mesh."""
import argparse
from pathlib import Path
import sys,json,re
import numpy as np
from math import cos,sin,hypot
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry import read_model,rotate,AXIS,wing
from ridge import height,trail


def tri(f):
    return np.vstack((f[:,:3], f[f[:,2]!=f[:,3]][:,[0,2,3]]))


def apply(v,t):
    x,y,z,a,s=map(float,t)
    return (v*s) @ np.array([[cos(a),sin(a),0],[-sin(a),cos(a),0],[0,0,1]]) + [x,y,z]


def shaft(tris):
    """Return heights intersected by a vertical ray in the Nanyong frame."""
    lo,hi=tris.min(1),tris.max(1)
    # Only triangles near the possible roof path can cross probes.
    keep=(hi[:,0]>-10)&(lo[:,0]<1)&(hi[:,1]>-165)&(lo[:,1]<0)
    tris,lo,hi=tris[keep],lo[keep],hi[keep]
    def at(x,y):
        sel=(lo[:,0]<=x)&(hi[:,0]>=x)&(lo[:,1]<=y)&(hi[:,1]>=y)
        t=tris[sel];a=t[:,0]; b=t[:,1]-a; c=t[:,2]-a
        u=x-a[:,0];v=y-a[:,1]
        det=b[:,0]*c[:,1]-b[:,1]*c[:,0]
        det[np.abs(det)<1e-12]=np.nan
        r=(u*c[:,1]-v*c[:,0])/det
        s=(v*b[:,0]-u*b[:,1])/det
        z=a[:,2]+r*b[:,2]+s*c[:,2]
        return np.sort(z[(r>=-1e-6)&(s>=-1e-6)&(r+s<=1.000001)])
    return at


def roof_probe(primitives):
    vertical=shaft(np.concatenate(primitives))
    res=[];errors=[]
    for d in np.arange(4.04,164,.23):
        z=height(d)
        for side in (-.29,0,.29):
            x=trail(d)+side
            samples=vertical(x,-d)
            # 0.26 m envelope includes the nosing of each foreground step.
            steps=samples[np.abs(samples-z)<.26]
            if not len(steps):
                errors.append(('no support',x,d,z,list(samples[-6:])));continue
            ground=steps[-1]
            overhead=samples[samples>ground+.028]
            if len(overhead):
                headroom=overhead[0]-ground
                res.append((float(headroom),float(d),float(x)))
                if headroom<2.1:
                    errors.append(('obstruction',x,d,z,ground,list(overhead[:5])))
    if errors:
        print(len(errors),errors[:4],errors[-4:])
        raise ValueError('roof route has blocked probes')
    return dict(count=3*len(np.arange(4.04,164,.23)),min_clearance_d_x=min(res))


def check(model):
    data,read=read_model(model)
    assert data["frame"]["epsg"]==32651
    keys=set();boxes=[];triangles=0;local=[];cost=0
    for p in data['parts']:
        assert p["asset_id"] not in keys
        keys.add(p['asset_id'])
        assert re.fullmatch('suzhou_(bld|road|veg|terrain|prop)_[a-z0-9_]+_01',p['asset_id']),p
        v,f,ma,ins=read(p)
        assert np.isfinite(v).all() and np.isfinite(ins).all()
        assert int(f.max())<len(v) and int(ma.max())<len(data['materials'])
        assert (ins[:,4]>0).all()
        t=tri(f)
        assert len(t)==p['triangles']
        triangles+=len(t)*len(ins)
        cost+=v.nbytes+f.nbytes+ma.nbytes+ins.nbytes
        v0,v1,v2=(v[t[:,i]] for i in range(3))
        areas=np.linalg.norm(np.cross(v1-v0,v2-v0),axis=1)*.5
        if areas.min()<1.e-9:raise ValueError((p['key'],np.sum(areas<1.e-9),v[t[np.argmin(areas)]]))
        for a in ins:
            if p['group']=='01_nanyong':
                assert abs(a[3]-AXIS)<.000001 and abs(a[4]-1)<.000001
                local.append(v[t].astype(np.float64))
            if len(ins)<32:
                world=apply(v,a)
                boxes.extend([world.min(0),world.max(0)])
    assert triangles==data["summary"]["triangles"]
    assert cost==(model/'mesh.bin').stat().st_size
    for c in [*data['cameras'].values(),*data['route']]:
        assert np.linalg.norm(np.array(c['eye'])-c['target'])>.001 and c['lens']>0
    out=dict(summary=data["summary"],buffer_bytes=cost,
             major_bounds=[np.min(boxes,0).tolist(),np.max(boxes,0).tolist()])
    if local:
        assert len(data['meta']['courts'])==7
        assert data['meta']['sunken_seats']==500
        assert data['meta']['module_m']==18
        out['ridge']=roof_probe(local)
    print(json.dumps(out,ensure_ascii=False))
    return out


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path)
    ap.add_argument('--report',type=Path)
    args=ap.parse_args()
    result=check(args.model)
    if args.report:
        with args.report.open('x') as dst:
            json.dump(result,dst,ensure_ascii=False,indent=2)
