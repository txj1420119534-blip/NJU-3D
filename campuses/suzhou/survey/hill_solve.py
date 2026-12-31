"""Optional resection of 76 consecutive frames of source F.

Only solved poses and held-out statistics are distributed. These routines
consume an independently obtained, licensed local copy, never fetch it.
Paths passed to this program are the image directory and a new private
working directory. Do not put decoded frames or tracks under version control.

The keyframe solution includes a soft west wall control in variant 1.
Variant 0 omits it and variant 2 also adds a weak grade prior. A test of
interpolation uses a split by point ID conditional on the keyframe fit.
"""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

import cv2 as cv
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
from stair_measure import proj
from ridge import height
from hill_views import GATES,require,samples

FRAMES='50b4e24564b9c2eefce76ab142b9d99ff50bb2ef369a93d14de0fe2b8f89d7b8'


def match(out,q):
    """Mutual matches within three keyframes. At most one feature per view."""
    cv.setNumThreads(1)
    cv.setRNGSeed(771)
    sift=cv.SIFT_create(nfeatures=3800,contrastThreshold=.021)
    selected=(0,5,10,15,20,25,35,40,45,50,55,69,74)
    features=[]
    for i in range(1,14):
        im=cv.imread(str(out/f'F{selected[i-1]:02}.jpg'),0)
        ks,ds=sift.detectAndCompute(im,None)
        ds=np.sqrt(ds/(ds.sum(1,keepdims=True)+1.e-6))
        xy=np.vstack([k.pt for k in ks])
        features.append((xy,ds))
        print(i,len(xy))
    matches=[]
    for i,(X,d) in enumerate(features):
        for j in range(i+1,min(i+4,len(features))):
            Y,e=features[j]
            mat=cv.FlannBasedMatcher(dict(algorithm=1,trees=3),dict(checks=34))
            a=mat.knnMatch(d,e,k=2)
            b=mat.match(e,d)
            pairs=np.array([(k.queryIdx,k.trainIdx,k.distance/max(t.distance,.0001)) for k,t in a if b[k.trainIdx].trainIdx==k.queryIdx and k.distance<t.distance*.82])
            if len(pairs)<20:continue
            x=X[pairs[:,0].astype(int)]
            y=Y[pairs[:,1].astype(int)]
            F,mask=cv.findFundamentalMat(x,y,cv.USAC_MAGSAC,1.9,.999,3000)
            if mask is None:continue
            print('pair',i+1,j+1,len(pairs),int(mask.sum()))
            for (u,v,r) in pairs[mask.ravel()!=0]:matches.append((r,(i,int(u)),(j,int(v))))
    tr={}
    for _,a,b in sorted(matches):
        A=tr.get(a,{a})
        B=tr.get(b,{b})
        if A==B or set(k[0] for k in A).intersection(k[0] for k in B):continue
        C=A|B
        for k in C:tr[k]=C
    items=sorted(set(tuple(sorted(s)) for s in tr.values()))
    xy=[[(i+1,*np.round(features[i][0][u],3).tolist()) for i,u in item] for item in items if len(item)>2]
    print('lengths',np.bincount([len(it) for it in items]),len(xy))
    with (q/'awning-tracks2.json').open('x') as f:json.dump(xy,f,separators=(',',':'))
    return xy


# Coordinate convention and angles match the wide stair observations.
init=np.array([[.03,-138.29,5.88,96.1,11.9,322.3,1.91],
    [-.2,-134.74,6.4,96.1,10.9,329,3],
    [-.5,-132.13,6.9,96.1,10.3,329,3],[-.62,-128.3,7.1,96.2,9.3,329,3],
    [-.86,-121.7,7.89,96.4,7.9,329,3],[-.9,-118.,8.2,96.2,7.5,329,1.9],
    [-1.22,-114.8,7.97,95.91,6.6,329,.3],[-1.24,-114.2,7.99,95.9,6.2,329,.21],
    [-1.4,-113.45,8,95.3,6.2,329,.21],[-1.4,-112.6,8.2,94.8,6.2,329,.21],
    [-1.52,-111.6,8.29,94,5.7,329,.05],[-1.51,-108.6,8.47,92,5.6,329,.12],
    [-1.36,-106.22,8.55,91,5.6,329,.1]])
# local survey anchors. Test unknown slot d. origin x~ -13.025

def guard(V,details=False):
    p=V[:91].reshape((-1,7))
    west=V[91]
    d1,d2=-113.97,-110.23
    a,b=-13.04,10.19
    e,g=13.486,18.593
    l,k=9.143,23.94
    anchor=np.array([[a,d1,g],[a,d1,e],[b,d1,g],[b,d1,e],
                  [a,-west,k],[a,-west,l],[0,d1,g],[0,d1,e],
                  [a,d2,e],[b,d2,e],[a,-42.81,g],[a,-42.81,e],
                  [a,-93,l],[a,-60,l],[a,-93,k],[a,-60,k]])
    xy=proj(p,anchor)
    obs=[]
    def add(i,j,u,v,sd):
        uv=xy[i-1,j]
        if u:obs.append((uv[0]-u)/sd)
        if v:obs.append((uv[1]-v)/sd)
    def line(i,j,k,u,v,sd):
        x,y=xy[i-1,j]
        X,Y=xy[i-1,k]
        obs.append(((u-x)*(Y-y)-(v-y)*(X-x))/(sd*max(2,np.hypot(X-x,Y-y))))
    for i,(x,y,u,v,r,s) in enumerate([
        (361,172,352,249,661,231),(335,148,326,220,710,206),
        (300,117,288,206,753,184),(229,62,215,176,845,141),
        (None,None,87,116,949,62)],1):
        if x:add(i,0,x,y,5.7)
        add(i,1,u,v,4.)
        if i!=5:add(i,3,r,s,8.8)
        else:line(i,1,3,r,s,5.1)
    for i,(x,y) in enumerate([(501,242),(501,214),(506,196),(504,163),(489,90)],1):
        line(i,1,3,x,y,4.)
    for i,x,y in [(2,436,235),(3,400,222),(4,451,203),(5,496,163),(6,490,79)]:line(i,8,9,x,y,5.6)
    for i,(x,y) in enumerate([(451,315),(449,305),(447,303),(440,304),(434,305),(430,304),(416,307),(412,307),(407,308),(402,308),(397,309),(391,316),(378,317)],1):
        add(i,5,x,y,8.)
    for i,(x,y) in enumerate([(171,255),(132,258),(115,265),(92,273),(48,275),(85,278),(80,291),(74,293),(72,296),(52,300),(54,304),(53,312),(66,329)],1):
        line(i,12,13,x,y,7.8 if i>4 else 13)
    for i,x,y in [(6,257,0),(7,276,0),(8,280,0),(9,281,0),(10,281,0),(11,278,0),(12,262,0),(13,257,0)]:line(i,14,15,x,y,16)
    if details:return xy,np.round(obs,1)
    return np.r_[obs,(west-76)/4.7,((p-init)/[1.73,4.15,1.52,4.5,4.5,49,4.]).ravel(),
                np.diff(p[:,5])/8,(p[:,5]-339)/22,np.diff(p[:,0])/1.12,np.diff(p[:,4])/3.,
                (p[0]-init[0])/[.31,1.45,.29,1.4,1.5,12,1.4]]

def show_bare(V):
    print('w',V[-1],np.round(V[:91].reshape(-1,7),2),flush=True)
    print(guard(V,True)[1])

def seed():
    X=np.r_[init.ravel(),76.]
    return least_squares(guard,X,method='trf',loss='soft_l1',f_scale=2,max_nfev=18).x


def axes(p):
    a,b,r=np.radians(p[:,[3,4,6]]).T
    sa,ca,sb,cb,sr,cr=map(lambda v:v[:,None],(np.sin(a),np.cos(a),np.sin(b),np.cos(b),np.sin(r),np.cos(r)))
    front=np.hstack((ca*cb,sa*cb,sb))
    right=np.hstack((sa,-ca,sa*0.))
    up=np.cross(right,front)
    return np.stack((right*cr+up*sr,right*sr-up*cr,front),1)

def decode(V):
    return V[:91].reshape(13,7)

def rays(P,cam,uv):
    A=axes(P)
    raw=np.column_stack((uv-[480,270],P[cam,5]))
    raw=np.einsum('ni,nij->nj',raw,A[cam])
    return raw/np.linalg.norm(raw,axis=1)[:,None]

def span(tracks):
    vals=[]
    for j,T in enumerate(tracks):
        for u,*p1 in T:
            for v,*p2 in T:
                if u<v:
                    vals.append((u-1,v-1,*p1,*p2,j))
    d=np.array(vals)
    return d[:,0].astype(int),d[:,1].astype(int),d[:,2:4],d[:,4:6],d[:,6].astype(int)

def epi(P1,span):
    i,j,x,y,s=span
    a=rays(P1,i,x)
    b=rays(P1,j,y)
    d=P1[j,:3]-P1[i,:3]
    n=np.cross(a,d)
    return (b*n).sum(1)*P1[j,5]/np.maximum(.01,np.linalg.norm(n,axis=1))

def init_epi(V,tracks):
    series=span(tracks)
    i,j,x,y,s=series
    scale=np.sqrt(np.bincount(s)[s])
    W=V
    for it,pix in enumerate([6.,2.,.65,.28]):
        def f(W):
            err=epi(decode(W),series)
            t=err/pix
            r=t/np.sqrt(1.+t*t)
            return np.r_[r/(scale**.8),guard(W)]
        # sparse derivatives, shared per-camera ray evaluations
        def jac(W):
            P1=decode(W)
            A=axes(P1)
            a=rays(P1,i,x)
            b=rays(P1,j,y)
            d=P1[j,:3]-P1[i,:3]
            def err(a,b,d,f):
                n=np.cross(a,d)
                t=(b*n).sum(1)*f/(pix*np.maximum(.01,np.linalg.norm(n,axis=1)))
                return t/(np.sqrt(1.+t*t)*scale**.8)
            first=err(a,b,d,P1[j,5])
            J=np.zeros((len(i),len(W)))
            seq=np.arange(len(i))
            eps=1.e-5
            for k in range(7):
                P2=P1.copy()
                P2[:,k]+=eps
                de=(P2-P1)[:,:3]
                J[seq,i*7+k]=(err(rays(P2,i,x),b,d-de[i],P1[j,5])-first)/eps
                J[seq,j*7+k]=(err(a,rays(P2,j,y),d+de[j],P2[j,5])-first)/eps
            g=guard(W)
            G=np.array([(guard(W+eps*k)-g)/eps for k in np.eye(len(W))]).T
            return np.vstack((J,G))
        R=least_squares(f,W,jac,method='lm',max_nfev=22)
        W=R.x
        print('epi',it,len(s),np.percentile(np.abs(epi(decode(W),series)),[25,50,90,95]).round(2),flush=True)
    return W

def linear(P1,tracks):
    values=np.array([(j,i-1,x,y) for j,T in enumerate(tracks) for i,x,y in T])
    j=values[:,0].astype(int)
    i=values[:,1].astype(int)
    Y=values[:,2:]
    u=rays(P1,i,Y)
    A=np.eye(3)-u[:,None,:]*u[:,:,None]
    J=np.zeros((len(tracks),3,3))
    S=np.zeros((len(tracks),3))
    np.add.at(J,j,A)
    np.add.at(S,j,np.einsum('nij,nj->ni',A,P1[i,:3]))
    X=np.linalg.solve(J,S[...,None])[...,0]
    def score(X):
        de=np.einsum('nij,nj->ni',axes(P1)[i],X[j]-P1[i,:3])
        err=np.linalg.norm(de[:,:2]*(P1[i,5:6]/np.maximum(.3,de[:,2:3]))+[480,270]-Y,axis=1)
        return np.sqrt(np.bincount(j,weights=err*err)/np.bincount(j))
    return X,score(X)


def adjust(W,X,E,tracks,level=1):
    keep=np.flatnonzero((E<8.0)&(X[:,1]>-132)&(X[:,1]<-18)&(X[:,2]>1.)&(X[:,2]<30))
    V=W.copy()
    P=X[keep].copy()
    total=len(P)
    d=np.array([(j,i-1,x,y) for j,s in enumerate(keep) for i,x,y in tracks[s]])
    j,i=d[:,:2].astype(int).T
    xy=d[:,2:]
    span_y=np.zeros((total,2))
    np.maximum.at(span_y[:,0],j,i)
    np.maximum.at(span_y[:,1],j,-i+13)
    vwidth=span_y.sum(1)-13
    # Exclude the sky, rails and lower landscape using an initial roof plane and image sector
    umax=np.zeros(total)
    np.maximum.at(umax,j,xy[:,0])
    vmax=np.zeros(total)
    np.maximum.at(vmax,j,xy[:,1])
    iswall=(P[:,0]<-8.7)&(P[:,0]>-15.7)&(P[:,2]>9.34)&(P[:,2]<24)&(umax<400)&(vmax<293)&(vwidth>=2)
    floor=(P[:,0]>-8.8)&(P[:,0]<3.7)&(P[:,2]>4.05)&(P[:,2]<8.36)&(vmax>348)&(vwidth>=2)&(P[:,1]<-97)
    print('initially',len(P),iswall.sum(),'west',floor.sum(),'floor',flush=True)
    def con(V):
        D=guard(V)
        p=decode(V)
        return np.r_[D*1.4,np.diff(p[:,5])/1.9,np.diff(p[:,:2],axis=0)[:,0]/.58,np.diff(p[:,2])/.49,
               np.diff(p[:,2],n=2)/.27,np.diff(p[:,3],n=2)/.75,np.diff(p[:,6],n=2)/1.08,
               ((p[0]-init[0])/[.17,.65,.21,1,1,8,1.05])]
    def reph(V,P,j,i,xy):
        Q=decode(V)
        A=axes(Q)[i]
        de=P[j]-Q[i,:3]
        R=np.einsum('nij,nj->ni',A,de)
        R[:,2]=np.maximum(R[:,2],.28)
        ratio=Q[i,5]/R[:,2]
        pred=R[:,:2]*ratio[:,None]
        J=ratio[:,None,None]*(A[:,:2]-R[:,:2,None]*A[:,2:]/R[:,2,None,None])
        out=pred+[480,270]-xy
        return out,J
    def shapes(P):
        d=-P[:,1]
        # Elevation assumed for test only. Keep a separate branch without any grade constraint
        Y=np.interp(d,dense,heights)
        return Y
    dense=np.arange(0.,165.01,.03)
    heights=np.array([height(a) for a in dense])
    def cond(P,wide):
        c=(P[:,0]+12.99)
        z=P[:,2]-(shapes(P)+.14)
        S=.88 if wide else .42
        iw=level>0
        ig=level>1
        wa=(iswall*iw)/(S*S+c*c*.72)
        wb=(floor*ig)/((.74*S)**2+.54*z*z)
        return np.array([wa*c,wa,wb*z,wb])
    def cost(V,P,scale,wide):
        d=reph(V,P,j,i,xy)[0]
        v=(d*d).sum(1)
        d1=(P[:,0]+12.99)
        d2=P[:,2]-(shapes(P)+.14)
        S=.88 if wide else .42
        c=(scale*scale*np.log1p(v/(scale*scale))).sum()+np.dot(con(V),con(V))
        if level>0:c+=np.log1p(.72*d1[iswall]**2/S**2).sum()/.72
        if level>1:c+=np.log1p(.54*d2[floor]**2/(.74*S)**2).sum()/.54
        return c
    def stats(V,P):
        d=reph(V,P,j,i,xy)[0]
        x=np.percentile(np.linalg.norm(d,axis=1),[25,50,80,95])
        wq=np.percentile(P[iswall,0],[10,50,90])
        fq=np.percentile((P[:,2]-shapes(P))[floor],[10,50,90])
        print('BA',np.round(x,3),'wall',np.round(wq,2),'flor',np.round(fq,2),flush=True)
    stats(V,P)
    for t in range(25):
        wide=t<5
        scale=max(.67,7.*.76**t)
        eps=1.e-5
        c=con(V)
        G=np.array([(con(V+eps*e)-c)/eps for e in np.eye(len(W))]).T
        r,B=reph(V,P,j,i,xy)
        A=np.zeros((len(j),2,7))
        A[:,:,:3]=-B
        for m in range(3,7):
            U=V.copy()
            U[m:91:7]+=eps
            A[:,:,m]=(reph(U,P,j,i,xy)[0]-r)/eps
        ww=1./(1.+(r*r).sum(1)/scale**2)
        ba=np.einsum('mxi,mxj,m->mij',B,A,ww)
        bb=np.einsum('mxi,mxj,m->mij',B,B,ww)
        br=np.einsum('mxi,mx,m->mi',B,r,ww)
        aa=np.einsum('mxi,mxj,m->mij',A,A,ww)
        ar=np.einsum('mxi,mx,m->mi',A,r,ww)
        D=np.zeros((total,3,3))
        e=np.zeros((total,3))
        np.add.at(D,j,bb)
        np.add.at(e,j,br)
        u0,u1,w0,w1=cond(P,wide)
        D[:,0,0]+=u1
        e[:,0]+=u0
        D[:,2,2]+=w1
        e[:,2]+=w0
        H=G.T@G
        L=G.T@c
        aab=np.zeros((13,7,7))
        arb=np.zeros((13,7))
        np.add.at(aab,i,aa)
        np.add.at(arb,i,ar)
        for k in range(13):H[k*7:k*7+7,k*7:k*7+7]+=aab[k]
        L[:91]+=arb.ravel()
        Eab=np.zeros((total,3,len(V)))
        Eab[j[:,None],:,7*i[:,None]+np.arange(7)]=ba.transpose(0,2,1)
        c0=cost(V,P,scale,wide)
        best=0
        for lam in [.0000003,.00003,.003,.03]:
            D0=D+lam*np.eye(3)*(D+.01)
            Di=np.linalg.inv(D0)
            left=(Di@Eab).reshape((-1,len(V)))
            K=H-Eab.reshape((-1,len(V))).T@left
            K+=np.diag(lam*(np.diag(H)+.01))
            g=L-left.T@e.ravel()
            dv=np.linalg.solve(K,-g)
            dp=-np.einsum('nij,nj->ni',Di,e+np.einsum('nij,j->ni',Eab,dv))
            for damp in (1.,.33,.11):
                nextV=V+damp*dv
                nextP=P+damp*dp
                c1=cost(nextV,nextP,scale,wide)
                if c1<c0:
                    V=nextV
                    P=nextP
                    best=1
                    break
            if best:break
        if t in (4,12,18,24):stats(V,P)
        if t>15 and c0-c1<.00001:break
    stats(V,P)
    X1=X.copy()
    X1[keep]=P
    return V,X1

def stages(q,tracks):
    """Epipolar seed, linear triangulation, then robust block elimination."""
    V=seed()
    W=init_epi(V,tracks)
    np.set_printoptions(suppress=True,precision=3)
    show_bare(W)
    X,E=linear(decode(W),tracks)
    print(np.percentile(E,[5,25,50,75,90,95]),'within 3',sum(E<3))
    with (q/'awning-sol2.json').open('x') as f:json.dump(dict(params=W.tolist(),points=X.tolist(),e=E.tolist()),f)
    for k in [1,2,0]:
        V,P=adjust(W,X,E,tracks,k)
        np.set_printoptions(suppress=True,precision=3)
        print(k,V[-1],decode(V),flush=True)
        with (q/f'awning-iter2-{k}.json').open('x') as f:json.dump(dict(params=V.tolist(),points=P.tolist()),f)


def fill(S,q,tracks):
    """Optical flow between adjacent keyframes, checked in both directions."""
    cv.setNumThreads(1)
    cv.setRNGSeed(854)
    K=np.array([0,5,10,15,20,25,35,40,45,50,55,69,74],int)
    T=tracks
    V=json.loads((q/"awning-iter2-1.json").read_bytes())
    X=np.array(V['points'])
    P=np.array(V['params'][:91]).reshape(13,7)
    frames=[cv.imread(str(S/f'F{i:02}.jpg'),0) for i in range(76)]
    require(all(im.shape==(540,960) for im in frames),'image size')
    gates=PchipInterpolator(K,P,axis=0)(np.arange(76))
    measurements=[{} for i in range(76)]
    for h,k in enumerate(K):
        indices=np.array([(j,x,y) for j,Q in enumerate(T) for r,x,y in Q if r==h+1])
        j=indices[:,0].astype(int)
        A=indices[:,1:]
        u=proj(P[h:h+1],X[j])[0]
        ok=(np.linalg.norm(u-A,axis=1)<1.35)&(X[j,1]>P[h,1]+.9)&(X[j,1]<4)&(X[j,2]>1)&(X[j,2]<26)
        print('anchor',k,ok.sum(),flush=True)
        for sign in (-1,1):
            J=j[ok]
            pts=A[ok].astype('f4')
            for i in range(k+sign, (K[h-1] if h else -1) if sign<0 else (K[h+1] if h+1<len(K) else 76),sign):
                base=frames[i-sign]
                delta=proj(gates[i:i+1],X[J])[0]-proj(gates[i-sign:i-sign+1],X[J])[0]
                init=pts+delta.astype('f4')
                kw=dict(winSize=(19,19),maxLevel=2,criteria=(cv.TERM_CRITERIA_EPS|cv.TERM_CRITERIA_COUNT,22,.014),flags=cv.OPTFLOW_USE_INITIAL_FLOW)
                y,st,bias=cv.calcOpticalFlowPyrLK(base,frames[i],pts,init.copy(),**kw)
                v,rt,eb=cv.calcOpticalFlowPyrLK(frames[i],base,y,pts.copy(),**kw)
                ok2=(st[:,0]>0)&(rt[:,0]>0)&(np.linalg.norm(v-pts,axis=1)<.78)&(bias[:,0]<24)&(np.linalg.norm(y-init,axis=1)<26)&(y[:,0]>4)&(y[:,0]<955)&(y[:,1]>4)&(y[:,1]<535)
                J=J[ok2]
                pts=y[ok2]
                if not len(J):break
                for r,uv in zip(J,pts,strict=True):
                    measurements[i].setdefault(r,[]).append(uv)
    solution=gates.copy()
    report={}
    for i,G in enumerate(measurements):
        if i in K:continue
        s=[(j,np.mean(vals,axis=0)) for j,vals in G.items() if np.max(np.ptp(vals,axis=0))<1.9]
        ind=np.array([j for j,x in s])
        uv=np.array([x for j,x in s])
        test=ind%5==2
        obs=~test
        def err(p):
            return proj(p[None],X[ind])[0]-uv
        p=gates[i]
        def res(v):
            return np.r_[err(v)[obs].ravel(),(v-p)/[.17,.49,.19,.45,.41,2.7,.32]]
        if len(ind)>14 and test.sum()>1:
            opt=least_squares(res,p,loss='cauchy',f_scale=1.1,max_nfev=14,x_scale='jac')
            solution[i]=opt.x
        a=np.linalg.norm(err(p),axis=1)
        b=np.linalg.norm(err(solution[i]),axis=1)
        print(i,obs.sum(),test.sum(),'fit',np.percentile(b[obs],[50,90]).round(2),'out',np.round(np.median(a[test]),2),np.round(np.median(b[test]),2),flush=True)
        report[i]={'fit':int(obs.sum()),'test':int(test.sum()),'median':round(float(np.median(b[test])),4),'p90':round(float(np.percentile(b[test],90)),4),'prior':round(float(np.median(a[test])),4)}
    with (q/'awning-poses1.json').open('x') as fd:json.dump(dict(keys=K.tolist(),pose=solution.round(7).tolist(),check=report),fd,allow_nan=False)
    print('range',np.percentile(np.diff(solution,axis=0),[0,50,100],axis=0),flush=True)
    return json.loads((q/'awning-poses1.json').read_bytes())


def solve(images,work):
    h=sha256()
    for i in range(76):
        h.update((images/f'F{i:02}.jpg').read_bytes())
    require(h.hexdigest()==FRAMES,'decoded sequence')
    work.mkdir()
    tracks=match(images,work)
    stages(work,tracks)
    fresh=fill(images,work,tracks)
    base=json.loads(GATES.read_bytes())
    require(fresh['keys']==base['keys'] and set(fresh['check'])==set(base['check']),
            'camera inventory')
    delta=np.abs(np.asarray(fresh['pose'])-samples()).max(axis=0)
    report=list(fresh['check'].values())
    print('tracks',len(tracks),'training',sum(v['fit'] for v in report),
          'test',sum(v['test'] for v in report),'max median',max(v['median'] for v in report),
          'deviation',delta,'exact',all(base[k]==v for k,v in fresh.items()),flush=True)
    require(np.all(delta<1e-4) and max(v['median'] for v in report)<1.,'calibration drift')


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('images','work'):cli.add_argument(k,type=Path)
    solve(**vars(cli.parse_args()))
