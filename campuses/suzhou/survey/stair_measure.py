"""Camera estimation and a held-out placement check on the wide south stair.

The seven F views share lens and acceleration priors. Do not use the plate
measurements to solve the cameras. Select 4 parallel plate supports on the
actual landings, then test their left and right ends in both unused views.
"""
from argparse import ArgumentParser
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from check import wing_mesh,shaft,tri
from stair_points import UV,ANCHORS,SIGMA,LIGHTS,BOARDS
from stair_frame import (MODEL,SCENE,BEFORE,AFTER,CAMERAS,NOSES,RISE,TIMES,KEYS,
                         base,lateral,moved,require)
from stair_replay import digest,write,cameras,variant
from geometry import read_model
from link_frame import point
from visibility import hits
from stair_oblique import distant,return_sill

I,J,S,LU,LV=np.array(LIGHTS).T
I=I.astype(int)
J=J.astype(int)
HOLD=(1,4)
CONTROL=(UV>=0)&(SIGMA>0)


def lamp_xyz(rows,x):
    return np.column_stack((x,-NOSES[rows]-.043,RISE*(rows+1)-.073))


def lamps(c,rows):
    # A rough aperture and axis prior. Ignore horizontal errors on the sides.
    x=np.where(S!=0,.54622+S*np.where(rows%2,3.15,3.6),np.where(rows%2,.218,-.218))
    return proj(c,lamp_xyz(rows,x))[I,np.arange(len(I))]-np.column_stack((LU,LV))


def proj(c,points):
    eye=c[:,:3]
    a,b,r=np.deg2rad(c[:,[3,4,6]]).T
    rot=np.array([np.cos(a),np.sin(a),np.zeros(len(c))])
    view=rot*np.cos(b)
    view[2]=np.sin(b)
    right=rot[[1,0,2]]*np.array([[1.],[-1.],[1.]])
    up=np.cross(right.T,view.T).T
    facing=np.stack((right*np.cos(r)+up*np.sin(r),
                     right*np.sin(r)-up*np.cos(r),view)).transpose(2,1,0)
    rays=(points[None]-eye[:,None,:])@facing
    depth=rays[:,:,2:]
    return [480.,270.]+rays[:,:,:2]*c[:,None,5:6]/np.maximum(depth,.5)


def corners(b):
    x,d,w,z=b.T
    return np.array([(x[:,None]+w[:,None]*[-.5,.5]).ravel(),
                     np.repeat(-d-.1575,2),np.repeat(z,2)]).T


def guess():
    t=TIMES-69.
    return np.column_stack((.55+0*t,-163.3+4.1*t,2.1+.585*t,94+0*t,
                            14+0*t,311+0*t,0.*t))


def solve(shift=0,flight=0):
    c0=guess()
    rows=J+shift*(I==6)+flight
    c0[:,1]+=flight*.835
    c0[:,2]+=flight*RISE
    c0[-1,1]+=shift*.715
    c0[-1,2]+=shift*RISE
    lw=8.
    def errors(p):
        c=p.reshape(-1,7)
        t=TIMES[:,None]
        vel=np.diff(c,axis=0)/np.diff(t,axis=0)
        acc=np.diff(vel,axis=0)/((t[2:]-t[:-2])/2)
        a=(proj(c,ANCHORS)-UV)/np.where(SIGMA>0,SIGMA,1e7)
        l=lamps(c,rows)
        return np.r_[a[CONTROL],l[:,1]/lw,l[S==0,0]/(lw*1.4),
                     ((c-c0)/[2.5,2.6,1.4,6.,5.,38.,2.5]).ravel(),
                     ((c[:,5]-np.mean(c[:,5]))/5.),
                     (np.diff(c,axis=0)/[.34,4,.62,1.1,.95,4.,1.2]).ravel(),
                     (acc/[1.7,2.,1.45,4.,3.,16.,3.5]).ravel()]
    result=least_squares(errors,c0.ravel(),loss='soft_l1')
    require(result.success,'camera convergence')
    return result.x.reshape((-1,7))


def support(c,i,k):
    valid=BOARDS[:,2*i:2*i+2]>=0
    valid[list(HOLD)]=False
    low,high=NOSES[k+1]+.28,NOSES[k]-.30
    sign=-1 if i%2==0 else 1
    span=BEFORE[i,2]

    def actual(x):
        return np.array([x[0],x[1],x[2],RISE*(k+1)+x[3]])

    def score(x):
        uv=proj(c,corners(actual(x)[None]))
        diff=uv-BOARDS[:,2*i:2*i+2]
        return np.r_[diff[valid]/4,(x-[sign*3.7,(low+high)/2,span,.487])/[2.,.64,.79,.065]]

    opt=least_squares(score,[sign*3.7,(low+high)/2,span,.487],loss='soft_l1',
                      bounds=([-7.,low,span*.7,.321],[7.,high,span*1.32,.523]))
    require(opt.success,'support convergence')
    return actual(opt.x),float(opt.cost)


def placement(c):
    poses=[]
    costs=[]
    for i,k in enumerate((7,11,15,19)):
        # Evaluate other landings with exactly the same dimensions and bounds.
        tries={r:support(c,i,r) for r in (k-4,k,k+4)}
        poses.append(tries[k][0])
        costs.append({str(r+1):round(cost,3) for r,(_,cost) in tries.items()})
    return np.array(poses),costs


def physical(vertices,faces,mat,boards,stone):
    """Read each actual plate edge and each of the 12 feet."""
    corners=[]
    clearances=[]
    contacts=[]
    for x,d,w,z in boards:
        p=vertices[faces]
        selected=np.abs(p[:,:,1].mean(axis=1)+d)<.24
        plate=p[selected&(mat=='cloud')].reshape(-1,3)
        foot=p[selected&(mat=='alum')].reshape(-1,3)
        require(len(foot)==3*6*4 and len(plate)==6*4,'plate elements')
        lo,hi=plate.min(0),plate.max(0)
        require(np.allclose((hi+lo)/2,[x,-d,z],atol=1e-5,rtol=0) and
                abs(w+lo[0]-hi[0])<1.e-5,'plate envelope')
        corners.extend([(u,lo[1],(hi[2]+lo[2])/2) for u in (lo[0],hi[0])])
        floor=base(d)
        contact=foot[np.abs(foot[:,2]-floor)<2e-6]
        require(len(np.unique(contact,axis=0))==12,'contact corners')
        require(all(abs(base(-y)-floor)<2e-6 for y in contact[:,1]),'riser contact')
        clearances.append(float(abs(NOSES[None]+contact[:,1:2]).min()))
        for x0,y0,z0 in np.unique(contact,axis=0):
            levels=stone(x0,y0)
            require(len(levels) and abs(levels.max()-z0)<2e-5,'actual support')
            contacts.append(float(abs(levels.max()-z0)))
    return np.array(corners),clearances,numerics(contacts)


def numerics(a):
    a=np.asarray(a)
    if not a.size:
        return dict(n=0)
    return dict(n=int(a.size),rms=float(np.sqrt((a*a).mean())),
                median=float(np.median(abs(a))),peak=float(abs(a).max()))


def audit(site,boards,position,occlusion):
    data,block=read_model(site)
    def get(key):
        p=next(p for p in data['parts'] if p['key']==key)
        v,f,col=wing_mesh(block(p))
        names=np.array([m[0] for m in data['materials']])
        return v.astype(float),f,names[col]

    stair,treads,_=get('ridge_stand')
    support=shaft(stair[tri(treads)],(-8.,-160.,8.,-143.))
    ends,gap,seats=physical(*get(KEYS[0]),boards,support)
    v,f,mat=get(KEYS[1])
    prism=v[f[mat=='light']].reshape((-1,6*4,3))
    centers=(prism.max(axis=1)+prism.min(axis=1))*.5
    centers[:,1]-=.006
    lights=lamp_xyz(J,np.array([position(int(j),int(s)) for j,s in zip(J,S)]))
    diff=np.linalg.norm(lights[:,None]-centers[None],axis=-1)
    require(diff.min(axis=1).max()<1.e-5,'luminaire locations')
    lights=centers[np.argmin(diff,axis=1)]
    pre=proj(CAMERAS,ends)
    delta=np.linalg.norm(pre-BOARDS,axis=-1)
    observed=BOARDS[:,:,0]>=0
    hold=np.zeros_like(observed)
    hold[list(HOLD)]=observed[list(HOLD)]
    require(np.isfinite(pre[observed]).all(),'plate projection')
    fitted=observed&~hold
    in_view=(pre[:,:,0]>=0)&(pre[:,:,0]<960)&(pre[:,:,1]>=0)&(pre[:,:,1]<540)
    lamps=proj(CAMERAS,lights)[I,np.arange(len(I))]-np.column_stack((LU,LV))
    output=dict(gaps_m=gap,vertical_contact_error_m=seats,
               independent=distant(data,block,ends,numerics,occlusion),
               plates=dict(fit=numerics(delta[fitted]),test=numerics(delta[hold]),
               outside=int((observed&~in_view).sum()),per_frame=[
                   np.where(mask,row,-1).round(2).tolist() for mask,row in zip(observed,delta)]),
               lights=dict(horizontal=numerics(lamps[:,0]),vertical=numerics(lamps[:,1])),
               visible={})
    if occlusion:
        rows=[]
        blocked=np.zeros_like(observed)
        for i,c in enumerate(CAMERAS):
            idx=np.flatnonzero(observed[i])
            ls=np.flatnonzero(I==i)
            objs=ends[idx]
            select=np.flatnonzero(CONTROL[i].any(axis=1))
            pts=np.concatenate((objs,lights[ls],ANCHORS[select]))
            results=hits(data,block,point(*c[:3]),[point(*p) for p in pts],pad=.06)
            for j,r in zip(idx,results):
                blocked[i,j]=r['blocked']
            rows.append(dict(t=float(TIMES[i]),plates=dict(zip(map(str,idx),results)),
                             lamps=dict(zip(map(str,ls),results[len(idx):])),
                             fixed=dict(zip(map(str,select),results[len(idx)+len(ls):]))))
        ok=(~blocked)&in_view
        output['visible']=dict(fit=numerics(delta[ok&fitted]),test=numerics(delta[ok&hold]),
                               blocked=int((blocked&observed).sum()),records=rows)
    return output


def evaluate(a):
    c=solve()
    p,costs=placement(c)
    require(np.max(abs(CAMERAS-c))<.003,'changed camera solution')
    require(np.max(abs(AFTER-p))<.003,'changed support solution')
    result=dict(source='F',t=TIMES.tolist(),hold=[float(TIMES[k]) for k in HOLD],
                scene=SCENE,mesh=MODEL,cameras=CAMERAS.tolist(),landings=costs,
                controls=numerics((proj(CAMERAS,ANCHORS)-UV)[CONTROL]),perturbations=[],
                calibration=numerics(lamps(CAMERAS,J)[:,1]),
                jamb=return_sill(CAMERAS,proj,numerics))
    if a.sensitivity:
        for shift in (-2,2):
            other=solve(shift)
            test,alternatives=placement(other)
            result['perturbations'].append(dict(shift=shift,eye=other[-1,:3].tolist(),
                controls=numerics((proj(other,ANCHORS)-UV)[CONTROL]),landings=alternatives,
                pose_delta=(test-p).round(3).tolist()))
        alternatives=[]
        for flight in (0,-4):
            alt=c if flight==0 else solve(flight=flight)
            poses=np.array([support(alt,i,j+flight)[0] for i,j in enumerate([7,11,15,19])])
            delta=np.linalg.norm(proj(alt,corners(poses))-BOARDS,axis=-1)
            alternatives.append(dict(offset=flight,plates=poses.round(5).tolist(),
                all_points=numerics(delta[BOARDS[:,:,0]>=0]),
                controls=numerics((proj(alt,ANCHORS)-UV)[CONTROL]),
                check=distant(None,None,corners(poses),numerics)))
        result['flights']=alternatives
    a.out.mkdir()
    with variant(a.site,a.out,cameras()) as (new,report):
        result['study']=report['study']
        for dataset,path,b,fx in [('before',a.site,BEFORE,lateral),('after',new,AFTER,moved)]:
            result[dataset]=audit(path,b,fx,a.hits)
    result['sources']={p.name:digest(p) for p in
                       [HERE/k for k in ('stair_points.py','stair_frame.py','stair_replay.py',
                                         'stair_measure.py','stair_oblique.py','visibility.py')]}
    write(a.out/'measure.json',result)
    for when in ('before','after'):
        print(when,result[when]['plates']['test'],result[when]['lights'])


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('site',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--hits',action='store_true')
    p.add_argument('--sensitivity',action='store_true')
    evaluate(p.parse_args())
