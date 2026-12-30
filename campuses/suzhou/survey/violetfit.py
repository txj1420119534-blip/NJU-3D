"""Short baseline behind the west wing. Relative estimates only.
Fit the camera motion using surrounding buildings. Reproject the V124
observations onto known-height planes before tracking their displacements.
"""
import sys
import json
from pathlib import Path
from math import sin,cos,radians
import numpy as np
from scipy.optimize import least_squares
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from civic import OFFICE,PODIUM
from hall_frame import FLIGHTS
from forumfit import project
from violet_frame import pos
from photogates import command

DATA=json.loads((HERE/'violet-obs.json').read_text())
_,_,size,gate=FLIGHTS[0]
CAM=np.array([*gate,0.],float)
CAM[5:8]*=3840/size[0]


def image(p,points):
    return project(p[:8],np.atleast_2d(points)-[0.,0.,PODIUM],roll=p[8])


def inverse(pixels,z):
    x,y,h,a,b,f,u,v=CAM[:8]
    a,b=map(radians,(a,b))
    right=np.array([sin(a),-cos(a),0.])
    look=np.array([cos(a)*cos(b),sin(a)*cos(b),sin(b)])
    up=np.cross(right,look)
    r=look+((np.atleast_2d(pixels)-[u,v])/f)@np.array([right,-up])
    return [x,y,h+PODIUM]+r*((z-PODIUM-h)/r[:,2])[:,None]


def good(q):
    return q['reverse']<=.35 and q['window']<=1.3


def relative(rows=None,scale=1.):
    fit=[m for m in (DATA['controls'] if rows is None else rows) if good(m)]
    pts=inverse([m['uv'] for m in fit],np.array([m['xyz'][2]+PODIUM for m in fit]))
    obs=np.array([m['ref'] for m in fit])
    sigma=np.array([84.,84.,42.,6.,4.,2047.,13.,13.,.005])*scale
    initial=CAM.copy()
    initial[5]*=.892
    def score(p):
        return np.r_[(p-initial)/sigma,(image(p,pts)-obs).ravel()/1.54]
    sol=least_squares(score,initial,loss='soft_l1',f_scale=1.4)
    assert sol.success
    return sol.x,image(sol.x,pts)-obs


def triangulate(alt):
    m=DATA['garden']
    p=np.array([q['uv'] for q in m])
    other=np.array([q['ref'] for q in m])
    z=np.array([q['z'] for q in m])
    ray0=inverse(p,z)
    v=image(alt,inverse(p,z+1))-image(alt,ray0)
    residual=other-image(alt,ray0)
    parallax=np.linalg.norm(v,axis=1)
    h0=z+np.sum(residual*v,axis=1)/np.maximum(1.e-9,parallax**2)
    return np.c_[ray0,residual,parallax,h0]


def fit_hall(scale=1.):
    """Separate long roof and gable ends. Keep the NW corner independent."""
    from violet_frame import roof_marks
    names=['house_W','house_E','house_SW','house_SE','house_NW']
    a={q['name']:q['uv'] for q in DATA['garden']}
    v=np.array([a[k] for k in names])
    guess=np.array([-31.32,42.49,.36,11.2,11.56,9.7,5.69,1.16])
    size=np.array([2.19,2.35,.072,1.867,1.738,1.691,.921,.327])
    def diff(x):
        return image(CAM,roof_marks(x))-v
    def loss(x):
        return np.r_[(x-guess)/size/scale,diff(x)[:-1].ravel()/7.4]
    a=least_squares(loss,guess)
    return a.x,diff(a.x)


def rms(d):
    return float(np.sqrt(np.mean(np.sum(d*d,axis=1))))


def candidates():
    from violet_frame import DOOR,XW,HALL,roof_marks,TOWER,RIDGE
    points={
        'gate_N':('violet',(XW-.356,DOOR+6.204,6.176)),
        'gate_S':('violet',(XW-.356,DOOR-6.204,6.176)),
        'lintel_N':('violet',(XW-.31,DOOR+3.167,3.935)),
        'lintel_S':('violet',(XW-.31,DOOR-3.167,3.935)),
        'foot_N':('violet',(XW-.31,DOOR+3.167,.04)),
        'high_N':('violet',(XW-.306,38.61,4.237)),
        'high_S':('violet',(XW-.306,29.347,4.237)),
        'wall_N':('violet',(XW-.306,42.42,3.342)),
        'apex':('violet_pavilion',(*TOWER[:2],RIDGE)),
        'cap_W':('violet_screen',(-7.187,58.197,4.374)),
        'cap_E':('violet_screen',(9.98,59.693,4.386))}
    controls=['house_W','house_E','house_SW','house_SE','house_NW']
    for k,q in zip(controls,roof_marks(HALL)):points[k]=('violet_tiles',q)
    return points


def bearings(meta,streams,points,keys):
    from visibility import hits
    import violet_frame as V
    obs={q['name']:q for q in DATA['garden']}
    out={}
    for camera,key,name in [(CAM,'uv','V124'),(V.CAM_123,'ref','V123.32')]:
        eye=pos(*camera[:2],camera[2]+PODIUM)
        targets=[pos(*v) for v in points]
        seen=hits(meta,streams,eye,targets,pad=.26)
        errors=image(camera,points)-np.array([obs[k][key] for k in keys])
        hall=np.array([k.startswith('house_') and k!='house_NW' for k in keys])
        held=np.array([k=='house_NW' for k in keys])
        out[name]=dict(hall_rms=rms(errors[hall]),last_corner_px=rms(errors[held]),
                       other_rms=rms(errors[~(hall|held)]),
                       blocked=[k for k,r in zip(keys,seen) if r['blocked']],
                       marks={k:dict(residual_px=t.tolist(),**r)
                              for k,t,r in zip(keys,errors,seen)})
    # Different cut and angle. Predict concealment without assigning
    # feature matches to unresolved areas of the aerial photograph.
    cam=np.r_[FLIGHTS[1][-1],0.]
    seen=hits(meta,streams,pos(*cam[:2],cam[2]+PODIUM),targets,pad=.26)
    out['V125']={k:dict(uv=p.tolist(),**r)
                 for k,p,r in zip(keys,image(cam,points)*2.,seen)}
    return out


def barge(mesh):
    """Probe the tile mesh above the top edge of each side infill panel."""
    from check import shaft,tri
    from geometry import COLOR
    v,f,m,poses=mesh
    v=v.astype(float)
    roof=v[tri(f[m==COLOR['tile']])]
    hit=shaft(roof,(-9.,-8.,9.,8.))
    gaps=[]
    for q in v[f[m==COLOR['base']]]:
        if q[:,2].min()<2.5:continue
        a,b=q[q[:,2].argsort()[-2:]]
        for t in np.linspace(.0001,.9999,max(4,round(np.linalg.norm(b-a)/.083))):
            X,Y,H=a+t*(b-a)
            layer=hit(X,Y)
            if not len(layer):raise ValueError(('missing tile cover',X,Y,H))
            gaps.append(layer.max()-H)
    return dict(count=len(gaps),top_min_m=float(min(gaps)),top_max_m=float(max(gaps)),
                above_tiles=sum(bool(d<0) for d in gaps))


def apron(meta,read):
    from violet_frame import HALL,ORIGIN,step
    from check import apply,tri,shaft
    from geometry import GRID,rotate
    from scipy.spatial import cKDTree
    from trailcheck import clearance
    sys.path.insert(0,str(HERE.parent/'web'))
    from violetwalk import patterns
    parts={j['key']:j for j in meta['parts']}
    cache={}
    for k,p in parts.items():
        if k.startswith('violet') or k in ('link_admin','office_return','administration'):
            v,f,m,t=read(p)
            a=apply(v,t[0])
            above=np.c_[np.stack(rotate(*(a[:,:2]-ORIGIN).T,-GRID),axis=1),a[:,2]]
            cache[k]=(above,above[tri(f)])
    pts=[]
    keys=[]
    errors=[]
    for key,(m,point) in candidates().items():
        err,j=cKDTree(cache[m][0]).query(point)
        errors.append(err)
        keys.append(key)
        pts.append(cache[m][0][j])
    check=bearings(meta,read,pts,keys)
    check['gable']={k:barge(read(parts[k])) for k in ('violet_tiles','violet_return_1','violet_return_2')}
    check['max_vertex_delta_m']=float(max(errors))
    mesh=np.concatenate([q[1] for q in cache.values()])
    ray=shaft(mesh,(-76.,-3.,17.,84.))
    samples=[]
    gaps=[]
    head=99.
    probes=[]
    offsets=[]
    cases=patterns()
    for name,path in cases.items():
        for a,b in zip(path,path[1:]):
            d=np.subtract(b,a)
            n=np.hypot(*d[:2])
            normal=np.array([-d[1],d[0],0.])/n
            for t in np.arange(.08,n,.461)/n:
                for q in [-.311,0.,.311]:
                    x,y,h=a+t*d+normal*q
                    S=ray(x,y)
                    feet=S[np.abs(S-h)<.233]
                    if not len(feet):
                        gaps.append([name,x,y,h])
                        continue
                    floor=float(feet[-1])
                    above=S[S>floor+.235]
                    clear=float(above.min(initial=99.)-floor)
                    if clear<2.10:
                        probes.append([name,x,y,h,clear])
                    head=min(head,clear)
                    if name not in ('steps','through','rear'):offsets.append(abs(h-floor))
                    samples.append(step(x,y,floor))
    trees=clearance(meta,read,np.array(samples))
    low=clearance(meta,read,np.array(samples),'shrub_')
    check.update(samples=len(samples),head_m=head,gaps=gaps,blocked=probes,
                 max_delta_m=float(max(offsets)),trees=trees,low=low,info=meta['meta']['violet'])
    return check


def run(model,out=None,tool=None,spp=4):
    from geometry import read_model
    from violet_frame import HALL,CAM_123
    cam,err=relative()
    estimates=triangulate(cam)
    valid=np.array([good(q) for q in DATA['garden']])
    hall,d=fit_hall()
    assert np.max(np.abs(hall-HALL))<1e-4
    assert np.allclose(cam,CAM_123,atol=.001)
    report=apron(*read_model(model))
    alt,e=relative([q for q in DATA['controls'] if q['name']!='office_west_3'])
    pts=[q for part,q in candidates().values()]
    report['rounding']=dict(excluded='office_west_3',controls=len(e),rms=rms(e),
                            max_pixel_change=float(np.linalg.norm(image(cam,pts)-image(alt,pts),axis=1).max()))
    for layer in ('planting','limestone'):
        a=np.asarray(DATA[layer],float)
        report[layer]=inverse(a[:,:2],a[:,2]).tolist()
    report.update(fit=cam.tolist(),controls_px=rms(err),control_count=len(err),valid=int(valid.sum()),
                  prior_hall_rms=rms(d[:4]),parallax_range=[float(f(estimates[valid,5])) for f in (min,max)],
                  hall_trials=[fit_hall(q)[0].tolist() for q in (.5,1.,2.)],
                  checks=[dict(name=v['name'],keep=bool(keep),turn_m=p[:3].tolist(),
                               residual_px=p[3:5].tolist(),px_per_m=float(p[5]),linear_height=float(p[6]))
                          for v,p,keep in zip(DATA['garden'],estimates,valid)])
    print('violet',report['samples'],report['head_m'],report['max_delta_m'],
          report['gaps'][:2],report['blocked'][:2],report['V124']['blocked'])
    return report


if __name__=='__main__':
    command(run)
