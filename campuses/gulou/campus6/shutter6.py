"""Three one-second tests, all from the same physical 24 fps camera.

Report residuals after local optical flow as a flicker proxy. Also record
absolute error against three stills and edge energy. Optical flow is a
diagnostic only, never used to synthesise any frame of the film.
"""
import cv2
import numpy as np
from pathlib import Path
import sys,json,subprocess as sp
cv2.setNumThreads(1)
TIMES=[10,37,63]


def strip(reel,out):
    rows=(reel/'camera.txt').read_bytes().splitlines(True)
    if len(rows)!=240:raise ValueError('Use travelling6 test')
    r=rows[25:49]+rows[116:140]+rows[184:208]
    out.mkdir(exist_ok=False,parents=True)
    (out/'motion.txt').write_bytes(b''.join(r))
    (out/'contact.txt').write_bytes(b''.join(r[k] for k in TIMES))


def luma(array):
    return cv2.transform(array,np.array([[.2126,.7152,.0722]],np.float32))


def read(path,w,h):
    b=sp.check_output(['ffmpeg','-nostdin','-loglevel','error','-xerror','-threads','1','-i',str(path),
        '-map','0:v:0','-filter_threads','1','-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=full',
        '-threads','1','-f','rawvideo','-pix_fmt','rgb24','-'])
    return [luma(x) for x in np.frombuffer(b,dtype='u1').reshape(72,h,w,3)]


def metrics(movie,k,ref):
    h,w=ref.shape
    y,x=np.indices((h,w),dtype='f')
    grid=np.stack([x,y],axis=-1)
    flow=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)
    raw=movie[TIMES[k]]
    edge=cv2.Laplacian(raw,cv2.CV_32F).std()
    soft=lambda u:cv2.GaussianBlur(u,(3,3),.53)
    d=np.abs(soft(raw).astype('f')-soft(ref))[4:-4,4:-4]
    stats=[]
    for j in range(k*24+2,k*24+24):
        before,now=movie[j-1:j+1]
        field=flow.calc(now,before,None)
        q=cv2.remap(before,grid+field,None,cv2.INTER_LINEAR)
        err=np.abs(q.astype('f')-now)[10:-10,10:-10]
        stats.append([err.mean(),np.percentile(err,95),100*(err>25).mean()])
    data=[d.mean(),np.percentile(d,95),edge,*np.mean(stats,axis=0)]
    return dict(zip(('vs_still','p95','edge','temporal','high','over25'),[round(float(x),4) for x in data]))


def compare(contacts,a,b,target):
    refs=[luma(cv2.imread(str(c))[:,:,::-1].copy()) for c in contacts]
    films=[read(path,*refs[0].shape[::-1]) for path in (a,b)]
    result={}
    for k,label in enumerate(['sprig','north','avenue']):
        result[label]=[metrics(movie,k,refs[k]) for movie in films]
        print(label,result[label])
    with target.open('x') as out:json.dump(result,out,indent=2)


if __name__=='__main__':
    paths=list(map(Path,sys.argv[1:]))
    if len(paths)==2:strip(*paths)
    else:compare(paths[:3],*paths[3:])
