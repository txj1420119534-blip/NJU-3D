"""Compare the real campus vertices with a different camera in a linked Cycles set.

Outdoor: original instance matrices, camera.txt, 36 x 27 mm.
Museum: stored float32 miniature buffers, position, quaternion and focal
length read back by Blender. Do not project a synthetic test cube alone.
"""
from pathlib import Path
import sys,argparse
import numpy as np
from scipy.spatial.transform import Rotation
sys.path.insert(0,str(Path(__file__).resolve().parent))
from travelling6 import optical,digest
from geometry6 import Stage
from cabinet6 import PARTS,RATIO,CENTRE
from edit6 import rd
from develop6 import store


def project(points,eye,axes,lens):
    xyz=(points.astype(float)-eye)@axes
    z=xyz[:,2]
    if z.min()<.001:raise ValueError('Behind the film plane')
    return xyz[:,:2]*(lens/z[:,None])*np.array([1920./36,-1440./27.])


def align(o):
    rec=rd(o.take)
    model=rd(o.wing.with_suffix('.json'))
    if (digest(o.wing)!=model['sha256'] or digest(o.stage/'survey.geo')!=model['stage']
        or rec['matched']!=12 or not rec['sha256'] or len(rec['path'])!=156
        or digest(o.camera)!=rd(o.camera.with_name('edit.json'))['hash']):
        raise ValueError('Source changed')
    shots=np.loadtxt(o.camera)
    if shots.shape!=(240,16):raise ValueError('First camera')
    maps=[]
    eyes=[]
    for k,r in enumerate(rec['path']):
        if r['frame']!=229+k:raise ValueError('Time')
        eyes.append(r['eye'])
        if k>=12:continue
        # Blender local forward is -Z. JSON contains WXYZ.
        rot=Rotation.from_quat(np.roll(r['orientation'],-1)).as_matrix()
        rot[:,2]*=-1.
        row=shots[228+k]
        eye,side,gaze,up=optical(row)
        full=(eye,np.stack((side,up,gaze),axis=1),row[5])
        small=(np.asarray(r['eye']),rot,r['lens'])
        maps.append((full,small))
    lo=np.min(eyes,0)
    hi=np.max(eyes,0)
    # Bounds include the linearly interpolated poses between all frame centres.
    report={}
    s=Stage(o.stage)
    with np.load(o.wing,allow_pickle=False) as data:
        for key in model['meshes']:
            xyz=data[key+'v']
            idx=data[key+'t']
            gap=1.e6
            for i in range(0,len(idx),24000):
                v=xyz[idx[i:i+24000]]
                sep=np.maximum(0.,np.maximum(lo-v.max(axis=1),v.min(axis=1)-hi))
                gap=min(gap,float(np.linalg.norm(sep,axis=1).min()))
            section=report[key]=dict(triangles=len(idx),vertices=len(xyz),lower_bound_mm=gap*1000.)
            if gap<.02:raise ValueError((key,'Too close',gap))
            if key not in PARTS:continue
            tn=vn=0
            measured=pos=0.
            visible=np.zeros(12,dtype=int)
            peaks=np.zeros(12)
            for j in PARTS[key]:
                v,t,_=s.geo[j]
                for i in s.users[j]:
                    m=s.instances[i]
                    placed=v@m[:,:3].T+m[:,3]
                    mini=xyz[vn:vn+len(v)]
                    if not np.array_equal(idx[tn:tn+len(t)]-vn,t):
                        raise ValueError(('Topology',key,j,i))
                    # Source-space reconstruction also includes parts that
                    # lie outside one or both camera gates.
                    recovered=((mini-CENTRE)*RATIO)@s.instances[3273,:,:3].T
                    pos=max(pos,float(np.max(np.abs(recovered-placed))))
                    for n,(full,small) in enumerate(maps):
                        px=project(placed,*full)
                        uv=project(mini,*small)
                        in_gate=(np.abs(px)<[960.,720.]).all(axis=1)
                        visible[n]+=np.count_nonzero(in_gate)
                        diff=np.linalg.norm(px-uv,axis=1)
                        measured=max(measured,float(np.max(diff)))
                        if np.any(in_gate):peaks[n]=max(peaks[n],np.max(diff[in_gate]))
                    tn+=len(t)
                    vn+=len(v)
            if (tn!=len(idx) or vn!=len(xyz) or pos>.0001 or measured>.02
                    or not np.isfinite(pos+measured)):
                raise ValueError((key,'Coverage',tn,vn,measured,pos))
            section.update(peak_world_mm=pos*1000.,peak_screen_px=measured,
                           in_frame=visible.tolist(),in_frame_px=peaks.tolist())
    items=[report[k] for k in PARTS]
    result=dict(model=model['sha256'],geometry=model['stage'],camera=digest(o.camera),
        rig=rec['sha256'],readback=digest(o.take),bounds=[lo.tolist(),hi.tolist()],
        gate=[1920,1440],first=228,frames=12,vertices=sum(p['vertices'] for p in items),
        triangles=sum(p['triangles'] for p in items),comparisons=sum(p['vertices'] for p in items)*12,
        in_frame=sum(sum(p['in_frame']) for p in items),in_frame_px=max(max(p['in_frame_px']) for p in items),
        peak_screen_px=max(p['peak_screen_px'] for p in items),peak_world_mm=max(p['peak_world_mm'] for p in items),
        lower_bound_mm=min(p['lower_bound_mm'] for p in report.values()),sections=report)
    if result['in_frame']<10000:raise ValueError('No anchor')
    store(o.dest,result)
    print({k:v for k,v in result.items() if k not in ['model','geometry','camera','rig','readback','sections','bounds']})


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['stage','wing','camera','take','dest']:p.add_argument(k,type=Path)
    align(p.parse_args())
