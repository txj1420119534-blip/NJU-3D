"""Independent check of the visible tyre patch over the actual road.
Evaluate all five 136° shutter samples and the midpoints of the four
linear Embree vertex intervals. Length is contact with the undeformed
tread at the chosen preload, not a tyre-pressure simulation.
"""
from pathlib import Path
import argparse,json,sys
import numpy as np
from scipy.spatial.transform import Rotation
sys.path.insert(0,str(Path(__file__).resolve().parent))
from rider6 import load_rig,sha
from bearing6 import Bearing


def sweep(keys):
    # Camera 540 has one preroll pose. At the last frame, extrapolate
    # the last interval rather than reading a key past the last pose.
    frames=keys[1:].astype('d')
    last=keys[:-1].astype('d')
    ahead=np.concatenate((keys[2:],last[-1:]))
    v=np.empty((len(frames),9,3,4))
    base=Rotation.from_matrix(frames[:,:,:3])
    for i in range(5):
        f=np.full(len(frames),abs(i-2)*17./180.)
        goal=last if i<2 else ahead
        if i>2:f[-1]*=-1.
        delta=Rotation.from_matrix(goal[:,:,:3])*base.inv()
        v[:,2*i,:,:3]=(Rotation.from_rotvec(delta.as_rotvec()*f[:,None])*base).as_matrix()
        v[:,2*i,:,3]=frames[:,:,3]+(goal[:,:,3]-frames[:,:,3])*f[:,None]
    v[:,4]=frames
    v[:,1::2]=(v[:,:-2:2]+v[:,2::2])*.5
    return v.reshape(-1,3,4)


def span(lengths):
    low,high=np.quantile(lengths,[0,1])
    return [round(float(x),6) for x in [low,np.median(lengths),high]]


def pressure(deck,wheel,keys,vertices,source):
    m=sweep(keys)
    centre=m[:,:,3]
    road,normal=deck.query(centre[:,:2])
    z=normal[:,2]
    # Minimise the distance of *all* tyre vertices to the tangent plane,
    # then check the actual height at each minimum. Also find both
    # intersections along the rolling line, on the evaluated triangles.
    slope=np.einsum('ij,ijk->ik',normal,m[:,:,:3])
    low=[]
    for start in range(0,len(m),64):
        low.extend((slope[start:start+64]@vertices.T).argmin(axis=1))
    pick=np.einsum('ijk,ik->ij',m[:,:,:3],vertices[low])+centre
    z0,_=deck.query(pick[:,:2])
    depth=1000*(z0-pick[:,2])
    error=(vertices[low]*slope).sum(axis=1)+(centre[:,2]-road)*z
    radius=np.linalg.norm(vertices[:,[0,2]],axis=1)
    line=vertices[(radius>.33099)&(abs(vertices[:,1])<.000001)]
    if len(line) not in (60,240) or abs(radius.max()-.331)>.000001:
        raise ValueError('Rolling line')
    line=line[np.argsort(np.arctan2(line[:,2],line[:,0]))]
    # Only check the short arc near the ground against the actual mesh.
    dot=slope@line.T
    half=int(np.ceil(len(line)*.09))
    angles=(np.argmin(dot,axis=1)[:,None]+np.arange(-half,half+1))%len(line)
    pts=np.einsum('ijk,ilk->ilj',m[:,:,:3],line[angles])+centre[:,None]
    bottom,_=deck.query(pts[:,:,:2].reshape(-1,2))
    gap=pts[:,:,2]-bottom.reshape(pts.shape[:2])
    i,j=np.nonzero(np.diff(gap<=0,axis=1))
    if not np.array_equal(np.bincount(i,minlength=len(m)),np.full(len(m),2)):
        raise ValueError(('Missing contact arc',wheel))
    f=gap[i,j]/(gap[i,j]-gap[i,j+1])
    hit=pts[i,j]+(pts[i,j+1]-pts[i,j])*f[:,None]
    ref,_=deck.query(hit[:,:2])
    lengths=1000*np.linalg.norm(hit[1::2]-hit[0::2],axis=1)
    if not source and (depth.min()<.4 or depth.max()>2.31 or lengths.max()>82 or lengths.min()<29):
        raise ValueError((wheel,span(depth),span(lengths)))
    touch=depth.reshape(-1,9)
    return dict(samples=len(m),points_per_ring=len(line),depth_mm=span(depth),length_mm=span(lengths),
                f120_depth_mm=float(touch[36,4]),f120_length_mm=float(lengths[36*9+4]),
                tangent_difference_mm=float(1000*np.max(abs(error/z+depth*.001))),
                edge_interpolation_mm=float(1000*np.max(abs(ref-hit[:,2]))),
                shutter_travel_mm=float(np.max(np.ptp(touch,axis=1))))


def run(o):
    r=json.loads(o.route.read_text())
    meta,v,b,t,c,p=load_rig(o.rider)
    if (meta['route']!=sha(o.route) or meta['rider']!=sha(o.rider) or
        p.shape!=(331,121,3,4) or r['frames']!=list(range(539,870)) or
        meta['parts'][1:3]!=['rear','front'] or 'pivots' not in meta['drive']):
        raise ValueError('Require the 121 joint axle-centred kit')
    stage=sha(o.stage/'survey.geo')
    if o.control:
        if r.get('bearing'):raise ValueError('Use the terrain-only control')
    elif r['bearing']['geometry']!=stage or r['bearing']['index']!=sha(o.stage/'survey.parts.json'):
        raise ValueError('Route and stage differ')
    deck=Bearing(o.stage,np.vstack((r['front'],r['rear'])))
    report=dict(route=meta['route'],rider=meta['rider'],stage=stage,shutter=136,
                control=o.control,order=['min','median','max'])
    for i,tag in enumerate(('rear','front'),1):
        report[tag]=pressure(deck,tag,p[:,i],v[b==i].astype('d'),o.control)
        print(tag,report[tag],flush=True)
    with o.out.open('x',encoding='ascii') as f:json.dump(report,f,indent=2,allow_nan=False)


if __name__=='__main__':
    opt=argparse.ArgumentParser(description=__doc__)
    for key in ['stage','route','rider','out']:opt.add_argument(key,type=Path)
    opt.add_argument('--control',action='store_true',help='Report the old road mesh discrepancy')
    run(opt.parse_args())
