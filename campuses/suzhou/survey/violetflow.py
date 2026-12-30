"""Replay V124 -> V123.32 optical tracking from a permitted copy of V.

Read-only. Prints differences relative to the rounded survey controls.
Raw frames stay in memory. Rebuilding the scene does not require the film.
"""
import argparse
from pathlib import Path
import subprocess
import json
import sys

import cv2 as cv
import numpy as np


def follow(frames,points,window):
    u=points.copy()
    success=[]
    errors=[]
    for a,b in zip(frames,frames[1:]):
        u,s,e=cv.calcOpticalFlowPyrLK(a,b,u,None,winSize=(window,window),maxLevel=2,
                                      criteria=(cv.TERM_CRITERIA_EPS|cv.TERM_CRITERIA_COUNT,50,.0002))
        success.append(s.ravel())
        errors.append(e.ravel())
    return u,np.min(success,axis=0),np.mean(errors,axis=0)


def replay(clip):
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from auditoriumfit import V124
    cv.setNumThreads(2)
    seq=subprocess.check_output(['ffmpeg','-v','error','-nostdin','-xerror','-threads','1',
                                 '-ss','123.32','-i',str(clip),'-an','-frames:v','18',
                                 '-threads','1','-f','rawvideo','-pix_fmt','gray','-'])
    frames=np.frombuffer(seq,dtype='u1').reshape(18,2160,3840)
    data=json.loads(Path(__file__).with_name('violet-obs.json').read_text())
    obs=data['controls']+data['garden']
    u=np.float32([q['uv'] for q in obs])
    # The west-campus controls were transcribed at 1080 x 608. Recover
    # their exact scaled positions before the 0.01-pixel JSON rounding.
    scale=np.array([3840/1080,2160/608])
    n=len(data['controls'])
    m=n-V124.size//2
    original=u.copy()
    u[:m]=np.rint(u[:m]/scale)*scale
    u[m:n]=V124.reshape(-1,2)*scale
    assert np.max(np.abs(u-original))<.0055
    ref,a,error=follow(frames[::-1],u,33)
    back,b,_=follow(frames,ref,33)
    wide,c,_=follow(frames[::-1],u,45)
    def norm(t):return np.linalg.norm(t,axis=1)
    turn,window=norm(back-u),norm(wide-ref)
    diff=norm(ref-[q['ref'] for q in obs])
    old=np.asarray([q['reverse']<=.35 and q['window']<=1.3 for q in obs])
    good=(a*b*c!=0)&(turn.round(2)<=.35)&(window.round(2)<=1.3)
    raw=(a*b*c!=0)&(turn<=.35)&(window<=1.3)
    for i in [True,False]:
        ids=np.arange(len(u))<len(data['controls'])
        if not i:ids=~ids
        print('controls' if i else 'garden',int(good[ids].sum()),'of',int(ids.sum()),
              'median error',float(np.median(error[ids])),
              'max displacement delta',float(diff[ids].max()))
    print('gates changed',[p['name'] for p,k in zip(obs,good!=old) if k])
    print('at rounding boundary',[p['name'] for p,k in zip(obs,good!=raw) if k])
    print('lost',[p['name'] for p,k in zip(obs,a*b*c) if not k])


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('clip',type=Path)
    replay(ap.parse_args().clip)
