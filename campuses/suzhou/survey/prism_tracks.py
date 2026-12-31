"""Track short sequences on the east roof from seven independent seed frames.

All input photos stay in the local survey. Only return geometric observations.
A location can be on a reflection, an object behind the glass, or the mullion
itself. Camera consistency alone does not distinguish the three.
"""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import sys

import cv2 as cv
import numpy as np
from scipy.spatial import cKDTree

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from hill_solve import FRAMES,axes,rays,proj,samples
from hill_views import SHA
from pool_walk import AXES
from revision import require,write,digest,read

SEEDS=(12,20,26,35,47,61,72)
OPTICS='13783377859ae4a27f2c031bf7a66c89fc9d9a514b1858b34f9e186182076950'
FIELDS='seed ordinal u v start end x y z median_px p90_px guess_x guess_y guess_z'.split()


def photos(folder):
    h=sha256()
    images=[]
    for i in range(76):
        path=folder/f'F{i:02}.jpg'
        h.update(path.read_bytes())
        grey=cv.imread(str(path),0)
        require(grey.shape==(540,960),'gate size')
        images.append(np.clip((grey.astype(int)-97)*2,0,255).astype('uint8'))
    require(h.hexdigest()==FRAMES,'frame series')
    return images


def rays_on_glass(folder):
    doc=read(folder/'rays.json')
    r=np.load(folder/'terms.npz',allow_pickle=False)['rays']
    require(doc['poses']==SHA and doc['samples']==OPTICS==sha256(r).hexdigest()
            and r.shape==(287580,21),'reference rays')
    i,x,y,m=r[:,:4].astype(int).T
    hit=r[:,5:8]@AXES
    return {k:(x[j],y[j],hit[j]) for k in SEEDS if (j:=(i==k)&(m==281)).any()}


def initial(row,image):
    x,y,p=row
    region=np.zeros_like(image)
    region[y,x]=255
    region=cv.dilate(region,np.ones((9,9),np.uint8))
    tree=cKDTree(np.c_[x,y])
    pts=cv.goodFeaturesToTrack(image,maxCorners=220,qualityLevel=.00053,
                              minDistance=10.,mask=region,blockSize=9)[:,0]
    return pts,p[tree.query(pts)[1]]


def follow(k,images,views,pts,guess):
    orient=axes(views)
    def predict(i,world):
        ray=(world-views[i,:3])@orient[i].T
        return ray[:,:2]*views[i,5]/np.maximum(.2,ray[:,2:])+[480.,270.]
    path=np.full((len(pts),len(views),2),np.nan)
    path[:,k]=pts
    kw=dict(winSize=(21,21),maxLevel=1,flags=cv.OPTFLOW_USE_INITIAL_FLOW,
            criteria=(cv.TERM_CRITERIA_EPS|cv.TERM_CRITERIA_COUNT,26,.01))
    # Predict offsets from the old glass. Reverse flow must return within
    # 0.58 px. Never start over across a failed step in the same track.
    for step in (-1,1):
        active=np.arange(len(pts))
        stop=max(-1,k-37) if step<0 else min(len(views),k+37)
        for u in range(k+step,stop,step):
            if not len(active):break
            v=u-step
            before=path[active,v].astype('f')
            aim=before+predict(u,guess[active])-predict(v,guess[active])
            pp,st,bias=cv.calcOpticalFlowPyrLK(images[v],images[u],before,aim.astype('f'),**kw)
            a,back,_=cv.calcOpticalFlowPyrLK(images[u],images[v],pp,before.copy(),**kw)
            ok=((st[:,0]>0)&(back[:,0]>0)&(np.linalg.norm(a-before,axis=1)<.58)&
                (bias[:,0]<18)&(np.linalg.norm(pp-aim,axis=1)<20)&
                (pp[:,0]>488)&(pp[:,0]<950)&(pp[:,1]>45)&(pp[:,1]<490))
            active=active[ok]
            path[active,u]=pp[ok]
    return path


def intersection(views,track):
    idx=np.flatnonzero(~np.isnan(track[:,0]))
    if len(idx)<11 or np.ptp(views[idx,1])<3.:return
    n=rays(views,idx,track[idx])
    b=np.eye(3)-n[:,:,None]*n[:,None,:]
    def solve(m):
        return np.linalg.solve(m.sum(0),(m@views[idx,:3,None]).sum(0)).ravel()
    x=solve(b)
    for _ in range(4):
        uv=proj(views[idx],x[None])[:,0]
        err=np.linalg.norm(uv-track[idx],axis=1)
        w=1./(np.maximum(1.,err)*np.maximum(1.,np.linalg.norm(x-views[idx,:3],axis=1))**2)
        x=solve(b*w[:,None,None])
    # Report errors for the final intersection, not the preceding iterate.
    err=np.linalg.norm(proj(views[idx],x[None])[:,0]-track[idx],axis=1)
    e=np.percentile(err,[50,90])
    if e[0]>.91 or e[1]>2.2 or x[0]<2. or x[0]>32.:return
    return [int(idx.min()),int(idx.max()),*x,*e]


def run(images,optics,out):
    cv.setNumThreads(1)
    pictures=photos(images)
    masks=rays_on_glass(optics)
    views=samples()
    table=[]
    counts=[]
    for k in SEEDS:
        pts,guess=initial(masks[k],pictures[k])
        tracks=follow(k,pictures,views,pts,guess)
        base=len(table)
        for j,path in enumerate(tracks):
            hit=intersection(views,path)
            if hit:table.append([k,j,*pts[j],*hit,*guess[j]])
        counts.append([k,len(pts),len(table)-base])
        print('seed',counts[-1],flush=True)
    data=np.asarray(table,float)
    require(all(c>=6 for _,_,c in counts) and len(table)>160 and
            data.shape[1]==len(FIELDS) and np.isfinite(data).all(),'tracks')
    doc=dict(poses=SHA,images=FRAMES,source=OPTICS,seeds=counts,cv=cv.__version__,
             code=digest(Path(__file__)),fields=FIELDS,observations=data.round(7).tolist())
    write(out,doc)
    require(read(out)==doc,'track readback')
    print('triangulated',len(table),digest(out),flush=True)


if __name__=='__main__':
    cmd=ArgumentParser(description=__doc__)
    for k in ('images','optics','out'):cmd.add_argument(k,type=Path)
    run(**vars(cmd.parse_args()))
