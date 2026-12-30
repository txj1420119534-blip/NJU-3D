"""Place one imagined morning cyclist on the physical surface of Zhongda Road.

The optical path is independent. The route is specified in the T17 frame,
not pixel positions. Lateral displacement is small and the slope comes from
the ground triangulation. Save both actual wheel contacts.
"""
from pathlib import Path
import sys,argparse,json
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from contour import Ground
from travelling6 import digest,optical
from fall6 import xy


def route(src,edit,out,lateral=.16,s0=76.4,context=False,asphalt=None,preload_mm=1.5):
    meta=json.loads((edit/'edit.json').read_text())
    if meta['hash']!=digest(edit/'camera.txt'):raise ValueError('Edit changed')
    shot=next(t for t in meta['shots'] if t['name']=='avenue')
    a,b=shot['first'],shot['stop']
    if context:a=next(t['first'] for t in meta['shots'] if t['name']=='arch')
    out.mkdir(exist_ok=False,parents=True)
    f=np.arange(a-1,b)
    t=(f-shot['first'])/24.
    g=Ground(json.loads((src/'metric.json').read_text()))
    rows=np.loadtxt(edit/'camera.txt')[f]
    # 12 to 14 km/h, smooth approach to an almost straight run.
    v0=3.514
    dist=v0*t+.143*(1-np.cos(1.1*t))-.051*np.sin(2.677*t)
    w=s0+dist
    u=lateral+.12*np.sin(.254*dist+.315)-.0126*dist
    p=np.stack([xy(l,r)[:2] for l,r in zip(u,w)])
    d=np.gradient(p,axis=0)
    d=d/np.linalg.norm(d,axis=1)[:,None]
    normal=np.column_stack((-d[:,1],d[:,0]))
    points=[]
    for i in (-.535,.535):
        pt=p+i*d
        interp,ids=g.sample(pt,True)
        if any(g.surface['materials'][g.surface['index'][j]]!='asphalt' for j in ids):
            raise ValueError(('Off the road',i))
        points.append(np.c_[pt,interp@g.z])
    if asphalt:
        from bearing6 import finish
        points,support,contact=finish(asphalt,points,d,preload_mm)
    rear,front=points
    direction=front-rear
    direction=direction/np.linalg.norm(direction,axis=1)[:,None]
    side=np.c_[normal,np.zeros(len(f))]
    up=np.cross(direction,side)
    foot=(rear+front)*.5
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(foot,axis=0),axis=1))]
    yaw=np.unwrap(np.arctan2(d[:,1],d[:,0]))
    accel=np.gradient(yaw,s)*np.gradient(s)**2*24**2
    roll=np.arctan2(-accel,9.81)+.0095*np.cos(s/.331*.519)
    m=np.stack([direction,side,up,foot],axis=-1)
    error=np.max(abs(np.stack((foot-.535*direction,foot+.535*direction))-points))
    # Test both sides of the handlebar against the street classification.
    for i in (-.475,.475):
        _,ids=g.sample(p+i*normal,True)
        if any(g.surface['materials'][g.surface['index'][j]]!='asphalt' for j in ids):
            raise ValueError(('Outside road corridor',i))
    image=[]
    for j,(cam,c) in enumerate(zip(rows,foot)):
        o,x,z,y=optical(cam)
        bounds=[]
        for v in [c,c+up[j]*1.865]:
            k=v-o
            xy_film=np.array([1024.,432.])+np.array([k@x,-(k@y)])*(2048./36.)*cam[5]/(k@z)
            if f[j]>=shot['first'] and (xy_film.min()<4 or xy_film[0]>2044 or xy_film[1]>860):
                raise ValueError(('Past film gate',j,xy_film))
            bounds.append(xy_film.tolist())
        image.append(bounds)
    pos=np.stack(image)
    record=dict(first=a,stop=b,track=meta['hash'],surface=digest(src/'metric.json'),
        user_frame='T17',lateral=lateral,s0=s0,frames=f.tolist(),metres=s.tolist(),roll=roll.tolist(),
        camera_distance=np.linalg.norm(foot-rows[:,:3],axis=1).tolist(),
        rear=rear.tolist(),front=front.tolist(),grid=m.tolist(),wheel_fit_max_m=float(error),
        kmh=(np.gradient(s)*86.4).tolist(),image=pos.round(2).tolist())
    if asphalt:
        record.update(bearing=contact,rear=support[0].tolist(),front=support[1].tolist())
        print('Measured road layer',contact)
    with (out/'route.json').open('x') as file:json.dump(record,file,allow_nan=False)
    print('Ride',len(rows),s[-1],np.rad2deg(abs(roll).max()),error,'image range',
          pos[1:].min(axis=(0,1)),pos[1:].max(axis=(0,1)))
    # Front of the bicycle, looking back, and full profile under identical sky.
    table=[]
    ix=shot['first']-f[0]
    if context:
        table.extend(rows[[1,ix//2,ix-30,ix-2]])
    for j in (ix,(ix+len(f))//2,len(f)-1):
        for angle in (0,np.pi*.5,.735):
            if angle==0:table.append(rows[j]);continue
            c=foot[j]+up[j]*.928
            o=c+direction[j]*(4.6*np.cos(angle))+side[j]*(4.6*np.sin(angle))+up[j]*.296
            vec=c-o
            q=rows[j].copy()
            q[:3]=o
            q[3:8]=[np.degrees(np.arctan2(-vec[0],vec[1])),
                np.degrees(np.arcsin(vec[2]/np.linalg.norm(vec))),24.7,np.linalg.norm(vec),4.34]
            table.append(q)
    np.savetxt(out/'review.txt',table,fmt=['%.8f']*15+['%d'])


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('src','edit','out'):p.add_argument(k,type=Path)
    p.add_argument('--right',type=float,default=.16)
    p.add_argument('--start',type=float,default=76.4)
    p.add_argument('--context',action='store_true',help='Start two cuts earlier, behind the arch')
    p.add_argument('--asphalt',type=Path,help='Stage directory containing the finished road geometry')
    p.add_argument('--preload-mm',type=float,default=1.5,help='Estimated loaded tyre compression')
    opt=p.parse_args()
    if not opt.asphalt and opt.preload_mm!=1.5:p.error('Need the finished road for a preload')
    route(opt.src,opt.edit,opt.out,opt.right,opt.start,opt.context,opt.asphalt,opt.preload_mm)
