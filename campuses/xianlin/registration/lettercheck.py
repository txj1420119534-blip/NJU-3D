"""Private visual check against two owner-supplied or university reference frames.

Read reprojected triangles from campus/review.py's --save-triangles. No
typeface, bitmap, text curve, photograph or video is distributed here.
Input ordering follows entry.py. Crops and masks are local study materials.
"""
from pathlib import Path
import argparse
import json
import sys

import cv2 as cv
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent/'campus')]
import entry
import tablets as stone


def plane(raw, i):
    corners=np.array([[-1.24,2.385],[1.24,2.385],[1.24,.12],[-1.24,.12]])
    u=(i-1.5)*stone.PITCH
    xyz=[[u+x,stone.FRONT+stone.TILT*z-stone.RAISED,z] for x,z in corners]
    src=entry.project(raw,xyz).astype('f')
    return cv.getPerspectiveTransform(src,raster(corners).astype('f'))


def raster(points):
    return (np.asarray(points)*[1.,-1.]+[1.24,2.385])*331.


def gold(frame, mask, which):
    # Transparent reflections, stone and blue bedding flowers are excluded by
    # chroma. Keep the two thresholds fixed between trials and between views.
    b,g,r=cv.split(frame.astype('f'))
    field=((r-b>39)&(g-b>27)&(r>128)).astype('u1')*255
    result=cv.warpPerspective(field,mask,(821,750))>128
    result[:20,:]=False
    result[690:,:]=False
    result[:,:124 if which else 96]=False
    result[:,-95:]=False
    n,ids,stats,_=cv.connectedComponentsWithStats(result.astype('u1'))
    return np.isin(ids,np.flatnonzero((stats[:,4]>1101)&(np.arange(n)>0)))


def compare(folder, mesh, paths, q=None):
    if q is None:
        q=entry.surface_fit()
    folder.mkdir(parents=True,exist_ok=False)
    result=[]
    pal=np.array([[45,32,25],[194,194,60],[76,119,239],[183,223,239]],'u1')
    for j,path in enumerate(paths):
        photo=cv.imread(str(path))
        if photo is None or photo.shape[:2]!=(2160,3840):
            raise ValueError('Expected original 3840 × 2160 frame '+str(path))
        row,views,diff=[],[],[]
        for i in range(4):
            h=plane(q[9+j*7:16+j*7],i)
            ref=gold(photo,h,j)
            if not ref.any():
                raise ValueError('Could not isolate the lettering')
            views.append(cv.warpPerspective(photo,h,(821,750)))
            tri=mesh[f'south{i}']
            xy=raster(tri*[stone.SIZE,stone.SIZE/np.hypot(1.,stone.TILT)]+[stone.X[i],stone.BASE[i]])
            if f'local{i}' in mesh:
                # Project the actual hollow, with its varying depth, through
                # the calibrated camera before rectifying the frontal view.
                space=mesh[f'local{i}'].reshape(-1,3)
                pixels=entry.project(q[9+j*7:16+j*7],space)
                xy=cv.perspectiveTransform(pixels.reshape(-1,1,2),h).reshape(-1,3,2)
            mask=np.zeros_like(ref,'u1')
            for t in np.rint(xy).astype('i'):
                cv.fillConvexPoly(mask,t,1)
            score=float(np.count_nonzero(ref&mask)/np.count_nonzero(ref|mask))
            row.append(round(score,5))
            diff.append(pal[ref.astype('u1')+2*mask])
        cv.imwrite(str(folder/f'frame{j}.png'),np.vstack([np.hstack(views),np.hstack(diff)]))
        result.append(row)
    record=dict(label='Fitted controls, colour-mask IoU. Not independent survey error.',
                raw_resolution=[3840,2160],pixels_per_m=331,frames=result,mean=float(np.mean(result)))
    with (folder/'comparison.json').open('x') as out:
        json.dump(record,out,indent=1)
    print(record)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('triangles',type=Path)
    cli.add_argument('folder',type=Path)
    cli.add_argument('frames',nargs=2,type=Path)
    cli.add_argument('--gate-frame',type=Path,help='Test the alternate camera pair from gate_depth.py')
    args=cli.parse_args()
    q=None
    if args.gate_frame:
        poses=json.loads(args.gate_frame.read_text(encoding='utf8'))
        if poses['schema']!='XL-gate-depth-1' or poses['image']!=[3840,2160]:
            raise ValueError('Need the two gate views at the native resolution')
        q=entry.surface_fit()
        for start,key in ((9,'Inscription'),(16,'GateDec')):
            row=poses['views'][key]
            initial=q[start:start+7]
            if not np.allclose(initial,row['before']['parameters'],rtol=1e-6,atol=1e-6):
                raise ValueError('Recalibrate the base view for '+key)
            initial[:]=row['after']['parameters']
    with np.load(args.triangles,allow_pickle=False) as data:
        compare(args.folder,data,args.frames,q)
