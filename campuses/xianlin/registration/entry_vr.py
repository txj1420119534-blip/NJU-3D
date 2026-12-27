"""Front view validation from the university panorama, xl-0, cube face f.

Camera pose is estimated from masonry only. Keep the four gold silhouettes
out of that solution. VR images may differ in date, stitching or planting.
"""
from pathlib import Path
import json
import argparse
import sys
from math import sin, cos
import cv2 as cv
import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
import entry
import tablets as stone

# Full cubemap face, column and row from the upper left. 4864 square.
R=2432.
FT=np.array([[1223,2453],[1510,2454],[1970,2456],[2260,2458],
             [2721,2456],[3013,2459],[3461,2463],[3749,2464]])
WALL=np.array([[495,2564],[4473,2578]])
BACK=np.array([[1568,2465],[2266,2467],[2703,2469],[3401,2472]])


def coords():
    anchors=np.arange(4)-1.5
    x=(anchors[:,None]*stone.PITCH+[-stone.WIDTH*.5,stone.WIDTH*.5]).ravel()
    def edge(y,z):
        return np.stack([x,np.full(8,y),np.full(8,z)],axis=-1)
    face=edge(stone.FRONT+stone.TILT*stone.HIGH,stone.HIGH)
    wall=np.array([[i*17.95,stone.WALL[0],stone.CAP] for i in (-1,1)])
    reverse=edge(stone.REAR,stone.HIGH)[[1,3,4,6]]
    return np.vstack([face,wall]),reverse


def project(p,xyz):
    cam=[*p[:3],R,*p[3:]]
    return entry.project(cam,xyz)+[R-1920,R-1080]


def solve():
    src,back=coords()
    dst=np.vstack([FT,BACK])
    train=np.vstack([src[:8],back])
    x0=np.array([-.2,-22.,1.71,-.01,-.036,.004])
    def error(v):
        return (project(v,train)-dst).ravel()
    fit=least_squares(error,x0,x_scale='jac',loss='linear')
    p=fit.x
    dif=error(p).reshape(-1,2)
    diff=project(p,src[8:])-WALL
    def stats(d):
        a=np.linalg.norm(d,axis=1)
        return dict(n=len(d),rms_px=float(np.sqrt(np.mean(a*a))),max_px=float(a.max()),
                    residual=d.round(3).tolist())
    if not fit.success or not .43<p[2]<3.5:
        raise ValueError('Cubemap camera height outside a plausible range')
    return p,dict(pose=p.tolist(),training=stats(dif),wall_holdout=stats(diff),
                  view='xl-0_f / 4864x4864, f=2432, principal point=(2432,2432)')


def camera(p):
    e,_,axes=entry.camera([*p[:3],R,*p[3:]])
    from ground import SOUTH
    yaw=np.deg2rad(SOUTH[2])
    r=np.array([[cos(yaw),sin(yaw),0],[-sin(yaw),cos(yaw),0],[0.,0.,1.]])
    eye=e@r+[*SOUTH[:2],-4.43]
    aim=eye+axes[2]@r*22.
    # Crop exactly [195:4670, 1600:3278] on the original cube.
    w,h=4475,1678
    return dict(eye=eye.tolist(),aim=aim.tolist(),lens=36.*R/w,aspect=w/h,
                shift=[((195+w*.5)-R)/w,(R-(1600+h*.5))/w],roll_rad=p[-1],mood='gold')


def isolate(im):
    b,g,r=cv.split(im.astype('f'))
    # Diffuse gold, plus highlights enclosed by the same coloured wash.
    warm=(r-b>25)&(g-b>14)&(r>149)&(g>134)
    bright=(r>223)&(g>205)&(b>163)
    m=cv.morphologyEx((warm|bright).astype('u1'),cv.MORPH_CLOSE,np.ones((3,3),'u1'))
    n,labels,stats,_=cv.connectedComponentsWithStats(m)
    return np.isin(labels,np.flatnonzero((stats[:,4]>=55)&(np.arange(n)>0)))


def evaluate(p,image,geo,dest):
    src=cv.imread(str(image))
    if src is None or src.shape[:2]!=(4864,4864):
        raise ValueError('Require the complete 4864 square front face, with level-4 centre tiles')
    crop=src[1600:3278,195:4670]
    # Use only the indicated full-resolution tiles.
    if np.min(crop.sum(-1).mean(1))<15:
        raise ValueError('Unfilled panorama strip')
    cv.imwrite(str(dest/'study.png'),crop)
    panels=[]
    report=[]
    for i in range(4):
        xyz=geo['local'+str(i)].reshape(-1,3)
        xy=project(p,xyz).reshape(-1,3,2)
        centre=int(.5*(FT[2*i,0]+FT[2*i+1,0]))
        y=FT[2*i,1]
        x=centre-143
        field=src[y:y+217,x:x+286].copy()
        actual=isolate(field)
        pred=np.zeros(field.shape[:2],np.uint8)
        for tri in np.round(xy-[x,y]).astype('i'):
            cv.fillConvexPoly(pred,tri,1)
        colour=np.array([[45,32,25],[194,194,60],[76,119,239],[183,223,239]],'u1')
        vis=colour[actual.astype('u1')+2*pred]
        panels.append(np.vstack([field,vis]))
        score=np.count_nonzero(pred&actual)/np.count_nonzero(pred|actual)
        report.append(dict(character='南京大學'[i],iou=round(float(score),5),
                           observed=int(actual.sum()),model=int(pred.sum())))
    cv.imwrite(str(dest/'masks.png'),np.hstack(panels))
    return report


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('folder',type=Path)
    ap.add_argument('--image',type=Path)
    ap.add_argument('--triangles',type=Path)
    args=ap.parse_args()
    args.folder.mkdir(parents=True,exist_ok=False)
    p,r=solve()
    if args.image and args.triangles:
        with np.load(args.triangles,allow_pickle=False) as geo:
            r['independent_letters']=evaluate(p,args.image,geo,args.folder)
    (args.folder/'report.json').write_text(json.dumps(r,indent=2,ensure_ascii=False)+'\n')
    (args.folder/'view.json').write_text(json.dumps({'SouthVR':camera(p)},indent=2)+'\n')
    print(json.dumps(r,ensure_ascii=False))
