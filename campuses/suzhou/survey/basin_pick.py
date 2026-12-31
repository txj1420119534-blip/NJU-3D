"""Measure projected crest support distances from F without exporting any reference pixels."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from hill_solve import FRAMES,proj,samples
from hill_views import SHA
from hill_plan import BEDS,island,grade,rim
from revision import digest,require,write,read

SELECT=(25,29,32,35,39,43,47,51,55,59,61,63,65,67,69,71,73,75)
ANGLES=np.arange(-18,218,4)
NORMAL=np.stack([np.cos(np.deg2rad(ANGLES)),np.sin(np.deg2rad(ANGLES))],axis=1)


def cap(camera,image,i):
    # A pair of conservative search windows around the previous projections.
    # Search the light horizontal surface separately from the grey wall below.
    xy=island(BEDS[3])
    z=rim(3,xy[:,1])
    g=np.zeros((540,960),np.uint8)
    for h in (z,z-.13+.062*(xy[:,1]+BEDS[3][-2])):
        uv=proj(camera[None],np.c_[xy,h])[0]
        hull=cv.convexHull(uv.astype('f'))
        cv.fillConvexPoly(g,np.rint(hull).astype(np.int32),1)
    r=38 if i>49 else 25 if i>28 else 13
    g=cv.dilate(g,cv.getStructuringElement(cv.MORPH_ELLIPSE,(r,r)))
    v=image.mean(2)
    mask=(g>0)&(v>(146 if i<48 else 139))&(np.ptp(image,axis=2)<24)
    y,x=np.nonzero(mask)
    return np.c_[x+.5,y+.5]


def readout(pts,i):
    take=(ANGLES>=0)&(ANGLES<=198)
    if i>=61:take&=ANGLES>155
    elif i<=32:take&=ANGLES<=188
    else:take|=ANGLES>=-12
    if i<=59:take&=ANGLES<=202
    val=pts@NORMAL.T
    g=pts[val.argmax(0)]
    take&=(g[:,1]<533.)&(g[:,0]<947)
    # Keep only directions away from the crop, without inferring the hidden side.
    return [[int(ANGLES[j]),round(float(w),6)] for j,w in enumerate(val.max(0)) if take[j]]


def run(images,out):
    cv.setNumThreads(1)
    cams=samples()
    h=sha256()
    measurements=[]
    for i in range(76):
        path=images/f'F{i:02}.jpg'
        h.update(path.read_bytes())
        if i not in SELECT:continue
        image=cv.imread(str(path),cv.IMREAD_COLOR)
        require(image.shape==(540,960,3),'frame shape')
        measurements.append([i,readout(cap(cams[i],image,i),i)])
    require(h.hexdigest()==FRAMES and len(measurements)==18 and
            sum(len(r) for _,r in measurements)==607,'image controls')
    doc=dict(series=FRAMES,poses=SHA,cv=cv.__version__,method=digest(Path(__file__)),
             units=['frame','degrees','px'],samples=measurements)
    write(out,doc)
    require(read(out)==doc,'observations')
    print('support table',digest(out),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('images',type=Path)
    cli.add_argument('out',type=Path)
    run(**vars(cli.parse_args()))
