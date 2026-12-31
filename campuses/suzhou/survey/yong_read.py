"""Measure visible headers on three Yong wings. No images are exported."""
from argparse import ArgumentParser
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from revision import digest,read,write,require
from yong_camera import YONG,solve,plane

HASH={52:'e374f3b00187ba3f7ede1ab8a59c93eb751cb9ff535d6051bc67b66195e0bade',
      53:'d3d7ac09f2e47f03b1afa7c1b689b5cbfd9000b750d83aaf4d36627628ee2c84'}
# Count consecutive unobstructed slots from the west, excluding partial
# rows behind the nearer roofs and the trees in front of the lowest floor.
VISIBLE={
    52:((10,10,10,10,10),(10,10,10,10),(10,8,4,4,4,4,4,4)),
    53:((10,10,10,10,10,8,8),(10,10,10,10,10),(10,10,8,4,4,4,4,3))}
P=20


def spans(mask):
    pairs=np.where(np.diff(np.r_[0,mask.astype(np.int8),0]))[0].reshape(-1,2)
    return pairs


def headers(p,k,visible):
    # Read each row separately. First locate the dark band at the top of
    # a loggia. A partly lit side panel can split its shadow into two.
    result=[]
    slot=[]
    for r,count in enumerate(visible):
        left=round(4.42*P)
        right=round((4.32+min(count,6)*3.55)*P)
        band=(p[:,left:right]<112).mean(1)>.23
        expected=(5.1+r*3.63)*P
        starts=[(a,b) for a,b in spans(band)
                if abs(a-expected)<P*.64 and (b-a)>.76*P]
        if not starts:continue
        require(len(starts)==1,'ambiguous band')
        y,end=starts[0]
        scan=p[y+6:y+16]
        # A bright window jamb leaves a small break in the dark area.
        mask=scan.mean(0)<105
        seg=spans(mask)
        wall=[(int(a),int(b)) for a,b in seg
              if a>1.*P and b<3.96*P and b-a>1.15*P]
        if len(wall)==1:slot.append([r,*wall[0]])
        for j in range(count):
            est=(5.9+(.41 if r%2==0 else -.41)+3.63*j)*P
            marks=[(a,b) for a,b in seg if abs((a+b)*.5-est)<1.44*P
                   and a>3.65*P and 1.92*P<=b-a<=2.81*P]
            if len(marks)!=1:continue
            a,b=marks[0]
            require(0<a<b<p.shape[1]-1,'image edge')
            result.append([r,j,int(a),int(b),int(y)])
    require(len(result)>16 and len(slot)>=2,'insufficient controls')
    return dict(headers=result,shaft=slot)


def measure(images,out):
    frames={}
    for i,d in HASH.items():
        img=images/f'F-{i}.jpg'
        require(digest(img)==d,'input frame')
        a=cv.imread(str(img),cv.IMREAD_GRAYSCALE)
        require(a.shape==(1080,1920),'frame size')
        q,camera=solve(i)
        rows=[]
        for k in range(3):
            H=plane(q,i,k)
            M=np.diag([P,P,1.])@np.linalg.inv(H)
            crop=cv.warpPerspective(a,M,(round(YONG[k][3]*P),41*P))
            row=headers(crop,k,VISIBLE[i][k])
            print(i,k,len(row['headers']),len(row['shaft']),flush=True)
            rows.append(row)
        frames[str(i)]=dict(hash=d,camera=camera,blocks=rows)
    report=dict(scale=P,frames=frames)
    write(out,report)
    # JSON normalises the control tuples to lists.
    import json
    require(read(out)==json.loads(json.dumps(report)),'controls readback')
    print('measured',digest(out),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for key in ('images','out'):cli.add_argument(key,type=Path)
    measure(**vars(cli.parse_args()))
