"""Associate the front coated hits with the actual triangles of this campus."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import sys
from hashlib import sha256

import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from revision import require,digest,read,read_model,parts,write
from hill_views import INDEX,SHA,LIT

MESH='2b4b729d00b45f798bcd769842b45ffbb59ce97daea9591595669b12b25a20d4'
SAMPLES='cf0e4a9f56d789398fecea0d99e0d4b1634297853c7860f832e79f0044610a29'
CODE='1b427626e280b4e6644c033cdfcdfb94fab024ea98aaecec30a79dd898dcacf5'


def coordinates(folder,samples):
    info=read(samples/'terms.json')
    pair=read(folder/'assembly.json')
    require(info['mesh']==pair['mesh']==MESH and info['scene']==pair['scene'] and
            pair['exchange']==digest(folder/'campus.json')==SAMPLES and
            info['gates']==SHA and info['sun']==list(LIT) and info['code']==CODE,
            'gallery shot or model')
    m,source=read_model(folder)
    require(m['mesh']==digest(folder/'mesh.bin'),'candidate')
    items=parts(m)
    v,f,_,poses=source(items['ridge_glass'])
    a=np.load(samples/'terms.npz',allow_pickle=False)['terms']
    require(len(a)==info['count']==61433 and sha256(a).hexdigest()==info['data'],'linear rows')
    o,=poses
    C,S=np.cos(o[3]),np.sin(o[3])
    R=np.array([[C,-S,0.],[S,C,0.],[0.,0.,1.]])
    xyz=(a[:,3:6].astype(float)-o[:3])@R/o[4]
    normal=a[:,6:9]@R
    w,g,_,t=source(items['ridge_skylights'])
    require(np.array_equal(poses,t),'placement')
    panes=np.array(m['attributes']['eave']['main'])
    require(panes.shape==(352,4) and len(np.unique(panes[:,0]))==352,'panes')
    return a.astype(float),xyz,normal,v[f].astype(float),w[g].astype(float),panes


def classify(xyz,normal,sheets):
    """Check plane distance, front normal and barycentric inclusion.

    Local face numbers, independent of Embree traversal order. A physical
    hit close to an edge can have two candidates. Keep the better fit.
    """
    tree=cKDTree(xyz)
    labels=np.full(len(xyz),-1,np.int32)
    best=np.full(len(xyz),np.inf)
    for index,quad in enumerate(sheets):
        centre=quad.mean(0)
        ids=np.array(tree.query_ball_point(centre,np.linalg.norm(quad-centre,axis=1).max()+.001),int)
        if not len(ids):continue
        for p,q,r in ((0,1,2),(0,2,3)):
            a,b,c=quad[[p,q,r]]
            B,C=b-a,c-a
            n=np.cross(B,C)
            l=np.linalg.norm(n)
            if l<1.e-9:continue
            n/=l
            E=xyz[ids]-a
            h=np.abs(E@n)
            u=E@np.cross(C,n)/l
            v=E@np.cross(n,B)/l
            err=h+np.maximum.reduce([np.zeros_like(u),-u,-v,u+v-1.])
            ok=(h<.0004)&(err<.00065)&(normal[ids]@n>.99998)&(err<best[ids])
            labels[ids[ok]]=index
            best[ids[ok]]=err[ok]
    return labels,best


def locate(folder,samples):
    a,p,n,glass,lights,faces=coordinates(folder,samples)
    ids,error=classify(p,n,np.vstack([glass,lights]))
    names=np.full(len(p),'other',dtype='<U10')
    mask=(ids>=0)&(ids<len(glass))
    names[mask]='other'
    names[(ids>=11)&(ids<=540)]='upper'
    for j,key in enumerate(('slope','return')):
        names[np.isin(ids,faces[faces[:,2]==j,0])]=key
    # d=111 is in the strip between the wells. The east glass extends
    # across x=0 at the toe so longitude would split several panes.
    west=lights[:,:,1].min(1)>-111.
    east=lights[:,:,1].max(1)<-111.
    require((west^east).all() and (ids>=0).all(),'well or coated triangle')
    for mask,key in ((west,'west'),(east,'east')):
        names[np.isin(ids,np.flatnonzero(mask)+len(glass))]=key
    return a,p,n,ids,error,names


def display(linear):
    y=np.maximum(0,LIT[-1]*linear)
    return 255*np.clip(y*(1.23+.12*y)/(1+.80*y+.12*y*y),0,1)**(1/2.21)


def targets(folder,a):
    # Local licensed/observation copies only. Never save the source raster
    # or reconstruct it from the validation output.
    truth=np.zeros((len(a),3))
    i,u,v=a[:,:3].astype(int).T
    b=np.arange(-3,4)
    for j in range(76):
        select=i==j
        with Image.open(folder/f'F{j:02}.jpg') as src:
            require(src.size==(960,540),'frame size')
            im=np.array(src.convert('RGB'))
        truth[select]=np.median(im[v[select,None,None]+b[:,None],u[select,None,None]+b[None,:]],(1,2))
    return truth
