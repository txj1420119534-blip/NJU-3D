"""Joint placement of the engraved name, with a single VI scale.

Inputs are projected Blender triangles from the preceding assembly and the
original two frames. Optimise the four origins and one *isotropic* scale only.
Camera and masonry parameters are frozen. No individual strokes are warped.
"""

import argparse
import json
from pathlib import Path
import sys

import cv2 as cv
import numpy as np
from scipy.ndimage import map_coordinates
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]

import entry
import lettercheck
import tablets as stone


def outline(xyz):
    vertices,f=np.unique(xyz.reshape(-1,3),axis=0,return_inverse=True)
    f=f.reshape(-1,3)
    lines=np.concatenate([f[:,[j,(j+1)%3]] for j in range(3)])
    edges,n=np.unique(np.sort(lines,axis=1),axis=0,return_counts=True)
    # Re-sample in arc length so a dense Bezier is handled the same as a line.
    u,v=vertices[edges[n==1]].transpose(1,0,2)
    length=np.linalg.norm(v-u,axis=-1)
    ends=np.cumsum(length)
    s=np.arange(.002,ends[-1],.005)
    i=np.searchsorted(ends,s)
    return v[i]-(v[i]-u[i])*((ends[i]-s)/length[i])[:,None]


def make(fields,cams,i,j,raw,img):
    h=lettercheck.plane(raw,i)
    mask=lettercheck.gold(img,h,j).astype('u1')
    distance=cv.distanceTransform(1-mask,cv.DIST_L2,cv.DIST_MASK_PRECISE)
    distance-=cv.distanceTransform(mask,cv.DIST_L2,cv.DIST_MASK_PRECISE)
    cams[j,i]=(raw,h)
    fields[j,i]=distance.astype('f8')/331.


def optimize(data,frames):
    q=entry.surface_fit()
    base=np.r_[stone.SIZE,stone.X,stone.BASE].astype(float)
    outlines=[]
    for i in range(4):
        xyz=outline(data['local'+str(i)])
        x=xyz[:,0]-(i-1.5)*stone.PITCH-stone.X[i]
        z=xyz[:,2]-stone.BASE[i]
        depth=xyz[:,1]-xyz[:,2]*stone.TILT-stone.FRONT
        outlines.append((x/stone.SIZE,z/stone.SIZE,depth))
    cams,fields={},{}
    for j,image in enumerate(frames):
        im=cv.imread(str(image))
        if im is None or im.shape[:2]!=(2160,3840):
            raise ValueError('Expected original 4K frames')
        for i in range(4):
            make(fields,cams,i,j,q[9+7*j:16+7*j],im)

    def distances(v,j,i):
        xx,zz,depth=outlines[i]
        X=xx*v[0]+(i-1.5)*stone.PITCH+v[i+1]
        Z=zz*v[0]+v[i+5]
        xyz=np.stack((X,stone.FRONT+depth+stone.TILT*Z,Z),axis=-1)
        cam,plane=cams[j,i]
        px=entry.project(cam,xyz)
        pts=cv.perspectiveTransform(px.reshape(-1,1,2),plane).reshape(-1,2)
        return map_coordinates(fields[j,i],pts[:,::-1].T,order=1,mode='nearest')

    def fit(ids):
        def residual(v):
            diff=[]
            for j in ids:
                for i in range(4):
                    vec=distances(v,j,i)
                    # One sample every 5 mm. Robust loss at 18 mm to
                    # downweight lost highlights and very thin brush tips.
                    wt=(.89,1.,1.11,1.19)[i] if j==0 else .74
                    diff.append(vec*wt*np.sqrt(1700./len(vec)))
            reg=(v-base)*np.array([.212]+[.25]*4+[.34]*4)
            return np.concatenate([*diff,np.tile(reg,200)])
        return least_squares(residual,base,loss='soft_l1',f_scale=.018,
                             bounds=(base-.066,base+.066),diff_step=2e-5,ftol=1.e-6).x

    def stats(v):
        return dict(parameters=v.round(6).tolist(), median_mm=[
            [round(1000*float(np.median(np.abs(distances(v,j,i)))),2)
             for i in range(4)] for j in range(2)])
    return dict(previous=stats(base),adjusted=stats(fit([0,1])),first_only=stats(fit([0])),
                second_only=stats(fit([1])),
                order=['VI scale','four horizontal offsets','four anchor heights'],
                scope='Same two photographs and previously solved cameras. Not independent control.')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('triangles',type=Path)
    ap.add_argument('dest',type=Path)
    ap.add_argument('frames',type=Path,nargs=2)
    args=ap.parse_args()
    with np.load(args.triangles,allow_pickle=False) as data:
        result=optimize(data,args.frames)
    args.dest.write_text(json.dumps(result,indent=2)+'\n')
    print(result['adjusted'])
